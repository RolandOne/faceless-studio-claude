# Faceless Studio for Claude Code: contributor rules

This file guides Claude Code when working **on this repository**. It is not loaded for people who install the plugin, so every rule that users depend on must live in the skills (`skills/faceless-studio/references/rules.md`) and be enforced in the tools.

## What this repository is

A Claude Code plugin and project-installable skill suite: 19 skills, 4 subagents, one guard hook and stdlib Python tools for running faceless video channels. Layout and design reasons: `docs/ARCHITECTURE.md`.

## Hard rules

- **No runtime data here.** Channel workspaces, generated media, voices and renders never enter this repository. Tests write to temporary folders inside the checkout, which `.gitignore` covers.
- **No credentials.** Nothing that looks like a key, token or password in any file.
- **The tools send media only through `astra.py`**, and only after a recorded `astra` decision. `voice.py record` may send script text, never media, to its one fixed address, and only after a `voice-engine` decision, an approved script and a booked cost.
- **No network code for platforms.** The tools must never contact a platform. An agent may upload a cut in the owner's signed-in browser only after `studio.py upload` passes, which needs an approval with `--upload studio`, or a running full-auto grant that the tool checks each time. Nothing creates accounts.
- **Channel-neutral.** No niche, palette, method or schedule is a default anywhere. The one exception is the voice: OpenAI's `alloy`, by the owner's decision. No other voice engine may be a fallback. Templates carry placeholders, not a look.
- **Standard library only** for Python tools, plus `ffmpeg`/`ffprobe` and an optional local Chrome or Blender detected at run time. No `pip`, `npm` or `brew` requirements.
- **Tools never overwrite** an output file and never take over a folder that already holds other work. `studio.py adopt` is the one exception: only a folder of studio channels, preview first, owner evidence required, marker file only.
- **Safety lives in the tools.** A hook or a sentence in a skill is a second layer, never the only one.
- **Honest verification.** No code path may mark a visual or listening check as passed from file metadata.

## Conventions

- One skill per folder under `skills/`, with a light `SKILL.md` (under 200 lines) and detail in `references/`. The orchestrator stays under about 1,100 words.
- Shared tools live in `skills/faceless-studio/scripts/` so that both install modes resolve them: plugin mode and symlinked `.claude/skills/` mode. Sibling skills reach them through `${CLAUDE_SKILL_DIR}/../faceless-studio/scripts`. Do not use `${CLAUDE_PLUGIN_ROOT}` in skills; it does not exist in project-install mode.
- Do not set `disable-model-invocation` on a skill the orchestrator routes to.
- A new production method is a new card in `skills/studio-produce/references/methods/` plus a row in its index. No other file should need to change.
- Subagents in `agents/` may not use `hooks`, `mcpServers` or `permissionMode`; plugin-shipped agents ignore them.
- Documentation is plain English: short sentences, no hype, state limits plainly.

## Before committing

```sh
python3 -B -m unittest discover -s tests          # all suites; media tests need ffmpeg, render tests need a local Chrome
claude plugin validate . --strict
```

Add or update a test for every tool behaviour you change. Update `CHANGELOG.md` and the version in `.claude-plugin/plugin.json` together. Record any new third-party idea or dependency in `THIRD_PARTY.md`.

## Source of the port

Ported from the Codex suite `RolandOne/faceless-studio` at commit `658801b`. That repository is read-only reference; never modify it from here.
