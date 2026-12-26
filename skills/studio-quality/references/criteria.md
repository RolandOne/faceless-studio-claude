# Review criteria

Sixteen items. For each: what to check, the evidence that allows a pass, and common faults. Item names match `verify.py qa judge`.

| Item | Check | Evidence for a pass | Common faults |
| --- | --- | --- | --- |
| `hook` | First 3 seconds: first frame, first line | First frames opened; opening line read against the brief | Blank or logo first frame, slow wind-up, promise not visible with sound off |
| `retention` | Something changes on screen at each beat; no dead stretch | Frames across the cut and the `seams` still-stretch list | Long holds, repeated image, payoff arrives late |
| `script` | Natural speech, one through-line, real payoff | Script read in full, with line references | Fact pile, filler, ending on a request |
| `facts` | Every claim, number and unit matches `facts.md` and its source | Fact-checker result per claim | Rounded wrongly, hedging dropped, outdated figure |
| `originality` | Words, look and framing are the channel's own | Comparison with the reference channels in research | Paraphrased competitor script, copied layout or character |
| `visual-quality` | Sharpness, artefacts, placeholder content, wrong fonts | Frames opened at full size | Blurry upscales, missing font fallback, lorem ipsum, stray debug text |
| `animation` | Motion is smooth and purposeful through cuts | Frames either side of each cut; `seams` result | One-frame flashes, pops, linear robotic moves |
| `composition` | Subject clear, balanced, inside the safe area | Frames with the safe box drawn | Text under platform controls, crowded frame |
| `narration` | Pronunciation, pace, tone | Owner listened, or fresh transcript matches the script | Mispronounced names, rushed numbers, wrong take used |
| `audio-mix` | Speech clear over bed, no clicks, pumping or cut tail | Owner listened; loudness and waveform picture as support | Bed masks voice, clipped peak, abrupt end |
| `caption-timing` | Caption shown matches the word spoken at that time | Sampled frames compared with `words.json` times | Drift after a re-voice, estimated timings, wrong spelling |
| `mobile-readability` | Every text line readable at phone size | Frames viewed at phone width | Small type, low contrast, long lines |
| `brand` | Palette, type, recurring elements match `STYLE.md` | Frames compared with the style brief | Off-palette colour, banned motif, another channel's look |
| `rights` | Every asset cleared with evidence and credit | Clean `assets` report and `credits.md` | Unrecorded font, unresolved image, missing attribution |
| `export` | File meets the technical target | Set by `qa init` measurements only | Wrong size, variable frame rate, loudness off target |
| `brief` | The cut delivers each "done when" line | Each line mapped to a frame, time or measurement | Promise changed during production |

## How to look at frames

1. Open the contact sheet for the overall rhythm and consistency.
2. Open each frame file at full size. Read every word on screen.
3. For frames marked `near_cut`, compare the pair either side of the cut.
4. Note the frame name and time for anything wrong.

## How to judge audio honestly

An assistant cannot hear. It can:

- Read loudness, true peak and silence measurements.
- Look at the waveform and spectrogram picture for clipping, dropouts, clicks and a cut tail.
- Compare a fresh transcript of the mix with the script when a recogniser is installed.

- Ask Astra to listen, when the owner allows it. The tool accepts its report only for this exact master and only when the log shows it read the sound.

The first three support a judgement. The pass itself needs the owner's ears, the transcript match or Astra's report. Otherwise the items stay unchecked and the report says so.

## Writing a fix

State the earliest stage at fault, the exact change, and which checks must be repeated. "Captions drift from 21 s: rebuild `words.json` from the final mix, burn again, repeat caption-timing and mobile-readability" is a fix. "Improve captions" is not.

## Severity

- **Blocker**: factual error, uncleared asset, wrong or missing audio, unreadable text, a measured export failure. Do not show as finished.
- **Should fix**: weak opening, a dead stretch, off-brand element.
- **Note**: taste. Offer it, the owner decides.
