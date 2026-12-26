#!/usr/bin/env python3
"""Render verification and the quality ledger.

check   measured export gates (streams, timing, loudness, black, freeze, silence)
seams   every frame compared with its neighbours (flashes, freezes, cuts)
sheet   review frames, a contact sheet and a frame index for a reviewer to look at
qa      a quality report that stays unchecked until someone records what they saw or heard

Exit codes: 0 pass, 1 a check failed, 3 nothing failed but something was not checked.
Measurements never mark a visual or listening item as passed."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
import sys

from studio import digest, read, require, save
from audio import measure

FF = ["ffmpeg", "-nostdin", "-hide_banner"]
PRESETS = {"short": dict(width=1080, height=1920), "long": dict(width=1920, height=1080)}

# item -> (what a pass needs, question for the reviewer)
ITEMS = {
    "hook": ("frames", "Do the first seconds show and say something that earns the next ten?"),
    "retention": ("frames", "Does each beat change what is on screen and move the question forward?"),
    "script": ("note", "Is the narration natural speech with one through-line and a real payoff?"),
    "facts": ("note", "Does every claim, number and unit match a recorded source?"),
    "originality": ("note", "Is the script, look and framing the channel's own, not a copy?"),
    "visual-quality": ("frames", "Are the frames sharp, clean and free of artefacts or placeholder content?"),
    "animation": ("frames", "Is motion purposeful and smooth through each cut and transition?"),
    "composition": ("frames", "Is the subject clear, balanced and inside the safe area?"),
    "narration": ("listen", "Are pronunciation, pace and tone right for every name and number?"),
    "audio-mix": ("listen", "Is speech clear over the bed, with no clicks, pumping or cut tail?"),
    "caption-timing": ("frames", "Do captions match the spoken words at the sampled frames?"),
    "mobile-readability": ("frames", "Is every text line readable at phone size?"),
    "brand": ("frames", "Do palette, type and recurring elements match the approved style?"),
    "rights": ("ledger", "Is every asset cleared with evidence and attribution?"),
    "export": ("check", "Does the file meet the technical target?"),
    "brief": ("note", "Does the cut deliver what the original brief promised?"),
}


def probe(path):
    result = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format",
                             "-of", "json", str(path)], check=True, capture_output=True, text=True)
    return json.loads(result.stdout), result.stderr.strip()


def detect(path, stream, chain, pattern):
    log = subprocess.run(FF + ["-i", str(path), "-map", stream, "-vf" if stream.startswith("0:v") else "-af",
                               chain, "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    return re.findall(pattern, log)


def faststart(path):
    """True when the index atom comes before the media data, so playback can start while loading."""
    with path.open("rb") as f:
        at = 0
        while True:
            head = f.read(8)
            if len(head) < 8:
                return None
            size, kind = int.from_bytes(head[:4], "big"), head[4:]
            if kind in (b"moov", b"mdat"):
                return kind == b"moov"
            if size == 1:
                size = int.from_bytes(f.read(8), "big")
            if size < 8:
                return None
            at += size
            f.seek(at)


def check(path, spec):
    require(path.suffix.lower() == ".mp4" and path.is_file(), "Supply a local MP4")
    data, errors = probe(path)
    rows = []
    def row(name, ok, seen, want=None):
        rows.append(dict(check=name, result="skipped" if ok is None else "pass" if ok else "fail",
                         observed=seen, expected=want))
    video = [s for s in data["streams"] if s["codec_type"] == "video"]
    audio = [s for s in data["streams"] if s["codec_type"] == "audio"]
    row("decode", not errors, errors or "no decoder errors")
    row("video-tracks", len(video) == 1, len(video), 1)
    require(video, "No video track")
    v = video[0]
    fps = Fraction(v["avg_frame_rate"])
    frames = int(v["nb_read_frames"])
    seconds = float(data["format"]["duration"])
    for key, seen in (("width", v["width"]), ("height", v["height"])):
        row(key, None if key not in spec else seen == spec[key], seen, spec.get(key))
    row("fps", None if "fps" not in spec else fps == Fraction(str(spec["fps"])), float(fps), spec.get("fps"))
    row("constant-frame-rate", v["avg_frame_rate"] == v["r_frame_rate"], f'{v["avg_frame_rate"]} avg, {v["r_frame_rate"]} base')
    row("video-codec", None if "video_codec" not in spec else v["codec_name"] == spec["video_codec"],
        v["codec_name"], spec.get("video_codec"))
    row("pixel-format", None if "pix_fmt" not in spec else v["pix_fmt"] == spec["pix_fmt"], v["pix_fmt"], spec.get("pix_fmt"))
    if "min_seconds" in spec or "max_seconds" in spec:
        row("duration", spec.get("min_seconds", 0) <= seconds <= spec.get("max_seconds", 1e9), round(seconds, 3),
            [spec.get("min_seconds"), spec.get("max_seconds")])
    else:
        row("duration", None, round(seconds, 3))
    if "frames" in spec:
        row("frame-count", frames == spec["frames"], frames, spec["frames"])
    row("faststart", faststart(path), "index first" if faststart(path) else "index after media or unknown")
    black = detect(path, "0:v:0", "blackdetect=d=0.2:pix_th=0.08", r"black_start:([\d.]+) black_end:([\d.]+)")
    row("no-black-stretch", not black, [[float(a), float(b)] for a, b in black])
    freeze = detect(path, "0:v:0", "freezedetect=n=-60dB:d=%s" % spec.get("freeze_seconds", 3),
                    r"freeze_start: ([\d.]+)")
    row("no-long-freeze", not freeze, [float(x) for x in freeze], f'under {spec.get("freeze_seconds", 3)} s')
    want_audio = spec.get("audio", True)
    row("audio-tracks", len(audio) == int(bool(want_audio)), len(audio), int(bool(want_audio)))
    loud = None
    if audio:
        a = audio[0]
        row("audio-sync-length", abs(float(a["duration"]) - float(v["duration"])) <= 2 / float(fps),
            round(float(a["duration"]) - float(v["duration"]), 4), "within two frames")
        row("audio-rate", None if "sample_rate" not in spec else int(a["sample_rate"]) == spec["sample_rate"],
            int(a["sample_rate"]), spec.get("sample_rate"))
        row("audio-channels", None if "channels" not in spec else a["channels"] == spec["channels"],
            a["channels"], spec.get("channels"))
        loud = measure(path)
        level = loud["integrated_lufs"]
        row("audio-audible", level is not None and level > -50, level, "above -50 LUFS")
        if "lufs" in spec and loud["integrated_lufs"] is not None:
            row("loudness", abs(loud["integrated_lufs"] - spec["lufs"]) <= spec.get("lufs_tolerance", 1.0),
                loud["integrated_lufs"], f'{spec["lufs"]} ±{spec.get("lufs_tolerance", 1.0)} LUFS')
        else:
            row("loudness", None, loud["integrated_lufs"])
        peak = loud["true_peak_dbtp"]
        row("true-peak", peak is not None and peak <= spec.get("peak", -1.0) + 0.05, peak, f'≤ {spec.get("peak", -1.0)} dBTP')
        gaps = detect(path, "0:a:0", "silencedetect=noise=-50dB:d=%s" % spec.get("silence_seconds", 2),
                      r"silence_start: (-?[\d.]+)")
        row("no-long-silence", not gaps, [float(x) for x in gaps], f'under {spec.get("silence_seconds", 2)} s')
    counts = {k: sum(r["result"] == k for r in rows) for k in ("pass", "fail", "skipped")}
    return dict(file=path.name, sha256=digest(path.resolve()), seconds=round(seconds, 3), frames=frames,
                fps=float(fps), width=v["width"], height=v["height"], loudness=loud, counts=counts, rows=rows,
                verdict="fail" if counts["fail"] else "incomplete" if counts["skipped"] else "pass",
                scope="File measurements only. Nobody has looked at or listened to this cut yet.")


def seams(path, flash=0.18, still=0.002, hold=3.0):
    """Decode every frame small and grey, then compare neighbours."""
    data, _ = probe(path)
    v = next(s for s in data["streams"] if s["codec_type"] == "video")
    fps = float(Fraction(v["avg_frame_rate"]))
    w, h = 32, 18
    proc = subprocess.Popen(FF + ["-v", "error", "-i", str(path), "-map", "0:v:0", "-vf", f"scale={w}:{h},format=gray",
                                  "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    size, prev, diffs = w * h, None, []
    while True:
        frame = proc.stdout.read(size)
        if len(frame) < size:
            break
        if prev is not None:
            diffs.append(sum(abs(x - y) for x, y in zip(frame, prev)) / (size * 255))
        prev = frame
    require(proc.wait() == 0 and diffs, "Could not decode frames")
    flashes, cuts, freezes, run = [], [], [], 0
    for i, d in enumerate(diffs):
        nxt = diffs[i + 1] if i + 1 < len(diffs) else 0
        if d > flash and nxt > flash:
            flashes.append(round((i + 1) / fps, 3))  # one odd frame between two similar stretches
        elif d > flash and (not flashes or abs(flashes[-1] - i / fps) > 2 / fps):
            cuts.append(round((i + 1) / fps, 3))
        run = run + 1 if d < still else 0
        if run == int(hold * fps):
            freezes.append(round((i + 1 - run) / fps, 3))
    return dict(frames=len(diffs) + 1, fps=fps, hard_cuts=cuts, single_frame_flashes=flashes,
                still_stretches=freezes, verdict="fail" if flashes else "pass",
                scope="Flashes fail. Cuts and stills are listed for a reviewer to judge against the plan.")


def sheet(path, out, count=12, cuts=(), safe=None, width=360):
    """Frames across the cut, plus one each side of every listed cut time."""
    require(path.is_file(), "Supply a local video")
    require(not out.exists(), "Choose a new review folder")
    data, _ = probe(path)
    v = next(s for s in data["streams"] if s["codec_type"] == "video")
    fps = float(Fraction(v["avg_frame_rate"]))
    total = int(v["nb_read_frames"])
    last = max(total - 2, 0) / fps  # seeking to the very last frame is unreliable; stop one frame short
    times = {round(last * i / (count - 1), 3) for i in range(count)} if count > 1 else {0.0}
    for cut in cuts:
        times |= {round(max(cut - 1 / fps, 0), 3), round(min(cut + 1 / fps, last), 3)}
    out.mkdir(parents=True)
    scale = f"scale={width}:-2"
    if safe:
        top, bottom, left, right = safe
        fw, fh = v["width"], v["height"]
        scale = (f"drawbox=x={left}:y={top}:w={fw - left - right}:h={fh - top - bottom}:color=red@0.9:t=6,{scale}")
    index = []
    for n, at in enumerate(sorted(times), 1):
        name = f"frame-{n:02}.jpg"
        subprocess.run(FF + ["-v", "error", "-ss", f"{at:.3f}", "-i", str(path), "-frames:v", "1", "-vf", scale + ",format=yuvj420p",
                             "-q:v", "3", str(out / name)], check=True)
        require((out / name).is_file(), f"No frame at {at} s")
        index.append(dict(frame=name, seconds=at, near_cut=any(abs(at - c) <= 2 / fps for c in cuts)))
    cols = min(6, len(index))
    rows = -(-len(index) // cols)
    subprocess.run(FF + ["-v", "error", "-framerate", "1", "-i", str(out / "frame-%02d.jpg"), "-vf",
                         f"tile={cols}x{rows}:padding=6:margin=6", "-frames:v", "1", "-q:v", "3",
                         str(out / "contact-sheet.jpg")], check=True)
    save(out / "frames.json", dict(video=path.name, sha256=digest(path.resolve()), safe_area_drawn=bool(safe),
                                  order="left to right, top to bottom", frames=index))
    return dict(folder=str(out), sheet=str(out / "contact-sheet.jpg"), frames=index,
                next="Open the contact sheet and the frames. Record what you see with qa judge.")


def qa_path(job):
    return job / "qa.json"


def qa_init(job, master, spec):
    report = check(job / master, spec)
    data = dict(master=master, sha256=report["sha256"], technical=report, items={
        name: dict(status="unchecked", needs=needs, question=question, evidence=None, fixes=[])
        for name, (needs, question) in ITEMS.items()})
    data["items"]["export"].update(status="pass" if report["verdict"] == "pass" else
                                   "fix" if report["verdict"] == "fail" else "unchecked",
                                   evidence=f'{report["counts"]} measured on {master}')
    if qa_path(job).exists():
        qa_path(job).rename(job / f"qa-{read(qa_path(job))['sha256'][:8]}.json")
    save(qa_path(job), data)
    return write_report(job, data)


def astra_heard(job, sha, item, name):
    """Accept Astra's ears only for this exact file, with sound proven heard and no open sound note."""
    require(name and (job / name).is_file(), "Point --review at the astra.py report")
    report = read(job / name)
    require(report.get("sha256") == sha, "That review is of a different cut")
    require(report.get("status") == "checked" and report.get("heard") is True, "Astra did not hear this cut")
    kinds = {"narration": ("voice",), "audio-mix": ("mix", "music", "sound-effect")}[item]
    found = [n["problem"] for n in report["notes"] if n["kind"] in kinds]
    require(not found, f"Astra reported: {found[:1]}. Fix it and review the new cut, or ask the owner to listen.")


