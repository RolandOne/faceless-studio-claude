# Mix notes

## Levels

| Element | Starting point |
| --- | --- |
| Narration | Normalised first, on its own, a little under the final target |
| Music bed | 16–20 dB under the voice, ducking a further few dB during speech |
| Effects | Loud enough to notice, never louder than the voice |
| Final mix | Channel target, commonly −14 LUFS integrated, true peak ≤ −1 dBTP |

## Ducking

`audio.py mix` uses the voice as the key for a compressor on the bed with a fast attack and a release of about a third of a second. Signs it is wrong:

- **Pumping** (bed surges between words): the release is too fast or the bed too loud. Lower `--music-db`.
- **Bed never recovers**: speech has no gaps. That is fine; the bed stays down.
- **Voice masked**: bed has energy in the speech band. Choose a darker bed or lower it.

## Synthesising effects with ffmpeg

```sh
# whoosh: filtered noise with a rising and falling envelope, 0.5 s
ffmpeg -n -f lavfi -i "anoisesrc=d=0.5:c=pink:a=0.6" -af "bandpass=f=1200:w=900,afade=t=in:d=0.25,afade=t=out:st=0.25:d=0.25" assets/whoosh.wav
# soft impact: low sine with a fast decay
ffmpeg -n -f lavfi -i "sine=f=70:d=0.6" -af "afade=t=out:st=0.02:d=0.55,volume=0.9" assets/hit.wav
# tick: a very short high sine
ffmpeg -n -f lavfi -i "sine=f=1800:d=0.04" -af "afade=t=out:d=0.04" assets/tick.wav
```

Record each as `original` with its command as the recipe.

## Reading the picture

`audio.py picture` puts the waveform over a spectrogram.

| You see | It means |
| --- | --- |
| Flat tops on the waveform | Clipping before the limiter. Lower the input. |
| A vertical bright line across all frequencies | A click, often at an edit. Cut at silence and add a short fade. |
| A blank column | A dropout or unintended silence |
| Energy stopping abruptly at the right edge | Cut-off tail. Add padding and a fade. |
| A constant bright band | Hum or a whistle in the source |

## Edits

Cut speech only at silence, and put a short fade of a few milliseconds on each side of an edit. After any edit, rebuild word timings from the edited audio.

## Stems

Keep the voice, bed and effects as separate files in the episode so a change to one does not mean redoing the others.

## Encoded check

AAC encoding can raise the true peak slightly. Measure the final MP4, not only the WAV: `audio.py measure master.mp4`.
