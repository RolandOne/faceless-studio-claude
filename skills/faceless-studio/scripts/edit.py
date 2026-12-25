#!/usr/bin/env python3
"""Compile local scene cues, export subtitles or compare a rendered MP4 with the plan."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys

from studio import digest, read, require


def local(root, name):
    require(isinstance(name, str) and name.strip() and not Path(name).is_absolute()
            and ".." not in Path(name).parts, "Use episode-relative paths")
    path = root / name
    require(path.resolve() == path and path.is_file() and path.stat().st_size,
            f"Missing, linked or empty episode file: {name}")
    return path


def text(value):
    return isinstance(value, str) and value.strip()


def number(value):
    require(type(value) in (int, float), "Expected numeric seconds")
    return Fraction(str(value))


def compile_edit(spec):
    require(not spec.is_symlink(), "Use the episode's own edit file")
    root = spec.resolve().parent
    data = read(spec)
    width, height, fps, frames = (data[k] for k in ("width", "height", "fps", "frames"))
    require(all(type(n) is int and n > 0 for n in (width, height, fps, frames))
            and width % 2 == height % 2 == 0, "Use positive even dimensions, integer fps and frame count")
    plan = dict(width=width, height=height, fps=fps, frames=frames, shots=[])
    assets = data.get("assets", {})
    require(isinstance(assets, dict), "Use a map of file names to rights records")

    def asset(name):
        local(root, name)
        item = assets.get(name)
        require(isinstance(item, dict) and item.get("rights") in
                ("original", "owned", "licensed", "permitted", "public-domain")
                and text(item.get("evidence")), f"Missing rights or evidence for {name}")

    if "audio" in data:
        asset(data["audio"])
        plan["audio"] = data["audio"]
    words = []
    if "words" in data:
        require("audio" in plan, "Word cues require a timed audio track")
        tokens = read(local(root, data["words"]))
        require(isinstance(tokens, list) and tokens, "Provide a nonempty word list")
        for i, token in enumerate(tokens, 1):
            label = token.get("display") or token.get("word")
            start, end = number(token["start"]), number(token["end"])
            require(text(label) and (words[-1][1] if words else 0) <= start < end <= Fraction(frames, fps),
                    f"Invalid, overlapping or out-of-range word {i}")
            words.append((start, end, " ".join(label.split())))

    def cue(at, label):
        if isinstance(at, str) and at.startswith("word:"):
            index = int(at[5:])
            require(1 <= index <= len(words), f"Unknown word in {label}")
            at = round(words[index-1][0] * fps)
        require(type(at) is int and 0 <= at < frames, f"Out-of-range cue in {label}")
        return at

    if "story" in data:
        story = data["story"]
        require(isinstance(story, dict), "Supply a story object")
        limit = story.get("opening_frames")
        require(type(limit) is int and 1 <= limit <= frames, "Check opening_frames against the cut")
        first = story.get("first_value")
        require(isinstance(first, dict) and text(first.get("visual")), "Describe the first useful visual")
        at = cue(first.get("at"), "first_value")
        require(at < limit, f"First useful visual at frame {at} misses opening frames 0–{limit-1}")
        promises = story.get("promises")
        require(isinstance(promises, list) and promises, "List at least one story promise")
        resolved = []
        for i, item in enumerate(promises, 1):
            require(isinstance(item, dict) and text(item.get("question")) and text(item.get("evidence")),
                    f"Describe the question and visible answer for promise {i}")
            start = cue(item.get("open"), f"promise {i} opening")
            end = cue(item.get("close"), f"promise {i} answer")
            require(start <= end, f"Promise {i} closes before it opens")
            if i == 1:
                require(start < limit, "Introduce the main question during the opening")
            resolved.append(dict(item, open=start, close=end))
        plan["story"] = dict(story, first_value=dict(first, at=at), promises=resolved)

    require(isinstance(data["shots"], list) and data["shots"], "Supply at least one shot")
    for i, shot in enumerate(data["shots"], 1):
        require("seconds" not in shot and "frames" not in shot,
                f"Shot {i} duration is derived from cue positions. Specify only at.")
        at = cue(shot["at"], f"shot {i}")
        require(at > plan["shots"][-1]["at"] if i > 1 else at == 0,
                f"Start at frame zero and advance each shot. Check shot {i}")
        require(text(shot["visual"]), f"Describe the visual change in shot {i}")
        used = shot.get("uses", [])
        require(isinstance(used, list), f"Use a list of files in shot {i}")
        require(not ("image" in shot and "clip" in shot), f"Shot {i} names both an image and a clip")
        for key in ("image", "clip"):
            if key in shot:
                asset(shot[key])
        for name in used:
            asset(name)
        plan["shots"].append(dict(shot, at=at))
    end = frames
    for shot in reversed(plan["shots"]):
        shot["frames"] = end - shot["at"]
        end = shot["at"]

    captions = []
    if "caption_ends" in data:
        ends = data["caption_ends"]
        require(isinstance(ends, list) and ends, "Supply caption end word numbers")
        prev = 0
        for last in ends:
            require(type(last) is int and prev < last <= len(words), "Check caption word ranges")
            start, end = round(words[prev][0] * 1000), round(words[last-1][1] * 1000)
            require(start < end, "Caption too short for millisecond timing")
            captions.append((start, end, " ".join(w[2] for w in words[prev:last])))
            prev = last
        require(prev == len(words), "Captions must cover the final word")
    return plan, captions


def stamp(ms):
    hours, ms = divmod(ms, 3600000)
    minutes, ms = divmod(ms, 60000)
    seconds, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"


def verify(plan, path):
    require(path.suffix.lower() == ".mp4", "Supply a local MP4")
    result = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
                             "-f", "mov", "-count_frames", "-show_streams", "-of", "json", path],
                            check=True, capture_output=True, text=True)
    require(not result.stderr.strip(), "Decoder reported errors. Check the source and export.")
    streams = json.loads(result.stdout)["streams"]
    video = [s for s in streams if s["codec_type"] == "video"]
    audio = [s for s in streams if s["codec_type"] == "audio"]
    require(len(video) == 1 and len(audio) == int("audio" in plan), "Unexpected video or audio tracks")
    v = video[0]
    require((v["width"], v["height"]) == (plan["width"], plan["height"]), "Wrong frame size")
    require(Fraction(v["avg_frame_rate"]) == plan["fps"], "Wrong average fps")
    require(int(v["nb_read_frames"]) == plan["frames"], "Wrong decoded frame count")
    duration = Fraction(plan["frames"], plan["fps"])
    for s in video + audio:
        require(int(s["nb_read_frames"]) > 0 and
                abs(Fraction(s["duration"]) - duration) <= Fraction(1, plan["fps"]) + Fraction(1, 1000000),
                f"Check {s['codec_type']} duration against planned frames")
    return dict(sha256=digest(path), frames=int(v["nb_read_frames"]), fps=plan["fps"],
                width=v["width"], height=v["height"], audio_tracks=len(audio),
                seconds=float(duration), scope="Stream and timing checks only")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path, help="Episode edit.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--srt", action="store_true", help="Print phrase subtitles")
    mode.add_argument("--check", metavar="MP4", help="Check a render relative to the episode")
    args = parser.parse_args()
    plan, captions = compile_edit(args.spec)
    if args.srt:
        require(captions, "Define words and caption_ends for subtitles")
        for i, (start, end, line) in enumerate(captions, 1):
            print(f"{i}\n{stamp(start)} --> {stamp(end)}\n{line}\n")
    else:
        if args.check is not None:
            plan = verify(plan, local(args.spec.resolve().parent, args.check))
        print(json.dumps(plan, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, AttributeError, ArithmeticError, OSError,
            subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped • {error}")
