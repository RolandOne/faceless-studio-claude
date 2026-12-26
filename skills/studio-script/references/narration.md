# Write the words before planning the shots

Use for original speech, including rewrites, reviews and new narration around existing footage. Preserve verbatim excerpts, named speakers' own words and locked copy. Skip this process for silent work. For a review request, start with the supplied text. For a script-only request, finish with the words and the reason for the most important edit.

## Find the one thing the listener needs

Read the brief, facts, channel voice, approved examples and relevant feedback. State who is talking to whom and what the listener wants to do or understand. Write the answer in a sentence. Identify the detail that changes what the listener would do. Use the selected opening as a starting point unless it's locked. A real question can be implicit. Avoid inventing a mystery to delay an instruction.

For a demonstration, imagine standing beside someone trying it for the first time. Where might they hesitate? What can they see, feel or hear that tells them when to act? Explain that decision. Let the picture handle obvious movement. If a step can be dangerous or misunderstood, keep the relevant condition in the spoken line.

## Write a clean take

Write one continuous spoken paragraph per short explanation in script.txt. For dialogue keep the turns. For longer pieces work a section at a time. Ignore shot counts, caption widths and music until the thought works. Never assemble narration by joining captions. Use the speaker's own vocabulary and natural contractions. Let the length follow the explanation and format. Estimate duration from the selected voice, including time to watch an action.

Read the whole passage at speaking speed without the storyboard. In a separate pass check the following.

- **Connection.** Why does the next thought belong here? Explain a reason, consequence or obstacle where a listener would have to guess. Don't insert stock transitions or a compulsory twist.
- **Specificity.** Replace an abstract direction with the actual action. “Once that’s reliable, add the cue” leaves two questions open. “When your dog sits every time you lift your hand, say ‘sit’ just before you lift it” answers both.
- **Rhythm.** Listen for a run of commands, repeated sentence shapes, manufactured questions, hype and endings that could be pasted onto any episode. Keep a short line when it serves the moment. Cut filler rather than stretching the script to a preset word count.
- **Speaker.** Can the listener tell which words are instructions and which are being demonstrated? Use clear attribution for quoted commands. Don't invent a personal story or credentials to sound relatable.
- **Meaning.** Recheck names, numbers, units, negations, safety limits, conditions and quoted words against the source after every rewrite.

For instance, “Tap the button. Watch what happens. There it is!” leaves a first-time user guessing. If the product actually works this way, try “Keep your finger on the button until the light turns green. If you let go while it’s still flashing, you’ll have to start again.” The light tells the viewer when to let go.

## Review the words on their own

If the project has its own narration guide or script judge, use that too and respect its approval stops. The steps here work without it.

Run the local helper on plain spoken text before synthesis. Use one script per episode and compare current drafts of the same series together. `T` is the scripts folder of the `faceless-studio` skill.

```sh
python3 "$T/narration.py" script.txt
python3 "$T/narration.py" episode-a/script.txt episode-b/script.txt
```

Inspect the quoted passages in context. The helper finds some repeated forms and short runs in whitespace-separated prose. It cannot tell whether an explanation is true or a voice sounds human. A recurring cue, necessary warning or intentional refrain can stay. For languages without word spaces, assess rhythm directly.

Set the script aside and retell it in two sentences. In the episode notes, record the retell, weakest quoted line, a specific edit or reason to keep it, and any open fact or delivery question. Score the actual draft from 1 to 10 on each dimension. Give a reason for each score.

| Dimension | Evidence for at least 8 |
| --- | --- |
| Flow | Each thought follows from the previous one without a missing step or competing topic. |
| Followability | The retell preserves the key decision and any condition that changes it. |
| Opening | The listener knows what to listen for from the first thought. |
| Payoff | The ending resolves the opening in concrete terms and stops. |
| Interest | The listener gets a particular observation, consequence or useful correction. |
| Natural speech | The phrasing suits the speaker and listener and survives a read at pace without the picture. |

Revise before narration if a score falls below 8, a factual issue remains or the retell loses the point. A high average can't excuse a weak line. Recheck the changed text. Label self-review as such. Never infer approval or claim to have heard an unrecorded draft.

## Hand off

Carry the exact selected words into the voice take and derive captions and shots from them. Preserve a rejected version separately. If the text changes, repeat the affected checks. Respect the existing owner decision or delegation. An editorial pass grants no new authority.

When there is a recording, have it heard once without pictures or captions: by the owner, or through the [Astra voice review](../../studio-produce/references/astra-timing.md) when they allow it. Note the time of a stumble, misplaced pause, ambiguous instruction or missing phrase. If the line sounds odd when spoken plainly, rewrite it before trying another voice. If the text works but the performance misses the emphasis, adjust delivery and have it heard again. Check the final phrase against the script. For a batch, compare the openings and endings aloud before repeating the format. Keep unchecked listening explicit.
