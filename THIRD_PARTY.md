# Third-party notices and attribution

## Code

This repository contains **no third-party source code, text, assets, fonts, models or media**. Every script, skill and template was written for this project. Nothing was copied, vendored or installed from the repositories below.

The Python tools use only the Python standard library. At run time they call programs already on the owner's machine:

| Program | Used for | Licence | Bundled here |
| --- | --- | --- | --- |
| FFmpeg, ffprobe | Encoding, mixing, measurement | LGPL or GPL depending on the build | No |
| Google Chrome or Chromium | Drawing HTML, SVG and Canvas frames | Chrome terms; Chromium BSD-style | No |
| Blender | Optional 3D rendering | GPL-2.0-or-later | No |
| Codex with its video tool | Optional review of picture and sound by GPT-6.3 Astra, through the owner's own account. Uploads the reviewed file to OpenAI | OpenAI terms | No |
| OpenAI Realtime voices | Default narration through `voice.py`, paid, with the owner's own key. Sends the script text | OpenAI terms | No |
| macOS `say` | Narration only if the owner asks for it | Apple software licence; check voice terms before commercial use | No |

Optional tools an owner may choose to add, each needing their approval: Edge TTS client, Piper, Kokoro, whisper.cpp, mlx-whisper, Remotion (free for individuals and small teams; a company licence applies above a size threshold, check current terms), three.js (MIT, vendored per episode with its licence file).

## Research that informed the design

These public projects were read on 2026-12-14 to learn common techniques. General, widely used techniques were re-implemented from scratch; no wording or code was reused. Licences are as stated in each repository on that date.

| Project | Licence | Ideas noted |
| --- | --- | --- |
| zentesimal/faceless-youtube-video-creator-skill | MIT | Script pace lint before voice; preview gate before a full render |
| MBGrao/ultimate-video-maker | MIT with exclusions for media and brand assets | One-line provider and cost statement before any paid call; stills of every scene before rendering |
| isabellagreco1997/script-to-video | MIT | Shots anchored to spoken words; contact sheets per shot; blurred self-backdrop for off-ratio images |
| qualixar/brief2mp4 | MIT | "Done when" lines in the brief; skipped is not passed (distinct exit code); small grey-frame seam scan; licence-filtered asset sourcing |
| Albert-PZY/motion-reel | MIT | Numbered review attempts; render the riskiest range first |
| tonyprots/motion-film-skill | MIT for the author's code only; parts carry no licence | Determinism probe; fresh-context "blind read" reviewer; transcript round-trip. Ideas only, no material used |
| Ansub/long-to-shorts | MIT with a fonts and logos notice | Snapping cut points to nearby silence; named reframing layouts; one approval for a batch of clips |
| Oh-Thats-Allie/short-form-clips | MIT | Re-transcribing a finished clip to catch clipped words; a ledger of used ranges |
| RishiGitH/3d-shorts-claude-skill | MIT | Declarative shot list for headless Blender; draft tier; labels as a separate 2D pass; input hashes per shot |
| haiderfarooq3/paper-reel | MIT | Voice as the clock; script spelling on measured word times |
| Matteoikarieth96/cartoon-shorts-skill | MIT | Driving Chrome over the DevTools protocol without packages; a written threat model |
| DrFIRASS/faceless-reels-skill | MIT | Flicker scanning; cost caps per run |
| browser-use/video-use, heygen-com/hyperframes, nateherkai/herk-edit-kit, artemnovitckii/claude-animation-skills, haidrrrry/claude-remotion-skill | MIT or Apache-2.0 | Short audio fades at every cut; contact sheets with the safe area drawn; frame-driven animation rules |

The [editing craft](skills/studio-produce/references/editing-craft.md) notes are adapted from the owner's own `RolandOne/same-day-edit-astra`.

The voice comparison, smaller upload copy, render queue, scoring loop, topic arena and real-to-3D steps generalise methods the owner built in their own channel projects. They were rewritten for this repository; no channel files were copied.

Deliberately **not** adopted: posting without a recorded approval, downloading media from video sites, voice cloning, installers that modify the system or the user's global Claude configuration, and prompts that ask users for stars or promotion.

## Channel assets

Fonts, music, footage, images and models used in a channel's videos are that channel's assets. Their licences are recorded per episode in the workspace rights ledger, outside this repository.
