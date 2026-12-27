#!/usr/bin/env python3
"""Report which local production tools this machine has, with the fallback for each gap.
Read-only. Installs nothing, contacts nothing and reads no credentials."""
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from astra import tools as astra_tools
from chrome import find as find_chrome


def run(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def which(*names):
    for name in names:
        if shutil.which(name):
            return shutil.which(name)
    return None


def main():
    filters = {line.split()[1] for line in run("ffmpeg", "-hide_banner", "-filters").splitlines() if len(line.split()) > 2}
    encoders = {line.split()[1] for line in run("ffmpeg", "-hide_banner", "-encoders").splitlines() if len(line.split()) > 2}
    blender = which("blender") or next((p for p in ("/Applications/Blender.app/Contents/MacOS/Blender",) if Path(p).exists()), None)
    venv = Path(os.environ.get("STUDIO_VENV", "")) / "bin" if os.environ.get("STUDIO_VENV") else None
    edge = which("edge-tts") or (str(venv / "edge-tts") if venv and (venv / "edge-tts").exists() else None)
    tools = {
        "ffmpeg": dict(found=which("ffmpeg"), needed_for="every render, mix and check", fallback="none. Ask the owner before any install"),
        "ffprobe": dict(found=which("ffprobe"), needed_for="render checks", fallback="none"),
        "libx264": dict(found="libx264" in encoders, needed_for="H.264 masters", fallback="h264_videotoolbox" if "h264_videotoolbox" in encoders else "none"),
        "videotoolbox": dict(found="h264_videotoolbox" in encoders, needed_for="fast Apple Silicon drafts", fallback="libx264"),
        "libass": dict(found="ass" in filters, needed_for="caption burn-in by ffmpeg", fallback="captions.py --mode chrome, then a soft track"),
        "drawtext": dict(found="drawtext" in filters, needed_for="text drawn by ffmpeg", fallback="draw text in HTML with render_html.py"),
        "chrome": dict(found=find_chrome(), needed_for="HTML, SVG, Canvas and Three.js frames, caption overlay, mockups", fallback="stills with compose.py"),
        "blender": dict(found=blender, needed_for="3D scenes", fallback="Three.js in render_html.py, or 2D"),
        "node": dict(found=which("node"), needed_for="Remotion, if the owner picks it", fallback="render_html.py needs no Node"),
        "whisper": dict(found=which("whisper-cli", "whisper-cpp", "mlx_whisper", "whisper"), needed_for="measured word times and transcript checks",
                        fallback="voice-engine word boundaries, or words.py estimate marked as estimated"),
        "openai-voice": dict(found=bool(os.environ.get("OPENAI_API_KEY")), needed_for="narration, the default for drafts and finals: voice.py record (paid)",
                             fallback="none. Ask the owner to set OPENAI_API_KEY in the shell. Never swap in another voice"),
        "edge-tts": dict(found=edge, needed_for="only if the owner asks for a Microsoft voice by name (sends text to a Microsoft service)", fallback="openai-voice"),
        "say": dict(found=which("say"), needed_for="only if the owner asks for a macOS voice", fallback="openai-voice"),
        "piper": dict(found=which("piper"), needed_for="only if the owner asks for an offline voice", fallback="openai-voice"),
        "astra": dict(found=all(astra_tools().values()), needed_for="watching and listening to cuts through the owner's own OpenAI sign-in",
                      fallback="ask the owner to listen; sound stays unchecked until then"),
        "pillow": dict(found=bool(importlib.util.find_spec("PIL")), needed_for="optional image work in Python", fallback="ffmpeg and Chrome cover the bundled tools"),
    }
    free = shutil.disk_usage(Path.home()).free
    report = dict(machine=dict(system=platform.system(), arch=platform.machine(), python=platform.python_version(),
                               apple_silicon=platform.system() == "Darwin" and platform.machine() == "arm64",
                               cpu_count=os.cpu_count(), free_gb=round(free / 1e9, 1)),
                  tools=tools,
                  missing=[k for k, v in tools.items() if not v["found"]],
                  cost="Everything listed is free and local, except openai-voice, which is paid and sends the script text, and edge-tts, which is free but sends it to Microsoft.",
                  rule="Do not install anything or use a paid service without the owner's recorded approval.")
    if free < 10e9:
        report["warning"] = "Under 10 GB free. Pipe frames into the encoder and clean scratch folders before a long render."
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
