---
name: studio-documentary
description: Plan and assemble cinematic faceless documentaries and factual long-form or short videos from sourced evidence, licensed or public-domain footage and images, maps, titles and narration, with every claim and asset traceable.
when_to_use: Use for documentary-style videos, history, science or true-story episodes built from archive and stock material, or any video where evidence and licensing drive the edit.
argument-hint: "[channel-slug] [episode]"
---

# Documentary production

Read the channel's `STYLE.md`, the episode `brief.md` and `facts.md`. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `T` is `${CLAUDE_SKILL_DIR}/../faceless-studio/scripts`. Script and facts come from `studio-script`; assets and rights from `studio-asset-sourcing`.

## 1. Evidence map

Before sourcing a single image, write `evidence.md`: for each script beat, the claim, its row in `facts.md`, and what the viewer should see.

| Beat | Claim | What is shown | Kind |
| --- | --- | --- | --- |

Kind is one of: **observation** (the real thing, photographed or filmed), **record** (document, map, data), **reconstruction** (drawn or modelled, labelled as such) or **illustration** (mood, clearly not evidence). Prefer observation when the claim is about what was seen. Never present a reconstruction or generated image as a real photograph.

## 2. Structure

- Short: one question, three to five beats, the payoff shown.
- Long-form: a cold open with the central question, then chapters, each with its own evidence and a turn. Get the chapter outline approved with the script.
- Give dates, places and names on screen when first mentioned.

## 3. Source and clear

Every image and clip goes through the rights ledger before it enters the edit. Archive and museum collections, government media libraries and CC-licensed repositories are the free starting points; check each item's own licence. Paid archive needs a spending approval. Keep a comparison honest: same scale, same orientation, same starting conditions.

## 4. Assemble

- **Stills** with slow moves: `compose.py` with `motion` per shot. Move toward the detail the narration names. Avoid a constant zoom on every shot.
- **Footage**: trim with `clip.py cut` (records the source range) and place as `clip` shots.
- **Maps, timelines, titles, lower thirds, source labels**: HTML or SVG pages rendered with `render_html.py`, in the channel's type and palette.
- Plan in `edit.json` with cues on words, compile `timeline.json`, assemble, then check with `edit.py --check`.

Shot patterns, pacing and on-screen sourcing: [documentary craft](references/craft.md).

## 5. Sound

Narration first. A low bed that leaves room for speech, and effects only for things visibly happening. Hand to `studio-sound-design`.

## 6. Integrity checks before quality review

- Each beat's picture matches its row in `evidence.md`.
- Reconstructions and generated images carry a visible label where a viewer could mistake them.
- No expert appears to endorse the video unless they did.
- Quotes are exact and in context.
- Credits are complete in `credits.md`.

Then run `studio-quality`.
