# Scoring loop

Use it to raise a cut that already works, when the owner sets a goal, or before an automatic post. It ranks what to fix. It does not replace the quality review and never marks an item as passed.

## Rules

- Whoever made the cut does not score it.
- Two reviewers score each cut on their own. The **lower** total counts.
- Every new cut gets two **fresh** reviewers who have not seen earlier scores. Do not tell them the goal, the last score or what changed.
- Fix the part with the most points to win back, and little else, so the next score shows whether it worked.
- Stop when a round gains less than 0.3, the goal is met or the round limit is reached. More rounds past that point mostly cost time. The limit is often the source footage or the idea.

## Run it

```sh
python3 "$T/score.py" plan EPISODE_DIR --maker NAME --goal 9 \
  [--part opening=30 --part clarity=20 ...] [--cap wrong-moment=6]
python3 "$T/verify.py" sheet EPISODE_DIR/cut.mp4 EPISODE_DIR/review-1 --count 14
python3 "$T/score.py" add EPISODE_DIR cut.mp4 --reviewer NAME --frames review-1 --scores scores-a.json
python3 "$T/score.py" show EPISODE_DIR
```

Weights add up to 100. Without `--part` the tool uses opening 25, clarity 20, picture 20, pace 20 and ending 15. Choose parts that fit the video. For a real clip that becomes 3D, for example: the exact moment 25, body match 25, transition 20, reveal 15, clarity 15.

`--cap` names a fault that no polish can make up for, with the highest total allowed when a reviewer reports it.

Each reviewer writes a file like this. Below 9, a part needs one concrete fix:

```json
{"parts": {"opening": {"score": 7, "why": "The break is off screen at 0:01", "frame": "frame-02.jpg", "fix": "Start 12 frames later"}},
 "faults": [], "summary": "One sentence"}
```

Use `studio-reviewer` twice in separate contexts, or one Claude reviewer and one from another model if the owner allows it. Give each only the brief, the frames and the parts.

## Reading the result

- The reviewers see still frames unless they say otherwise. Sound is not scored.
- Models score generously. If the owner gives their own score for a cut, note the gap in the episode notes and subtract it when you judge how close the next one is.
- With many episodes, fix a fault that several share first, then work on the weakest episode.
- Show the owner the best cut, its score and what holds it back. Say so plainly if the goal was not reached.
