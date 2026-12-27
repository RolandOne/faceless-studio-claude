# Comparison with the Codex version

Source: `RolandOne/faceless-studio` at commit `658801b`. Version 1.1.0 also brings over the later Codex work: Pilot Mode, spoken script review, the editorial guide, story cues, and saves and shares.

## At a glance

| | Codex version | Claude Code version |
| --- | --- | --- |
| Skills | 6 | 19 |
| Subagents | 0 | 4 |
| Hooks | 0 | 1 |
| Python tools | 4 (`studio.py`, `compose.py`, `edit.py`, `narration.py`) | 20 |
| Tests | 20 | 109 |
| Packaging | Links into `.agents/skills` | Plugin and marketplace, plus per-project installer |
| Invocation | `$faceless-studio` | `/faceless-studio` (project) or `/faceless-studio:faceless-studio` (plugin) |
| Workflow | Research → design → produce → release → review | Nine stages from a blank profile, each with a recorded decision |

## What was kept

- The six core skills and their responsibilities.
- `studio.py` release ledger: stage, approve, preflight, record, withdraw, metric, cleanup, with the same file-hash binding and the same safeguards.
- `edit.py` word and frame cues, SRT export and render-versus-plan check.
- `compose.py` stills assembly.
- The blank profile and style brief, and the rule that nothing is chosen for the owner.
- All 20 of its tests, which pass unchanged against the extended tools.

## What changed, and why

| Area | Codex version | Claude Code version | Reason |
| --- | --- | --- | --- |
| Instructions | Dense prose in six files | Light `SKILL.md` files with `references/` loaded on demand | Progressive disclosure keeps context small |
| Routing | Relative links between sibling skills | Skill descriptions with `when_to_use`, plus an explicit stage table | Claude Code selects skills from descriptions |
| Tool paths | "Resolve this file's directory" | `${CLAUDE_SKILL_DIR}` | Native substitution; works when linked |
| Independent review | Checklist run by the same agent | `studio-reviewer` and `studio-blind-viewer` subagents in their own context | A reviewer that did not build the cut is less biased |
| Research | In the main conversation | `studio-researcher` and `studio-fact-checker` subagents | Keeps web pages out of the main context |
| Approvals | Release only | Every milestone, bound to file hashes, with delegation and revoke | The brief requires waiting at each milestone |
| Production gates | Advice in prose | `progress` refuses stages until script and voice are approved | Enforced, testable |
| Quality report | Free-form `review.md` | `qa.json` ledger; visual and listening items cannot pass without evidence | "Never claim a pass from metadata" is now enforced |
| Spending | Advice | `cost` refuses beyond an approved limit | Enforced |
| Rights | Fields in `edit.json` | Per-episode ledger with hashes; delivery blocked while unresolved | One source of truth |
| Workspace safety | Any folder | Marker file; other folders refused; studio channels adopted after a preview | Cannot take over a live production folder by accident |
| Uploads | Allowed when the owner authorises them | Allowed per exact cut with `--upload studio`; one attempt until the platform is checked | Prevents wrong-account and double posts |
| Account creation | Allowed when the owner authorises it | Done by the owner with a guide | Credentials stay with the owner |
| Listening | Astra runs the session and can listen | Astra is asked for timing notes; Claude edits | Claude cannot hear |
| Image mockups | A specific image tool named | Local HTML rendering first, any authorised generator second, honest prompt-only fallback | No assumed tool |
| Captions | SRT only | SRT, VTT, ASS, burned-in with three fallbacks | Burned captions were a gap |
| Motion rendering | Left to other tools | Bundled deterministic HTML renderer with no Node | A free local path for motion graphics |
| Word timing | Hand-made `words.json` | Converters for five sources, script alignment, estimate, phrase grouping | Timing was the hardest manual step |
| Audio | One ffmpeg command in the docs | Measure, normalise, ducked mix, synthesised bed, review picture | Repeatable mixing |
| Clipping | One ffmpeg command in the docs | Permission-gated cutter with silence snapping, reframing and provenance | Authorised clipping is a core use |
| Methods | One reference file | Registry of thirteen cards with a shared contract | New methods without a rewrite |
| Hook | None | Guard blocks hand edits to ledgers | Defence in depth |

## Behaviour differences to know

- `studio.py init` now refuses a folder that already holds other files, and other commands refuse a folder without the marker. A workspace created by the Codex tool has no marker, so this tool will not operate on it until `adopt` marks it. The marker does not affect the Codex tool. Do not run both on the same channel at the same time.
- `init` creates more folders and two more ledgers per channel.
- `--root` may be omitted when `FACELESS_STUDIO_HOME` is set.
- `compose.py` accepts `clip` shots and `motion` on stills. Timelines that worked before still work.
- `status` output gains a `channels` list. The `calendar` and `free_bytes` keys are unchanged.
