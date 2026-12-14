# Launch plan template

Copy into `strategy/launch-plan.md` and fill from the owner's answers and measured pilot effort. Remove any line that does not apply.

```markdown
# Launch plan: CHANNEL

Prepared DATE · Timezone TZ · Format FORMAT

## Cadence
- Releases per week: N, on WEEKDAYS at HH:MM
- Why this is sustainable: pilot took X hours end to end; owner has Y hours a week
- Reserve rule: never fewer than N finished episodes ahead

## 30-day calendar
| Day | Pillar | Working title | Status | Owner review needed by |
| --- | --- | --- | --- | --- |

## Weekly workflow
| Day | Studio does | Owner does | Time |
| --- | --- | --- | --- |
| Mon | Trend scan, pick next ideas | Approve ideas | 15 min |
| Tue | Facts and scripts | Approve scripts | 20 min |
| Wed | Voice, visuals | Approve voice | 10 min |
| Thu | Edit, sound, captions, quality review | Watch cuts, approve or revise | 30 min |
| Fri | Fixes, release packages | Schedule approved cuts on the platform | 20 min |

## Backlog
- Ideas ready: N (target: at least 3 weeks of releases)
- Next scan: DATE

## Measurement
| When | Numbers | Where the owner reads them | Recorded with |
| --- | --- | --- | --- |
| 24 h after release | Views, average percentage viewed | Platform analytics | `metric ... 24 VIEWS --viewed PCT` |
| 7 days | Views, average percentage viewed, subscriber change | Platform analytics | `metric ... 168 VIEWS --viewed PCT --subs N` |
| Day 30 and 90 | Totals per pillar, subscriber trend | Platform analytics | `report` |

## What would change the plan
- A pillar's episodes sit below the channel median at 7 days for three releases in a row → review that pillar.
- Average percentage viewed drops in the first seconds → test a different opening style on one episode.
- Production takes more hours than planned two weeks running → reduce cadence before quality drops.

## First experiment
One change only, stated before release: what changes, on which episode, what result would count as better.

## Costs
Monthly budget approved: AMOUNT. Expected spend: AMOUNT on ITEMS.
```

## Notes

- The workflow table is an example shape. Build it around the days the owner is actually available.
- Do not promise results. Early numbers on a new channel are noisy; decide on trends across several releases.
- Platform features, limits and monetization thresholds change. Check the current policy page and date the note.
