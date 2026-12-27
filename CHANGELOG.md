# Changelog

## 1.2.1 - 2026-12-27

### Fixed
- `astra.py` marks a file as heard only when sound came back for at least 95% of it. Before, a request for sound counted even if the sound was still pending.
- Astra is told to ask again when sound is pending.

## 1.2.0 - 2026-12-27

### Added
- `voice.py`: records two takes with OpenAI's Realtime voices, compares any take with the script, and replaces one bad line. The older OpenAI voices stop on 6 January 2027. Needs a `voice-engine` decision, an approved script and a spending limit.
- Full-auto mode: `studio.py auto`, one written approval for one channel with an end date, post limit, accounts and minimum score. It is off by default.
- `publish.py`: a smaller upload copy under a size limit, tied to the exact master. `upload` offers it.
- `studio.py confirm`: compares the account, time, caption and copyright result shown on the upload page with the approved package.
- Scheduling windows, such as Facebook's 29 days, checked before an upload. `upload_limits` in the profile corrects them.
- `studio.py metrics`: imports a CSV of numbers in one format for every channel.
- `batch.py`: one render at a time, a disk check, and a hand-over between coding services at a usage limit.
- `score.py`: two fresh reviewers per cut, the lower score counts, and a stop rule.
- `arena.py`: ranks short test clips of many ideas and compares them with rivals.
- `clip.py pose` and `clip.py handoff`, plus a method card, for a real clip that turns into 3D.
- `reference.py`: a style report from a video file the owner supplies.
- `audio.py sting`, a logo reveal guide and an image post guide.
- `pilot --count`, so Pilot Mode can make one video.
- How to reach the skill from cloud sessions, in the README.

### Changed
- OpenAI is the default voice engine for drafts, stand-ins and finals, starting from Alloy. The studio no longer offers `say`, Piper, Kokoro or Microsoft Edge voices first, and never falls back to them.
- One rule: a running full-auto approval is now the only exception to a yes for each upload.
- Scripts open on the action or the failure. Named places and products are modelled from real photos.
- `record` notes whether a studio upload was confirmed on the page first.

## 1.1.0 - 2026-12-25

### Added
- Pilot Mode, also called Auto Mode: `studio.py pilot` and a guide for ten videos from one idea. The owner approves every release.
- Spoken script review with `narration.py`, an editorial guide, and optional story cues in `edit.json`.
- `astra.py`: GPT-6.3 Astra watches and listens through the owner's Codex sign-in and lists timing fixes. Needs a recorded `astra` decision. It never changes the edit.
- `verify.py qa judge --heard-by astra --review FILE`, accepted only for the exact master and only when sound was read.
- `studio.py adopt` and `track`, to open channels made with the earlier studio tool.
- Uploads the owner approves: `approve --upload studio`, `upload` and `record ... not-found`. The default approval still leaves the upload to the owner.
- Saves and shares in `metric` and `report`, with rates per 1,000 views.
- Editing craft notes for different kinds of video.
- The guard hook also protects `pilot.json` and Astra reports.

## 1.0.0 - 2026-12-14

First Claude Code release. Ported from the Codex suite `RolandOne/faceless-studio` at commit `658801b` and rebuilt around Claude Code skills, subagents, hooks and plugin packaging.

### Added
- Plugin and marketplace manifests, plus `install.py` for a per-project install that gives the bare `/faceless-studio` command.
- Thirteen specialist skills: trends, strategy, branding, script, voice, asset sourcing, motion graphics (with 2D animation and data visualisation), 3D, documentary, clipping, sound design, captions and quality.
- Four subagents: independent reviewer, blind viewer, web researcher and fact checker.
- A guard hook that blocks hand edits to workspace ledgers.
- Nine-stage channel workflow from a blank profile, with a recorded owner decision at each milestone.
- `studio.py`: workspace marker, episode versions, stage tracker, decision ledger with file-bound approval gates, delegation, spending limits, asset rights ledger, backlog, calendar listing, matched-age report and storage report.
- New tools: `words.py` (word timing), `captions.py` (SRT, VTT, ASS, burn-in with fallbacks), `audio.py` (measure, normalise, ducked mix, synthesised bed, review picture), `clip.py` (authorised cutting and reframing), `render_html.py` and `chrome.py` (deterministic HTML, SVG, Canvas and Three.js rendering with no Node), `verify.py` (export checks, seam scan, contact sheets, quality ledger), `brand.py` (device crop previews) and `doctor.py` (capability report).
- A pluggable production-method registry with thirteen method cards.
- 54 tests, including a full synthetic episode rendered and verified end to end.

### Changed
- `compose.py` now assembles local clips and slow moves on stills as well as plain stills.
- `edit.py` checks rights records for clip shots.
- `studio.py init` creates research, strategy, design, brand and analytics folders and refuses folders that already hold other work.
- The channel profile gains goals, positioning, budget, capacity, resources, pillars, brand and export targets. All start empty.

### Removed
- Codex-specific interface file and `.agents/skills` installer.
