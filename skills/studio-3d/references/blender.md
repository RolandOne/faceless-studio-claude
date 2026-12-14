# Blender recipe

Checked with Blender 4.4 in background mode on Apple Silicon. Versions differ: read enum values from the running Blender rather than trusting names from memory, and check `blender --version` first.

## Run headless

```sh
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"     # or: blender on PATH
"$BLENDER" --background --factory-startup --python scene.py -- --shots shots3d.json --out scratch/frames --draft
```

`--factory-startup` ignores the user's preferences and add-ons, so the render is repeatable. Arguments after `--` go to the script.

## Script skeleton

```python
import bpy, json, sys, math
args = sys.argv[sys.argv.index("--") + 1:]
shots = json.load(open(args[args.index("--shots") + 1]))
out = args[args.index("--out") + 1]
draft = "--draft" in args

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = shots["width"], shots["height"]
scene.render.resolution_percentage = 50 if draft else 100
scene.render.fps = shots["fps"]
scene.frame_step = 3 if draft else 1

# Engine names changed between versions. Pick from what this build offers.
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
scene.render.engine = next(e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES") if e in engines)

# build objects, materials, lights and camera here from shots[...]
# animate by inserting keyframes at each shot's frame span

scene.render.image_settings.file_format = "PNG"
for shot in shots["shots"]:
    scene.frame_start, scene.frame_end = shot["at"], shot["at"] + shot["frames"] - 1
    scene.render.filepath = f"{out}/{shot['id']}/f"
    bpy.ops.render.render(animation=True)
```

Frame files are named `f0001.png` and so on, which the cleanup tool recognises.

## Settings that matter on Apple Silicon

- EEVEE renders on the GPU through Metal and is usually fast enough for stylised explainers.
- Cycles: enable the Metal device in a script, keep samples low with denoising for drafts, and expect minutes per frame at full quality.
- Motion blur and volumetrics multiply render time. Add them last.

## Encode a shot

```sh
ffmpeg -nostdin -n -framerate 30 -start_number 1 -i scratch/frames/shot1/f%04d.png \
  -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart shot1.mp4
```

For a draft rendered every third frame use `-framerate 10` and scale up, for timing checks only.

## Common faults

| Symptom | Cause |
| --- | --- |
| Black frames | No light or no camera in the scene |
| Object pops between frames | Keyframe interpolation set to constant, or a modifier evaluated differently per frame |
| Clipped geometry | Camera clip start or end too tight |
| Flicker in shadows | Too few samples or soft-shadow settings |
| Different result on re-render | Random seed animated or not fixed |

## Materials and colour

Set colours on shader node inputs; look nodes up by type, not by their display name. Use the channel palette from `STYLE.md` and a fixed view transform so colours match the 2D elements.