def qa_judge(job, a):
    data = read(qa_path(job))
    require(digest(job / data["master"]) == data["sha256"], "The master changed. Run qa init on the new cut.")
    require(a.item in ITEMS and a.item != "export", "Unknown item, or export which only measurements can set")
    item = data["items"][a.item]
    require(a.evidence.strip(), "Say what was seen, heard or read")
    frames = []
    for ref in a.frame:
        folder, _, name = ref.rpartition("/")
        index = read(job / folder / "frames.json")
        require(index["sha256"] == data["sha256"], "Those frames came from a different cut")
        require(any(f["frame"] == name for f in index["frames"]), f"{name} is not in that frame index")
        frames.append(ref)
    if a.status == "pass":
        needs = item["needs"]
        if needs == "frames":
            require(frames, "A visual pass needs at least one --frame that the reviewer opened")
        elif needs == "listen":
            require(a.heard_by in ("owner", "transcript", "astra"),
                    "A listening pass needs --heard-by owner, --heard-by transcript with a fresh transcript of the mix, "
                    "or --heard-by astra with its review of this cut")
            if a.heard_by == "astra":
                astra_heard(job, data["sha256"], a.item, a.review)
            if a.heard_by == "transcript":
                require(a.transcript and (job / a.transcript).is_file(), "Point --transcript at the fresh transcript file")
        elif needs == "ledger":
            from studio import rights
            require(rights(job)["ok"], "The asset rights ledger still has open entries")
    item.update(status=a.status, evidence=a.evidence, frames=frames, heard_by=a.heard_by,
                transcript=a.transcript, review=a.review, reviewer=a.reviewer)
    if a.status == "fix":
        require(a.fix, "Give the fix: which stage to redo and what to change")
        item["fixes"].append(a.fix)
    save_replace(qa_path(job), data)
    return write_report(job, data)


