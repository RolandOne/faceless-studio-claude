# 2D animation

Character and object animation uses the same renderer and page contract as motion graphics. This note covers what differs.

## Design for reuse

- Draw each character or prop once as an SVG group with named parts: body, head, arm-left, eye-left, mouth. Store it in a separate file and inline it at load.
- Give every part a pivot point (`transform-origin`) at its joint. A pose is a set of angles and offsets; an action is a function from progress to a pose.
- Keep proportions, line weight and palette in the channel's `STYLE.md` so the character looks the same in every episode. Record the model sheet (front, side, expressions) in `brand/`.

## Motion

- Interpolate between key poses with easing. Add a few frames of anticipation before a move and a small overshoot after.
- Idle motion keeps a still character alive: a slow breathing scale and an occasional blink, both computed from the frame number with a seeded schedule.
- Move on arcs, not straight lines, by easing x and y differently.
- Squash and stretch sparingly and keep volume constant.
- For speech without lip-sync, open and close a simple mouth on word starts from `words.json`. For closer sync, map a small set of mouth shapes to letters in the word, held for the word's duration.

## Scenes

- Stage one action at a time. The viewer's eye goes to what moves.
- Change the framing between beats: a push-in is a scale on the scene group, a cut is a different `draw` function.
- Parallax: move background layers at a fraction of the foreground speed.

## Originality and rights

- Characters must be the channel's own design. Do not copy an existing character's silhouette, face or costume, and do not build a look around another company's mascot.
- Purchased or downloaded character packs are assets: record the licence and confirm it covers monetised video.

## Checks

- Render stills of each key pose and open them before the full render.
- Run `verify.py seams` on the result: a single-frame flash usually means a pose jumped.
- Read the action with the sound off. If the story is unclear without narration, simplify the staging.
