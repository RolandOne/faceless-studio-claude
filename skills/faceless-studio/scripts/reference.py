#!/usr/bin/env python3
"""Measure a reference video the owner supplied as a file: size, length, cuts, movement, loudness and frames to study.
It never downloads. The report describes how a video is built, so a channel can learn from it without copying it."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from audio import measure
from clip import info, local, scenes
from studio import digest, require, save
from verify import sheet

BRIEF = """# Style report: {name}

Source: {source}

Measured from the file. Frames were looked at as stills, so camera moves are inferred. Sound was measured, not heard.

| | |
| --- | --- |
| Size | {width}x{height}, {fps} fps |
| Length | {seconds} s |
| Hard cuts | {cuts} ({pace}) |
| Longest shot | {longest} s |
| Loudness | {loud} |

## What to write here after opening every frame

- **First second.** What is on screen and why someone would stay.
- **Shots and movement.** Framing, camera, what changes at each cut.
- **Words on screen.** Size, place, how many at a time.
- **Colour and light.**
- **Sound.** Only what the numbers or a transcript show.
- **What makes it work.** Two or three techniques, in general terms.
- **What we will do differently.** The channel's own subject, look, layout and wording.
"""


def movement(path):
    """Average change between frames for each second, 0 to 255."""
    text = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vf",
                           "scale=135:-2,format=gray,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
                           "-an", "-f", "null", "-"], capture_output=True, text=True, check=True).stdout
    found, at = {}, None
    for line in text.splitlines():
        stamp = re.search(r"pts_time:([\d.]+)", line)
        if stamp:
            at = int(float(stamp[1]))
        elif "YAVG=" in line and at is not None:
            found.setdefault(at, []).append(float(line.split("=")[1]))
    return [dict(second=s, change=round(sum(v) / len(v), 2)) for s, v in sorted(found.items())]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", help="Local file the owner supplied")
    parser.add_argument("folder", type=Path, help="New folder for the report")
    parser.add_argument("--source", required=True, help="Link or description of where it came from")
    parser.add_argument("--count", type=int, default=16, help="Frames across the video")
    a = parser.parse_args()
    path = local(a.video)
    require(not a.folder.exists(), "Choose a new report folder")
    meta = info(path)
    require(meta["video"], "No picture in this file")
    cuts = [c for c in scenes(path) if 0 < c < meta["seconds"]]
    marks = [0, *cuts, meta["seconds"]]
    loud = measure(path) if meta["audio"] else None
    sheet(path, a.folder, a.count, cuts[:20])
    data = dict(source=a.source, sha256=digest(path.resolve()), **meta, hard_cuts=cuts, loudness=loud, movement=movement(path),
                scope="Measurements only. Nobody has looked at the frames or listened yet.")
    save(a.folder / "measurements.json", data)
    top, _, bottom = (meta["fps"] or "0/1").partition("/")
    (a.folder / "style-report.md").write_text(BRIEF.format(
        name=path.stem, source=a.source, width=meta["width"], height=meta["height"], fps=round(int(top) / int(bottom or 1), 2),
        seconds=round(meta["seconds"], 1), cuts=len(cuts), pace=f"one every {meta['seconds'] / (len(cuts) + 1):.1f} s",
        longest=round(max(b - c for c, b in zip(marks, marks[1:])), 1),
        loud=f"{loud['integrated_lufs']} LUFS, peak {loud['true_peak_dbtp']} dBTP" if loud else "no sound"), encoding="utf8")
    print(json.dumps(dict(folder=str(a.folder), hard_cuts=len(cuts), seconds=round(meta["seconds"], 2), loudness=loud,
                          next="Open the contact sheet and every frame, then finish style-report.md."), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, StopIteration, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped • {error}")
