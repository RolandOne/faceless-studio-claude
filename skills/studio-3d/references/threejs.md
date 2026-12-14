# Three.js recipe

Three.js scenes use the same renderer and page contract as 2D pages. Read the motion graphics [page contract](../../studio-motion-graphics/references/page-contract.md) first.

## Setup

- Vendor one three.js build file into the episode's `scene/vendor/` together with its licence file. The renderer blocks the network, so a CDN link will fail. Downloading the file needs the owner's go-ahead; record it in the rights ledger as `licensed` (MIT).
- Load it with a relative `<script>` or module import. Module imports from `file://` work because the renderer allows local file access.

## Deterministic drawing

```js
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(SCENE.width, SCENE.height, false);

window.renderFrame = (frame, fps) => {
  const t = frame / fps;                 // the only clock
  pose(scene, camera, frame);            // set every transform from the frame number
  renderer.render(scene, camera);
};
```

- Do not use `THREE.Clock`, `requestAnimationFrame` loops or `AnimationMixer.update(delta)` with real time. For a mixer, call `mixer.setTime(frame / fps)`.
- `preserveDrawingBuffer: true` keeps the frame available for capture.
- Wait for textures and models in `window.ready`.

## Performance

Headless Chrome draws WebGL with a software renderer. Keep geometry and lights modest, avoid heavy post-processing, and test a 3-second range before the full render. If a scene needs real GPU quality, move it to Blender.

## Looks that work

- Flat or toon materials with one key light read well at phone size.
- A slow camera orbit or push-in gives depth cheaply.
- Exploded views: offset parts along their normals by an eased amount.
- Add labels in a 2D SVG layer above the canvas so type stays sharp.

## Checks

`render_html.py probe` must pass. Capture stills at four frames and open them; a blank canvas usually means a missing light, a camera inside an object or a failed local import.
