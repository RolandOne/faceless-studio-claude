---
name: studio-research
description: Research real faceless channels, audiences and niches with live links. Compares 5–10 niches on demand, competition, growth, monetization, production difficulty and sustainability, and profiles reference channels before a look is chosen.
when_to_use: Use for niche discovery, competitor and reference channel analysis, market evidence for a new channel, or an editorial refresh of an existing one.
argument-hint: "[channel-slug] [niche or question]"
---

# Niche and channel research

Read the channel's `profile.json` and `research/interview.md`. Tools and rules are in the `faceless-studio` skill: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). Do not infer a market from the owner's country or language.

## Method

1. **Frame the search** from the interview: interests, audience, format, time, budget, limits. If the owner has no niche, search widely across categories that fit their time and budget.
2. **Gather evidence.** Delegate the web work to the `studio-researcher` subagent, one request per niche or per batch of channels, so pages stay out of this conversation. Without a subagent or web access, do the search yourself, or deliver a research plan with every entry labelled unverified.
3. **Verify links.** Open every channel and video URL you intend to show. Drop any that fail. Never present a remembered channel as current.
4. **Separate what you saw from what you infer.** Public counts and dates are observations. Retention, revenue and cause are not visible; say so.

## Deliverables

`research/channels.md`: for each of 5–8 comparable channels per niche, including small specialists: URL, observation date, subscriber count, upload cadence, three recent and three top videos with URL, date, views and length, hook, visual method, voice, caption treatment, and recurring viewer questions from comments.

`research/niches.md`: a comparison of 5–10 niches when the evidence supports that many. Shorten the list rather than pad it. Score each 1–5 with the evidence beside the score. Scoring guide: [niche scoring](references/niche-scoring.md).

| Niche | Demand | Competition | Growth | Monetization | Production difficulty | Sustainability | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |

For each niche add: who watches, the underserved question, why this owner could sustain it, likely monthly cost and hours, rights or accuracy risks, and three example video ideas. End with a recommendation and its weakest point.

For an open choice, also compare why viewers would return, three future episodes and the likeliest reason the series stalls: [series comparison](../faceless-studio/references/editorial.md#choose-a-series).

## Decision

Show the comparison. Ask which niche to take forward, or whether to research further. Record the answer as `niche` with `--file research/niches.md`, then hand the chosen niche to `studio-strategy`. For an established channel, start from its own results and never change an approved identity because of one competitor.
