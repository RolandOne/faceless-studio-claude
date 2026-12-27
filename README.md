# Faceless Studio for Claude Code

A Claude Code skill suite for starting and running faceless video channels. It takes an owner from a blank profile through niche research, strategy, creative direction, branding and a reviewed pilot MP4, then plans the launch and manages the channel. It handles many channels and keeps each one separate.

The owner decides the niche, look, voice, method, every cost and every release. The studio researches, builds, verifies and stops at each milestone for an answer. It uploads only an exact cut you approved, or cuts that pass your limits while a full-auto approval you gave is running. It never creates accounts.

## What is inside

| Part | Count | Where |
| --- | --- | --- |
| Skills | 19 (6 core, 13 specialist) | `skills/` |
| Subagents | 4 | `agents/` |
| Guard hook | 1 | `hooks/` |
| Python tools | 20, standard library plus ffmpeg | `skills/faceless-studio/scripts/` |
| Production method cards | 14 | `skills/studio-produce/references/methods/` |
| Tests | 108 | `tests/` |

## Requirements

Claude Code, and nothing else to set up for planning. The suite is Claude Code native: skills, subagents and one hook, with tools written in standard-library Python. There is no `pip`, `npm` or `brew` step, no account, and no API key until you record narration. The default voice is OpenAI's Alloy, which is paid and needs your own key.

- Stages 1 to 3 (discovery, niche research, strategy) need only Claude Code and the `python3` that ships with macOS developer tools or any Linux.
- Making video needs `ffmpeg` and `ffprobe` on the PATH. This is the one outside program the studio cannot work around. If it is missing, the studio says so and asks before anything is installed.
- Google Chrome or Chromium, if present, is used for mockups, HTML animation and burned-in captions. Without it the studio falls back to stills and a switchable subtitle track.
- Codex with its video tool, if present, lets GPT-6.3 Astra watch and listen to a cut and list timing fixes. It uploads that cut to OpenAI, so it runs only after you agree.
- Everything else is optional and never required: Blender, a speech recogniser, other voice engines, Node. The studio detects what the machine has and only offers methods that work on it.

## Install

### Option A: one project, bare `/faceless-studio`

```sh
python3 install.py /path/to/your/project
```

This links the skills and subagents into that project's `.claude/` folder. It overwrites nothing and stops if a name is taken. Start a new Claude Code session there and type `/faceless-studio`. Keep this checkout in place, or use `--copy` for an independent copy. Remove with `--uninstall`.

### Option B: plugin, for any project

```sh
claude plugin marketplace add RolandOne/faceless-studio-claude
```

```sh
claude plugin install faceless-studio@faceless-studio-claude --scope project
```

Use `--scope user` to enable it everywhere. Plugin skills are namespaced: the command is `/faceless-studio:faceless-studio` and specialists are `/faceless-studio:studio-script` and so on. The plugin also loads the guard hook.

### Option C: try it without installing

```sh
claude --plugin-dir /path/to/faceless-studio-claude
```

## First run

In Claude Code, type:

> /faceless-studio I want to start a faceless channel but I have no niche yet. Interview me one question at a time.

The studio checks the machine, asks where to keep your channel data (it suggests a new folder such as `~/FacelessStudio`, outside any repository) and starts the interview. To skip that question in later sessions, set `FACELESS_STUDIO_HOME` to the folder you chose. This is optional.

More prompts for every stage: [docs/EXAMPLES.md](docs/EXAMPLES.md).

### Cloud sessions

A session in the cloud cannot see skills that exist only on your computer, and it does not add a marketplace listed in a repository's settings. Use one of these:

- **For one repository:** run `python3 install.py /path/to/that/repo --copy` and commit the new `.claude/skills` and `.claude/agents` folders. Repeat after an update.
- **For every cloud session in an environment:** add these lines to the environment's setup script. They install the plugin for that whole environment, so the command is `/faceless-studio:faceless-studio`.

```sh
claude plugin marketplace add RolandOne/faceless-studio-claude
claude plugin install faceless-studio@faceless-studio-claude --scope user
```

Channel data does not travel with the skill. Keep the workspace somewhere that session can reach.

## Pilot Mode

> /faceless-studio Use Auto Mode. My idea is a series about how everyday machines fail. Make ten Shorts and bring me the launch plan.

Ask for one video and you get one. [Pilot Mode](skills/faceless-studio/references/pilot.md) turns an idea into one or ten checked videos and one launch package. You approve what goes out. The studio then compares results at 24 hours and seven days and recommends continue, revise or stop.

## Full-auto mode

> /faceless-studio Run `tide-lab` by yourself until 20 January. At most ten posts on the account in its profile, nothing under 8 out of 10, no spending.

Off until you turn it on for one channel. The studio picks topics, makes and checks the videos and schedules them. It leaves a slot empty rather than post a weak video, stops for passwords, spending and anything about existing posts, and ends by itself on the last day with a summary. Terms: [full-auto mode](skills/faceless-studio/references/full-auto.md).

## Channels made with the earlier studio

```sh
python3 skills/faceless-studio/scripts/studio.py --root /path/to/workspace adopt
```

