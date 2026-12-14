#!/usr/bin/env python3
"""Word-timed captions from words.json: SRT, VTT, ASS with an active-word highlight, and
burn-in. Burn-in picks what this machine can do: ffmpeg with libass, else a local Chrome
overlay, else a soft subtitle track. The result always says which one was used."""
import argparse
import html
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from studio import read, require
from words import convert, phrases

STYLE = dict(font="Helvetica Neue, Arial, sans-serif", font_file=None, weight=800, size=72, color="#FFFFFF",
             active="#FFD400", stroke="#000000", stroke_width=10, centre_y=0.62, uppercase=False,
             highlight=True, margin=90, line_height=1.15)


def load(a):
    words = convert(a.words)
    if a.ends:
        ends = read(a.ends)
        ends = ends["caption_ends"] if isinstance(ends, dict) else ends
    else:
        ends = phrases(words, a.max_words, a.max_chars)
    require(isinstance(ends, list) and ends and ends[-1] == len(words)
            and all(type(e) is int and 0 < e for e in ends) and ends == sorted(set(ends)),
            "Caption ends must rise and finish on the last word")
    style = dict(STYLE)
    if a.style:
        extra = read(a.style)
        require(set(extra) <= set(STYLE), "Unknown style key: " + ", ".join(sorted(set(extra) - set(STYLE))))
        style.update(extra)
    blocks, prev = [], 0
    for last in ends:
        blocks.append(words[prev:last])
        prev = last
    return blocks, style


def label(word, style):
    return word["display"].upper() if style["uppercase"] else word["display"]


def states(blocks, style, hold=0.25):
    """(start, end, block index, active word index or None) with no overlaps."""
    out = []
    for b, block in enumerate(blocks):
        end = block[-1]["end"]
        if b + 1 < len(blocks) and blocks[b + 1][0]["start"] - end <= hold:
            end = blocks[b + 1][0]["start"]
        if not style["highlight"]:
            out.append((block[0]["start"], end, b, None))
            continue
        for i, word in enumerate(block):
            stop = block[i + 1]["start"] if i + 1 < len(block) else end
            out.append((word["start"], stop, b, i))
    return [s for s in out if s[1] > s[0]]


def stamp(seconds, sep=","):
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02}{sep}{ms:03}"


def srt(blocks, style, vtt=False):
    lines = ["WEBVTT", ""] if vtt else []
    for n, block in enumerate(blocks, 1):
        text = " ".join(label(w, style) for w in block)
        sep = "." if vtt else ","
        lines += [str(n), f"{stamp(block[0]['start'], sep)} --> {stamp(block[-1]['end'], sep)}", text, ""]
    return "\n".join(lines)


def ass_colour(value):
    value = value.lstrip("#")
    return f"&H00{value[4:6]}{value[2:4]}{value[0:2]}&".upper()


def ass(blocks, style, width, height):
    def t(seconds):
        cs = round(seconds * 100)
        return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"
    family = style["font"].split(",")[0].strip()
    margin_v = round(height * (1 - style["centre_y"]) - style["size"] / 2)
    head = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {width}", f"PlayResY: {height}", "WrapStyle: 0", "",
            "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV",
            f"Style: Cap,{family},{style['size']},{ass_colour(style['color'])},{ass_colour(style['stroke'])},"
            f"{-1 if style['weight'] >= 600 else 0},1,{style['stroke_width'] / 2:g},0,2,{style['margin']},{style['margin']},{margin_v}",
            "", "[Events]", "Format: Layer, Start, End, Style, Text"]
    for start, end, b, active in states(blocks, style):
        parts = []
        for i, word in enumerate(blocks[b]):
            text = label(word, style).replace("{", "(").replace("}", ")")
            parts.append(f"{{\\c{ass_colour(style['active'])}}}{text}{{\\c{ass_colour(style['color'])}}}" if i == active else text)
        head.append(f"Dialogue: 0,{t(start)},{t(end)},Cap,{' '.join(parts)}")
    return "\n".join(head) + "\n"


def page(block, active, style, width, band):
    face = (f"@font-face{{font-family:CapFont;src:url('{Path(style['font_file']).resolve().as_uri()}')}}"
            if style["font_file"] else "")
    family = ("CapFont," if style["font_file"] else "") + style["font"]
    spans = " ".join(f"<span{' class=a' if i == active else ''}>{html.escape(label(w, style))}</span>"
                     for i, w in enumerate(block))
    return (f"<!doctype html><meta charset=utf8><style>{face}html,body{{margin:0;background:transparent;width:{width}px;"
            f"height:{band}px;overflow:hidden}}div{{box-sizing:border-box;width:{width}px;height:{band}px;"
            f"padding:0 {style['margin']}px;display:flex;align-items:center;justify-content:center;text-align:center;"
            f"font:{style['weight']} {style['size']}px/{style['line_height']} {family};color:{style['color']};"
            f"-webkit-text-stroke:{style['stroke_width']}px {style['stroke']};paint-order:stroke fill;"
            f"flex-wrap:wrap;gap:0 .28em}}.a{{color:{style['active']}}}</style><div>{spans}</div>")


