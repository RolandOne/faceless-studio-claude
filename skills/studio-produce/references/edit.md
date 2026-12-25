# Timing, timeline and assembly

Frame-accurate planning for an episode with an integer frame rate. Work inside the episode folder. `T` is the `faceless-studio` skill's scripts folder. These tools never fetch media, contact a service or record approval, and they refuse to overwrite a file.

## edit.json

```json
{
  "width": 1080, "height": 1920, "fps": 30, "frames": 1350,
  "audio": "mix.wav", "words": "words.json", "caption_ends": [4, 9, 13],
  "assets": {
    "mix.wav": {"rights": "original", "evidence": "assets.json#mix"},
    "assets/a.png": {"rights": "original", "evidence": "assets.json#a"}
  },
  "shots": [
    {"at": 0, "visual": "Pose the question", "image": "assets/a.png", "motion": "zoom-in"},
    {"at": "word:5", "visual": "Reveal the diagram", "image": "assets/b.png"},
    {"at": "word:10", "visual": "Expert excerpt", "clip": "assets/c.mp4", "start": 2.0}
  ]
}
```

- `at` is a zero-based frame or a one-based word number written `word:N`. Word starts round to the nearest frame. The first shot starts at frame 0. Durations are derived from the next cue; the last shot runs to `frames`.
- `words.json` is a list of `{"display": "word", "start": s, "end": s}` on the mix clock, one entry per displayed word, punctuation attached. Make it with `words.py`.
- `caption_ends` lists the last word number of each caption phrase and must end on the final word. Get a first pass from `words.py phrases`, then adjust breaks by hand at natural phrase ends. Omit for no captions.
- Declare the mix and every image, clip and extra file (`uses`) in `assets` with a rights value of `original`, `owned`, `licensed`, `permitted` or `public-domain` and an evidence pointer. All paths stay inside the episode. Symlinks are refused.
- Omit `audio` and `words` for a silent, frame-cued plan.

## Story cues

For an optional timing check, add a top-level `story` to edit.json. This complete example uses a silent continuous shot.

```json
{
  "width": 1080, "height": 1920, "fps": 30, "frames": 240,
  "shots": [{"at": 0, "visual": "Compare offset paper strips, then align them on a ruler"}],
  "story": {
    "opening_frames": 90,
    "first_value": {"at": 36, "visual": "The ruler shows the strips start at different marks"},
    "promises": [
      {"question": "Which strip is longer?", "open": 0, "close": 168,
       "evidence": "The tips match once both strips start at zero"}
    ]
  }
}
```

Set `opening_frames` to the intended window in whole frames. At 30 fps, 90 means frames 0 through 89. Put the main question first. Its opening and the first useful visual must fall inside that window. Each question needs a visible answer cue at or after its opening and before the cut ends. Use frame numbers or `word:N` for `at`, `open` and `close`. No extra cuts are needed. Use a cue for each new question even when several overlap.

Compile the plan as below to see resolved frame numbers. A late clue or missing answer stops compilation. This checks declared timing only. Inspect the [actual export](../../faceless-studio/references/editorial.md#check-the-export) for truth, readability, pacing and whether the image delivers the answer. Plans without `story` work unchanged.

## Commands

```sh
python3 "$T/edit.py" edit.json                                   # print the compiled plan
( set -C && python3 "$T/edit.py" edit.json > timeline.json )     # save it, never overwriting
( set -C && python3 "$T/edit.py" edit.json --srt > captions.srt )
python3 "$T/compose.py" timeline.json preview.mp4                # assemble stills and clips
python3 "$T/edit.py" edit.json --check master.mp4                # compare a render with the plan
```

`--check` compares frame size, average frame rate, decoded frame count, track counts and track durations within one frame, and prints the file's SHA-256. It does not look at the picture or listen to the mix.

## compose.py

Assembles a `timeline.json` whose shots are stills or local clips, with an optional mixed audio track.

- Still: `{"image": "a.png", "frames": 90}` or `"seconds": 3`. Optional `"motion"`: `zoom-in`, `zoom-out`, `pan-left`, `pan-right`, `pan-up`, `pan-down`. Motion is a slow move computed per frame on an enlarged copy, so it does not shimmer.
- Clip: `{"clip": "c.mp4", "start": 2.0, "frames": 120}`. The clip is trimmed, scaled to fit and padded. Its own sound is dropped; put dialogue in the mix.
- Shots with `uses` are refused: layered or composited shots belong to a renderer (`render_html.py`, Blender, Remotion), which can read the same frame spans from `timeline.json`.
- The audio must not be longer than the picture. Extend the last shot rather than cutting a tail.

## After a change

A new take, a trim or a rewritten line changes word times. Rebuild `words.json`, then `timeline.json`, captions and every render that depends on them, and repeat the checks. Keep earlier files under new names.
