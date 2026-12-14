---
name: studio-motion-graphics
description: Build motion graphics, 2D animation, animated explainers and data visualisations as local HTML, SVG or Canvas pages rendered deterministically frame by frame to MP4, timed to narration words. Covers Remotion as an owner-chosen alternative.
when_to_use: Use for animated diagrams, kinetic typography, 2D character or object animation, charts that build with the narration, SVG or HTML animation, or when the owner asks for Remotion.
argument-hint: "[channel-slug] [episode]"
---

# Motion graphics and 2D

Read the channel's `STYLE.md` and the episode's `timeline.json` and `words.json`. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `T` is `${CLAUDE_SKILL_DIR}/../faceless-studio/scripts`.

The bundled renderer drives a local Chrome with no Node, no packages and no network. A page draws each frame from its number, so the same input always gives the same video.

## 1. Scene data, then drawing

Copy the [scene template](assets/scene.html) into the episode as `scene/index.html`. Put the timeline, word times and style values in a `data.js` file beside it and keep drawing code separate from data. Everything the page loads must be a local file in the episode: fonts, images, libraries.

The page contract, easing and layering rules: [page contract](references/page-contract.md). Character and object animation: [2D animation](references/2d-animation.md). Charts: [data visualisation](references/data-viz.md).

## 2. Anchor motion to words

Each reveal starts on the frame of the word that names it, from `timeline.json`. Progress inside a shot is `(frame - shot.at) / shot.frames`. Never use the clock, `Math.random()` without a fixed seed, CSS animations or transitions; they do not follow the frame number.

## 3. Look before rendering everything

```sh
python3 "$T/render_html.py" probe scene/index.html --width 1080 --height 1920 --frames N
python3 "$T/render_html.py" still scene/index.html scratch/f0450.png --width 1080 --height 1920 --frame 450
```

`probe` must report `deterministic: true`. Capture a still at the opening, the hardest transition, the densest frame and the payoff. Open each one. Check text overflow, safe areas, contrast and that the style matches `STYLE.md`. Fix before the full render.

## 4. Render

```sh
touch BUSY
python3 "$T/render_html.py" render scene/index.html picture.mp4 --width 1080 --height 1920 --fps 30 --frames N --audio mix.wav --progress 150
rm BUSY
python3 "$T/edit.py" edit.json --check picture.mp4
```

Frames go straight into the encoder; nothing is written to disk per frame. A simple 1080×1920 page renders at about 10 frames a second on an M3 Pro; heavy pages are slower, so time a short range first. Render captions as a later pass with `studio-captions` unless the style needs captions animated inside the scene.

## Remotion

Only when the owner chooses it. It needs Node and a project-local `npm install`, which requires their approval, and it has licence terms for larger companies that you must check and state. Keep the same contract: read `timeline.json`, drive every animation from the current frame, render to the episode folder, then run the same checks.

## Quality bar

- One idea on screen at a time. At most a few text blocks.
- Ease every move; nothing starts or stops at constant speed unless it is mechanical.
- Stagger entrances by a few frames.
- Hold the final state of each beat long enough to read.
- Every number, axis and label matches `facts.md`.
