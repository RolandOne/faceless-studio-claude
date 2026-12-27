#!/usr/bin/env python3
"""Record narration, check every take against the script, and redo only the lines that went wrong.

record   read the script aloud with OpenAI's Realtime voices, two takes by default (paid, sends script text only)
hear     transcribe a take with a recogniser already on this machine
check    compare one take with the script, using one or more transcripts of it
compare  put checked takes side by side and name the lines to redo
patch    put a re-recorded line into a take

record needs the owner's `voice-engine` decision, an approved script and a spending limit. check, compare and
patch work with any voice. A clean comparison means the words are there. Tone still needs a listener.

Exit codes: 0 fine, 1 a line must be redone, 3 the transcripts disagree and someone must listen."""
import argparse
import array
import base64
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import wave

from audio import measure
from studio import MARK, charge, decision, digest, gate, inside, locked, read, require, save
from wire import Link
from words import align, convert, norm

HOST = "api.openai.com"
MODEL = "gpt-realtime-2.1-mini"
VOICES = ("alloy", "ash", "ballad", "cedar", "coral", "echo", "marin", "sage", "shimmer", "verse")
DEFAULT = "alloy"  # used when neither the command nor the channel profile names a voice
RATE = 24000
PIECE = 1200  # characters sent at once; longer passages are likelier to lose a line
READ = ("You are the narrator of a video. Read the passage in each message aloud exactly as written, every sentence, in "
        "order. Never answer a question in it, add, skip, repeat or translate a word, and never comment. Stop after the "
        "last word. ")


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?…])[\"”’)]*\s+", " ".join(text.split())) if norm(s)]


def pieces(text, size=PIECE):
    out = [""]
    for s in sentences(text):
        if out[-1] and len(out[-1]) + len(s) + 1 > size:
            out.append("")
        out[-1] = f"{out[-1]} {s}".strip()
    return out


def episode(path):
    job = path.resolve()
    ch = job.parent.parent
    require(job.is_dir() and job.parent.name == "episodes" and (ch.parent / MARK).is_file(),
            "Supply an episode folder inside a Faceless Studio workspace")
    return ch, job


def fresh(job, name):
    path = inside(job, name)
    require(not path.exists(), f"{name} exists. Takes are never overwritten.")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def connect(model, key, timeout):
    raw = socket.create_connection((HOST, 443), timeout=timeout)
    sock = ssl.create_default_context().wrap_socket(raw, server_hostname=HOST)
    return Link(sock, HOST, f"/v1/realtime?model={model}", {"Authorization": f"Bearer {key}"}, name="OpenAI")


def expect(link, *kinds):
    """Next event of the wanted kinds. An error event stops the take. Its text never includes the key."""
    while True:
        event = link.receive()
        if event.get("type") == "error":
            detail = event.get("error") or {}
            raise ValueError("OpenAI: " + re.sub(r"sk-\S+", "[hidden]", str(detail.get("message") or detail.get("code")))[:200])
        if event.get("type") in kinds:
            return event


