#!/usr/bin/env python3
"""Make a smaller copy of an approved master for an upload page with a size limit.

copy     two-pass encode under the limit, compared with the master, recorded with both fingerprints

The master stays the release. `studio.py upload` offers the copy only while the master and the copy are exactly the
files recorded here. Nothing is uploaded by this tool."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from clip import info
from studio import digest, require, save

FF = ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error"]


def similarity(one, two):
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(one), "-i", str(two), "-lavfi",
                          "[0:v:0][1:v:0]ssim", "-an", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    found = re.findall(r"All:([\d.]+)", log)
    require(found, "Could not compare the copy with the master")
    return float(found[-1])


def copy(a):
    job = a.episode.resolve()
    master = job / "master.mp4"
    sha = digest(master)
    require(1 <= a.max_mb <= 4000, "Choose a size from 1 MB")
    limit = int(a.max_mb * 1_000_000)
    folder = job / "upload"
    book = folder / "copy.json"
    require(not folder.is_symlink(), "Unsafe upload folder")
    if master.stat().st_size <= limit:
        return dict(needed=False, master=str(master), bytes=master.stat().st_size, next="The master already fits. Upload it as it is.")
    require(not book.exists() or json.loads(book.read_text())["master_sha256"] != sha, "A copy of this master exists. See upload/copy.json.")
    out = folder / f"upload-{sha[:8]}.mp4"
    require(not out.exists(), f"{out.name} exists")
    meta = info(master)
    sound = 128 if meta["audio"] else 0
    rate = limit * 8 / meta["seconds"] / 1000 * 0.98 - sound
    require(rate >= a.min_kbps, f"Only {rate:.0f} kb/s would be left for the picture. Raise the limit or upload the master another way.")
    folder.mkdir(exist_ok=True)
    video = ["-c:v", "libx265", "-tag:v", "hvc1"] if a.codec == "hevc" else ["-c:v", "libx264", "-profile:v", "high"]
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        part = Path(temp) / "copy.mp4"
        for _ in range(3):
            def step(n):
                stats = str(Path(temp) / "pass")
                passes = (["-x265-params", f"pass={n}:stats={stats}:log-level=error"] if a.codec == "hevc"
                          else ["-pass", str(n), "-passlogfile", stats])
                return [*video, "-preset", a.preset, "-b:v", f"{int(rate)}k", "-pix_fmt", "yuv420p", *passes]
            subprocess.run(FF + ["-y", "-i", str(master), "-map", "0:v:0", *step(1), "-an", "-f", "null", "-"], check=True, capture_output=True)
            subprocess.run(FF + ["-y", "-i", str(master), "-map", "0:v:0", "-map", "0:a:0?", *step(2), "-c:a", "aac", "-b:a", "128k",
                                 "-movflags", "+faststart", str(part)], check=True, capture_output=True)
            if part.stat().st_size <= limit:
                break
            rate *= limit / part.stat().st_size * 0.97
        require(part.stat().st_size <= limit, "Could not get under the limit")
        made = info(part)
        require((made["width"], made["height"], made["fps"]) == (meta["width"], meta["height"], meta["fps"])
                and abs(made["seconds"] - meta["seconds"]) < 0.1, "The copy differs in size, speed or length")
        ssim = similarity(part, master)
        require(ssim >= a.min_ssim, f"The copy is too different from the master (SSIM {ssim:.3f}). Try --codec hevc or a larger limit.")
        part.replace(out)
    record = dict(file=f"upload/{out.name}", sha256=digest(out), bytes=out.stat().st_size, master_sha256=sha, ssim=round(ssim, 4),
                  codec=a.codec, video_kbps=int(rate))
    save(book, record)  # replaces the record of an older master
    return dict(needed=True, **record, next="Open a few frames of the copy next to the master, above all fast motion and small text.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("copy")
    p.add_argument("episode", type=Path)
    p.add_argument("--max-mb", type=float, default=9.8, help="Largest file, in millions of bytes")
    p.add_argument("--codec", choices=["h264", "hevc"], default="h264")
    p.add_argument("--preset", default="slow", choices=["veryfast", "medium", "slow"])
    p.add_argument("--min-ssim", type=float, default=0.95)
    p.add_argument("--min-kbps", type=int, default=400)
    print(json.dumps(copy(parser.parse_args()), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped • {error}")
