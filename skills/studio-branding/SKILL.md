---
name: studio-branding
description: Develop a faceless channel's brand with name and handle candidates, logo and banner, description and positioning line, typography, colour palette and reusable guidelines, then check every asset at real device crops and small sizes.
when_to_use: Use for channel naming, handle ideas, logo, avatar, banner, channel description, brand guidelines, or checking brand assets for legibility on phone, tablet, desktop and TV.
argument-hint: "[channel-slug]"
---

# Brand development

Read `profile.json`, `strategy/strategy.md` and the chosen direction in `design/`. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). Work in `brand/vN/`. The owner may do branding before or after the pilot.

## Names and handles

1. Offer 8–12 names in distinct styles (descriptive, evocative, coined, question-led) with a one-line reason each. Short, sayable, easy to spell after hearing it once.
2. For the owner's shortlist, search for existing channels, trademarks and domains with the same or confusable names and link what you find. You cannot confirm a handle is free; only the platform can, when the owner types it. Mark every handle **proposed, unverified**.
3. Give two or three handle variants per name.

## Identity kit

- **Logo and avatar.** A simple mark that survives a 32 px circle. Build it as SVG or HTML and capture with `render_html.py still` at 800×800 or larger, or use an authorised image tool and redraw the lettering yourself.
- **Banner.** 2560×1440 with name and tagline inside the centre 1546×423 area.
- **Palette.** Four to six colours with hex values and their jobs (background, text, accent, warning). Check text contrast.
- **Typography.** A display and a text face with licence notes that allow video use. Sizes for captions, titles and thumbnails.
- **Words.** Positioning line, channel description in two lengths, and three tone rules with a do and a don't.
- **Thumbnail or cover system.** Layout rules and one worked example.

Once the logo is approved, a short [logo reveal](references/logo-reveal.md) with an original sound is optional.

## Device checks

```sh
T="${CLAUDE_SKILL_DIR}/../faceless-studio/scripts"
python3 "$T/brand.py" banner brand/v1/banner.png brand/v1/check-banner
python3 "$T/brand.py" avatar brand/v1/avatar.png brand/v1/check-avatar
python3 "$T/brand.py" thumbnail brand/v1/thumb-example.png brand/v1/check-thumb
```

Open every preview. The name must read in the mobile banner crop, the mark at 32 px, the thumbnail text at phone-list size. Fix and re-run into a new folder until they do. Do not record approval on unchecked assets.

## Guidelines and decision

Write `brand/vN/guidelines.md`: the kit with file names, colour and type rules, spacing, logo misuse examples, caption style, voice tone, and what never appears. Show the kit at real sizes with the check previews. Record `brand` with `--file brand/vN/guidelines.md`. Put confirmed values in `profile.json` `brand`. Creating the actual channel is Stage 8 in `studio-release`, done by the owner.
