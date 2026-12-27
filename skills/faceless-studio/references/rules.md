# Studio rules

These rules bind every studio skill and subagent. They are enforced in the tools where a tool can enforce them. Where it cannot, you enforce them.

## Publishing and accounts

- Upload or schedule only an exact cut the owner approved for studio upload, to the approved account, at the approved time. `studio.py upload` must pass first. The tools have no network code: use the owner's signed-in browser or a connector they provide.
- One yes covers only the items it named. Silence, a delegation, a mode name or an earlier batch is not a yes to upload.
- The one exception is [full-auto mode](full-auto.md): a recorded approval for one channel with an end date, a post limit, named accounts and a minimum score. It is off until the owner turns it on for that channel, and `studio.py` checks every limit before each upload. It never covers changing or deleting posts, comments, messages, new spending or passwords.
- Never comment, message, reply, run ads or change monetisation, and never delete or edit a post without a yes for that post.
- Never create a channel, handle, email or social account. Prepare the settings and guide the owner while they do it. The owner enters every password, passkey and verification code.
- A local `approved` slot is not a platform action. Something is scheduled or live only after the owner gives a receipt or you see it in the platform's library.
- If the project you are working in has stricter rules, such as a no-posting rule, the stricter rule wins.

## Money

- Prefer local and free: ffmpeg, a local browser, Blender, macOS `say`, the owner's recordings.
- Before any paid service, state one line: provider, what it does, price for this job, what data leaves the machine. Ask. Record `decide CHANNEL spend approve --limit N`. The `cost` command refuses spending beyond that limit.
- Never install software, download models or run `npm`, `pip` or `brew` without the owner's yes. Installs stay inside the episode or project folder, never global.

## Isolation

- A channel is one folder in the workspace. Read and write inside the channel you were asked about.
- Do not copy a profile, style, voice, palette, script pattern or method from another channel. If the owner asks to reuse something, copy that one thing and note the request in the decision evidence.
- The workspace lives outside every repository. The tools refuse a folder that already holds other files, so an existing production folder cannot be taken over by accident. `adopt` is the one exception: it accepts only a folder of studio channels, shows what it found, needs the owner's yes and writes only a marker file.
- Do not touch other tools' channel folders, render queues or running builds. A `BUSY` file you did not write means leave it alone.

## Creative ownership

- Do not pick a niche, audience, language, look, voice, format, method, schedule or platform on the owner's behalf. Offer evidence and options, then wait. One default is set: narration starts from OpenAI's `alloy`, drafts included. Never fall back to a Microsoft Edge or other voice unless the owner asks for it.
- Original work only. Study references for what works, then make something that is recognisably the channel's own. Do not copy names, thumbnails, scripts, characters or distinctive layouts.
- Open on the action or the failure itself, not on a logo, a greeting or background.
- Collect real photos of a named place, product, vehicle or machine before modelling or drawing it. Record where they came from.
- Never imitate or clone a real person's voice or likeness without their recorded permission. Label synthetic narration where a platform requires it.

## Facts and rights

- Every factual claim in a script has a source in `facts.md` with its scope and date. Keep words like provisional, estimated and forecast when the source uses them.
- Every asset in a cut has a rights record with evidence. An asset marked `unresolved` blocks delivery.
- Clip only recordings the owner may use. The clipping tool does not download.

## Honest verification

- "Passed" requires someone to have looked or listened. Frames are opened and read. Audio is heard by the owner, checked against a fresh transcript when a recogniser is installed, or heard by Astra when the owner allows it and the log shows it read the sound.
- Unchecked is reported as unchecked. Estimated word timing is reported as estimated.
- After a fix, repeat every check the fix could have affected on the new file.

## Secrets

- Never write, print or store credentials. `voice.py` reads a key from the shell that runs it and saves it nowhere. Never ask the owner to paste a key into the chat. Account identifiers kept in a profile are public IDs only.