This previews what it found. Add `--apply --evidence "where you agreed"` to mark the folder as a workspace. It writes one marker file and changes nothing else. `track CHANNEL EPISODE` then adds the stage tracker to an episode you want to continue.

## The workflow

| Stage | What you get | You decide |
| --- | --- | --- |
| 1 Discovery | Your goals, time, budget and limits written down | Is the summary right |
| 2 Niche research | 5–10 niches compared, with links to real channels | Which niche |
| 3 Strategy | Audience, gap, positioning, pillars, backlog | Approve the strategy |
| 4 Creative direction | Real mockups of several methods with cost and effort | Which direction |
| 5 Brand | Names, logo, banner, type, palette, guidelines, device checks | Approve the kit |
| 6 Pilot | A playable MP4 with a quality report | Script, voice, final cut |
| 7 Launch plan | 30-day calendar, workflow, backlog, measures | Approve the plan |
| 8 Channel setup | A step-by-step guide you follow yourself | Confirm when done |
| 9 Ongoing | Trends, analysis, experiments, storage | Each change |

## Skills

**Core:** `faceless-studio` (orchestrator), `studio-research`, `studio-design`, `studio-produce`, `studio-release`, `studio-review`.

**Specialists:** `studio-trends`, `studio-strategy`, `studio-branding`, `studio-script`, `studio-voice`, `studio-asset-sourcing`, `studio-motion-graphics` (also 2D animation and data visualisation), `studio-3d`, `studio-documentary`, `studio-clipping`, `studio-sound-design`, `studio-captions`, `studio-quality`.

**Subagents:** `studio-researcher`, `studio-fact-checker`, `studio-reviewer`, `studio-blind-viewer`.

How they fit together: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Tools

All tools print JSON and refuse to overwrite a file. All run offline except `astra.py`, which sends the reviewed file, and `voice.py record`, which sends the script text. Each needs its own recorded yes. Full command list: [operations guide](skills/faceless-studio/references/operations.md).

| Tool | Does |
| --- | --- |
| `studio.py` | Channels, episodes and versions, decisions and gates, rights, costs, backlog, calendar, release ledger, analytics, cleanup |
| `words.py` | Word-level timing from recognisers, voice engines or an estimate; phrase grouping; script pace |
| `narration.py` | Finds repeated openings, endings and clipped runs across scripts |
| `voice.py` | Records two takes, compares them with the script and replaces a single bad line |
| `astra.py` | Asks Astra to watch and listen, then lines its notes up with the measured words |
| `edit.py` | Frame-accurate scene plan, story cues, SRT, render-versus-plan check |
| `compose.py` | Assembles stills, clips and slow moves with a mixed track |
| `render_html.py` | Renders HTML, SVG, Canvas or Three.js pages frame by frame with a local Chrome |
| `captions.py` | SRT, VTT, ASS and burned-in captions with fallbacks |
| `audio.py` | Loudness measurement, two-pass normalisation, ducked mix, synthesised bed and logo sound |
| `clip.py` | Cuts and reframes authorised local recordings, with provenance; joins a real clip to a matching 3D shot |
| `reference.py` | Measures a reference video you supply: cuts, movement, loudness, frames to study |
| `verify.py` | Export checks, seam scan, contact sheets, quality ledger |
| `score.py` | Two fresh reviewers per cut, lower score counts, next fix, stop rule |
| `arena.py` | Ranks short test clips of many ideas and compares them with rivals |
| `batch.py` | One render at a time, disk check, hand-over at a usage limit |
| `publish.py` | Smaller upload copy under a size limit, tied to the master |
| `brand.py` | Banner, avatar and thumbnail previews at device sizes |
| `doctor.py` | Reports available tools and fallbacks |

## Safety

- No upload without your yes for the exact cut, account and time, unless you gave a full-auto approval for that channel. The tools check its dates, accounts, post limit and minimum score before each upload. The ledger allows one attempt, so a timeout cannot become a double post.
- No account creation, comments, messages or ads. The tools contain no platform code; uploads go through your signed-in browser or a connector you provide.
- No paid step without a recorded spending limit.
- Approvals are bound to the exact files shown. A changed file voids the approval.
- Channels never share creative choices.
- A workspace cannot be an existing folder with other work in it. Only a folder of studio channels can be adopted, after a preview and your yes.
- A visual or listening check is never marked passed from file measurements.

Full rules: [skills/faceless-studio/references/rules.md](skills/faceless-studio/references/rules.md).

## Verify the package

```sh
python3 -B -m unittest discover -s tests
```

```sh
claude plugin validate . --strict
```

Contributor rules for Claude Code live in `.claude/CLAUDE.md`. Claude Code loads that file when you work in this repository; it is kept out of the repository root because a plugin root does not load a `CLAUDE.md`.

Tests use synthetic media in temporary folders. Media tests need ffmpeg; render tests need a local Chrome and are skipped without one.

## More

- [Architecture](docs/ARCHITECTURE.md)
- [Example prompts](docs/EXAMPLES.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Comparison with the Codex version](docs/COMPARISON.md)
- [Third-party notices](THIRD_PARTY.md)
- [Changelog](CHANGELOG.md)
