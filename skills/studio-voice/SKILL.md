---
name: studio-voice
description: Audition and record narration for a faceless video with OpenAI voices by default or another engine the owner asks for, compare takes fairly, record the owner's choice and produce measured word-level timing for editing and captions.
when_to_use: Use for voice auditions, choosing a narrator voice, generating narration, fixing pronunciation, re-voicing a line, or making words.json word timings from a recording.
argument-hint: "[channel-slug] [episode]"
---

# Voice and word timing

Needs an approved `script` for the episode. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `T` is `${CLAUDE_SKILL_DIR}/../faceless-studio/scripts`. Work in the episode's `voice/` folder.

## Rules for voices

- Never clone or imitate a real person's voice without their recorded permission. The owner's own voice needs the owner's yes.
- Use the channel's approved voice if `profile.json` has one. Do not borrow another channel's voice.
- **OpenAI is the default voice engine**, for drafts, stand-ins and finals. With no channel voice set, start from `alloy`. The owner can name another at any time.
- Never use a Microsoft Edge voice (any `...Neural` name, `edge-tts`), macOS `say`, Piper or Kokoro unless the owner asks for that engine. "Free", "only a draft" and "no key" are not reasons.
- If OpenAI cannot run because a yes, a limit or the key is missing, say which one and ask once. Leave the draft silent until then. Do not fill in with another voice.
- A silent video is valid. Record the timed visual plan as the `voice` decision instead.

## 1. See what is available

`python3 "$T/doctor.py"` shows whether the OpenAI key is set. The voice is paid and sends the script text to OpenAI, so it needs the channel's `voice-engine` decision and a spending limit. Ask for both together, once. The owner's own recording is always welcome. Other engines, for when the owner asks: [voice engines](references/engines.md).

## 2. Audition

Pick the hardest 10–15 seconds of the script: names, numbers and the payoff line. If the passage is script line 3, render it in `alloy` and one to three other OpenAI voices. Bring them to the same loudness so volume does not bias the choice:

```sh
python3 "$T/voice.py" record EPISODE_DIR --voice alloy --line 3 --takes 1 --name try-alloy --estimate USD
python3 "$T/audio.py" normalize voice/try-alloy-1.wav voice/audition-a.wav --lufs -16
python3 "$T/audio.py" measure voice/audition-a.wav
```

Record engine, voice name, rate and settings for each take in `voice/auditions.md`. You cannot hear. With the owner's permission, `astra.py voice` can listen for stumbles and stress ([Astra timing](../studio-produce/references/astra-timing.md)). Tell the owner you cannot hear, give them the files to play, and ask which voice and what to change. If a recogniser is installed, transcribe each take and report words that came out wrong; that finds errors but does not judge tone.

## 3. Record the full take

Use `voice.py`. It records two takes in one voice and sends only the script and your reading notes. Without `--voice` it uses the channel's voice, else `alloy`:

```sh
python3 "$T/voice.py" record EPISODE_DIR --estimate USD --notes voice/notes.txt
```

It needs the owner's `voice-engine` decision for the channel, the approved script, a spending limit and a key in the shell. Before the first use, tell the owner the provider, the price and that the script text leaves the machine. In a batch, a second episode also needs `voice-sample`: the owner heard one finished sample.

If the owner asked for another engine, render the whole script with the chosen settings, using the respellings from `pronunciation.md`. Normalise to the channel's voice level. Check the duration against the format and look at `audio.py picture` for clipping, dropouts and a cut tail.

### Compare every take with the script

Engines drop short lines and change words, most often at the end of a script. Transcribe each take, with two different recognisers or models if you have them, then:

```sh
python3 "$T/voice.py" check EPISODE_DIR voice/take-1.wav --heard HEARD_A.json --heard HEARD_B.json
python3 "$T/voice.py" compare EPISODE_DIR voice/take-1.wav voice/take-2.wav
```

`redo` means every transcript heard the line wrong. `listen` means they disagree, so someone must listen before paying for another take. Record only the bad line with `--line N` and put it in with `voice.py patch`. Then transcribe and check the patched take again. A clean check covers the words, not the tone.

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
