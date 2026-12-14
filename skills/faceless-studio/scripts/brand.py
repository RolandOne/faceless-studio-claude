#!/usr/bin/env python3
"""Preview how a banner, avatar or thumbnail survives each device crop and small size.
Makes local preview images only. A person must look at them before a brand kit is approved."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from studio import require

# YouTube channel art guidance: upload 2560x1440, centre areas shown per device.
BANNER = {"tv": (2560, 1440), "desktop": (2560, 423), "tablet": (1855, 423), "mobile": (1546, 423)}
AVATAR = (176, 98, 48, 32)
THUMB = {"watch-page": (336, 188), "home-feed": (246, 138), "phone-list": (168, 94)}


def size(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height", "-of", "csv=p=0", str(path)], text=True)
    return tuple(int(x) for x in out.strip().split(","))


def make(src, dst, chain):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", str(src), "-vf", chain, "-frames:v", "1",
                    str(dst)], check=True)
    return dst.name


def run(a):
    require(a.image.is_file(), "Missing image")
    require(not a.folder.exists(), "Choose a new preview folder")
    w, h = size(a.image)
    a.folder.mkdir(parents=True)
    notes, files = [], {}
    if a.kind == "banner":
        if (w, h) != (2560, 1440):
            notes.append(f"Banner is {w}x{h}. Platform guidance is 2560x1440; previews are scaled to it.")
        for device, (cw, ch) in BANNER.items():
            files[device] = make(a.image, a.folder / f"banner-{device}.png",
                                 f"scale=2560:1440,crop={cw}:{ch},scale={min(cw, 1280)}:-2")
        notes.append("Name and tagline must sit inside the mobile crop, the centre 1546x423.")
    elif a.kind == "avatar":
        if w != h or w < 800:
            notes.append(f"Avatar is {w}x{h}. Use a square of at least 800 px.")
        for px in AVATAR:
            # circle mask, as platforms show it
            files[f"{px}px"] = make(a.image, a.folder / f"avatar-{px}.png",
                                    f"scale={px}:{px},format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':"
                                    f"a='255*lte(hypot(X-{px / 2},Y-{px / 2}),{px / 2})'")
        notes.append("The mark must still read at 32 px inside the circle.")
    else:
        if (w, h) != (1280, 720):
            notes.append(f"Thumbnail is {w}x{h}. Use 1280x720 for landscape video.")
        for place, (cw, ch) in THUMB.items():
            files[place] = make(a.image, a.folder / f"thumb-{place}.png", f"scale={cw}:{ch}")
        notes.append("Read the text at phone-list size. The bottom-right corner is covered by the duration badge.")
    return dict(kind=a.kind, source=str(a.image), size=[w, h], folder=str(a.folder), previews=files, notes=notes,
                scope="Previews only. Open each file and judge legibility before recording approval.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["banner", "avatar", "thumbnail"])
    parser.add_argument("image", type=Path)
    parser.add_argument("folder", type=Path)
    try:
        print(json.dumps(run(parser.parse_args()), indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped • {error}")
