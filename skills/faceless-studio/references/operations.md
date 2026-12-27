# Studio operations

All tools are Python 3.10+ standard library plus ffmpeg and ffprobe. They run on macOS and Linux, call no platform API and print JSON. Two send something out, each only after its own recorded yes: `astra.py` (the reviewed file) and `voice.py record` (the script text). `T` is the scripts folder of the `faceless-studio` skill, `S` is `python3 "$T/studio.py" --root "$DATA"`. `DATA` is the owner's private workspace. Set `FACELESS_STUDIO_HOME` to omit `--root`.

Slugs are lowercase letters, digits and hyphens. `DAY` is an ISO date. Evidence is a short nonsecret pointer to where the owner answered or where a receipt lives.

## Channels

```sh
S init CHANNEL            # blank profile, blank STYLE.md, empty ledgers and folders
S status                  # every channel: decisions, episode stages, calendar, free disk
S storage [CHANNEL]       # read-only sizes per episode and scratch folder
S pilot CHANNEL [--idea TEXT --count N]   # start a pilot of one to ten videos, or read its progress and results
S adopt [--apply --evidence WHERE]   # preview, then mark, a workspace made by the earlier studio tool
```

`init` on a new empty folder marks it as a workspace. Any other folder is refused. `adopt` accepts a folder whose loose contents are only folders and which holds at least one studio channel. It writes the marker and nothing else, and lists what it will leave alone. `status` then shows each older episode under `untracked` until `track` adds its tracker. Edit `profile.json` with the owner's answers; unknowns stay `null`. Set `timezone` (IANA name), `local_time` (`HH:MM`), `weekdays` (ISO numbers, Monday is 1) and `platforms` (destination key to public account ID) before planning a calendar.

## Decisions and gates

```sh
S decide CHANNEL KIND approve|revise|reject --question Q --option TEXT --evidence WHERE [--episode EP] [--file F ...]
S decide CHANNEL KIND delegate|revoke --question Q --evidence WHERE      # channel-wide hand-over
S decide CHANNEL spend approve --question Q --evidence WHERE --limit 20  # spending ceiling
S gate CHANNEL KIND [--episode EP]                                        # exit 0 only if approved and unchanged
```

Kinds in use: `discovery`, `niche`, `strategy`, `direction`, `brand`, `script`, `voice`, `storyboard`, `pilot`, `calendar`, `setup`, `spend`, `cleanup`, `astra`, `voice-engine`, `voice-sample`. Any slug works for a new kind. `--file` paths are relative to the episode when `--episode` is given, otherwise to the channel.

## Episodes

```sh
S episode CHANNEL NAME [--format short|long|...]   # creates episodes/NAME-v1, then -v2, -v3
S track CHANNEL EPISODE [--format F]               # add the tracker and rights ledger to an older episode folder
S progress CHANNEL EPISODE STAGE todo|active|done|blocked [--note TEXT]
S asset CHANNEL EPISODE assets/file.png --rights original|owned|licensed|permitted|public-domain|unresolved \
    --source URL-or-recipe --evidence WHERE [--creator C --license L --attribution TEXT]
S assets CHANNEL EPISODE                             # rights report: missing, unresolved, changed
S cost CHANNEL AMOUNT CURRENCY ITEM EVIDENCE [--episode EP]
```

Stages: brief, facts, script, voice, storyboard, assets, visuals, edit, sound, captions, thumbnail, qa, delivered. Put a `BUSY` file in the episode during a render and `KEEP_BUILD` to protect it from cleanup. Temporary files go in `scratch/`.

## Timing, edit and captions

```sh
python3 "$T/words.py" lint script.txt --wpm 150 --seconds 30 60
python3 "$T/narration.py" script.txt [other-episode/script.txt ...]   # repeated openings, endings and clipped runs
python3 "$T/words.py" convert timings.json > words.json     # whisper.cpp, Whisper, Edge TTS boundaries, SRT, VTT
python3 "$T/words.py" align script.txt heard.json > words.json   # script spelling on measured times
python3 "$T/words.py" estimate script.txt voice.wav > words.json # no recogniser: marked estimated
python3 "$T/words.py" phrases words.json > ends.json
python3 "$T/edit.py" edit.json [--srt | --check master.mp4]
python3 "$T/captions.py" srt|vtt|ass words.json [--ends ends.json] [--style caption-style.json]
python3 "$T/captions.py" burn video.mp4 words.json out.mp4 --ends ends.json --style caption-style.json
```

`edit.json` and `timeline.json` contracts are in the `studio-produce` skill's [edit reference](../../studio-produce/references/edit.md).

## Narration takes

```sh
python3 "$T/voice.py" record EPISODE_DIR --voice NAME --estimate USD [--takes 2] [--notes voice/notes.txt]   # paid
python3 "$T/voice.py" hear EPISODE_DIR voice/take-1.wav --tool whisper-cli --model /path/to/model
python3 "$T/voice.py" check EPISODE_DIR voice/take-1.wav --heard HEARD_A.json [--heard HEARD_B.json]
python3 "$T/voice.py" compare EPISODE_DIR voice/take-1.wav voice/take-2.wav
python3 "$T/voice.py" record EPISODE_DIR --voice NAME --estimate USD --line 7 --takes 1 --name line7
python3 "$T/voice.py" patch EPISODE_DIR voice/take-1.wav voice/line7-1.wav voice/final.wav --line 7 --heard HEARD_A.json
```

