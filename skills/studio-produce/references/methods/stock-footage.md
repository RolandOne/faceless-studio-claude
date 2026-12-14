# Stock and licensed footage

**What it is.** Narration over licensed or free-to-use clips.

**Skill that runs it.** `studio-asset-sourcing`

**Tools.** compose.py, clip.py for trims

**Cost.** Free libraries exist; paid libraries need approval

**Rights.** Medium. Keep each licence and its limits.

**Watch out.** Generic footage reads as filler. Use only clips that show the thing being said.

**Contract.** Read frame spans from `timeline.json`. Deliver picture that matches it frame for frame, then pass `edit.py --check` and `verify.py check` on the master.
