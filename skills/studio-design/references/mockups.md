# Making mockups locally

A mockup rendered by the same engine that will make the episodes is the most honest pitch. It costs nothing and shows real type, colour and layout.

## A frame from a page

Write one self-contained HTML file per keyframe in the direction's folder. Use local fonts and local images only; the renderer blocks the network.

```html
<!doctype html><meta charset="utf8">
<style>
  @font-face { font-family: Display; src: url("fonts/YourLicensedFont.woff2"); }
  html, body { margin: 0; width: 1080px; height: 1920px; background: #101418; }
  /* keep key content clear of platform controls: for vertical video leave the bottom and right edges free */
</style>
<svg viewBox="0 0 1080 1920" width="1080" height="1920"> ... </svg>
```

```sh
T="${CLAUDE_SKILL_DIR}/../faceless-studio/scripts"
python3 "$T/render_html.py" still opening.html opening.png --width 1080 --height 1920
```

Use `--width 1920 --height 1080` for landscape, `1280x720` for thumbnails and `2560x1440` for a banner. If the page defines `window.renderFrame(frame, fps)`, `--frame N` captures that moment of an animation.

## A board

Lay the keyframes, thumbnail grid and channel-page mock on one HTML page with `<img>` tags and capture it at a large size. Label each direction in the image so boards cannot be confused.

## Checks before showing

- Open each PNG and look at it. Fix overflow, clipped text and wrong fonts.
- Scale a copy to phone width (about 360 px wide for vertical, 168 px for a thumbnail) and confirm the main text is readable: `python3 "$T/brand.py" thumbnail thumb.png thumb-previews`.
- Fonts: use system fonts or files whose licence allows video and embedding. Record the licence in `notes.md`.
- No real logos, no other channel's characters or layouts, no invented statistics.

## 3D directions

Render one real frame from Blender or Three.js at low samples instead of imitating 3D with a picture. Record the render time for that frame; it predicts episode cost.

## When an image generator is authorised

Prompt pattern: "Create an original [board or frame] for [viewer] about [question]. Use [medium], [palette], [layout], [subject design] and [recurring cue]. Show [moment]. Leave [area] empty for text. Avoid [exclusions]." Save the prompt, tool, date and output file beside the image. Typeset exact words yourself in HTML afterwards; generated lettering is unreliable.
