# Educational explainer

**What it is.** Diagrams, labels and simple animation that make one idea clear.

**Skill that runs it.** `studio-motion-graphics`

**Tools.** render_html.py (SVG, Canvas), compose.py for an animatic

**Cost.** Free

**Rights.** Low. Everything is drawn for the episode.

**Watch out.** Accuracy of diagrams is the main risk. Keep geometry and units testable.

**Contract.** Read frame spans from `timeline.json`. Deliver picture that matches it frame for frame, then pass `edit.py --check` and `verify.py check` on the master.
