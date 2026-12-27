# From a real clip into 3D

The video opens on real footage, freezes at the moment that matters and turns into a 3D view of what happened inside. It works for an injury, a machine failure or a structure giving way.

## 1. Rights first

Before editing, record the clip with `S asset` or `clip.py cut`. A clip found online is `unresolved` until the owner has permission, and it blocks delivery. If it cannot be cleared, open on a 3D recreation instead. If a person can be recognised, get their permission too.

## 2. Find the exact moment

Step through the clip frame by frame and write in `shots3d.json`:

- the time of the frame where it happens, not the reaction after it
- which side, joint or part, seen in the clip itself
- the person's build, clothing and colours, or the machine's exact model
- camera height, angle and direction of movement

Show that single frame to the owner and confirm the moment and the side before modelling. Freezing on the wrong moment or breaking the wrong leg cannot be fixed later with polish.

## 3. Match the pose

Set the 3D camera first, then the body or machine, then the light. Use joint positions from a pose tool if one is installed. Render one still and compare:

```sh
python3 "$T/clip.py" pose real.mp4 match.png scratch/pose-1.png --at 2.47
```

Open the picture. In the middle panel the joints, horizon and outline should lie on top of each other. Repeat until they do.

## 4. Join them

The 3D shot starts in the matched pose, inside a copy of the real setting, and moves to the clean 3D view with one slow camera move.

```sh
python3 "$T/clip.py" handoff real.mp4 shot3d.mp4 opening.mp4 --in 0.4 --at 2.47 --hold 0.3 --blend 0.5 \
  --width W --height H --fps 30 --rights owned --evidence WHERE
```

Aim for the event within three seconds and the whole opening within about six. Start the 3D camera moving before the dissolve ends, so it does not stop dead. The joined clip has no sound: add it in the mix.

## 5. Check

- Step through the freeze and the dissolve frame by frame. Look for a jump in size, a second face or limb, and a flash.
- Use only filmed frames of real people. No invented in-between frames and no retouching of a person.
- Anatomy and engineering details need a source in `facts.md`, and an expert if the claim is medical.
- Finish one opening and score it with the [scoring loop](../../studio-quality/references/scoring.md) before making a batch.
