---
name: studio-asset-sourcing
description: Find, create and clear the images, footage, music, sound effects, fonts and data a faceless video needs, and keep a rights ledger with licence evidence and attribution for every asset in the cut.
when_to_use: Use to source stock or archive footage, public-domain or Creative Commons media, AI-generated images or video, music and fonts, to check whether an asset may be used, or to fix a rights ledger that blocks delivery.
argument-hint: "[channel-slug] [episode]"
---

# Assets and rights

Read the episode's `shots.md` and the channel's `STYLE.md`. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). Every file used in a cut lives in the episode's `assets/` folder and has a rights record.

## Order of preference

1. **Make it.** Diagrams, shapes, type and synthesised sound made for the episode are `original` and need no clearance. `audio.py bed` makes an original music bed.
2. **Owner's own material.** Recordings, photos and footage they shot: `owned`.
3. **Public domain and CC0.** Check the item's own page, not the site's general claim: `public-domain`.
4. **Attribution licences** such as CC BY: `licensed`, with the exact credit line. Avoid non-commercial and no-derivatives licences for a monetised channel.
5. **Free stock libraries** under their own licence: `licensed`, with the licence URL and date.
6. **Paid stock or AI generation.** Ask first, record a spending limit, keep the receipt or generation record: `licensed` or `original` as the terms state.
7. **Permission from a person**: `permitted`, with where the permission is recorded.

Details per source type and what to capture: [licences](references/licences.md).

## For each asset

1. Open the source page and read the licence that applies to that item. Note territory, term, editing and monetization limits.
2. Save the file into `assets/` with a descriptive name. Downloading a file is the owner's call: state the file, source and size and ask, unless they already delegated asset downloads for this channel.
3. Record it:

```sh
S --root "$DATA" asset CHANNEL EPISODE assets/glacier.jpg --rights public-domain \
  --source "https://..." --creator "Name" --license "Public domain (US Gov work)" \
  --evidence "licence statement on source page, read DATE" --attribution "Photo: Name / Agency"
```

4. If you cannot settle the rights, record `--rights unresolved` and keep it out of the cut. Unresolved assets block delivery.

## Rules that prevent trouble

- No footage or music ripped from other videos. No logos, characters or game footage without a licence.
- A real person's face or voice needs their permission or a licence that covers it.
- AI-generated media: use only a tool the owner authorised, check its commercial terms, never depict a real person, and note it for the platform's synthetic-media disclosure.
- Fonts are assets. Record their licence too.
- Screen recordings: the owner records them. Check every frame for private data before use.

## Before delivery

```sh
S --root "$DATA" assets CHANNEL EPISODE
```

The report must show `ok: true`: nothing missing a record, nothing unresolved, nothing changed since it was recorded. Write the credits block for the description from the `attribution` fields.
