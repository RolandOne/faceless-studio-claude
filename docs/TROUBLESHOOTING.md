# Troubleshooting

Every tool prints `Stopped • reason` and exits non-zero when it refuses something. The reason is usually the fix.

## Install and discovery

| Symptom | Cause and fix |
| --- | --- |
| `/faceless-studio` is not listed | Start a new session; skills load at session start. For the plugin the command is `/faceless-studio:faceless-studio`. |
| `Already occupied, no changes made` from `install.py` | The project already has a skill or agent with that name. Nothing was changed. Rename or remove yours, or use the plugin instead. |
| Links broke after moving the checkout | Links point at this folder. Run `install.py --uninstall` then install again, or use `--copy`. |
| A specialist cannot find `studio.py` | All skills must be installed together; specialists reach the tools through the `faceless-studio` skill folder. Re-run the installer. |
| Guard hook does not fire | It ships with the plugin only. In a project install the tools still enforce the rules. |

## Workspace

| Message | Meaning |
| --- | --- |
| `Not a Faceless Studio workspace` | The folder has no `.studio-root` marker. Use a new, empty folder and run `init`. Existing folders with other files are refused on purpose. For channels made with the earlier studio tool, run `adopt`. |
| `Loose files here` | `adopt` accepts only a folder that holds channel folders. Move the loose files elsewhere or choose the right folder. |
| `Give --root or set FACELESS_STUDIO_HOME` | No workspace path was given. |
| `Use a lowercase slug` | Channel and episode names use lowercase letters, digits and hyphens. |
| `Missing, linked or empty episode file` | The path leaves the episode, is a symlink, or the file is empty. Copy the file into the episode. |
| Tests or tools fail under `/tmp` on macOS | `/tmp` is a symlink and the tools refuse symlinked paths. Use a real path such as one under your home folder. |

## Approvals

| Message | Meaning |
| --- | --- |
| `No recorded owner decision for script` | Ask the owner, then record their answer with `decide`. |
| `changed after the script approval` | The approved file was edited. Show the new version and record a new decision. |
| `Latest ... decision is revise, not approve` | The last recorded answer was not an approval. |
| `Bind the decision to the exact files shown` | Add `--file` for what the owner saw, or `--option` with the text they chose. |
| `No approved spending limit` | Record `decide CHANNEL spend approve --limit N` after the owner agrees. |
| `Files, style, account or time changed. Hold and restage.` | Something in a release package changed after staging. Stage again and get a new approval. |

## Full-auto, uploads and voices

| Message | Meaning |
| --- | --- |
| `No running full-auto approval` | The owner has not turned it on for this channel, it was stopped, or its last day has passed. Ask; do not extend it yourself. |
| `below the approved minimum ... Leave the slot empty` | Working as intended. Improve the cut or skip the day. |
| `Its last upload was not confirmed` | Look for that post on the platform. Run `confirm` if the page is still open. If it was already recorded without a check, the owner decides about the rest. |
| `accepts dates up to 29 days ahead` | Upload it after the date shown, or correct `upload_limits` in `profile.json` if the platform changed. |
| `The copy is too different from the master` | Try `--codec hevc`, or a larger limit. |
| `The channel's voice is ... which is not one OpenAI voice` | The profile names another engine's voice. Ask the owner, then pass `--voice` or record with their engine. |
| `Let the owner hear one voiced sample first` | Play one finished take to the owner and record `voice-sample`. |
| `OpenAI: ...` | The service's own message. Your key is never shown. A failed call is still booked as a cost; check the usage page. |
| Exit code 75 from `batch.py` | Not now: another render is running, the disk is short, or every service is at its limit. |

## Rendering

| Symptom | Fix |
| --- | --- |
| `No local Chrome or Chromium found` | Install Chrome yourself, or set `STUDIO_CHROME` to a Chromium binary. Without one, use `compose.py` for stills and `captions.py --mode soft`. |
| `Page error: ...` | A JavaScript error in the scene page. The message is the browser's. |
| Blank or white frames | The page loads something from the network, which is blocked. Use local files. |
| `probe` reports drifting frames | Drawing depends on the clock, CSS animation, unseeded random numbers or state kept between frames. Derive everything from the frame number. |
| Fonts look wrong | Chrome fell back to a default. Point `font_file` at a local font, or load it with `@font-face` and wait in `window.ready`. |
| Render is slow | Time a 3-second range first. Reduce blur and filters; WebGL runs in software in headless mode. Move heavy 3D to Blender. |
| `Choose a new MP4 path` | Tools never overwrite. Pick a new name. |
| `Audio would be cut off. Extend the timeline.` | The mix is longer than the picture. Lengthen the last shot. |
| `Wrong decoded frame count` from `edit.py --check` | The render and the plan disagree. Rebuild `timeline.json` after any timing change and render to its exact frame count. |

## Captions

| Symptom | Fix |
| --- | --- |
| `mode: soft` and no visible captions | This ffmpeg has no libass and no Chrome was found. Captions are a switchable track only. |
| Captions drift | Word times were estimated, or the audio changed after timing. Rebuild `words.json` from the final mix with a recogniser or the voice engine's word boundaries. |
| `Caption ends must rise and finish on the last word` | `caption_ends` must be increasing word numbers ending at the last word. |
| Text runs outside the safe box | Lower `size`, raise `margin`, or shorten phrases in `ends.json`. Check again with `verify.py sheet --safe`. |

## Audio

| Symptom | Fix |
| --- | --- |
| `The track is silent` | The input has no signal. Check the voice file. |
| Loudness misses the target by more than 1 LU | Very short or very dynamic audio. Normalise the voice first, then mix. |
| True peak above the ceiling on the MP4 | Encoding raised it. Mix with a lower `--peak`, for example −1.5. |
| Bed too loud under speech | Lower `--music-db`. |

## Quality review

| Message | Meaning |
| --- | --- |
| Exit code 3, verdict `incomplete` | Nothing failed, but items are unchecked. This is not a pass. |
| `A visual pass needs at least one --frame` | Cite a frame from a sheet made from this master. |
| `Those frames came from a different cut` | Make a new sheet from the current master. |
| `A listening pass needs --heard-by owner` | An assistant cannot hear. The owner listens, or a recogniser's transcript of the mix is checked against the script. With the owner's permission, Astra can listen instead. |
| `astra.py` ends with exit code 3 | Astra did not check the cut. Read `reason`: Codex missing, a usage limit, or no sound read. The sound stays unchecked. |
| `The master changed. Run qa init on the new cut.` | Old evidence does not carry to a new file. |

## Disk

`studio.py storage` shows sizes. `cleanup` previews by default and removes only recognised frame files in an approved episode's `scratch/` folder. It refuses while `BUSY` or `KEEP_BUILD` exists. A 60-second PNG sequence at 1080×1920 can exceed 5 GB; encode shot by shot and clean after verifying.

## Still stuck

Run `python3 skills/faceless-studio/scripts/doctor.py` and the test suite. A failing test names the broken capability.
