---
name: studio-script
description: Research, fact-check and write an original narration script for a faceless Short or long-form video, with a sourced fact sheet, a strong opening, natural spoken rhythm, pace checks, titles and a description.
when_to_use: Use to write or rewrite a video script, hook, voiceover or outline, to build or verify a fact sheet, or when a script sounds like a list of facts.
argument-hint: "[channel-slug] [episode] [topic]"
---

# Script and facts

Read the channel's `strategy/strategy.md`, `STYLE.md` and the episode `brief.md`. Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `T` is `${CLAUDE_SKILL_DIR}/../faceless-studio/scripts`.

## 1. Facts before words

Write `facts.md` in the episode: one row per claim the script will make.

| # | Claim | Source (URL or citation) | Exact passage or figure | Scope and date | Confidence |
| --- | --- | --- | --- | --- | --- |

Prefer primary sources. Keep the source's hedging words. Then ask the `studio-fact-checker` subagent to check every row against its source independently; it has not seen your reasoning. Remove or soften any claim it cannot confirm. An unverified line does not go to voice.

## 2. Write for the ear

- One question, one through-line. Each sentence follows from the last with "but" or "so", not "and also".
- **Opening.** Start on the action or the failure already happening, say one short line over it, and hold back the reason. The first sentence states a concrete tension the viewer can picture, in under three seconds of speech. No greeting, no "in this video". Write three different openings and keep the one a stranger would stop for.
- Short sentences a person can say in one breath. Plain words. Numbers rounded the way people say them, with the exact figure kept in `facts.md`.
- Let the viewer predict before the answer. Land the payoff, then stop. End on the answer or a line that loops to the opening, not on a request.
- Shorts: usually 110–150 words for 45–60 seconds. Long-form: outline chapters first, each with its own small question and payoff, and get the outline approved before drafting.
- Original wording only. Never paraphrase a competitor's script line by line.

Compare openings together with their cover frame: [editorial guide](../faceless-studio/references/editorial.md#choose-the-opening-before-the-expensive-work). Structures and worked patterns: [script craft](references/script-craft.md).

## 3. Check pace

```sh
python3 "$T/words.py" lint script.txt --wpm 150 --seconds 30 60
```

Fix sentences flagged as too long and confirm the estimated length fits the format. Read the script aloud in your head once more for tongue-twisters and for names or numbers the voice may mispronounce; list those in `pronunciation.md` for `studio-voice`.

## 4. Review it as speech

Before any voice, captions or shots, work through the [spoken script review](references/narration.md): retell it from memory, score it and rewrite the weakest line. Compare related episodes together:

```sh
python3 "$T/narration.py" script.txt ../other-episode-v1/script.txt
```

The helper finds repeated wording. It cannot tell whether a script is good or true. A script-only request ends here with the reviewed words.

## 5. Package and decide

Save `script.txt` (spoken words only, no stage directions), three titles, a short description with sources and credits, and the display spelling of any phonetic respellings. Show the owner the script, the titles and the fact sheet summary. Record the answer:

```sh
S --root "$DATA" decide CHANNEL script approve --episode EP --question "Approve this script?" \
  --option "Approved as shown" --evidence "chat DATE" --file script.txt --file facts.md
```

Any later change to `script.txt` or `facts.md` voids the approval. Hand off to `studio-voice`.