def save_replace(path, value):
    path.unlink()
    save(path, value)


def write_report(job, data):
    items = data["items"]
    open_items = [k for k, v in items.items() if v["status"] == "unchecked"]
    fixes = [k for k, v in items.items() if v["status"] == "fix"]
    verdict = "fix" if fixes else "incomplete" if open_items else "pass"
    lines = [f"# Quality report", "", f"Master `{data['master']}` · SHA-256 `{data['sha256']}`", "",
             f"**Verdict: {verdict}.** {len(fixes)} to fix, {len(open_items)} not yet checked.", "",
             "| Item | Status | Evidence | Fix |", "| --- | --- | --- | --- |"]
    for name, v in items.items():
        seen = (v["evidence"] or v["question"]).replace("|", "/")
        if v.get("frames"):
            seen += " (" + ", ".join(v["frames"]) + ")"
        lines.append(f"| {name} | {v['status']} | {seen} | {'; '.join(v['fixes']).replace('|', '/')} |")
    lines += ["", "## Measured export checks", "", "| Check | Result | Observed | Expected |", "| --- | --- | --- | --- |"]
    for r in data["technical"]["rows"]:
        lines.append(f"| {r['check']} | {r['result']} | {r['observed']} | {r['expected'] if r['expected'] is not None else ''} |")
    lines += ["", "Unchecked means nobody has verified it. It is not a pass.", ""]
    (job / "quality-report.md").write_text("\n".join(lines), encoding="utf8")
    return dict(verdict=verdict, to_fix=fixes, unchecked=open_items, report=str(job / "quality-report.md"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def target(p):
        p.add_argument("--preset", choices=sorted(PRESETS), help="Frame size for vertical short or landscape long form")
        p.add_argument("--spec", type=Path, help="JSON with the channel's own targets")
        for key in ("width", "height", "frames", "sample_rate", "channels"):
            p.add_argument("--" + key.replace("_", "-"), type=int)
        for key in ("fps", "min_seconds", "max_seconds", "lufs", "peak"):
            p.add_argument("--" + key.replace("_", "-"), type=float)
        p.add_argument("--silent", action="store_true", help="The cut has no audio track by design")

    p = sub.add_parser("check")
    p.add_argument("video", type=Path)
    target(p)
    sub.add_parser("seams").add_argument("video", type=Path)
    p = sub.add_parser("sheet")
    p.add_argument("video", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("--count", type=int, default=12)
    p.add_argument("--cut", type=float, action="append", default=[], help="Cut time in seconds to sample around")
    p.add_argument("--timeline", type=Path, help="timeline.json from edit.py, to sample around every cut")
    p.add_argument("--safe", type=int, nargs=4, metavar=("TOP", "BOTTOM", "LEFT", "RIGHT"))
    q = sub.add_parser("qa").add_subparsers(dest="action", required=True)
    p = q.add_parser("init")
    p.add_argument("episode", type=Path)
    p.add_argument("master")
    target(p)
    p = q.add_parser("judge")
    p.add_argument("episode", type=Path)
    p.add_argument("item")
    p.add_argument("status", choices=["pass", "fix", "unchecked"])
    p.add_argument("--evidence", required=True)
    p.add_argument("--frame", action="append", default=[], help="review-folder/frame-NN.jpg that was opened")
    p.add_argument("--heard-by", choices=["owner", "transcript", "astra"])
    p.add_argument("--transcript")
    p.add_argument("--review", help="astra.py report for this exact master, relative to the episode")
    p.add_argument("--fix")
    p.add_argument("--reviewer", default="unnamed")
    q.add_parser("show").add_argument("episode", type=Path)
    a = parser.parse_args()

    def spec():
        out = dict(PRESETS.get(a.preset, {}))
        if a.spec:
            out.update(read(a.spec))
        for key in ("width", "height", "frames", "sample_rate", "channels", "fps", "min_seconds", "max_seconds", "lufs", "peak"):
            if getattr(a, key) is not None:
                out[key] = getattr(a, key)
        if a.silent:
            out["audio"] = False
        return out

    if a.command == "check":
        out = check(a.video, spec())
    elif a.command == "seams":
        out = seams(a.video)
    elif a.command == "sheet":
        cuts = list(a.cut)
        if a.timeline:
            plan = read(a.timeline)
            cuts += [s["at"] / plan["fps"] for s in plan["shots"][1:]]
        out = sheet(a.video, a.folder, a.count, cuts, a.safe)
    else:
        job = a.episode.resolve()
        require(job.is_dir(), "Supply the episode folder")
        if a.action == "init":
            out = qa_init(job, a.master, spec())
        elif a.action == "judge":
            out = qa_judge(job, a)
        else:
            out = write_report(job, read(qa_path(job)))
    print(json.dumps(out, indent=2, ensure_ascii=False))
    verdict = out.get("verdict")
    sys.exit(1 if verdict in ("fail", "fix") else 3 if verdict == "incomplete" else 0)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, StopIteration, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped • {error}")
