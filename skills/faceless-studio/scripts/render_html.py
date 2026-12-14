#!/usr/bin/env python3
"""Render a local HTML, SVG, Canvas or Three.js page to video or a still, frame by frame.

The page draws from the frame number, never from the clock:
    window.renderFrame = (frame, fps) => { ...draw... }      // may return a Promise
    window.ready = Promise                                    // optional, awaited once after load
Network is blocked, so fonts, scripts and images must be local files beside the page."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from chrome import Browser
from studio import digest, require


def size(a):
    require(a.width > 0 and a.height > 0 and a.width % 2 == a.height % 2 == 0, "Use positive even dimensions")


def draw(browser, frame, fps):
    browser.js(f"(async()=>{{if(window.renderFrame)await window.renderFrame({frame},{fps});"
               "await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));return true})()")


def start(a):
    require(a.page.is_file(), "Supply a local HTML or SVG file")
    browser = Browser(a.width, a.height)
    browser.open(a.page)
    browser.js("(async()=>{if(document.fonts)await document.fonts.ready;if(window.ready)await window.ready;return true})()")
    return browser


def render(a):
    size(a)
    require(a.frames > 0 and a.fps > 0, "Give a frame count and an integer frame rate")
    require(a.output.suffix.lower() == ".mp4" and not a.output.exists(), "Choose a new MP4 path")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "image2pipe", "-framerate", str(a.fps), "-c:v", "png", "-i", "-"]
    if a.audio:
        require(a.audio.is_file(), "Missing audio track")
        cmd += ["-i", str(a.audio)]
    cmd += ["-map", "0:v:0", "-frames:v", str(a.frames), "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf),
            "-pix_fmt", "yuv420p", "-r", str(a.fps)]
    if a.audio:
        cmd += ["-map", "1:a:0", "-af", "apad", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-t", f"{a.frames / a.fps:.6f}"]
    cmd += ["-movflags", "+faststart", str(a.output)]
    with start(a) as browser:
        encoder = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        try:
            for frame in range(a.frames):
                draw(browser, frame, a.fps)
                encoder.stdin.write(browser.shot())
                if a.progress and frame % a.progress == 0:
                    print(f"frame {frame}/{a.frames}", file=sys.stderr)
            encoder.stdin.close()
        except BaseException:
            encoder.kill()
            a.output.unlink(missing_ok=True)
            raise
        require(encoder.wait() == 0, "Encoder failed")
    return dict(output=str(a.output), frames=a.frames, fps=a.fps, seconds=a.frames / a.fps,
                width=a.width, height=a.height, sha256=digest(a.output.resolve()))


def still(a):
    size(a)
    require(a.output.suffix.lower() == ".png" and not a.output.exists(), "Choose a new PNG path")
    with start(a) as browser:
        draw(browser, a.frame, a.fps)
        a.output.write_bytes(browser.shot(transparent=a.transparent))
    return dict(output=str(a.output), frame=a.frame, width=a.width, height=a.height)


def probe(a):
    """The same frame drawn cold and again after visiting other frames must be identical."""
    size(a)
    picks = sorted({0, a.frames // 3, a.frames // 2, a.frames - 1})
    with start(a) as browser:
        first = {}
        for f in picks:
            draw(browser, f, a.fps)
            first[f] = hashlib.sha256(browser.shot()).hexdigest()
        drift = []
        for f in reversed(picks):
            draw(browser, f, a.fps)
            if hashlib.sha256(browser.shot()).hexdigest() != first[f]:
                drift.append(f)
    return dict(frames_tested=picks, drifting=drift, deterministic=not drift,
                note=None if not drift else "Drawing depends on history or the clock. Derive everything from the frame number and a fixed seed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("render", "still", "probe"):
        p = sub.add_parser(name)
        p.add_argument("page", type=Path)
        if name != "probe":
            p.add_argument("output", type=Path)
        p.add_argument("--width", type=int, required=True)
        p.add_argument("--height", type=int, required=True)
        p.add_argument("--fps", type=int, default=30)
        if name == "still":
            p.add_argument("--frame", type=int, default=0)
            p.add_argument("--transparent", action="store_true")
        else:
            p.add_argument("--frames", type=int, required=True)
        if name == "render":
            p.add_argument("--audio", type=Path)
            p.add_argument("--crf", type=int, default=17)
            p.add_argument("--progress", type=int, default=0, help="Report every N frames")
    a = parser.parse_args()
    out = dict(render=render, still=still, probe=probe)[a.command](a)
    print(json.dumps(out, indent=2))
    if a.command == "probe" and out["drifting"]:
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped • {error}")
