# Logo reveal with original sound

A short animation of the approved logo, usually 2 to 4 seconds in a video and up to 15 as a stand-alone piece. Make it after the logo is approved. A Short that opens on a logo loses viewers, so use it at the end or as a small mark.

1. **Protect the logo.** Work from a copy of the approved file. The last frame must match it exactly: overlay the two and check edges, gaps and small letters.
2. **Pick one action from the brand itself.** A glint, a fold, a ripple, a part clicking into place. One is enough. Do not reuse another channel's reveal.
3. **Write the times.** First readable shape, the main movement, the hit, the name, a still hold of at least 0.8 seconds.
4. **Make the sound first**, then move the picture to it:

```sh
python3 "$T/audio.py" sting brand/vN/logo-sound.wav 3.0 --hit 1.2 --root 110 --seed 1
```

This makes an original rise, impact and bell. Change `--root` and `--seed` for another character. A composed track is better if the owner has one or approves the cost.

5. **Animate** with `render_html.py` for flat or simple 3D marks, or `studio-3d` for solid relief. Land the main movement on the `--hit` frame.
6. **Offer three clearly different versions once**, at comment-picture size as well as full size. Ask which one, instead of making many small variations.
7. **Check** the first, fastest and last frames, a 32 px circle and a phone crop. Someone must listen before it is used. Deliver square and vertical files. A GIF has no sound.
