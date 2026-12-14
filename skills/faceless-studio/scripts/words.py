#!/usr/bin/env python3
"""Word-level narration timing. Converts recogniser or voice-engine output to words.json,
keeps script spelling on measured times, estimates timing when no recogniser exists,
groups words into caption phrases and checks script pace. Standard library only."""
import argparse
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import subprocess
import sys

from studio import require

SKIP = re.compile(r"^\[.*\]$|^<.*>$")
PUNCT = re.compile(r"^[^\w]+$")


def seconds(stamp):
    parts = stamp.strip().replace(",", ".").split(":")
    return sum(float(p) * 60 ** i for i, p in enumerate(reversed(parts)))


def cues(text):
    """One entry per SRT or VTT cue."""
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "")):
        lines = [l for l in block.strip().split("\n") if l.strip()]
        for i, line in enumerate(lines):
            if "-->" in line:
                start, end = line.split("-->")
                label = " ".join(lines[i + 1:]).strip()
                if label:
                    out.append((label, seconds(start), seconds(end.split()[0])))
                break
    return out


def raw_tokens(path):
    """Return (label, start, end, glue) from any supported source. glue joins a token to the last word."""
    text = path.read_text(encoding="utf8")
    if path.suffix.lower() in (".srt", ".vtt"):
        return [(label, a, b, False) for label, a, b in cues(text)]
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        data = [json.loads(line) for line in text.splitlines() if line.strip()]
    out = []
    if isinstance(data, dict) and "transcription" in data:  # whisper.cpp -oj
        for t in data["transcription"]:
            label = t["text"]
            out.append((label.strip(), t["offsets"]["from"] / 1000, t["offsets"]["to"] / 1000,
                        bool(out) and not label.startswith(" ")))
    elif isinstance(data, dict) and "segments" in data:  # openai-whisper, mlx-whisper, faster-whisper
        for seg in data["segments"]:
            require("words" in seg, "Transcribe again with word timestamps enabled")
            for w in seg["words"]:
                label = w.get("word", w.get("text", ""))
                out.append((label.strip(), float(w["start"]), float(w["end"]), False))
    else:
        require(isinstance(data, list) and data, "Unrecognised timing file")
        for t in data:
            if "offset" in t:  # Edge TTS word boundaries, 100 ns ticks
                if t.get("type", "WordBoundary") != "WordBoundary":
                    continue
                start = t["offset"] / 1e7
                out.append((t["text"].strip(), start, start + t["duration"] / 1e7, False))
            else:
                label = t.get("display") or t.get("word") or t.get("text") or ""
                out.append((label.strip(), float(t["start"]), float(t["end"]), False))
    return out


def convert(path):
    words = []
    for label, start, end, glue in raw_tokens(path):
        if not label or SKIP.match(label):
            continue
        if words and (glue or PUNCT.match(label)):
            words[-1]["display"] += label
            words[-1]["end"] = max(words[-1]["end"], end)
            continue
        if PUNCT.match(label):
            continue
        start = max(start, words[-1]["end"] if words else 0)
        if end <= start:
            end = start + 0.01
        words.append(dict(display=label, start=round(start, 3), end=round(end, 3)))
    require(words, "No words found")
    return words


def voiced(audio, noise, gap):
    """Spans of the recording that are not silent, from ffmpeg silencedetect."""
    total = float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(audio)], text=True))
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(audio), "-map", "0:a:0",
                          "-af", f"silencedetect=noise={noise}dB:d={gap}", "-f", "null", "-"],
                         capture_output=True, text=True, check=True).stderr
    spans, at = [], 0.0
    for kind, value in re.findall(r"silence_(start|end): (-?[\d.]+)", log):
        value = min(max(float(value), 0.0), total)
        if kind == "start":
            if value > at:
                spans.append((at, value))
        else:
            at = value
    if at < total:
        spans.append((at, total))
    require(spans, "The recording is silent")
    return spans


def estimate(script, audio, noise=-35, gap=0.25):
    """Share the voiced time between words by length. Marked estimated: check by listening."""
    tokens = script.read_text(encoding="utf8").split()
    require(tokens, "Empty script")
    spans = voiced(audio, noise, gap)
    budget = sum(b - a for a, b in spans)
    weights = [len(t) + 1 for t in tokens]
    scale = budget / sum(weights)

    def real(at):
        for a, b in spans:
            if at <= b - a + 1e-9:
                return a + at
            at -= b - a
        return spans[-1][1]

    words, used = [], 0.0
    for token, weight in zip(tokens, weights):
        start, used = used, used + weight * scale
        a, b = real(start), real(used)
        if b <= a:
            b = a + 0.01
        words.append(dict(display=token, start=round(a, 3), end=round(b, 3), estimated=True))
    for prev, cur in zip(words, words[1:]):
        cur["start"] = max(cur["start"], prev["end"])
        cur["end"] = max(cur["end"], cur["start"] + 0.001)
    return words


def norm(label):
    return re.sub(r"[^\w]", "", label.lower())


