#!/usr/bin/env python3
"""Local audio measurement, two-pass loudness normalisation, ducked mixing, a synthesised
music bed and a waveform picture for review. Uses ffmpeg only. Never overwrites a file."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from studio import require

FF = ["ffmpeg", "-nostdin", "-hide_banner"]


def fresh(path):
    require(not path.exists(), f"Choose a new output path. {path.name} exists")
    return str(path)


def source(path):
    require(path.is_file() and path.stat().st_size, f"Missing audio file {path}")
    return str(path)


def measure(path):
    """Integrated loudness, range and true peak of the first audio track, by EBU R128."""
    log = subprocess.run(FF + ["-i", source(path), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True, check=True).stderr
    tail = log[log.rindex("Summary:"):] if "Summary:" in log else ""
    def grab(pattern):
        m = re.search(pattern, tail)
        return float(m.group(1)) if m and m.group(1) not in ("-inf", "nan") else None
    out = dict(integrated_lufs=grab(r"I:\s+(-?[\d.]+|-inf) LUFS"), range_lu=grab(r"LRA:\s+(-?[\d.]+) LU"),
               true_peak_dbtp=grab(r"Peak:\s+(-?[\d.]+|-inf) dBFS"))
    require(tail, "No loudness summary. Is there an audio track?")
    return out


def normalize(src, dst, lufs=-14.0, peak=-1.0, lra=11.0):
    """Measure, then apply a linear gain where possible. Output is 48 kHz stereo."""
    target = f"I={lufs}:TP={peak}:LRA={lra}"
    log = subprocess.run(FF + ["-i", source(src), "-map", "0:a:0", "-af", f"loudnorm={target}:print_format=json",
                               "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    first = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    require(first["input_i"] not in ("-inf", "inf"), "The track is silent")
    chain = (f"loudnorm={target}:measured_I={first['input_i']}:measured_TP={first['input_tp']}:"
             f"measured_LRA={first['input_lra']}:measured_thresh={first['input_thresh']}:"
             f"offset={first['target_offset']}:linear=true")
    codec = ["-c:a", "pcm_s16le"] if dst.suffix.lower() == ".wav" else ["-c:a", "aac", "-b:a", "192k"]
    subprocess.run(FF + ["-v", "error", "-n", "-i", str(src), "-map", "0:a:0", "-af", chain,
                         "-ar", "48000", "-ac", "2", *codec, fresh(dst)], check=True)
    return dict(output=str(dst), before=measure(src), after=measure(dst), target_lufs=lufs, target_peak=peak)


def mix(voice, dst, music=None, music_db=-18.0, duck=True, sfx=(), lufs=-14.0, peak=-1.0, tail=0.4):
    """Voice over an optional bed and effects. The bed dips under speech and recovers in gaps."""
    fresh(dst)
    inputs, filters, layers = ["-i", source(voice)], [], []
    if music:
        inputs += ["-stream_loop", "-1", "-i", source(music)]
        filters.append("[0:a]aformat=channel_layouts=stereo:sample_rates=48000,apad=pad_dur=%s,asplit=2[v][key]" % tail)
        filters.append(f"[1:a]aformat=channel_layouts=stereo:sample_rates=48000,volume={music_db}dB[bed]")
        if duck:
            filters.append("[bed][key]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=320[bedd]")
            layers = ["[v]", "[bedd]"]
        else:
            filters.append("[key]anullsink")
            layers = ["[v]", "[bed]"]
    else:
        filters.append("[0:a]aformat=channel_layouts=stereo:sample_rates=48000,apad=pad_dur=%s[v]" % tail)
        layers = ["[v]"]
    for n, item in enumerate(sfx):
        name, _, at = item.rpartition("@")
        require(name and float(at) >= 0, "Write effects as file@seconds")
        index = n + (2 if music else 1)
        inputs += ["-i", source(Path(name))]
        ms = int(float(at) * 1000)
        filters.append(f"[{index}:a]aformat=channel_layouts=stereo:sample_rates=48000,adelay={ms}:all=1[s{n}]")
        layers.append(f"[s{n}]")
    filters.append("".join(layers) + f"amix=inputs={len(layers)}:duration=first:normalize=0[m]")
    with tempfile.TemporaryDirectory() as temp:
        rough = Path(temp) / "rough.wav"
        subprocess.run(FF + ["-v", "error", *inputs, "-filter_complex", ";".join(filters), "-map", "[m]",
                             "-c:a", "pcm_s24le", str(rough)], check=True)
        result = normalize(rough, dst, lufs, peak)
    result["voice"] = measure(voice)
    if music:
        result["bed_gain_db"] = music_db
        result["ducked"] = duck
    result["scope"] = "Measured levels only. Intelligibility and musical balance need a listener."
    return result


def bed(dst, seconds, root=110.0, seed=0):
    """A plain synthesised drone pad from sine partials. Original, royalty-free and repeatable."""
    require(0 < seconds <= 3600 and 40 <= root <= 440, "Choose 0-3600 seconds and a 40-440 Hz root")
    ratios = [(1, .30), (1.5, .18), (2, .14), (2.5 if seed % 2 else 2.4, .09), (3, .06)]
    def side(shift):
        return "+".join(f"{g}*sin(2*PI*{root * r + shift * (i + 1) * .11:.4f}*t)*(0.7+0.3*sin(2*PI*{.05 + .013 * i + seed * .001:.4f}*t))"
                        for i, (r, g) in enumerate(ratios))
    fade = min(2.0, seconds / 4)
    chain = f"lowpass=f=1800,afade=t=in:d={fade},afade=t=out:st={seconds - fade}:d={fade},volume=0.5"
    subprocess.run(FF + ["-v", "error", "-n", "-f", "lavfi", "-i",
                         f"aevalsrc={side(0)}|{side(1)}:s=48000:d={seconds}", "-af", chain,
                         "-c:a", "pcm_s16le", fresh(dst)], check=True)
    return dict(output=str(dst), seconds=seconds, root_hz=root, rights="original", recipe="audio.py bed, sine partials")


def sting(dst, seconds, hit, root=110.0, seed=0):
    """A short original sound for a logo: a rise that lands on the hit, a low impact and a bell that rings out."""
    require(0.8 <= seconds <= 20 and 0.2 <= hit <= seconds - 0.5 and 40 <= root <= 440,
            "Choose 0.8-20 seconds, a hit at least 0.2 s in and 0.5 s before the end, and a 40-440 Hz root")
    ratios = [(4, .20), (6, .12), (8, .08), (10 if seed % 2 else 9, .05)]
    after = f"max(t-{hit},0)"
    on = f"gte(t,{hit})"
    def side(shift):
        rise = f"0.16*pow(min(t/{hit},1),3)*lt(t,{hit})*sin(2*PI*({root}*t+{root}*t*t/(2*{hit})))"
        low = f"0.55*{on}*exp(-5*{after})*sin(2*PI*({root * .5}*{after}+{root * .12}*(1-exp(-18*{after}))))"
        bell = "+".join(f"{g}*{on}*exp(-{1.6 + i * .7}*{after})*sin(2*PI*{root * r + shift * (i + 1) * .4 + seed * .03:.4f}*{after})"
                        for i, (r, g) in enumerate(ratios))
        return f"{rise}+{low}+{bell}"
    fade = min(0.4, seconds - hit)
    subprocess.run(FF + ["-v", "error", "-n", "-f", "lavfi", "-i", f"aevalsrc={side(0)}|{side(1)}:s=48000:d={seconds}".replace(",", "\\,"),
                         "-af", f"alimiter=limit=0.9:level=0,afade=t=out:st={seconds - fade}:d={fade}", "-c:a", "pcm_s16le", fresh(dst)], check=True)
    return dict(output=str(dst), seconds=seconds, hit=hit, root_hz=root, rights="original", recipe=f"audio.py sting, seed {seed}",
                next="Land the logo's key movement on the hit. Someone must listen before it is used.")


def picture(src, dst, width=1600):
    """Waveform above spectrogram, so a reviewer can see clipping, dropouts, gaps and a cut tail."""
    graph = (f"[0:a]asplit[a][b];[a]showwavespic=s={width}x300:split_channels=0:colors=white[w];"
             f"[b]showspectrumpic=s={width}x420:legend=0[s];[w][s]vstack[o]")
    subprocess.run(FF + ["-v", "error", "-n", "-i", source(src), "-filter_complex", graph, "-map", "[o]",
                         "-frames:v", "1", fresh(dst)], check=True)
    return dict(output=str(dst), top="waveform", bottom="spectrogram 0 Hz at the bottom",
                scope="A picture of the sound. It does not replace listening.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("measure").add_argument("audio", type=Path)
    for name in ("normalize", "mix"):
        p = sub.add_parser(name)
        p.add_argument("voice" if name == "mix" else "audio", type=Path)
        p.add_argument("output", type=Path)
        p.add_argument("--lufs", type=float, default=-14.0, help="Channel target, integrated")
        p.add_argument("--peak", type=float, default=-1.0, help="True peak ceiling in dBTP")
    p.add_argument("--music", type=Path)
    p.add_argument("--music-db", type=float, default=-18.0)
    p.add_argument("--no-duck", action="store_true")
    p.add_argument("--sfx", action="append", default=[], metavar="FILE@SECONDS")
    p = sub.add_parser("bed")
    p.add_argument("output", type=Path)
    p.add_argument("seconds", type=float)
    p.add_argument("--root", type=float, default=110.0)
    p.add_argument("--seed", type=int, default=0)
    p = sub.add_parser("sting", help="Original logo sound")
    p.add_argument("output", type=Path)
    p.add_argument("seconds", type=float)
    p.add_argument("--hit", type=float, required=True, help="When the logo lands, in seconds")
    p.add_argument("--root", type=float, default=110.0)
    p.add_argument("--seed", type=int, default=0)
    p = sub.add_parser("picture")
    p.add_argument("audio", type=Path)
    p.add_argument("output", type=Path)
    a = parser.parse_args()
    if a.command == "measure":
        out = measure(a.audio)
    elif a.command == "normalize":
        out = normalize(a.audio, a.output, a.lufs, a.peak)
    elif a.command == "mix":
        out = mix(a.voice, a.output, a.music, a.music_db, not a.no_duck, a.sfx, a.lufs, a.peak)
    elif a.command == "bed":
        out = bed(a.output, a.seconds, a.root, a.seed)
    elif a.command == "sting":
        out = sting(a.output, a.seconds, a.hit, a.root, a.seed)
    else:
        out = picture(a.audio, a.output)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped • {error}")
