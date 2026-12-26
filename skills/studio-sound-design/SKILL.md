---
name: studio-sound-design
description: Design and mix the soundtrack of a faceless video with narration kept clear, a music bed that ducks under speech, purposeful sound effects, original synthesised beds, and loudness normalised and measured on the final file.
when_to_use: Use for audio mixing, music and sound effects placement, ducking, loudness normalisation to a LUFS target, fixing clicks, pumping or a cut-off tail, or making a royalty-free bed.
argument-hint: "[channel-slug] [episode]"
---

# Sound design and mix

Read the channel's `STYLE.md` for the audio feel and `profile.json` `targets` for loudness. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `T` is `${CLAUDE_SKILL_DIR}/../faceless-studio/scripts`.

You cannot hear. You can measure, look at a waveform and spectrogram, and check a transcript. Say which of those you did, and ask the owner to listen before a mix is called good. If the owner allows it, [Astra](../studio-produce/references/astra-timing.md) can listen for effects that miss their action and music that fights the voice.

## 1. Plan

List in `sound.md`: the voice take, whether there is a bed and its mood, and each effect with the frame or word it lands on and the visible event it explains. Silence is a tool; leave gaps where a point needs to land. No effect without something on screen causing it.

## 2. Sources

- **Bed.** An original synthesised pad is free and has no rights risk: `python3 "$T/audio.py" bed assets/bed.wav SECONDS --root 110`. Change `--root` and `--seed` for a different colour. Licensed music is an asset and needs a rights record.
- **Effects.** Synthesise simple ones with ffmpeg (a sine sweep for a whoosh, filtered noise for an impact) or use licensed files. Record each in the rights ledger.

## 3. Mix

```sh
python3 "$T/audio.py" mix voice/take.wav mix.wav --music assets/bed.wav --music-db -18 \
  --sfx assets/hit.wav@3.20 --sfx assets/whoosh.wav@11.45 --lufs -14 --peak -1
```

The bed is lowered, compressed by the voice so it dips under speech and recovers in gaps, mixed without automatic gain changes, then normalised in two passes to the target. Place an effect a few frames after the word it marks rather than on top of it. Use `--no-duck` only for a bed that is already quiet and steady.

Targets come from the channel. A common choice for online video is about −14 LUFS integrated with true peak at or below −1 dBTP; confirm with the owner and store it in `profile.json` `targets`.

## 4. Check

```sh
python3 "$T/audio.py" measure mix.wav
python3 "$T/audio.py" picture mix.wav scratch/mix.png
```

- Integrated loudness within about 1 LU of the target; true peak under the ceiling.
- Voice clearly above the bed: the mix result reports voice level and bed gain. If the bed sits less than about 12 dB under the voice during speech, lower it.
- Open the picture: no flat-topped clipping, no gaps where speech should be, no hard edge at the end. The tail should fade, not stop.
- If a recogniser is installed, transcribe `mix.wav` and compare with the script. A word lost under the music shows up as a difference.

Mixing detail and fault-finding: [mix notes](references/mix-notes.md).

## 5. After any change

A new take, a moved effect or a different bed means a new mix file, a new measurement and a rebuilt master. Measure loudness again on the encoded `master.mp4`; encoding can shift the peak. Record the measured values in the quality report.
