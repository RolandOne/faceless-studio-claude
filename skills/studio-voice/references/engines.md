# Voice engines

OpenAI is the default for drafts and finals. Use any other synthetic engine in this table only when the owner asks for it.

Check availability with `doctor.py`. Never install an engine or download a model without the owner's approval. Terms and prices change; confirm them on the provider's page before relying on this table, and note the date.

| Engine | Runs | Cost | Word timing | Notes |
| --- | --- | --- | --- | --- |
| **OpenAI Realtime voices, through `voice.py`: the default** | Online | Per minute of speech; a key and a spending limit | From a recogniser | Script text leaves the machine. Starts from Alloy. Also Ash, Coral, Cedar, Marin and five more. May change or drop words, so check every take. |
| Owner's recording | Local | Free | From a recogniser, or estimated | Best authenticity. Needs a quiet room. |
| macOS `say` | Local, built in | Free | Estimated, or from a recogniser | Always available on a Mac. Only on request, drafts included. Check Apple's terms for the chosen voice before commercial use. |
| Piper | Local | Free, open source | Estimated, or from a recogniser | Fast on Apple Silicon. Voice licences vary per model; read the model card. |
| Kokoro | Local | Free, open weights | Estimated, or from a recogniser | Natural for English. Model download is several hundred MB. |
| Edge TTS | Online, Microsoft | Free | Word boundaries from the service | Only on request, never as a stand-in. Script text leaves the machine. No account. Unofficial client; availability can change. |
| Other paid neural voices | Online | Per character or subscription | Often provided | Needs a spending approval and a check of commercial terms. |

## OpenAI voices after 6 January 2027

Read on the [deprecations page](https://developers.openai.com/api/docs/deprecations) on 2026-12-26. Check it again before relying on these dates.

- `gpt-4o-mini-tts`, `tts-1` and `tts-1-hd` stop on **6 January 2027**. Scripts that call `/v1/audio/speech` with them stop working.
- The named replacement is `gpt-realtime-2.1-mini`, which works only through the Realtime API. `voice.py record` uses it. It offers voices with the same names, but the sound can differ, so audition before continuing a series.
- It is a conversation model that has been told to read. It can answer a question in the script or skip a line. That is why the check above is not optional.
- `whisper-1` and `gpt-4o-transcribe` stop on **26 February 2027**. `voice.py hear` uses local recognisers only and is not affected. The newer online transcriber is not confirmed to give word times.
- Audio out was listed at 20 USD per million tokens on 2026-12-21. As a rough guess that is 2 to 3 US cents per spoken minute. Look at the current price and the usage each take reports.

If a series depends on an old voice, record what it still needs before the date, with the owner's yes for the cost, and keep the takes.

Online voices may need an AI label on the platform. Check its current rule.

## Recognisers for measured timing

| Tool | Runs | Notes |
| --- | --- | --- |
| whisper.cpp (`whisper-cli`) | Local | Word-level JSON with `-ml 1 -sow -oj`. Models are large downloads. |
| mlx-whisper | Local, Apple Silicon | Fast on M-series. Use word timestamps. |
| Voice engine boundaries | With the voice | Most accurate for synthetic speech when offered. |

`words.py convert` reads all of these, plus SRT and VTT with one word per cue.

## Getting Edge TTS boundaries

If the owner asked for a Microsoft voice and a project-local environment already provides it:

```sh
edge-tts --voice VOICE --file script.txt --write-media voice/take.mp3 --write-subtitles voice/take.vtt
```

Newer versions write sentence-level cues by default; use the client's word-boundary option, or capture the `WordBoundary` events as JSON lines. `words.py convert` accepts either the JSON events or one-word-per-cue subtitles. Confirm the result has one entry per spoken word before using it.

## Fair comparison

- Same passage, same loudness, same sample rate.
- Include the hardest name, the biggest number and the payoff line.
- Label files neutrally (a, b, c) so the choice is about sound.
- Keep the losing takes until the pilot is approved.