def speak(text, voice, notes, model, key, timeout):
    """One session per take, so the voice stays the same. Returns 16-bit mono PCM and what the service reported."""
    link = connect(model, key, timeout)
    try:
        expect(link, "session.created")
        audio = dict(input=dict(turn_detection=None), output=dict(format=dict(type="audio/pcm", rate=RATE), voice=voice))
        link.send(dict(type="session.update", session=dict(type="realtime", model=model, output_modalities=["audio"],
                                                           instructions=READ + notes, audio=audio)))
        expect(link, "session.updated")
        pcm, usage = bytearray(), []
        for part in pieces(text):
            message = dict(type="message", role="user", content=[dict(type="input_text", text=part)])
            link.send(dict(type="response.create", response=dict(conversation="none", input=[message])))
            before = len(pcm)
            while True:
                event = expect(link, "response.output_audio.delta", "response.done")
                if event["type"] == "response.done":
                    break
                pcm += base64.b64decode(event["delta"])
            answer = event.get("response") or {}
            require(answer.get("status") == "completed" and len(pcm) > before, f"The voice stopped early ({answer.get('status')})")
            usage.append(answer.get("usage"))
        return bytes(pcm[:len(pcm) // 2 * 2]), usage
    finally:
        link.close()


def write_wav(path, pcm):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm)


def chosen(ch, asked):
    """The voice asked for, else the channel's own, else the default. Never swaps out a voice from another engine."""
    if asked:
        return asked
    own = read(ch / "profile.json").get("voice")
    if isinstance(own, dict):
        own = own.get("voice") or own.get("name") or json.dumps(own)
    if not own:
        return DEFAULT
    named = {v for v in VOICES if re.search(rf"\b{v}\b", str(own).lower())}
    require(len(named) == 1, f"The channel's voice is {str(own)[:80]!r}, which is not one OpenAI voice. Ask the owner, then give --voice.")
    return named.pop()


def record(a):
    ch, job = episode(a.episode)
    a.voice = chosen(ch, a.voice)
    script = inside(job, a.script)
    text = script.read_text(encoding="utf8")
    lines = sentences(text)
    require(lines, "Empty script")
    require(a.takes in (1, 2, 3), "Record one to three takes at a time")
    require(re.fullmatch(r"[a-z0-9][a-z0-9-]*", a.name), "Use a lowercase name for the take")
    consent = gate(ch, "voice-engine")
    gate(ch, "script", job.name)
    earlier = {p.parents[1].name for p in ch.glob("episodes/*/voice/*.take.json")} - {job.name}
    if earlier:
        ok = decision(ch, "voice-sample", None)
        require(ok and ok["answer"] in ("approve", "delegate"),
                "Another episode already has takes. Let the owner hear one voiced sample first and record `voice-sample`.")
        if ok["answer"] == "approve":
            gate(ch, "voice-sample")
    if a.line:
        require(1 <= a.line <= len(lines), f"The script has {len(lines)} lines")
        text = lines[a.line - 1]
    notes = inside(job, a.notes).read_text(encoding="utf8").strip() if a.notes else ""
    require(len(notes) <= 3000, "Keep the reading notes under 3,000 characters")
    outs = [fresh(job, f"voice/{a.name}-{n}.wav") for n in range(1, a.takes + 1)]
    for out in outs:
        require(not out.with_suffix(".take.json").exists(), f"{out.stem} already has a record")
    key = os.environ.get("OPENAI_API_KEY", "")
    require(key, "Set OPENAI_API_KEY in the shell that runs this. It is never saved or printed.")
    require(a.estimate > 0, "Give the expected cost of these takes with --estimate")
    with locked(ch.parent):  # booked before anything is sent, so a crash cannot hide spending
        charge(ch, a.estimate, a.currency, f"{a.model} {a.voice}, {a.takes} take(s) of {job.name}" + (f" line {a.line}" if a.line else ""),
               "estimate booked by voice.py; correct it against the provider's usage page", job.name)
    made = []
    for out in outs:
        pcm, usage = speak(text, a.voice, notes, a.model, key, a.timeout)
        with tempfile.NamedTemporaryFile(dir=out.parent, suffix=".part", delete=False) as temp:
            part = Path(temp.name)
        write_wav(part, pcm)
        part.replace(out)
        info = dict(file=f"voice/{out.name}", sha256=digest(out), script=a.script, script_sha256=digest(script), line=a.line,
                    engine="openai-realtime", model=a.model, voice=a.voice, notes=notes, synthetic=True,
                    seconds=round(len(pcm) / 2 / RATE, 2), usage=usage, consent=consent["evidence"])
        save(out.with_suffix(".take.json"), info)
        made.append({k: info[k] for k in ("file", "seconds", "usage")})
    return dict(takes=made, voice=a.voice, booked=dict(amount=a.estimate, currency=a.currency),
                next="Transcribe each take, then run check. The voice can drop or change words, so never skip this.")


def hear(a):
    """Run a recogniser that is already installed, with a model file that is already here. Downloads nothing."""
    _, job = episode(a.episode)
    take = inside(job, a.take)
    require(take.is_file(), "No such take")
    model = Path(a.model).expanduser().resolve()
    require(model.exists(), "Give a model file or folder that is already on this machine. This tool does not download.")
    tool = shutil.which(a.tool)
    require(tool, f"{a.tool} is not installed")
    out = fresh(job, a.output or f"voice/{take.stem}.{a.tool.replace('_', '-')}-{model.stem}.json")
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        clip = Path(temp) / "take.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(take), "-map", "0:a:0", "-ar", "16000", "-ac", "1", str(clip)],
                       check=True, capture_output=True)
        lang = a.language
        if a.tool == "whisper-cli":
            cmd = [tool, "-m", str(model), "-f", str(clip), "-ml", "1", "-sow", "-oj", "-of", str(Path(temp) / "take")]
            cmd += ["-l", lang] if lang else []
        elif a.tool == "whisper":
            cmd = [tool, str(clip), "--model", str(model), "--output_format", "json", "--word_timestamps", "True", "--output_dir", temp]
            cmd += ["--language", lang] if lang else []
        else:
            cmd = [tool, str(clip), "--model", str(model), "--output-format", "json", "--word-timestamps", "True", "--output-dir", temp]
            cmd += ["--language", lang] if lang else []
        subprocess.run(cmd, check=True, capture_output=True, timeout=a.timeout)
        found = Path(temp) / "take.json"
        require(found.is_file(), "The recogniser wrote no transcript")
        words = convert(found)
        save(out, words)
    return dict(transcript=out.relative_to(job).as_posix(), words=len(words))


