---
name: studio-quality
description: Review a rendered faceless video against its brief across hook, retention, script, accuracy, originality, visuals, animation, composition, narration, mix, caption timing, mobile readability, brand, rights and export quality, using measured checks, inspected frames and an independent reviewer, then list actionable fixes.
when_to_use: Use to quality-check a rendered MP4, verify a render before showing the owner, run technical export checks, make a contact sheet, review a pilot, or re-check a cut after fixes.
argument-hint: "[channel-slug] [episode]"
---

# Quality review

Read the episode's `brief.md`, `facts.md`, `script.txt`, `shots.md` and the channel's `STYLE.md`. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `T` is `${CLAUDE_SKILL_DIR}/../faceless-studio/scripts`. `EP` is the episode folder path.

**The one rule:** nothing is a pass until someone looked at it or listened to it. File measurements set only the `export` item. Everything else starts as `unchecked` and stays that way until evidence is recorded. The tool enforces this.

## 1. Measure the file

Take targets from `profile.json` `targets` and the brief.

```sh
python3 "$T/verify.py" qa init "$EP" master.mp4 --preset short --fps 30 --min-seconds 30 --max-seconds 60 --lufs -14 --peak -1
python3 "$T/edit.py" "$EP/edit.json" --check master.mp4
python3 "$T/verify.py" seams "$EP/master.mp4"
```

`qa init` runs the export checks (streams, size, frame rate, duration, black stretches, long freezes, silence, loudness, true peak, fast start) and writes `qa.json` and `quality-report.md`. Exit code 1 means a measured failure, 3 means incomplete. `seams` compares every frame with its neighbours and fails on single-frame flashes.

## 2. Make the review material

```sh
python3 "$T/verify.py" sheet "$EP/master.mp4" "$EP/review-1" --count 12 --timeline "$EP/timeline.json" --safe TOP BOTTOM LEFT RIGHT
python3 "$T/audio.py" picture "$EP/master.mp4" "$EP/review-1-audio.png"
```

This samples the whole cut plus a frame either side of every cut, draws the safe area, and writes `frames.json` with each frame's time.

## 3. Independent review

Hand the review to the `studio-reviewer` subagent (named `faceless-studio:studio-reviewer` when installed as a plugin). Give it the episode path and nothing about what you intended; it reads the brief and looks at the frames itself. For a second opinion on clarity, give `studio-blind-viewer` only the frames and ask it to retell the video. Compare its retelling with the brief's promise. If subagents are unavailable, do the review yourself in a fresh pass: open every frame file, do not rely on memory of the build.

Criteria, what counts as evidence for each, and the questions to ask: [criteria](references/criteria.md).

## 4. Record what was seen

```sh
python3 "$T/verify.py" qa judge "$EP" composition pass --reviewer studio-reviewer \
  --evidence "Subject centred, labels inside safe box in all 14 frames" --frame review-1/frame-03.jpg --frame review-1/frame-09.jpg
python3 "$T/verify.py" qa judge "$EP" caption-timing fix --evidence "frame-07 at 21.4 s shows 'lakes' while words.json has 'freeze'" \
  --frame review-1/frame-07.jpg --fix "captions: rebuild words.json from the final mix, burn again"
```

- Visual items need at least one `--frame` from a sheet made from this exact master.
- `narration` and `audio-mix` need `--heard-by owner`, or `--heard-by transcript --transcript FILE` with a fresh transcript of the mix, or `--heard-by astra --review astra/final-1.json` with [Astra's review](../studio-produce/references/astra-timing.md) of this exact master. Measurements and the waveform picture support the judgement but cannot replace it. If none is available, leave them `unchecked` and ask the owner to listen.
- `rights` passes only when the asset ledger is clean.
- Every `fix` names the stage to redo and the change.

## 5. Fix and repeat

Repair the earliest stage at fault, keep the previous cut, render a new master, then run `qa init` again. A new master resets every item: old evidence does not carry over. Re-check at least every item the fix could have touched and say which checks you repeated.

To raise a good cut further, or before an automatic post, run the [scoring loop](references/scoring.md): two fresh reviewers, the lower score counts, fix the weakest part, stop when a round adds little.

## 6. Report

```sh
python3 "$T/verify.py" qa show "$EP"
```

Give the owner the verdict (`pass`, `fix` or `incomplete`), the path to `quality-report.md`, the contact sheet, and a plain list of what is still unchecked and why. Then mark the stage: `S progress CHANNEL EPISODE qa done`. Do not mark it done while a `fix` is open.
