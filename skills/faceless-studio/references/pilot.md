# Pilot Mode

"Auto Mode" means the same thing. The owner gives one idea. The studio makes and checks the videos, prepares one launch package and, once they are out, compares the results. A mode name grants no permission to spend, publish or open an account. A request for advice ends there. Running a channel without a yes for each upload is a different thing: [full-auto mode](full-auto.md).

**One video or ten?** One, if the owner gives a topic or asks for "a video". Ten, if they want to test an idea or launch a channel. If it is unclear, make one first: it is also episode one of a ten-video pilot.

For one video: state the plan and its limits in one message, take one yes for the routine choices, make the video with every check, and come back once with the finished file, what is unchecked and the question whether to release it. Skip the test design and the comparison below.

## Start or resume

```sh
S pilot CHANNEL --idea "The owner's idea" --count 1    # one video
S pilot CHANNEL --idea "The owner's idea"              # new channel with ep01-v1 to ep10-v1
S pilot CHANNEL                                        # progress, receipts and results so far
```

Look for a matching channel first and resume it. `pilot.json` is the ordered list of its episodes. When a cut is replaced, keep the old version and point its entry at the new folder. The report counts master files on disk and recorded posts. A file on disk is not a review or an approval.

## What the owner hands over

Show the plan once: audience, promise, format, look, voice, the test and the cost limit. When the owner agrees to let the studio make the routine choices, record it:

```sh
S decide CHANNEL KIND delegate --question "May the studio choose this for the pilot?" --evidence "chat DATE"
```

Do this for each kind they agreed to, usually `niche`, `strategy`, `direction`, `brand`, `script`, `voice` and `pilot`. Never delegate `spend`, `setup` or `calendar`. Note each choice and its reason in the channel's files so the owner can change it. Honour any review stop they ask for.

## Decide what ten videos will test

1. Run `studio-research` on the idea, comparable channels and viewer questions. Write one sentence naming the viewer, the promise and why they would come back.
2. Choose one test, one measure, one comparison age and a time or cost limit. Example: alternate a prediction opening and a result-first opening across five comparable pairs, then compare average percentage viewed at seven days. Keep length, voice, look and posting time similar. With no earlier results, call the run exploratory.
3. Write ten different questions, openings and payoffs in `strategy/content-plan.md`, each with its own evidence. Replace weak or repeated topics. Every video must stand alone.

## Make them privately

Make episode one completely, through `studio-produce` and `studio-quality`, before starting the others. Fix its weakest beat and measure the real effort. Then make the other nine as a [batch](batch.md). Every episode keeps every check: facts, rights, [spoken script review](../../studio-script/references/narration.md), sound, captions and export. Compare all ten scripts together for openings, instructions and endings that could be swapped between episodes.

Prepare one review page with the ten playable masters, their quality reports, titles, covers, descriptions, disclosures and proposed dates, plus the proposed name, handles, avatar, banner and bio. Check every public file for the owner's personal details.

## Hand over the launch

Use `studio-release`. The owner opens the account with the setup guide. Ask who uploads. If the owner says the studio may, one yes can cover all ten, but only for the listed cuts, account, dates and visibility: record each with `approve ... --upload studio`. Ask for the brand, the ten cuts, the destination and the dates together, and record each permission separately. Propose one release a day at a stated time and time zone. After each upload, check the saved time, visibility and link in the platform's library, or ask the owner for them, and record the receipt.

## Watch and decide

Ask the owner for the numbers, or read an export they provide, at 24 hours and at seven days after each release. If this host can set reminders and the owner agrees, set one for each date and end after the last one. Without that, give the owner the list of dates. Never report a result nobody has seen.

`S pilot CHANNEL` picks the closest reading within 24 ± 2 and 168 ± 12 hours for each live post and gives medians with sample sizes. Split by test group before drawing a conclusion. Then give one recommendation:

- **Continue** when several episodes meet the goal within budget. Name the pattern that can be repeated.
- **Revise** when interest gathers around one topic, or viewers leave at a beat that can be fixed. Propose one change and how to measure it.
- **Stop** when comparable results keep missing the goal or the work cannot be sustained. Leave the channel and files as they are.

If the evidence is thin, say what is still unknown. The pilot ends here. Wait for a new brief before making more.