## Batches, scores and test clips

```sh
python3 "$T/batch.py" render EPISODE_DIR --need-gb N [--wait MINUTES] -- COMMAND ARGS...
python3 "$T/batch.py" work EPISODE_DIR --first "COMMAND" --then "COMMAND"
python3 "$T/batch.py" status "$DATA"
python3 "$T/score.py" plan|add|show EPISODE_DIR ...
python3 "$T/arena.py" init|idea|rival|score|duel|rank ARENA_DIR ...
python3 "$T/reference.py" VIDEO NEW_FOLDER --source "link or description"
```

Guides: [batches](batch.md), [scoring](../../studio-quality/references/scoring.md), [topic arena](../../studio-trends/references/arena.md).

## Picture and sound

```sh
python3 "$T/compose.py" timeline.json preview.mp4                    # stills, clips and slow moves
python3 "$T/render_html.py" probe page.html --width W --height H --frames N
python3 "$T/render_html.py" render page.html out.mp4 --width W --height H --fps 30 --frames N [--audio mix.wav]
python3 "$T/render_html.py" still page.html out.png --width W --height H [--frame N] [--transparent]
python3 "$T/clip.py" probe|scenes|silences SOURCE
python3 "$T/clip.py" cut SOURCE out.mp4 --in S --out S --rights permitted --evidence WHERE [--snap] [--layout fit --width 1080 --height 1920]
python3 "$T/clip.py" pose real.mp4 match.png compare.png --at S
python3 "$T/clip.py" handoff real.mp4 shot3d.mp4 out.mp4 --at S --width W --height H --fps 30 --rights R --evidence WHERE
python3 "$T/audio.py" measure FILE
python3 "$T/audio.py" mix voice.wav mix.wav [--music bed.wav --music-db -18] [--sfx hit.wav@3.2] [--lufs -14 --peak -1]
python3 "$T/audio.py" bed bed.wav SECONDS [--root 110]
python3 "$T/audio.py" sting logo.wav SECONDS --hit SECONDS     # original logo sound
python3 "$T/audio.py" picture mix.wav mix.png
python3 "$T/brand.py" banner|avatar|thumbnail IMAGE preview-folder
```

## Verification

```sh
python3 "$T/verify.py" check master.mp4 --preset short --fps 30 --min-seconds 30 --max-seconds 60 --lufs -14
python3 "$T/verify.py" seams master.mp4
python3 "$T/verify.py" sheet master.mp4 review-1 --count 12 [--timeline timeline.json] [--safe TOP BOTTOM LEFT RIGHT]
python3 "$T/verify.py" qa init EPISODE_DIR master.mp4 [same targets as check]
python3 "$T/verify.py" qa judge EPISODE_DIR ITEM pass|fix --evidence TEXT [--frame review-1/frame-03.jpg] [--heard-by owner] [--fix TEXT]
python3 "$T/verify.py" qa show EPISODE_DIR
```

Exit code 0 is a pass, 1 a failure, 3 means nothing failed but something is unchecked. Take targets from the channel's `profile.json` `targets` and `STYLE.md`, not from habit.

## Calendar, release ledger and analytics

```sh
S idea CHANNEL "Title" [--pillar P --note N --source URL]
S backlog CHANNEL
S plan CHANNEL DAY --days 30          # adds open slots on the chosen weekdays
S assign CHANNEL DAY IDEA_NUMBER
S calendar CHANNEL
S stage CHANNEL DAY EPISODE           # needs master.mp4, review.md, release.json; returns a fingerprint
S approve CHANNEL DAY FINGERPRINT EVIDENCE [--upload studio|auto]   # studio only if the owner said you may upload it
S preflight CHANNEL DAY PLATFORM ACCOUNT_ID
S upload CHANNEL DAY PLATFORM ACCOUNT_ID    # run just before a studio upload; allows one attempt, sends nothing
S confirm CHANNEL DAY PLATFORM ACCOUNT_ID --time SHOWN --caption-file FILE --copyright clear|none-shown|pending|claim
S record CHANNEL DAY PLATFORM scheduled|live|removed|not-found EVIDENCE
S withdraw CHANNEL DAY
S metric CHANNEL DAY PLATFORM AGE_HOURS VIEWS [--viewed PCT --subs N]
S metrics CHANNEL numbers.csv         # many readings at once, all or nothing
S report CHANNEL                      # matched-age medians per platform
S cleanup CHANNEL DAY [--apply]       # preview first; removes only known scratch frames
S auto CHANNEL grant|status|check|stop   # full-auto mode, see its guide
python3 "$T/publish.py" copy EPISODE_DIR [--max-mb 9.8]   # smaller copy for an upload page with a size limit
```

`release.json` has `destinations` keyed by the platform names in `profile.json`; each needs `account_id`, `title`, `caption` and `visibility`. An optional `cover` names `cover.jpg` or `cover.png`. These commands only check and record; none of them contacts a platform. `upload` refuses unless the approval was given with `--upload studio`, and refuses a second attempt until you record what is on the platform. `confirm` compares what the upload page shows with the approved package, just before you press Schedule. `metrics` needs the columns `day,platform,hours,views` and accepts `viewed,subs,saves,shares`; leave unknown cells empty. Scheduling windows are checked for platforms with a known one, and `upload_limits` in `profile.json` corrects them. `not-found` means you looked and the post is not there. `record ... live` needs the verified public URL.
