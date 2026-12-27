# Topic arena

Use it when the owner has many possible channels or series and wants to see what the studio makes well before choosing one. Many cheap test clips, one ranking, then a comparison with real rivals.

## 1. Set it up

Agree the number of ideas, usually 10 to 25, the clip length, the time to spend and any cost. Test clips are normally made with free tools. Keep the arena in a channel folder made for tests, for example `research/arena-NAME/`.

```sh
python3 "$T/arena.py" init ARENA_DIR --judges 3 --max-seconds 10
python3 "$T/arena.py" idea ARENA_DIR SLUG "Title" clip.mp4 --maker NAME
```

Leave out ideas that need footage the owner cannot use, a real person's likeness, or facts that cannot be sourced.

## 2. Make the clips

- 6 to 9 seconds, vertical or horizontal as the channel would be, showing the strongest moment first.
- The same time budget for every idea, so the ranking is about the idea.
- Render in turn with [batch.py](../../faceless-studio/references/batch.md). Check each clip for broken frames before anyone scores it.

## 3. Judge

Three fresh judges score every clip on its first second, look, ending, originality and whether it can be repeated. A maker cannot judge their own clip.

```sh
python3 "$T/arena.py" score ARENA_DIR SLUG --judge NAME --part first-second=8 --part look=7 --part ending=6 --part original=8 --part repeatable=7 --why TEXT
python3 "$T/arena.py" duel ARENA_DIR ONE TWO --judge NAME --winner ONE --why TEXT
python3 "$T/arena.py" rank ARENA_DIR
```

Duel the top five against each other. Swap which clip is shown first between judges. A large `spread` means the judges disagree, so look yourself.

## 4. Compare with what is out there

For each of the top ideas pick about three rivals: a big hit, a recent average video and a small new channel. Add the public link with the views and date seen. Watch them in the browser. Nothing is downloaded.

```sh
python3 "$T/arena.py" rival ARENA_DIR SLUG "Channel, video" https://... --for IDEA --note "views, date seen"
```

Duel the idea against each rival. A close loss with a clear reason is useful: it says what the channel must do better.

## 5. Decide

Show the owner the clips, the table and what the judges could not tell. The ranking shows what looks good to the judges, not what viewers want. Recommend a small public test for the best one or two through [Pilot Mode](../../faceless-studio/references/pilot.md), then record `niche` or `direction` with the owner's choice.
