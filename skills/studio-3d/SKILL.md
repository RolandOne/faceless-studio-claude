---
name: studio-3d
description: Produce 3D shots for faceless videos with headless Blender or local Three.js, from a declarative shot list through draft renders to final frames timed to narration, with labels added as a separate 2D pass.
when_to_use: Use for Blender animation, 3D explainers of mechanisms and objects, cutaways and exploded views, Three.js scenes, or when a 2D approach cannot show depth or a physical process.
argument-hint: "[channel-slug] [episode]"
---

# 3D production

Read the channel's `STYLE.md` and the episode's `timeline.json`. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `T` is `${CLAUDE_SKILL_DIR}/../faceless-studio/scripts`. 3D is the slowest method: confirm with the owner that depth or a physical mechanism is worth the render time.

## Pick the engine

Run `python3 "$T/doctor.py"`.

| Engine | Use when | Cost in time |
| --- | --- | --- |
| Blender, background mode | Lighting, materials and physical accuracy matter | Seconds to minutes per frame |
| Three.js through `render_html.py` | Stylised, light scenes; fast iteration | Near real time for simple scenes, software-rendered |

If a Blender MCP connection to the owner's open Blender exists in this session, you may use it for interactive look development, with their go-ahead. Batch renders still run headless so they are repeatable.

## Workflow

1. **Shot list.** Write `shots3d.json` in the episode: per shot the frame span from `timeline.json`, subject, camera move, reveal (cutaway, x-ray, explode, flow arrows) and labels. Scene code reads this file; nothing is hard-coded per shot.
2. **Build the subject** in a script, from primitives and modifiers or from a model the owner may use. Imported models are assets: record the licence. Use real dimensions and units. For a named place, product or machine, collect real photos from several sides first and compare the model with them.
3. **Draft first.** Render at half size and every third frame. Assemble the draft with `compose.py` and check framing, motion and clipping before spending on quality.
4. **Stills at the risky frames**: the first frame, mid-transition, the densest moment, the last frame. Open them and look.
5. **Final render** to a frame sequence in `scratch/frames/`, shot by shot. Re-render only shots whose inputs changed; keep a hash of each shot's inputs beside its frames.
6. **Encode and overlay.** Encode frames to video, delete the frame files once the encode verifies, then add labels and captions as a 2D pass with `render_html.py` or `captions.py`. Text changes then need no 3D re-render.

To open on real footage that turns into 3D, follow [from a real clip into 3D](references/real-to-3d.md).

Blender commands, scene script skeleton and render settings for Apple Silicon: [Blender recipe](references/blender.md). Three.js page notes: [Three.js recipe](references/threejs.md).

## Disk and machine care

- One heavy render at a time. `batch.py render` waits for a turn, checks the disk and handles the `BUSY` file ([batches](../faceless-studio/references/batch.md)).
- A 60-second 1080×1920 PNG sequence can exceed 5 GB. Check `S storage` first, encode shot by shot and clean `scratch/frames/` after verification.
- Never stop a render you did not start.

## Checks

Run `edit.py --check`, `verify.py seams` for popping or frozen frames, and `verify.py sheet` with the timeline so every cut is sampled. A still that looks 3D from an image generator is not evidence of render quality; only rendered frames are.
