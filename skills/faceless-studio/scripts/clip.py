#!/usr/bin/env python3
"""Cut and reframe authorised local recordings. Works on a copy and records where each cut
came from. Never downloads: the source must be a local file the owner may use."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import wave

from studio import RIGHTS, digest, read, require, save

FF = ["ffmpeg", "-nostdin", "-hide_banner"]


def local(path):
    require("://" not in str(path), "Local files only. This tool does not download.")
    path = Path(path)
    require(path.is_file() and path.stat().st_size, f"Missing source {path}")
    return path


def info(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)], text=True)
    data = json.loads(out)
    video = [s for s in data["streams"] if s["codec_type"] == "video"]
    audio = [s for s in data["streams"] if s["codec_type"] == "audio"]
    return dict(seconds=float(data["format"]["duration"]), video=len(video), audio=len(audio),
                width=video[0]["width"] if video else None, height=video[0]["height"] if video else None,
                fps=video[0]["avg_frame_rate"] if video else None)


def scenes(path, threshold=0.3):
    log = subprocess.run(FF + ["-i", str(path), "-map", "0:v:0", "-vf", f"select='gt(scene,{threshold})',showinfo",
                               "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    return [round(float(t), 3) for t in re.findall(r"pts_time:([\d.]+)", log)]


def silences(path, noise=-35, gap=0.3):
    log = subprocess.run(FF + ["-i", str(path), "-map", "0:a:0", "-af", f"silencedetect=noise={noise}dB:d={gap}",
                               "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    starts = re.findall(r"silence_start: (-?[\d.]+)", log)
    ends = re.findall(r"silence_end: (-?[\d.]+)", log)
    return [[round(max(float(a), 0), 3), round(float(b), 3)] for a, b in zip(starts, ends)]


def snap(path, at, window=0.4):
    """Move a cut point to the quietest 10 ms nearby, so a word or breath is not clipped."""
    start = max(at - window, 0)
    raw = subprocess.run(FF + ["-v", "error", "-ss", f"{start:.3f}", "-t", f"{2 * window:.3f}", "-i", str(path),
                               "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    step = 160 * 2
    best, quiet = at, None
    for i in range(0, len(raw) - step + 1, step):
        chunk = memoryview(raw)[i:i + step].cast("h")
        rms = (sum(x * x for x in chunk) / len(chunk)) ** .5
        if quiet is None or rms < quiet:
            quiet, best = rms, start + (i + step / 2) / 32000
    require(quiet is not None, "No audio near that time")
    return dict(requested=at, snapped=round(best, 3), rms=round(quiet, 1), silent=quiet < 200,
                note=None if quiet < 200 else "No silence nearby. Listen to this edge.")


def layout(mode, w, h, centre):
    if mode == "source":
        return "null"
    if mode == "crop":
        return (f"scale=-2:{h},crop={w}:{h}:(iw-{w})*{centre}:0,setsar=1" )
    if mode == "fit":  # whole picture over a blurred, enlarged copy of itself
        return (f"split[a][b];[a]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=24:4[bg];"
                f"[b]scale={w}:{h}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1")
    raise ValueError("Use source, crop or fit")


def cut(a):
    src = local(a.source)
    out = Path(a.output)
    require(out.suffix.lower() == ".mp4" and not out.exists(), "Choose a new MP4 path")
    require(a.rights in RIGHTS and a.evidence.strip(), "Record the right to use this recording and its evidence first")
    meta = info(src)
    require(meta["video"] and 0 <= a.start < a.end <= meta["seconds"] + 0.05, "Check the in and out times")
    start, end, edges = a.start, a.end, []
    if a.snap and meta["audio"]:
        edges = [snap(src, start), snap(src, end)]
        start, end = edges[0]["snapped"], edges[1]["snapped"]
    length = end - start
    require(length > 0.2, "Clip too short")
    if a.layout != "source":
        require(a.width and a.height and a.width % 2 == a.height % 2 == 0, "Give even --width and --height")
        require(0 <= a.centre <= 1, "Centre is 0 (left) to 1 (right)")
    vf = layout(a.layout, a.width, a.height, a.centre)
    cmd = FF + ["-v", "error", "-n", "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{length:.3f}",
                "-filter_complex", f"[0:v:0]{vf}[v]", "-map", "[v]"]
    if a.fps:
        cmd += ["-r", str(a.fps)]
    cmd += ["-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p"]
    if meta["audio"]:
        fade = min(0.03, length / 4)
        cmd += ["-map", "0:a:0", "-af", f"afade=t=in:d={fade},afade=t=out:st={length - fade:.3f}:d={fade}",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    subprocess.run(cmd + ["-movflags", "+faststart", str(out)], check=True)
    record = dict(output=out.name, sha256=digest(out.resolve()), source=str(src), source_sha256=digest(src.resolve()),
                  source_in=round(start, 3), source_out=round(end, 3), layout=a.layout, rights=a.rights,
                  evidence=a.evidence, speaker=a.speaker, context=a.context, edges=edges)
    note(out, record)
    record["next"] = "Watch both edges with the surrounding context. Check the cut keeps the speaker's meaning."
    return record


def pose(a):
    """The chosen real frame, the matching 3D frame and the two laid over each other."""
    real, made = local(a.source), local(a.render)
    out = Path(a.output)
    require(out.suffix.lower() == ".png" and not out.exists(), "Choose a new PNG path")
    r = info(real)
    require(r["video"] and 0 <= a.at < r["seconds"], "That time is outside the real clip")
    w, h = r["width"], r["height"]
    fit = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,format=rgb24"
    graph = f"[0:v]{fit},split[r1][r2];[1:v]{fit},split[m1][m2];[r2][m2]blend=all_expr='A*0.5+B*0.5'[mid];[r1][mid][m1]hstack=inputs=3[o]"
    subprocess.run(FF + ["-v", "error", "-n", "-ss", f"{a.at:.3f}", "-i", str(real), "-i", str(made), "-filter_complex", graph,
                         "-map", "[o]", "-frames:v", "1", str(out)], check=True)
    return dict(output=str(out), order="real frame, both overlaid, 3D frame", at=a.at,
                next="Open it. Joints, camera height, lens and horizon should line up in the middle picture.")


def handoff(a):
    """Play the real clip to the exact frame, hold it, then dissolve into the 3D shot that starts in the same pose."""
    real, made = local(a.source), local(a.render)
    out = Path(a.output)
    require(out.suffix.lower() == ".mp4" and not out.exists(), "Choose a new MP4 path")
    require(a.rights in RIGHTS and a.evidence.strip(), "Record the right to use the real clip and its evidence first")
    r, m = info(real), info(made)
    require(r["video"] and m["video"], "Both files need a picture")
    require(0 <= a.start < a.at < r["seconds"], "The freeze time must be inside the real clip")
    require(a.hold >= 0 and 0 < a.blend <= 2 and a.blend < m["seconds"], "Use a hold of 0 or more and a blend shorter than the 3D shot")
    require(a.width % 2 == a.height % 2 == 0 and a.fps > 0, "Give an even size and a frame rate")
    fit = f"scale={a.width}:{a.height}:force_original_aspect_ratio=increase,crop={a.width}:{a.height},setsar=1"
    play = round((a.at - a.start) * a.fps) + 1          # frames up to and including the chosen one
    still = round((a.hold + a.blend) * a.fps)           # it stays on screen through the hold and the dissolve
    first = play + still
    offset = (first - round(a.blend * a.fps)) / a.fps
    graph = (f"[0:v:0]fps={a.fps},{fit},trim=end_frame={play},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop={still},"
             f"settb=1/{a.fps},format=yuv420p[a];[1:v:0]fps={a.fps},{fit},setpts=PTS-STARTPTS,settb=1/{a.fps},format=yuv420p[b];"
             f"[a][b]xfade=transition=fade:duration={a.blend}:offset={offset:.6f}[v]")
    subprocess.run(FF + ["-v", "error", "-n", "-ss", f"{a.start:.3f}", "-i", str(real), "-i", str(made), "-filter_complex", graph,
                         "-map", "[v]", "-an", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], check=True)
    record = dict(output=out.name, sha256=digest(out.resolve()), source=str(real), source_sha256=digest(real.resolve()),
                  source_in=a.start, source_out=a.at, render=str(made), render_sha256=digest(made.resolve()), freeze_at=round((play - 1) / a.fps, 3),
                  dissolve=[round(offset, 3), round(offset + a.blend, 3)], rights=a.rights, evidence=a.evidence)
    note(out, record)
    return dict(record, next="Step through the freeze and the dissolve frame by frame. The clip has no sound; add it in the mix.")


def note(out, record):
    book = out.parent / "clips.json"
    entries = read(book) if book.exists() else []
    save(book, entries + [record])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("probe").add_argument("source")
    p = sub.add_parser("scenes")
    p.add_argument("source")
    p.add_argument("--threshold", type=float, default=0.3)
    sub.add_parser("silences").add_argument("source")
    p = sub.add_parser("snap")
    p.add_argument("source")
    p.add_argument("seconds", type=float)
    p = sub.add_parser("cut")
    p.add_argument("source")
    p.add_argument("output")
    p.add_argument("--in", dest="start", type=float, required=True)
    p.add_argument("--out", dest="end", type=float, required=True)
    p.add_argument("--rights", required=True, help=", ".join(RIGHTS))
    p.add_argument("--evidence", required=True, help="Where the permission is recorded")
    p.add_argument("--speaker", default="")
    p.add_argument("--context", default="", help="What question the excerpt answers")
    p.add_argument("--snap", action="store_true", help="Move both edges to nearby silence")
    p.add_argument("--layout", choices=["source", "crop", "fit"], default="source")
    p.add_argument("--width", type=int)
    p.add_argument("--height", type=int)
    p.add_argument("--centre", type=float, default=0.5)
    p.add_argument("--fps", type=int)
    p = sub.add_parser("pose", help="Compare a real frame with a 3D frame")
    p.add_argument("source")
    p.add_argument("render", help="3D still or shot that starts in the matching pose")
    p.add_argument("output")
    p.add_argument("--at", type=float, required=True)
    p = sub.add_parser("handoff", help="Freeze a real clip and dissolve into a 3D shot")
    p.add_argument("source")
    p.add_argument("render")
    p.add_argument("output")
    p.add_argument("--in", dest="start", type=float, default=0.0)
    p.add_argument("--at", type=float, required=True, help="The exact moment, in seconds of the real clip")
    p.add_argument("--hold", type=float, default=0.3)
    p.add_argument("--blend", type=float, default=0.5)
    p.add_argument("--width", type=int, required=True)
    p.add_argument("--height", type=int, required=True)
    p.add_argument("--fps", type=int, required=True)
    p.add_argument("--rights", required=True, help=", ".join(RIGHTS))
    p.add_argument("--evidence", required=True)
    a = parser.parse_args()
    if a.command in ("cut", "pose", "handoff"):
        out = dict(cut=cut, pose=pose, handoff=handoff)[a.command](a)
    else:
        src = local(a.source)
        out = (info(src) if a.command == "probe" else scenes(src, a.threshold) if a.command == "scenes"
               else silences(src) if a.command == "silences" else snap(src, a.seconds))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped • {error}")
