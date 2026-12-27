# Real clip into 3D

**What it is.** Real footage that freezes at the key moment and turns into a matching 3D view of what happened inside.

**Skill that runs it.** `studio-3d`

**Tools.** ffmpeg, plus Blender or Three.js for the 3D shot. A pose tool helps but is optional.

**Cost.** Free with local tools. Matching the pose by eye takes most of the time.

**Rights.** High. The clip needs permission before editing, and so does any person who can be recognised. Record it with `clip.py`.

**Recipe.** Follow [from a real clip into 3D](../../../studio-3d/references/real-to-3d.md): clear the clip, confirm the exact frame, match the pose with `clip.py pose`, render the 3D shot, join them with `clip.py handoff`.

**Watch out.** Freezing on the reaction instead of the event, or modelling the wrong side.

**Contract.** Read frame spans from `timeline.json`. Deliver picture that matches it frame for frame, then pass `edit.py --check` and `verify.py check` on the master.
