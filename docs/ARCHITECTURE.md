# Architecture

## Layout

```text
faceless-studio-claude/
  .claude-plugin/
    plugin.json            plugin manifest
    marketplace.json       makes this repository its own one-plugin marketplace
    icon.png
  skills/
    faceless-studio/       orchestrator
      SKILL.md
      references/          rules, workflow, discovery interview, operations, data layout
      scripts/             all shared Python tools
      assets/              blank profile.json and STYLE.md
    studio-<name>/         18 more skills, each SKILL.md plus references/
    studio-produce/references/methods/   one card per production method
  agents/                  four subagents
  hooks/                   hooks.json and guard.py
  tests/                   109 tests
  docs/                    this file, examples, troubleshooting, comparison
  install.py               per-project installer
  .claude/CLAUDE.md        rules for working on this repository (kept out of the plugin root, which does not load it)
```

Runtime data is not here. It lives in the owner's workspace: see [data layout](../skills/faceless-studio/references/data-layout.md).

## How the parts connect

```mermaid
flowchart TD
    O["Owner"] -->|"/faceless-studio"| M["faceless-studio<br/>orchestrator"]
    M --> R["studio-research"]
    M --> T["studio-trends"]
    R --> S["studio-strategy"]
    S --> D["studio-design"]
    D --> B["studio-branding"]
    B --> P["studio-produce<br/>episode pipeline"]
    P --> SC["studio-script"]
    P --> V["studio-voice"]
    P --> A["studio-asset-sourcing"]
    P --> MG["studio-motion-graphics"]
    P --> T3["studio-3d"]
    P --> DOC["studio-documentary"]
    P --> CL["studio-clipping"]
    P --> SD["studio-sound-design"]
    P --> CAP["studio-captions"]
    P --> Q["studio-quality"]
    Q --> REL["studio-release"]
    REL --> REV["studio-review"]
    REV --> T
    REV --> M

    R -.-> AR(["studio-researcher"])
    T -.-> AR
    SC -.-> AF(["studio-fact-checker"])
    Q -.-> AQ(["studio-reviewer"])
    Q -.-> AB(["studio-blind-viewer"])

    subgraph Tools["Python tools: stdlib + ffmpeg"]
        ST["studio.py<br/>ledger and gates"]
        ED["words / edit / compose /<br/>render_html / captions /<br/>audio / clip / brand"]
        VF["verify.py<br/>checks and quality ledger"]
    end
    M --> ST
    P --> ED
    Q --> VF
    ST --> W[("Owner's workspace<br/>one folder per channel")]
    ED --> W
    VF --> W
    H{{"guard hook"}} -. "blocks hand edits to ledgers" .-> W
```

Solid arrows are hand-offs between skills. Dotted arrows are subagent delegations.

## Design decisions

### Progressive disclosure

Claude Code loads only each skill's name and description until a skill is used. The orchestrator's `SKILL.md` is about 900 words: rules, set-up, the stage table and routing. Stage detail, the interview, commands and folder contracts sit in `references/` and are read when needed. Each specialist follows the same shape. A test caps `SKILL.md` length and checks that every link resolves.

### Two install modes

Claude Code namespaces plugin skills as `/plugin:skill`. The bare `/faceless-studio` command exists only for skills in a project's or user's `.claude/skills/` folder. So the repository supports both:

| | Plugin | Project install (`install.py`) |
| --- | --- | --- |
| Command | `/faceless-studio:faceless-studio` | `/faceless-studio` |
| Subagent names | `faceless-studio:studio-reviewer` | `studio-reviewer` |
| Guard hook | Loaded | Not loaded |
| Updates | `claude plugin update` | Immediate (links) |

To work in both, skills find tools through `${CLAUDE_SKILL_DIR}` and never through `${CLAUDE_PLUGIN_ROOT}`. All tools live in one skill's `scripts/` folder; siblings reach them with `../faceless-studio/scripts`. Because the hook is absent in project mode, every safety rule is enforced in the tools first.

### Approvals as records

The Codex version bound a release to file hashes. This version extends that to every milestone. `studio.py decide` stores the question, the chosen option, where the owner answered and the hashes of the files shown. `gate` passes only if the latest decision is an approval and the files are unchanged. `progress` calls the gates, so production cannot start before the script and voice decisions exist. The owner can delegate a kind of decision per channel and revoke it.

### Isolation

- A channel is a folder. Commands take a channel slug and resolve every path inside it; relative paths with `..`, absolute paths and symlinks are refused.
- A workspace is marked with `.studio-root`. `init` claims only a new, empty folder. Any other folder is refused, so an existing production folder cannot be taken over by accident. `adopt` is the one way in for channels made with the earlier studio tool: it accepts only a folder of studio channels, previews first, needs recorded evidence and writes only the marker.
- Nothing in the skills carries a default niche or look. The one default voice is OpenAI's `alloy`, which the owner asked for. A channel's own voice always wins. Templates hold placeholders.

### Honest quality review

