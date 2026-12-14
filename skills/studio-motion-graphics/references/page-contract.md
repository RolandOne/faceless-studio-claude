# Page contract for render_html.py

## What the renderer does

1. Starts a local headless Chrome with the network blocked and a fresh profile.
2. Opens the page as a `file://` URL at the exact pixel size, device scale 1.
3. Waits for the load event, `document.fonts.ready` and, if defined, `window.ready`.
4. For each frame calls `await window.renderFrame(frame, fps)`, waits two animation frames, takes a PNG and pipes it to ffmpeg.

## What the page must do

- Define `window.renderFrame(frame, fps)`. It may return a Promise, for example to wait for an image decode.
- Draw the whole frame from `frame` alone. Calling frame 300, then 10, then 300 again must give the same pixels both times. `render_html.py probe` tests this.
- Load only local files, by relative path. Vendored libraries (for example a copy of three.js or d3 with its licence file) live beside the page.
- Set `html, body { margin: 0; overflow: hidden }` and size the stage to the render size.

## What breaks determinism

| Cause | Use instead |
| --- | --- |
| `Date.now()`, `performance.now()`, `requestAnimationFrame` time | The `frame` argument |
| CSS `animation` and `transition` | Compute the style for this frame and set it |
| `Math.random()` | A seeded generator, reset from the frame or shot |
| State carried between frames, such as particles stepped once per call | Positions as a pure function of frame, or re-simulate from frame 0 |
| Video elements | Pre-extract frames, or composite the clip in `compose.py` |
| Web fonts from a CDN | Local font files, loaded before `window.ready` resolves |

## Layers

Back to front: background, subject, annotations (labels, arrows), on-screen text, caption band. Leave the caption band empty if captions are added later by `captions.py`. Keep key content out of the platform's control areas; take the safe area from the channel's `STYLE.md` and check it with `verify.py sheet --safe`.

## Timing helpers

```js
const shot = SCENE.shots.findLast((s) => frame >= s.at);
const p = (frame - shot.at) / shot.frames;            // 0..1 within the shot
const since = (word) => (frame - Math.round(SCENE.words[word - 1].start * fps)) / fps;  // seconds since a word
```

Start a reveal a frame or two before its word, never after. Finish entrances within about half a second. Hold the settled state until the next cue.

## Performance

- SVG with a few hundred nodes and Canvas 2D are fast. Large blurs, many filters and huge images slow every frame.
- WebGL runs through software rendering in headless mode. Keep scenes light or use Blender.
- Render a 3-second range first to estimate the full time.
- A page error stops the render and names the JavaScript error.
