---
name: studio-release
description: Plan a faceless channel's launch and releases with a 30-day content calendar, publishing schedule, production workflow, backlog and measurement plan, prepare channel settings and a setup guide the owner follows, keep a ledger of exact-cut approvals and receipts, and upload or schedule the cuts the owner approved for it.
when_to_use: Use for launch planning, content calendars, publishing schedules, channel setup guidance, release metadata, recording an approval for an exact cut, uploading or scheduling an approved cut, or reconciling what the owner scheduled or published.
argument-hint: "[channel-slug]"
---

# Launch planning, setup and release ledger

Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `S` is `python3 "${CLAUDE_SKILL_DIR}/../faceless-studio/scripts/studio.py" --root "$DATA"`.

**The owner decides every release.** You may upload or schedule only a cut they approved for studio upload. They create accounts and type every credential. If the surrounding project forbids posting, that rule stands even when asked here; say so.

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
3. Show the owner the cut, the exact metadata, destinations, date and time with timezone, and any open quality items. Ask for the release and who uploads. Only after their yes: `S approve CHANNEL DAY FINGERPRINT "evidence"`, adding `--upload studio` only if they said you may upload it. One answer can cover a batch when every item was listed.
4. **Owner uploads:** run `S preflight CHANNEL DAY PLATFORM ACCOUNT_ID` first. When they give you the receipt or public URL, record it as below.
5. **Studio uploads:** follow the [upload steps](references/upload.md).
6. `S record CHANNEL DAY PLATFORM scheduled|live EVIDENCE` only for a state you were shown or saw in the platform's library.
7. `S withdraw CHANNEL DAY` blocks a cut locally at once. It does not touch the platform. Cancel or remove a post there only with the owner's yes for that post, check that it is gone, then record `removed`. A replacement is a new episode version with a new approval.

For still posts made from an episode, see [image posts](references/image-posts.md). To let the studio run one channel until an end date, see [full-auto mode](../faceless-studio/references/full-auto.md).

Report planned, approved, confirmed scheduled, live and unresolved items separately.
