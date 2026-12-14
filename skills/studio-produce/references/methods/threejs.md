# Three.js

**What it is.** Real-time 3D drawn in the browser and captured frame by frame.

**Skill that runs it.** `studio-3d`

**Tools.** render_html.py with a local three.js file

**Cost.** Free

**Rights.** Low. Keep the three.js licence file with the vendored copy.

**Watch out.** Faster than Blender, less photoreal. Software rendering is slow for heavy scenes.

**Contract.** Read frame spans from `timeline.json`. Deliver picture that matches it frame for frame, then pass `edit.py --check` and `verify.py check` on the master.
