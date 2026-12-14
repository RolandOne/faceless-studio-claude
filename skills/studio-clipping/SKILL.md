---
name: studio-clipping
description: Turn authorised long recordings such as podcasts, interviews and talks into self-contained short clips. Selects moments from a transcript, cuts on silence, reframes to vertical, captions the result and records the source range and permission for every clip.
when_to_use: Use for podcast or interview clipping, long-to-short repurposing, cutting highlights from the owner's own or licensed recordings, or reframing landscape footage to vertical.
argument-hint: "[channel-slug] [episode] [source file]"
---

# Authorised clipping

Shared rules and commands: [rules](../faceless-studio/references/rules.md), [operations](../faceless-studio/references/operations.md). `T` is `${CLAUDE_SKILL_DIR}/../faceless-studio/scripts`.

## Permission comes first

Clip only a recording the owner owns or has permission to use, as a local file they provide. Ask what the permission covers (which recording, which platforms, monetised or not) and where it is recorded. `clip.py` does not download and refuses a cut without `--rights` and `--evidence`. If permission is missing or unclear, stop and offer an original explainer with attributed paraphrase instead. Never imitate a speaker's voice.

## 1. Understand the recording

```sh
python3 "$T/clip.py" probe SOURCE
python3 "$T/clip.py" silences SOURCE > scratch/silences.json
python3 "$T/clip.py" scenes SOURCE > scratch/scenes.json
```

Get a transcript with word or segment times: the owner's, or from an installed recogniser (`doctor.py` shows which). Without one, ask the owner for time ranges. A transcript is a lead, not proof: confirm every candidate against the footage.

## 2. Choose moments

Read the whole transcript, then propose up to ten candidates. Each must:

- Stand alone: no dangling "that", "he" or "as I said".
- Open on a line that makes a stranger curious and end on a completed thought.
- Keep the speaker's meaning, including qualifiers and negations.
- Fit the format length.
- Differ from the others in topic.

For each candidate write in `clips.md`: in and out times, speaker, the question it answers, the first and last sentence, and what the channel adds (title, context card, captions). Show the list and let the owner pick. Selection rubric: [clip selection](references/selection.md).

## 3. Cut on silence and reframe

```sh
python3 "$T/clip.py" cut SOURCE clip-01.mp4 --in 312.4 --out 351.9 --snap \
  --rights permitted --evidence "email from guest, DATE, kept by owner" --speaker "Name" \
  --context "Why the first version failed" --layout fit --width 1080 --height 1920
```

- `--snap` moves each edge to the quietest point nearby and warns when no silence exists.
- `--layout crop --centre 0.35` keeps a vertical slice around the speaker; `fit` keeps the whole frame over a blurred copy; `source` leaves the frame as is.
- To choose a crop centre, extract a still per scene, look at where the speaker sits, and set the centre per scene. Cut scenes separately and join them with `compose.py` when the speaker moves.
- Each cut is appended to `clips.json` with the source hash and range.

## 4. Check the edges

Watch, or have the owner watch, two seconds either side of each edge in the source. Look at stills at the first and last frame and at every crop change: no half-faces, no cut graphics. If a recogniser is installed, transcribe the finished clip and compare it with the source transcript for clipped words.

## 5. Finish

Captions from the clip's own words with `studio-captions` (timings must be measured on the clip, not copied from the source). Loudness with `studio-sound-design`. Record the clip in the rights ledger, then run `studio-quality`. Keep a list of used ranges so a moment is not published twice.
