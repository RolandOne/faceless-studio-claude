---
name: studio-produce
description: Produce or resume one private faceless video, vertical Short or landscape long-form, from brief to a playable reviewed MP4. Runs the episode pipeline of facts, script, voice, storyboard, assets, visuals, edit, sound, captions, thumbnail and quality review, calling the specialist skills at each step.
when_to_use: Use to make a pilot or an episode, resume a half-built one, or choose a production method for a specific video.
argument-hint: "[channel-slug] [episode-name or topic]"
---

# Episode production

Read the channel's `profile.json`, `STYLE.md` and the episode folder. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `T` is `${CLAUDE_SKILL_DIR}/../faceless-studio/scripts`, `S` is `python3 "$T/studio.py" --root "$DATA"`.

Start or resume:

```sh
S episode CHANNEL NAME --format short     # new version folder; or reuse the open one from: S status
```

Mark each stage with `S progress CHANNEL EPISODE STAGE active` when you begin and `done` when its output exists and is checked. The tool refuses production stages until the script and voice decisions are recorded. Resume at the first stage that is not `done`. Put a `BUSY` file in the episode while rendering and remove it after.

## Pipeline

| Stage | Output in the episode folder | Specialist |
| --- | --- | --- |
| brief | `brief.md`: viewer question, promise, format, length, "done when" lines each checkable in the finished cut | this skill |
| facts | `facts.md`: every claim with source, scope, date; checked by `studio-fact-checker` | `studio-script` |
| script | `script.txt`, three titles, description. **Owner approves → `script`** | `studio-script` |
| voice | auditions, chosen take, `words.json`. **Owner approves → `voice`** | `studio-voice` |
| storyboard | `shots.md` and `edit.json`: each beat anchored to a word or frame, with the visible change, plus [story cues](references/edit.md#story-cues) for the first clue and each answer | this skill, [edit reference](references/edit.md), [editing craft](references/editing-craft.md) |
| assets | files in `assets/`, each with a rights record | `studio-asset-sourcing` |
| visuals | rendered picture without captions | the method's skill, below |
| edit | assembled cut matching `timeline.json` frame for frame | [edit reference](references/edit.md) |
| sound | `mix.wav` at the channel's loudness target | `studio-sound-design` |
| captions | sidecar SRT and, if the style calls for it, burned-in captions | `studio-captions` |
| thumbnail | `cover.png` checked at small size | `studio-branding` checks |
| qa | `review-N/`, `qa.json`, `quality-report.md` | `studio-quality` |
| delivered | `master.mp4`. **Owner approves → `pilot`** or the episode | this skill |

## Choosing the method

Use the channel's approved method. If none is approved, compare two candidates on the same beat and ask. Each method has a card with tools, cost, rights and its render recipe: [methods index](references/methods/README.md). Run `python3 "$T/doctor.py"` and offer only what this machine can do.

- Motion graphics, 2D animation, data visualisation, SVG/HTML/Canvas, Remotion → `studio-motion-graphics`
- Blender or Three.js 3D → `studio-3d`
- Documentary, stock and licensed footage → `studio-documentary`
- Interview and podcast clips → `studio-clipping`
- Stills, AI-generated images or video, screen recordings, hybrids → the method card, with `compose.py` for assembly

A new method needs only a new card in `references/methods/`; nothing else changes. Every method must end at the same contract: a `master.mp4` that passes `edit.py --check` against `edit.json` and `verify.py check` against the channel targets.

## Order of work that saves time

1. Lock the voice before picture. The recording is the clock; never stretch it to fit visuals.
2. Build a cheap animatic first: stills or flat scenes on the real timing with `compose.py`. Fix pacing here. If the owner allows it, have Astra watch and listen to this draft, then apply the notes you agree with: [Astra timing](references/astra-timing.md).
3. Render the opening, the hardest transition and the payoff before the full render.
4. Render picture without captions, then add captions as a separate pass so a wording fix does not need a re-render.
5. Record actual time, disk use and any cost (`S cost ...`) in the episode notes.

## Deliver

Run `studio-quality`. Judge opening, pacing and payoff separately with the [editorial check](../faceless-studio/references/editorial.md#check-the-export). Show the owner the MP4 path, the contact sheet, the quality report with unchecked items named, the rights report, titles, description and cover. Ask for the decision and record `pilot` (or the episode kind) with `--episode EP --file master.mp4`. Approval of a cut does not authorise spending, account setup or publication. Release planning belongs to `studio-release`.
