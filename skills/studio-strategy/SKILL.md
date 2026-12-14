---
name: studio-strategy
description: Turn a chosen niche into a channel strategy with target audience, content gaps, unique positioning, repeatable content pillars, competitive differentiation and a starter backlog.
when_to_use: Use after a niche is chosen, when a channel lacks a clear promise or pillars, or when results suggest the positioning should change.
argument-hint: "[channel-slug]"
---

# Channel strategy

Needs an approved `niche` decision, or the owner's own niche. Read `profile.json`, `research/niches.md` and `research/channels.md`. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md).

Write `strategy/strategy.md`, one page, in this order. Ground each claim in a line from the research; mark anything else as a hypothesis to test.

1. **Viewer.** One specific person: what they already watch, what they are trying to understand or feel, when they watch.
2. **Gap.** Two or three questions or formats that the reference channels handle badly or not at all, with the links that show it.
3. **Promise.** One sentence a viewer could repeat: what they get every time.
4. **Positioning.** How this channel differs from the three closest references in subject angle, depth, tone and format. Differentiate on something the owner can sustain, not on effort alone.
5. **Pillars.** Three to five repeatable series. For each: the recurring question, a title pattern, why it can run for 50 episodes, production effort, and sources of truth for its facts.
6. **Will not do.** Topics, claims and styles ruled out, from the owner's limits and from risk.
7. **Success measures.** What to watch at 24 hours and 7 days per video and at 30 and 90 days per channel, taken from the owner's goal.
8. **Pilot question.** One episode question that shows the promise. Every creative direction in Stage 4 uses this same question.

Then seed the backlog with 15–30 ideas, each tied to a pillar and a reason:

```sh
S --root "$DATA" idea CHANNEL "Title" --pillar PILLAR --note "why now" --source URL
```

Update `profile.json` only with what the owner confirms: `audience`, `promise`, `positioning`, `pillars`, `series`.

Show the page. Ask for approval or changes and record `strategy` with `--file strategy/strategy.md`. Hand the pilot question to `studio-design`.
