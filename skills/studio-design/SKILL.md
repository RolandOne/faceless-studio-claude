---
name: studio-design
description: Explore creative directions for a faceless channel. Compares production methods, builds original visual mockups of video frames, thumbnails and channel identity with the tools available, explains cost and trade-offs, and records the owner's chosen direction as a versioned style.
when_to_use: Use when choosing or changing a channel's look, comparing 2D, 3D, documentary, motion graphics or hybrid approaches, or making mockups before a pilot.
argument-hint: "[channel-slug]"
---

# Creative direction

Read `profile.json`, `strategy/strategy.md` and the pilot question. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). Keep an approved style in force until the owner accepts a replacement. Never assume a method: the owner may want something not on any list.

## 1. Listen first

Ask the owner to describe the feeling, references they like and dislike, and hard constraints. If they already have a direction, build that. If they give a reference video as a file, measure it with `python3 "${CLAUDE_SKILL_DIR}/../faceless-studio/scripts/reference.py" VIDEO design/ref-NAME --source LINK`, open every frame and finish its style report before pitching. For a link only, watch it in the browser or ask for the file; the tools do not download. Learn the technique, never copy the look. Otherwise propose two to four directions that differ in method, not only in colour. When the positioning is open, also compare curiosity, tension and mastery for the same question: [editorial guide](../faceless-studio/references/editorial.md#choose-a-series).

## 2. Check what this machine can make

Run `python3 "${CLAUDE_SKILL_DIR}/../faceless-studio/scripts/doctor.py"`. Offer only directions you can actually mock up and later produce, or state what is missing. Method cards with effort, cost and rights: [production methods](../studio-produce/references/methods/README.md).

## 3. Make real mockups

For each direction, in `design/vN/<direction>/`, using the same pilot question:

- Three keyframes in the chosen aspect ratio: opening, explanation, payoff.
- One thumbnail or cover and a six-item grid to show consistency across episodes.
- A channel page mock with avatar and banner placeholders. No invented view counts.
- `notes.md`: method, tools, palette, type, motion rules, sound, what repeats every episode, what is banned, and how each image was made.

Ways to make them, in order of preference. Details and a starter page: [mockups](references/mockups.md).

1. **Rendered locally**: write an HTML/SVG/Canvas page and capture it with `render_html.py still`, or render a Blender or Three.js frame. This shows what production will really look like.
2. **An image generation tool the owner has authorised** in this session. Record the prompt and tool. Ask before any tool that costs money.
3. **Prompt-only**: if neither is possible, say so in the first line and label the pitch as prompt-only. Do not describe images as if they exist.

A generated still that looks 3D proves nothing about real render quality or speed; say so.

## 4. Compare

Open every mockup yourself before showing it. Write `design/vN/comparison.md`:

| Direction | Method | Clarity at phone size | Originality | Hours per episode | Cost per episode | Rights risk | Render time here | Main weakness |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

Show the boards together and ask which direction to pilot. Record `direction` with `--file design/vN/comparison.md` and the chosen option text.

## 5. Save the style

After the pilot is approved, write the channel's `STYLE.md` from the chosen direction: palette with hex values, fonts with licences, layout and safe areas, motion vocabulary, caption style, sound, the signature element, banned motifs, export targets and the render recipe. Keep the previous file as `STYLE.vN.md`, set `style_version`, `route`, `look`, `voice`, `pacing` and `targets` in `profile.json`. Pilot approval never grants publication.
