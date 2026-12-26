---
name: studio-captions
description: Create word-timed captions for a faceless video with phrase grouping, SRT, VTT and ASS files, an active-word highlight and burned-in captions in the channel's style, checked on real frames for sync, safe area and phone readability.
when_to_use: Use for subtitles, burned-in or karaoke-style captions, SRT export, caption timing drift, caption styling, or checking that captions are readable on a phone.
argument-hint: "[channel-slug] [episode]"
---

# Captions

Needs `words.json` on the clock of the final mix (from `studio-voice`). Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `T` is `${CLAUDE_SKILL_DIR}/../faceless-studio/scripts`.

## 1. Words

- Captions show the script's display spelling, never a phonetic respelling or a recogniser's guess. `words.py align` gives script spelling on measured times.
- If any word is marked `estimated`, say so. Estimated timing drifts; measured timing is needed for a word-by-word highlight.
- Rebuild `words.json` after any change to the audio.
- Measured word times set captions. [Astra's notes](../studio-produce/references/astra-timing.md) can show that they drift, but never replace them.

## 2. Phrases

```sh
python3 "$T/words.py" phrases words.json --max-words 4 --max-chars 24 > ends.json
```

This breaks at punctuation, pauses and size limits. Then edit `ends.json` by hand: keep names, numbers with their units and short clauses together; never strand a single small word. Long-form sidecar captions can use longer phrases, up to two lines of about 32 characters. Put the final list in `edit.json` as `caption_ends`.

## 3. Style

Write `caption-style.json` from the channel's `STYLE.md`. Do not ship the tool's neutral defaults as a channel look.

```json
{"font": "Family Name, sans-serif", "font_file": "assets/fonts/Licensed.woff2", "weight": 800, "size": 72,
 "color": "#FFFFFF", "active": "#FFD400", "stroke": "#000000", "stroke_width": 10,
 "centre_y": 0.62, "uppercase": false, "highlight": true, "margin": 90, "line_height": 1.15}
```

`centre_y` is the vertical centre of the caption band as a share of frame height. Keep the band inside the channel's safe area and clear of important picture. `highlight: false` shows each phrase without a moving active word.

## 4. Files and burn-in

```sh
( set -C && python3 "$T/captions.py" srt words.json --ends ends.json > captions.srt )
python3 "$T/captions.py" ass words.json --width 1080 --height 1920 --ends ends.json --style caption-style.json > captions.ass
python3 "$T/captions.py" burn picture.mp4 words.json master.mp4 --ends ends.json --style caption-style.json
```

`burn` reports the mode it used:

| Mode | Needs | Result |
| --- | --- | --- |
| `libass` | ffmpeg built with libass | Burned in by ffmpeg |
| `chrome` | A local Chrome | Burned in from a transparent overlay drawn by the browser, with the exact font file |
| `soft` | Nothing extra | A switchable subtitle track. **Not burned in**; say so plainly |

Always deliver the sidecar SRT as well; platforms use it for accessibility and search.

## 5. Check on frames

```sh
python3 "$T/verify.py" sheet master.mp4 review-N --count 12 --timeline timeline.json --safe TOP BOTTOM LEFT RIGHT
```

Open the frames. For each sampled frame confirm: the caption shown matches the word being spoken at that time in `words.json`, the text sits inside the safe box, nothing overflows or covers key picture, and the widest phrase is readable at phone size. Check the first caption, the last caption and the longest one specifically. Record the result with `studio-quality` under `caption-timing` and `mobile-readability`. Fix phrase breaks or style and burn again into a new file.