def align(script, heard):
    """Spelling from the script, times from the recording."""
    tokens = script.read_text(encoding="utf8").split()
    require(tokens and heard, "Need script words and heard words")
    a, b = [norm(t) for t in tokens], [norm(h["display"]) for h in heard]
    words, unmatched = [], 0
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "delete" and not words and j1 == 0:
            start, end = 0.0, heard[0]["start"]
        elif j2 > j1:
            start, end = heard[j1]["start"], heard[j2 - 1]["end"]
        else:
            start = heard[j1 - 1]["end"] if j1 else 0.0
            end = heard[j1]["start"] if j1 < len(heard) else start
        if i2 == i1:
            continue
        if tag == "equal":
            for k in range(i2 - i1):
                words.append(dict(display=tokens[i1 + k], start=heard[j1 + k]["start"], end=heard[j1 + k]["end"]))
            continue
        unmatched += i2 - i1
        span = max(end - start, 0.01 * (i2 - i1))
        weights = [len(t) + 1 for t in tokens[i1:i2]]
        at = start
        for token, weight in zip(tokens[i1:i2], weights):
            step = span * weight / sum(weights)
            words.append(dict(display=token, start=round(at, 3), end=round(at + step, 3), estimated=True))
            at += step
    for prev, cur in zip(words, words[1:]):
        cur["start"] = round(max(cur["start"], prev["end"]), 3)
        cur["end"] = round(max(cur["end"], cur["start"] + 0.001), 3)
    return words, dict(script_words=len(tokens), heard_words=len(heard), unmatched=unmatched,
                       note="Listen to every unmatched word. The recording may differ from the script.")


def phrases(words, max_words=4, max_chars=24, gap=0.35):
    """Last word number of each caption phrase. Breaks at punctuation, pauses and size limits."""
    ends, count, chars = [], 0, 0
    for i, w in enumerate(words, 1):
        label = w.get("display") or w.get("word")
        count, chars = count + 1, chars + len(label) + 1
        last = i == len(words)
        pause = not last and words[i]["start"] - w["end"] >= gap
        nxt = 0 if last else len(words[i].get("display") or words[i].get("word")) + 1
        if last or pause or label[-1] in ".?!,;:" or count >= max_words or chars + nxt > max_chars:
            ends.append(i)
            count = chars = 0
    return ends


def lint(script, wpm, seconds_range, max_sentence):
    text = script.read_text(encoding="utf8")
    tokens = text.split()
    require(tokens, "Empty script")
    sentences = [s.strip() for s in re.split(r"(?<=[.?!])\s+", " ".join(tokens)) if s.strip()]
    est = len(tokens) / wpm * 60
    notes = []
    if seconds_range and not seconds_range[0] <= est <= seconds_range[1]:
        notes.append(f"Estimated {est:.1f} s is outside {seconds_range[0]}-{seconds_range[1]} s at {wpm} words a minute")
    for n, s in enumerate(sentences, 1):
        if len(s.split()) > max_sentence:
            notes.append(f"Sentence {n} has {len(s.split())} words. Hard to say in one breath")
    digits = sorted(set(re.findall(r"\S*\d\S*", text)))
    return dict(words=len(tokens), sentences=len(sentences), estimated_seconds=round(est, 1),
                first_sentence=sentences[0], first_sentence_words=len(sentences[0].split()),
                numbers_to_verify=digits, notes=notes,
                scope="Counts only. Hook strength, accuracy and voice need a reader and a listener.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("convert", help="Recogniser, Edge TTS, SRT or VTT timings to words.json").add_argument("source", type=Path)
    p = sub.add_parser("estimate", help="No recogniser: share voiced time by word length")
    p.add_argument("script", type=Path)
    p.add_argument("audio", type=Path)
    p = sub.add_parser("align", help="Script spelling on measured word times")
    p.add_argument("script", type=Path)
    p.add_argument("heard", type=Path)
    p = sub.add_parser("phrases", help="Caption phrase ends for edit.json caption_ends")
    p.add_argument("words", type=Path)
    p.add_argument("--max-words", type=int, default=4)
    p.add_argument("--max-chars", type=int, default=24)
    p.add_argument("--gap", type=float, default=0.35)
    p = sub.add_parser("lint", help="Script length and pace counts")
    p.add_argument("script", type=Path)
    p.add_argument("--wpm", type=float, default=150)
    p.add_argument("--seconds", type=float, nargs=2, metavar=("MIN", "MAX"))
    p.add_argument("--max-sentence", type=int, default=28)
    a = parser.parse_args()
    if a.command == "convert":
        out = convert(a.source)
    elif a.command == "estimate":
        out = estimate(a.script, a.audio)
    elif a.command == "align":
        out, stats = align(a.script, convert(a.heard))
        print(json.dumps(stats), file=sys.stderr)
    elif a.command == "phrases":
        out = phrases(convert(a.words), a.max_words, a.max_chars, a.gap)
    else:
        out = lint(a.script, a.wpm, a.seconds, a.max_sentence)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, IndexError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped • {error}")
