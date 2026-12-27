---
name: studio-trends
description: Monitor current trends for one channel's niche. Finds rising topics, formats and viewer questions with dated links, filters them against the channel's strategy and adds the fitting ones to the backlog.
when_to_use: Use for a weekly or on-demand trend check, when the backlog runs low, or before planning the next calendar month.
argument-hint: "[channel-slug] [topic window]"
---

# Trend monitoring

Read the channel's `strategy/strategy.md`, `backlog.json` and the latest `research/trends-*.md`. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). Trends belong to one channel; never apply one channel's findings to another.

1. **Scan.** Use the `studio-researcher` subagent to check, for this niche only: recent uploads on the reference channels that outperformed that channel's usual views at a similar age, new channels gaining quickly, search suggestions, and current events with a clear tie to a pillar. Each finding needs a URL and the date observed.
2. **Classify.** Label each finding as a topic, a format or a viewer question. Note how old it is and whether it is a spike or a slow rise.
3. **Filter** against the strategy. Keep a finding only if it fits a pillar and the promise, the facts can be sourced, the owner's limits allow it, and the channel can add an original angle. A trend the channel cannot explain better than what exists is noise.
4. **Time it.** Say how soon the idea must ship to matter and whether the production method can meet that.
5. **Write** `research/trends-DATE.md`: kept findings with evidence, rejected findings with the reason, and a short note on what changed since the last scan.
6. **Add** the kept ideas to the backlog with their source link:

```sh
S --root "$DATA" idea CHANNEL "Title" --pillar PILLAR --note "trend: why now, ship by DATE" --source URL
```

To choose between many possible channels or series, make short test clips and rank them in a [topic arena](references/arena.md).

Report the three strongest ideas and what you would drop from the calendar to make room. Changing the calendar is the owner's decision. A recurring check is set up only when the owner asks for one, with an end date; installing this skill starts nothing in the background.
