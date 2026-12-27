# Workspace layout

The workspace is private runtime data. It never lives inside the skill repository or any other repository.

```text
$DATA/
  .studio-root                 marks a Faceless Studio workspace
  <channel>/                   one folder per channel, mode 0700
    profile.json               the owner's answers; unknowns are null
    STYLE.md                   the approved style brief, versioned by style_version
    decisions.json             every owner decision, bound to file hashes
    calendar.json              slots, release packages, receipts, metrics
    pilot.json                 a pilot's idea and ordered episodes, if any
    auto.json                  full-auto approvals, if the owner gave any
    backlog.json               ideas with pillar and source
    costs.json                 actual spending against approved limits
    research/                  interview.md, niches.md, channels.md, trends-DATE.md
    strategy/                  strategy.md, launch-plan.md
    design/vN/<direction>/     mockups, keyframes, prompt records, comparison.md
    brand/vN/                  kit files, guidelines.md, crop previews, setup-guide.md
    analytics/                 report-DATE.md
    episodes/<name>-vN/        one folder per episode version
      state.json               stage tracker and history
      brief.md facts.md script.txt shots.md
      assets/                  every sourced or generated asset in the cut
      assets.json              rights record per asset, with hash
      words.json edit.json timeline.json captions.srt
      voice/                   auditions, takes with their records, checks and the chosen take
      upload/                  smaller copy for an upload page, tied to the master
      scores.json              reviewers' scores per cut
      review-N/                frames, contact sheet, frames.json
      astra/                     timing notes from Astra, one report per review
      qa.json quality-report.md
      master.mp4 cover.png release.json review.md
      scratch/                 temporary frames and drafts, safe to clean
      BUSY KEEP_BUILD          marker files
```

## Ownership

- The ledgers (`decisions.json`, `calendar.json`, `costs.json`, `assets.json`, `qa.json`, `clips.json`, `state.json`, `scores.json`, `auto.json`, `arena.json`) are written only by the tools. Do not edit them by hand. The plugin's guard hook blocks direct edits.
- Everything else in a channel is working material you may write.
- Nothing is shared between channels. A cross-channel report reads each channel separately.

## Versions

- A new cut is a new episode version. Earlier versions stay.
- A new style is a new `style_version` and a copy of the old `STYLE.md` kept as `STYLE.vN.md`.
- A new design or brand round is a new `vN` folder.
- Tools refuse to overwrite an output file. Choose a new name.