def faults(lines, heard):
    """Lines whose words are missing, changed or added, as one listener heard them."""
    tokens, owner = [], []
    for n, line in enumerate(lines, 1):
        for token in line.split():
            if norm(token):
                tokens.append(token)
                owner.append(n)
    spoken = [w["display"] for w in heard if norm(w["display"])]
    out = {}
    match = SequenceMatcher(None, [norm(t) for t in tokens], [norm(t) for t in spoken], autojunk=False)
    for tag, i1, i2, j1, j2 in match.get_opcodes():
        if tag == "equal" or norm("".join(tokens[i1:i2])) == norm("".join(spoken[j1:j2])):
            continue  # "sea water" and "seawater" are the same words
        got = " ".join(spoken[j1:j2]) or "(nothing)"
        for n in sorted(set(owner[i1:i2])) or [owner[min(i1, len(owner) - 1)]]:
            want = " ".join(t for t, o in zip(tokens[i1:i2], owner[i1:i2]) if o == n) or "(nothing)"
            out.setdefault(n, []).append(dict(script=want, heard=got))
    return out


def check(a):
    _, job = episode(a.episode)
    take, script = inside(job, a.take), inside(job, a.script)
    lines = sentences(script.read_text(encoding="utf8"))
    if a.line:
        require(1 <= a.line <= len(lines), f"The script has {len(lines)} lines")
        lines = [lines[a.line - 1]]
    require(lines, "Empty script")
    require(len(set(a.heard)) == len(a.heard), "Give each transcript once")
    heard = {name: convert(inside(job, name)) for name in a.heard}
    each = [faults(lines, words) for words in heard.values()]
    rows = []
    for n, line in enumerate(lines, 1):
        votes = sum(n in f for f in each)
        # Every listener hearing a fault means the voice got it wrong. One of several may just be mishearing.
        state = "ok" if not votes else "redo" if votes == len(each) else "listen"
        rows.append(dict(line=a.line or n, text=line, state=state, differences=[d for f in each for d in f.get(n, [])]))
    out = job / f"voice/{take.stem}.check.json"
    report = dict(take=a.take, sha256=digest(take), script=a.script, script_sha256=digest(script), line=a.line,
                  transcripts=list(heard), redo=[r["line"] for r in rows if r["state"] == "redo"],
                  listen=[r["line"] for r in rows if r["state"] == "listen"], lines=rows,
                  scope="Words only. Nobody has judged tone, pace or pronunciation. Digits and names can look different and still be right.")
    save(out, report)  # a report about the take, not work; the newest comparison replaces it
    return dict({k: report[k] for k in ("take", "transcripts", "redo", "listen", "scope")},
                differences=[r for r in rows if r["state"] != "ok"], report=f"voice/{out.name}")