def has_filter(name):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return any(line.split()[1:2] == [name] for line in out.splitlines())


def video_info(path):
    data = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                               "stream=width,height,avg_frame_rate,duration", "-of", "json", str(path)], text=True))
    s = data["streams"][0]
    num, _, den = s["avg_frame_rate"].partition("/")
    return s["width"], s["height"], int(num) / int(den or 1), float(s["duration"])


def burn(a, blocks, style):
    require(a.video.is_file(), "Missing video")
    require(a.output.suffix.lower() == ".mp4" and not a.output.exists(), "Choose a new MP4 path")
    width, height, fps, seconds = video_info(a.video)
    mode = a.mode
    if mode == "auto":
        from chrome import find
        mode = "libass" if has_filter("ass") else "chrome" if find() else "soft"
    encode = ["-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-map", "0:a?", "-c:a", "copy", "-movflags", "+faststart"]
    base = ["ffmpeg", "-nostdin", "-v", "error", "-n"]
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        if mode == "libass":
            require(has_filter("ass"), "This ffmpeg has no libass. Use --mode chrome or soft.")
            (temp / "c.ass").write_text(ass(blocks, style, width, height), encoding="utf8")
            subprocess.run(base + ["-i", str(a.video), "-vf", "ass=c.ass", "-map", "0:v:0", *encode,
                                   str(a.output.resolve())], check=True, cwd=temp)
        elif mode == "chrome":
            from chrome import Browser
            band = int(style["size"] * style["line_height"] * 2.4 + style["stroke_width"] * 2) // 2 * 2
            top = max(0, min(height - band, round(height * style["centre_y"] - band / 2)))
            plan = states(blocks, style)
            with Browser(width, band) as browser:
                (temp / "blank.html").write_text("<html style='background:transparent'>")
                browser.open(temp / "blank.html")
                (temp / "blank.png").write_bytes(browser.shot(transparent=True))
                for n, (_, _, b, active) in enumerate(plan):
                    (temp / "s.html").write_text(page(blocks[b], active, style, width, band), encoding="utf8")
                    browser.open(temp / "s.html")
                    browser.js("document.fonts.ready.then(()=>true)")
                    (temp / f"s{n}.png").write_bytes(browser.shot(transparent=True))
            lines, at = ["ffconcat version 1.0"], 0.0
            def add(name, length):
                frames = round(length * fps)
                if frames > 0:
                    lines.extend([f"file {name}", f"duration {frames / fps:.6f}"])
            for n, (start, end, _, _) in enumerate(plan):
                start, end = round(start * fps) / fps, round(end * fps) / fps
                add("blank.png", start - at)
                add(f"s{n}.png", end - max(start, at))
                at = max(at, end)
            add("blank.png", max(seconds - at, 1 / fps))
            lines.append("file blank.png")
            (temp / "list.txt").write_text("\n".join(lines) + "\n")
            graph = f"[1:v]fps={fps},format=rgba[c];[0:v][c]overlay=0:{top}:eof_action=pass:format=auto[v]"
            subprocess.run(base + ["-i", str(a.video), "-f", "concat", "-safe", "0", "-i", str(temp / "list.txt"),
                                   "-filter_complex", graph, "-map", "[v]", *encode, "-t", f"{seconds:.6f}",
                                   str(a.output)], check=True)
        else:
            (temp / "c.srt").write_text(srt(blocks, style), encoding="utf8")
            subprocess.run(base + ["-i", str(a.video), "-i", str(temp / "c.srt"), "-map", "0:v:0", "-map", "0:a?",
                                   "-map", "1:0", "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text",
                                   "-movflags", "+faststart", str(a.output)], check=True)
    return dict(output=str(a.output), mode=mode, burned=mode != "soft", phrases=len(blocks),
                note=None if mode != "soft" else "Captions are a switchable track, not visible pixels. Burn-in needs libass or Chrome.",
                next="Sample frames with verify.py sheet and read the captions at phone size.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("srt", "vtt", "ass", "burn"):
        p = sub.add_parser(name)
        if name == "burn":
            p.add_argument("video", type=Path)
        p.add_argument("words", type=Path)
        if name == "burn":
            p.add_argument("output", type=Path)
            p.add_argument("--mode", choices=["auto", "libass", "chrome", "soft"], default="auto")
        if name == "ass":
            p.add_argument("--width", type=int, required=True)
            p.add_argument("--height", type=int, required=True)
        p.add_argument("--ends", type=Path, help="JSON list of phrase-end word numbers, or an edit.json")
        p.add_argument("--style", type=Path, help="JSON with the channel's caption style")
        p.add_argument("--max-words", type=int, default=4)
        p.add_argument("--max-chars", type=int, default=24)
    a = parser.parse_args()
    blocks, style = load(a)
    if a.command == "burn":
        print(json.dumps(burn(a, blocks, style), indent=2))
    elif a.command == "ass":
        sys.stdout.write(ass(blocks, style, a.width, a.height))
    else:
        sys.stdout.write(srt(blocks, style, a.command == "vtt"))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, IndexError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped • {error}")
