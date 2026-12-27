# Timing notes from Astra

Claude can measure sound but cannot hear it. GPT-6.3 Astra, through the owner's own Codex sign-in, can watch a cut and listen to it. Use it for how the sound sits against the picture. It advises. You decide, change `edit.json` and rebuild.

This step is optional. Everything else works without it.

## Before the first use

1. `python3 "$T/astra.py" ready` shows whether Codex and its video tool are on this machine. If not, skip this step and ask the owner to listen.
2. Tell the owner that the take or cut is uploaded to OpenAI and that reviews use their Codex allowance. Ask once per channel, then record it:

```sh
S decide CHANNEL astra approve --question "May Astra watch and listen to this channel's drafts? They are sent to OpenAI." \
  --option "Yes" --evidence "chat DATE"
```

The tool refuses without this record. It removes any OpenAI key from the environment, so a review uses the plan and cannot run up API charges. Do not send footage of people who have not agreed to it.

## The three moments

```sh
python3 "$T/astra.py" voice EPISODE_DIR voice/take.wav --words words.json          # before planning shots
python3 "$T/astra.py" draft EPISODE_DIR draft.mp4 --words words.json --timeline timeline.json --fps 30
python3 "$T/astra.py" final EPISODE_DIR master.mp4 --words words.json --timeline timeline.json --fps 30
```

- **voice** finds the pauses worth keeping, the stressed words and any stumble. Use it to choose cut points.
- **draft** finds captions, cuts, effects and music that land early, late or rushed. Two rounds per episode version. More needs the owner's yes, given with `--extra-round`.
- **final** checks the exact master once.

Always pass `--words` when you have measured times. In one test on a made-up Short with five planted mistakes, Astra found all five with the word times and four without. It missed a caption that was 3 frames late. That test had one clear voice and no music, so treat a clean report as a good sign, not proof.

Run one at a time. Each takes minutes. Exit code 3 means not checked: read `reason`, tell the owner, and leave the sound unchecked.

## Apply the notes

The report is saved in the episode's `astra/` folder. Work through every note and write in `review.md` what you changed, or why you did not.

- **Trust the measured clock over Astra's.** Its times are approximate. The tool puts each target on the nearest measured word start as `cue` and gives a `frame`. Use the `cue` when the change belongs to a word. For an effect, find the exact frame of the action by opening the frames around it.
- A caption note usually means `words.json` came from an older mix. Rebuild the word times instead of moving captions by hand.
- Fix the earliest cause. One late cut can create several notes.
- Astra's `confidence: low` is a reason to look, not to change.
- A note that changes the words, the voice or an approved choice goes to the owner.
- After changes, rebuild, run `edit.py --check`, and review the new file. A report covers only the exact file it was made from.

## What it can pass

With a `final` report that says `checked`, has no open note on that sound, and matches the master:

```sh
python3 "$T/verify.py" qa judge "$EP" narration pass --heard-by astra --review astra/final-1.json --evidence "what was heard"
```

The same works for `audio-mix`. "Heard" needs both a finished sound read in Codex's own log and Astra saying it covered the whole file. Sound must have come back for at least 95% of the file; asking for it is not enough. Tell the owner Astra did the listening. Names and tone are still best judged by the owner.
