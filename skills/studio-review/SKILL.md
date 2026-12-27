---
name: studio-review
description: Run a faceless channel after launch with performance analysis at matched ages, per-pillar comparisons, controlled one-change experiments, a feedback loop into the backlog and calendar, production bottleneck review and safe storage cleanup that protects masters and active builds.
when_to_use: Use for weekly or monthly channel reviews, analytics, deciding what to make next from results, designing an experiment, portfolio status across channels, or freeing disk space safely.
argument-hint: "[channel-slug or all]"
---

# Ongoing management

Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `S` is `python3 "${CLAUDE_SKILL_DIR}/../faceless-studio/scripts/studio.py" --root "$DATA"`. Review each channel on its own data; never apply one channel's lesson to another without saying it is a hypothesis.

## Performance

1. **Collect.** The owner reads the numbers in the platform's analytics and gives them to you, or you read an export file they provide. Record each at a fixed age so episodes are comparable:

```sh
S metric CHANNEL DAY PLATFORM 24 VIEWS --viewed PCT
S metric CHANNEL DAY PLATFORM 168 VIEWS --viewed PCT --subs N --saves N --shares N
S report CHANNEL
S pilot CHANNEL                      # a ten-video pilot: medians at 24 hours and seven days
```

For many readings, write a CSV with `day,platform,hours,views` and any of `viewed,subs,saves,shares`, then run `S metrics CHANNEL FILE`. Use the same file format for every channel. Only a post recorded as `live` accepts metrics. Leave unknown fields out; do not estimate them. Saves, shares and subscribers are also shown per 1,000 views.

2. **Compare like with like.** Same platform, same format, same age. `report` gives the median per group and each episode's ratio to it. Shorts and long-form are never mixed.
3. **Read it carefully.** With fewer than about ten episodes in a group, treat every pattern as a lead. Views do not explain cause. Match the first drop in the audience to the moment of the first clue or the answer. Look for what the strongest and weakest episodes differ in: opening line, first frame, topic, length, pillar.
4. **Write `analytics/report-DATE.md`:** the table, three observations with the episodes that show them, what cannot be concluded yet, and one proposed change. Method and report template: [analytics](references/analytics.md).

## Experiments

One change at a time, stated before release: the hypothesis, the single variable, the episodes it applies to, the measure, the age at which it is read and what result would count. Record the owner's go-ahead as a decision of kind `experiment`. Keep the channel identity stable; a new look needs a new pilot and approval through `studio-design`.

## Feed the plan

Size the week from measured effort with the [weekly planning guide](../faceless-studio/references/editorial.md#plan-a-week-and-learn).

Turn findings into backlog ideas (`S idea`), retire pillars that stay below median, and propose calendar changes. The owner decides. Run `studio-trends` when the backlog drops under three weeks of releases.

## Production review

From `S status` and episode histories: where episodes wait longest (usually an owner decision or a render), how actual hours compare with the plan, total cost against budget from `costs.json`. Propose one fix to the workflow.

## Portfolio

For several channels, report each separately, then shared limits only: render time, disk space and the owner's review hours. Prioritise the oldest blocked decision.

## Storage

```sh
S storage [CHANNEL]                 # read-only sizes
S cleanup CHANNEL DAY               # preview what would be removed
S cleanup CHANNEL DAY --apply       # only with the owner's cleanup approval
```

Cleanup removes only recognised generated frames and numbered pre-fix copies inside an approved episode's `scratch/` folder, never masters, sources, voices, reviews or ledgers. It refuses when a `BUSY` or `KEEP_BUILD` file exists or when anything changed after staging. Preview first, ask, record a `cleanup` decision, then apply. Report free space before and after. Never delete anything outside the workspace, and never free space by removing unapproved work.