`verify.py qa init` measures the file and fills only the `export` item. The other fifteen items start `unchecked`. `qa judge` refuses a visual pass without a frame from a sheet made from that exact master, and refuses a listening pass unless the owner listened, a fresh transcript exists, or Astra heard that exact file. A new master resets everything. Exit code 3 means "nothing failed, something unchecked", so an incomplete review cannot be mistaken for a pass. The `studio-reviewer` subagent runs in its own context and sees the frames, not the build conversation.

### Astra advises on timing

Claude cannot hear. `astra.py` runs GPT-6.3 Astra through the owner's own Codex sign-in on a temporary copy of a take or cut. It needs a recorded `astra` decision because the file is uploaded to OpenAI, and it removes OpenAI keys from the environment so a review cannot create API charges. Whether sound was read is taken from Codex's event log as well as the model's answer. Suggested times are put on the nearest measured word, because the model's times are approximate. The tool writes a report and nothing else; Claude makes the edits. Any failure leaves the sound unchecked.

### Full-auto as a bounded grant

The owner asked for a mode that runs a channel for some days without a yes per upload. It is a separate record, `auto.json`, not a wider delegation: one channel, an end time, a post limit, a snapshot of account IDs and a minimum score. `approve --upload auto` stands in for the owner's look only when the exact cut has a full quality pass, clean rights and two independent scores at or above the minimum. `upload` checks the grant again. An upload whose page was never confirmed blocks the next one. The evidence text is trusted, as with every other decision.

### Voices that can miss a line

`voice.py` reaches one fixed address, over a small WebSocket client in `wire.py` that `chrome.py` shares. It sends script text and never media. The cost is booked against the owner's limit before the first byte is sent. The current voices are conversation models asked to read, so the comparison with the script is a separate step that works for any engine and needs independent transcripts. The model's own transcript is not accepted as proof.

### One render at a time

`batch.py` uses an operating-system file lock that the render itself holds open. A crash therefore releases it, and there is no stale lock to clean up.

### Pluggable production methods

Every method ends at the same contract: picture that matches `timeline.json` frame for frame and a master that passes `edit.py --check` and `verify.py check`. A method is a card in `skills/studio-produce/references/methods/`. Adding one touches no skill.

### Rendering without Node

`chrome.py` speaks the DevTools protocol to a local Chrome over a hand-written WebSocket client, using only the standard library. The page draws each frame from its number; `render_html.py` pipes screenshots into ffmpeg. The network is blocked so renders are repeatable and no CDN is touched. `probe` checks that the same frame drawn twice gives the same pixels.

### Capability detection

This machine's ffmpeg has no libass or drawtext. Rather than require a different build, `captions.py burn` tries libass, then a Chrome-drawn transparent overlay, then a soft subtitle track, and reports which it used. `doctor.py` lists every optional tool with its fallback.

## Specialist verdicts

The brief listed fifteen candidate specialists. Each was judged on whether it has a distinct trigger and procedure.

| Candidate | Verdict | Reason |
| --- | --- | --- |
| studio-trends | Skill | Recurring job with its own trigger and output |
| studio-strategy | Skill | Stage 3; distinct deliverable |
| studio-branding | Skill | Stage 5; owns device crop checks |
| studio-script | Skill | Facts and writing; uses the fact-checker |
| studio-clipping | Skill | Permission-first workflow and its own tool |
| studio-documentary | Skill | Evidence map and sourcing discipline differ from other methods |
| studio-motion-graphics | Skill | Owns the HTML renderer contract |
| studio-2d | Reference inside `studio-motion-graphics` | Same renderer and contract; differs only in craft notes |
| studio-3d | Skill | Different engines, costs and disk behaviour |
| studio-voice | Skill | Auditions, consent rules, word timing |
| studio-sound-design | Skill | Mixing and loudness |
| studio-captions | Skill | Phrase grouping, styles, burn-in fallbacks |
| studio-asset-sourcing | Skill | Rights ledger |
| studio-quality | Skill, plus two subagents | Independent review needs a separate context |
| studio-analytics | Reference inside `studio-review` | Analysis and the decisions it feeds are one job; splitting would duplicate |

## Stage and gate map

| Stage | Skill | Decision kind | Enforced by |
| --- | --- | --- | --- |
| 1 Discovery | faceless-studio | `discovery` | `gate` |
| 2 Niche | studio-research | `niche` | `gate` |
| 3 Strategy | studio-strategy | `strategy` | `gate` |
| 4 Direction | studio-design | `direction` | `gate` |
| 5 Brand | studio-branding | `brand` | `gate` |
| 6 Pilot | studio-produce | `script`, `voice`, `pilot` | `progress` refuses production stages; delivery needs QA, rights and master |
| 7 Launch plan | studio-release | `calendar` | `gate` |
| 8 Setup | studio-release | `setup` | Owner acts; public IDs recorded |
| 9 Ongoing | studio-review, studio-trends | `experiment`, `cleanup`, `spend` | `cost` limit; `cleanup` preconditions |
| Release | studio-release | fingerprint approval | `stage`, `approve`, `preflight` |
