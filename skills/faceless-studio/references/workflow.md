# Channel workflow

Nine stages from a blank profile to a running channel. Each ends with a deliverable in the channel folder and one recorded owner decision. `gate` must pass before the next stage starts, unless the owner delegated that decision or chose a different order.

| # | Stage | Skill | Deliverables (in the channel folder) | Decision kind |
| --- | --- | --- | --- | --- |
| 1 | Discovery | faceless-studio | `research/interview.md`, first `profile.json` fields | `discovery` |
| 2 | Niche research | studio-research | `research/niches.md`, `research/channels.md` | `niche` |
| 3 | Strategy | studio-strategy | `strategy/strategy.md`, backlog seeds | `strategy` |
| 4 | Creative direction | studio-design | `design/vN/<direction>/` mockups, `design/vN/comparison.md` | `direction` |
| 5 | Brand | studio-branding | `brand/vN/` kit, `brand/vN/guidelines.md`, crop previews, `STYLE.md` | `brand` |
| 6 | Pilot | studio-produce | `episodes/<name>-vN/master.mp4`, `quality-report.md` | `script`, `voice`, `pilot` |
| 7 | Launch plan | studio-release | `calendar.json` slots, `backlog.json`, `strategy/launch-plan.md` | `calendar` |
| 8 | Channel setup | studio-release | `brand/vN/setup-guide.md` followed by the owner | `setup` |
| 9 | Ongoing | studio-trends, studio-review | `research/trends-DATE.md`, `analytics/report-DATE.md` | per experiment |

## What each milestone must show the owner

- **Niche.** The compared niches with links that open, what was observed versus inferred, and your recommendation with its weakest point.
- **Strategy.** One page: who it is for, the gap, the promise, three to five pillars, what the channel will not do.
- **Direction.** Actual images or rendered frames for at least two directions on the same pilot question, with method, effort, cost and risk for each.
- **Brand.** The kit at real sizes: avatar at 32 px in a circle, banner in the mobile crop, a thumbnail at phone-list size.
- **Script and voice.** The exact script file and a playable audition of the hardest lines.
- **Pilot.** The MP4, the contact sheet, the quality report with every unchecked item named, the rights ledger and the measured cost and time.
- **Calendar.** Thirty days of slots with a topic each, the weekly workload and how results will be measured.

## Gates the tools enforce

- `progress CHANNEL EPISODE STAGE active|done` refuses production stages until `script` and `voice` are approved for that episode and the approved files are unchanged. A silent video records its timed visual plan as the `voice` decision.
- `progress ... delivered done` also needs the quality stage done, a `quality-report.md`, a clean rights ledger and `master.mp4`.
- `stage` and `approve` bind a release to the exact master, metadata, style, accounts and time. `preflight` fails if any of them changed.
- `cost` refuses paid spending without an approved limit.

## Revisions

A `revise` or `reject` answer is also recorded. Fix the earliest stage that caused the problem, keep the previous version, and show the new one. A changed script after approval needs a new `script` decision; a new cut needs a new episode version (`episode CHANNEL NAME` again gives `-v2`).
