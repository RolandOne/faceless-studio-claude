---
name: studio-release
description: Plan a faceless channel's launch and releases with a 30-day content calendar, publishing schedule, production workflow, backlog and measurement plan, prepare channel settings and a setup guide the owner follows, and keep a local ledger of exact-cut approvals and owner-reported receipts.
when_to_use: Use for launch planning, content calendars, publishing schedules, channel setup guidance, release metadata, recording an approval for an exact cut, or reconciling what the owner scheduled or published.
argument-hint: "[channel-slug]"
---

# Launch planning, setup and release ledger

Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `S` is `python3 "${CLAUDE_SKILL_DIR}/../faceless-studio/scripts/studio.py" --root "$DATA"`.

**This skill never uploads, schedules, posts or creates an account.** The owner performs every platform action. You prepare, guide and record. If the surrounding project forbids posting, that rule stands even when asked here; say so.

## Stage 7: launch plan

1. **Cadence.** From the owner's weekly hours and the measured pilot effort, propose a cadence they can sustain for three months. Fewer, reliable uploads beat a burst. Set `timezone`, `local_time` and `weekdays` in `profile.json` with the owner's choices.
2. **Calendar.**

```sh
S plan CHANNEL START_DAY --days 30
S assign CHANNEL DAY IDEA_NUMBER      # from: S backlog CHANNEL
S calendar CHANNEL
```

Alternate pillars, front-load the strongest ideas, and keep at least a week of finished episodes in reserve before the first release.

3. **Write `strategy/launch-plan.md`:** the calendar as a table, the weekly production workflow (who does what on which day, including the owner's review time), the backlog depth, a reserve rule, and the measurement system: which numbers are read at 24 hours and 7 days, where the owner finds them, and what result would trigger a change. Template: [launch plan](references/launch-plan.md).
4. Show it and record `calendar` with `--file strategy/launch-plan.md`. A planned slot is a target, not an obligation.

## Stage 8: channel setup guide

Write `brand/vN/setup-guide.md` for the owner to follow by hand: [setup guide outline](references/setup-guide.md). It lists each setting with the prepared value: name, handle options (unverified until the platform accepts one), description, avatar and banner files, links, default upload settings, audience and synthetic-media disclosures, and two-step verification. Check the platform's current help pages for the steps and note the date; interfaces change.

The owner creates the account, types every credential and confirms each step. Afterwards record only public identifiers in `profile.json` `platforms`, and record `setup` with the owner's confirmation. Never store a password, recovery code or token.

## Release ledger

When the owner wants a specific cut released:

1. Write `release.json` in the episode with per-destination `account_id`, `title`, `caption`, `visibility`, plus disclosures, audience and credits. Copy `quality-report.md` conclusions into `review.md`.
2. `S stage CHANNEL DAY EPISODE` binds the master, metadata, style, accounts and time into a fingerprint.
3. Show the owner the cut, the exact metadata, destinations, date and time with timezone, and any open quality items. Only after their yes: `S approve CHANNEL DAY FINGERPRINT "evidence"`.
4. Before the owner uploads, `S preflight CHANNEL DAY PLATFORM ACCOUNT_ID` confirms nothing changed since approval.
5. The owner uploads or schedules in the platform's own interface. When they give you the receipt or public URL, record it: `S record CHANNEL DAY PLATFORM scheduled|live EVIDENCE`. Never record a platform state you have not been shown.
6. `S withdraw CHANNEL DAY` blocks a cut locally at once. Removal from a platform is the owner's action; record `removed` when they confirm it. A replacement is a new episode version with a new approval.

Report planned, approved, owner-confirmed scheduled, live and unresolved items separately.
