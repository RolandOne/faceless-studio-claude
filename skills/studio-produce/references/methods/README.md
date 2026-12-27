# Production methods

One card per method. The owner chooses; nothing here is a default. Combine methods only when each adds something the viewer can understand.

| Method | Skill | Cost | Rights load |
| --- | --- | --- | --- |
| [Cinematic documentary](documentary.md) | `studio-documentary` | Free with public-domain and CC sources | High |
| [Educational explainer](explainer.md) | `studio-motion-graphics` | Free | Low |
| [Authorised interview and podcast clips](clipping.md) | `studio-clipping` | Free | High |
| [Stock and licensed footage](stock-footage.md) | `studio-asset-sourcing` | Free libraries exist | Medium |
| [AI-generated images and video](ai-generated.md) | `studio-asset-sourcing` | Usually paid per image or second | Medium |
| [Motion graphics](motion-graphics.md) | `studio-motion-graphics` | Free | Low, apart from fonts and icons |
| [2D animation](2d-animation.md) | `studio-motion-graphics` | Free | Low when characters are original |
| [Blender 3D](3d-blender.md) | `studio-3d` | Free | Low for original models; check licences of imported models |
| [Real clip into 3D](real-to-3d.md) | `studio-3d` | Free | High: the clip and any person in it |
| [Three.js](threejs.md) | `studio-3d` | Free | Low |
| [Remotion](remotion.md) | `studio-motion-graphics` | Free for individuals and small teams | Low for original components |
| [Data visualisation](data-viz.md) | `studio-motion-graphics` | Free | Medium |
| [Screen recordings](screen-recording.md) | `studio-asset-sourcing` | Free | Medium |
| [Hybrid](hybrid.md) | `studio-produce` | As per the methods used | As per the methods used |

## Adding a method

Copy [the template](_template.md) to a new file, fill it in and add a row above. No skill needs to change, because every method meets the same contract:

1. It reads the episode's `timeline.json` for frame spans and the channel's `STYLE.md` for the look.
2. It writes picture into the episode folder without touching anything outside it.
3. Its master passes `edit.py --check` and `verify.py check`.
4. Its assets are in the rights ledger.

State the method's tools, cost and what leaves the machine before first use, and get the owner's approval for any install or paid step.
