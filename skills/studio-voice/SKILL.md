---
name: studio-voice
description: Audition and record narration for a faceless video with local or owner-authorised voices, compare takes fairly, record the owner's choice and produce measured word-level timing for editing and captions.
when_to_use: Use for voice auditions, choosing a narrator voice, generating narration, fixing pronunciation, re-voicing a line, or making words.json word timings from a recording.
argument-hint: "[channel-slug] [episode]"
---

# Voice and word timing

Needs an approved `script` for the episode. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `T` is `${CLAUDE_SKILL_DIR}/../faceless-studio/scripts`. Work in the episode's `voice/` folder.

## Rules for voices

- Never clone or imitate a real person's voice without their recorded permission. The owner's own voice needs the owner's yes.
- Use the channel's approved voice if `profile.json` has one. Do not borrow another channel's voice.
- A silent video is valid. Record the timed visual plan as the `voice` decision instead.

## 1. See what is available

`python3 "$T/doctor.py"` lists voice engines. Options and trade-offs: [voice engines](references/engines.md). Free and local first: macOS `say`, Piper or Kokoro if installed, the owner's recording. Edge TTS is free but sends the script text to an online service; say so and ask once per channel. Paid voices need a spending approval.

## 2. Audition

Pick the hardest 10–15 seconds of the script: names, numbers and the payoff line. Render the same passage with two to four candidate voices or settings. Bring them to the same loudness so volume does not bias the choice:

```sh
say -v "Voice Name" -o voice/a-raw.aiff "passage"          # example local engine
python3 "$T/audio.py" normalize voice/a-raw.aiff voice/audition-a.wav --lufs -16
python3 "$T/audio.py" measure voice/audition-a.wav
```

Record engine, voice name, rate and settings for each take in `voice/auditions.md`. You cannot hear. With the owner's permission, `astra.py voice` can listen for stumbles and stress ([Astra timing](../studio-produce/references/astra-timing.md)). Tell the owner you cannot hear, give them the files to play, and ask which voice and what to change. If a recogniser is installed, transcribe each take and report words that came out wrong; that finds errors but does not judge tone.

## 3. Record the full take

Render the whole script with the chosen settings, using the respellings from `pronunciation.md`. Normalise to the channel's voice level. Check the duration against the format and look at `audio.py picture` for clipping, dropouts and a cut tail. Fix a bad line by re-rendering that sentence and splicing at silence, then re-measure.

## 4. Word timing

Use the best source available, in this order:

```sh
python3 "$T/words.py" convert boundaries.json > heard.json       # engine word boundaries, or a recogniser's word-level output
python3 "$T/words.py" align script.txt heard.json > words.json   # script spelling on measured times
python3 "$T/words.py" estimate script.txt voice/take.wav > words.json   # last resort
```

`align` reports unmatched words: listen-check each one with the owner. `estimate` shares the voiced time by word length and marks every word `estimated`; captions timed this way drift, so say so in the quality report and prefer a real measurement.

## 5. Decide

Give the owner the full take to play. Record the answer:

```sh
S --root "$DATA" decide CHANNEL voice approve --episode EP --question "Approve this narration take?" \
  --option "Voice X, take 2" --evidence "chat DATE" --file voice/take.wav
```

Save the voice name and settings in `profile.json` `voice` only when the owner says this is the channel's voice. A change to the take voids the approval; timings, captions and picture built on the old take must be rebuilt.