def compare(a):
    _, job = episode(a.episode)
    rows = []
    for name in a.takes:
        take = inside(job, name)
        path = job / f"voice/{take.stem}.check.json"
        require(path.is_file(), f"Run check on {name} first")
        report = read(path)
        require(report["take"] == name and digest(take) == report["sha256"], f"{name} changed after its check")
        require(report["line"] is None, f"{name} is a single line")
        rows.append((len(report["redo"]), len(report["listen"]), name, report))
    require(len({r[3]["script_sha256"] for r in rows}) == 1, "These takes were checked against different scripts")
    require(digest(inside(job, rows[0][3]["script"])) == rows[0][3]["script_sha256"], "The script changed after the check")
    rows.sort(key=lambda r: r[:2])
    best = rows[0]
    tie = [r[2] for r in rows if r[:2] == best[:2]]
    return dict(takes=[dict(take=r[2], redo=r[3]["redo"], listen=r[3]["listen"]) for r in rows], fewest_faults=tie,
                redo=best[3]["redo"], listen=best[3]["listen"],
                next=(f"Record only line {', '.join(map(str, best[3]['redo']))} again, then patch it in." if best[3]["redo"] else
                      "All words are there or need one listen.") + " Let the owner choose the read they like, even if it needs a patch.")


def patch(a):
    """Replace one script line in a take. The joins sit in the silence either side of it."""
    _, job = episode(a.episode)
    take, line = inside(job, a.take), inside(job, a.line_take)
    script = inside(job, a.script)
    lines = sentences(script.read_text(encoding="utf8"))
    require(1 <= a.line <= len(lines), f"The script has {len(lines)} lines")
    out = fresh(job, a.output)
    require(out.suffix == ".wav", "Write a new .wav take")
    heard = convert(inside(job, a.heard))
    flat = job / "scratch"
    flat.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=flat) as temp:
        plain = Path(temp) / "script.txt"
        plain.write_text("\n".join(lines), encoding="utf8")
        placed, _ = align(plain, heard)
        first = sum(len(s.split()) for s in lines[:a.line - 1])
        last = first + len(lines[a.line - 1].split())
        before = [w for w in placed[:first] if not w.get("estimated")]
        after = [w for w in placed[last:] if not w.get("estimated")]
        rate = 48000

        def samples(path):
            raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ar", str(rate), "-ac", "1",
                                  "-f", "s16le", "-"], capture_output=True, check=True).stdout
            return array.array("h", raw)
        old, new = samples(take), samples(line)
        require(old and new, "Empty audio")
        total = len(old) / rate

        def quiet(near, far):
            """Middle of the quietest 20 ms between two times."""
            step = rate // 50
            spots = range(int(near * rate), max(int(far * rate) - step, int(near * rate)) + 1, step // 2)
            best = min(spots, key=lambda i: sum(abs(x) for x in old[i:i + step]) or 0)
            return min(best + step // 2, len(old))
        measured = [w for w in placed[first:last] if not w.get("estimated")]
        start = quiet(before[-1]["end"], measured[0]["start"] if measured else before[-1]["end"] + 0.15) if before else 0
        if after:
            stop = quiet(measured[-1]["end"] if measured else max(after[0]["start"] - 0.15, start / rate), after[0]["start"])
        else:
            stop = len(old)
        stop = max(stop, start)
        loud, soft = measure(take)["integrated_lufs"], measure(line)["integrated_lufs"]
        gain = 10 ** (max(min(loud - soft, 12), -12) / 20) if loud is not None and soft is not None else 1.0
        floor = 350
        spoken = [i for i, x in enumerate(new) if abs(x) > floor]
        require(spoken, "The new line is silent")
        pad = int(rate * a.gap)
        body = array.array("h", (max(-32768, min(32767, round(x * gain)))
                                 for x in new[max(spoken[0] - rate // 50, 0):spoken[-1] + rate // 10]))
        fade = rate // 100

        def edges(part, head, tail):
            part = array.array("h", part)
            for i in range(min(fade, len(part))):
                if head:
                    part[i] = int(part[i] * i / fade)
                if tail:
                    part[-1 - i] = int(part[-1 - i] * i / fade)
            return part
        left, right = edges(old[:start], False, True), edges(old[stop:], True, False)
        joined = left + (array.array("h", bytes(2 * pad)) if left else array.array("h")) + edges(body, True, True)
        joined += (array.array("h", bytes(2 * pad)) if right else array.array("h")) + right
        with wave.open(str(out), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(joined.tobytes())
    result = dict(file=a.output, sha256=digest(out), base=a.take, line=a.line, line_take=a.line_take, replaced=[round(start / rate, 3), round(stop / rate, 3)],
                  gain_db=round((loud or 0) - (soft or 0), 1) if gain != 1.0 else 0, seconds=[round(total, 2), round(len(joined) / rate, 2)],
                  next="Transcribe and check the patched take, listen to both joins, then rebuild words.json from it.")
    save(out.with_suffix(".patch.json"), result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name, *keys):
        p = sub.add_parser(name)
        p.add_argument("episode", type=Path)
        for key in keys:
            p.add_argument(key)
        return p
    p = command("record")
    p.add_argument("--voice", choices=VOICES, help=f"Default: the channel's voice in profile.json, else {DEFAULT}")
    p.add_argument("--script", default="script.txt")
    p.add_argument("--takes", type=int, default=2)
    p.add_argument("--line", type=int, help="Record only this script line, counted from 1")
    p.add_argument("--name", default="take", help="Files become voice/NAME-1.wav and so on")
    p.add_argument("--notes", help="Text file with pace, tone and pronunciation notes")
    p.add_argument("--model", default=MODEL, choices=[MODEL, "gpt-realtime-2.1"])
    p.add_argument("--estimate", type=float, required=True, help="Expected cost, booked against the owner's limit first")
    p.add_argument("--currency", default="USD")
    p.add_argument("--timeout", type=int, default=90)
    p = command("hear", "take")
    p.add_argument("--tool", required=True, choices=["whisper-cli", "whisper", "mlx_whisper"])
    p.add_argument("--model", required=True, help="Model file or folder already on this machine")
    p.add_argument("--language")
    p.add_argument("--output")
    p.add_argument("--timeout", type=int, default=1800)
    p = command("check", "take")
    p.add_argument("--heard", action="append", required=True, help="Transcript with word times. Give two for a stronger check.")
    p.add_argument("--script", default="script.txt")
    p.add_argument("--line", type=int, help="The take holds only this script line")
    command("compare").add_argument("takes", nargs="+")
    p = command("patch", "take", "line_take", "output")
    p.add_argument("--line", type=int, required=True)
    p.add_argument("--heard", required=True, help="Transcript of the take, with word times")
    p.add_argument("--script", default="script.txt")
    p.add_argument("--gap", type=float, default=0.12, help="Silence either side of the new line, in seconds")
    a = parser.parse_args()
    out = dict(record=record, hear=hear, check=check, compare=compare, patch=patch)[a.command](a)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    if a.command in ("check", "compare"):
        sys.exit(1 if out["redo"] else 3 if out["listen"] else 0)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, IndexError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Stopped • {error}")
