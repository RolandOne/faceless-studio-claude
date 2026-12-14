# Voice engines

Check availability with `doctor.py`. Never install an engine or download a model without the owner's approval. Terms and prices change; confirm them on the provider's page before relying on this table, and note the date.

| Engine | Runs | Cost | Word timing | Notes |
| --- | --- | --- | --- | --- |
| Owner's recording | Local | Free | From a recogniser, or estimated | Best authenticity. Needs a quiet room. |
| macOS `say` | Local, built in | Free | Estimated, or from a recogniser | Always available on a Mac. Good for drafts and animatics. Check Apple's terms for the chosen voice before commercial use. |
| Piper | Local | Free, open source | Estimated, or from a recogniser | Fast on Apple Silicon. Voice licences vary per model; read the model card. |
| Kokoro | Local | Free, open weights | Estimated, or from a recogniser | Natural for English. Model download is several hundred MB. |
| Edge TTS | Online, Microsoft | Free | Word boundaries from the service | Script text leaves the machine. No account. Unofficial client; availability can change. |
| Paid neural voices | Online | Per character or subscription | Often provided | Needs a spending approval and a check of commercial terms. |

## Recognisers for measured timing

| Tool | Runs | Notes |
| --- | --- | --- |
| whisper.cpp (`whisper-cli`) | Local | Word-level JSON with `-ml 1 -sow -oj`. Models are large downloads. |
| mlx-whisper | Local, Apple Silicon | Fast on M-series. Use word timestamps. |
| Voice engine boundaries | With the voice | Most accurate for synthetic speech when offered. |

`words.py convert` reads all of these, plus SRT and VTT with one word per cue.

## Getting Edge TTS boundaries

If the owner has approved it and a project-local environment already provides it:

```sh
edge-tts --voice VOICE --file script.txt --write-media voice/take.mp3 --write-subtitles voice/take.vtt
```

Newer versions write sentence-level cues by default; use the client's word-boundary option, or capture the `WordBoundary` events as JSON lines. `words.py convert` accepts either the JSON events or one-word-per-cue subtitles. Confirm the result has one entry per spoken word before using it.

## Fair comparison

- Same passage, same loudness, same sample rate.
- Include the hardest name, the biggest number and the payoff line.
- Label files neutrally (a, b, c) so the choice is about sound.
- Keep the losing takes until the pilot is approved.
