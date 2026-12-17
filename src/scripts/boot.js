// Loads three.js and the point data only on pages that carry a field. A field that
// cannot run shows its still image.

const canvases = [...document.querySelectorAll('canvas[data-delta]')];
const showStill = (canvas) => canvas.closest('.mf-field')?.classList.add('mf-field--still');

if (canvases.length) {
  Promise.all([
    import('./delta.js'),
    fetch('/delta/points.bin').then((res) => {
      if (!res.ok) throw new Error(`points.bin -> ${res.status}`);
      return res.arrayBuffer();
    }),
  ])
    .then(([scene, buffer]) => {
      const bytes = new Uint8Array(buffer);
      for (const canvas of canvases) {
        try {
          scene.mount(canvas, bytes, JSON.parse(canvas.dataset.delta || '{}'));
        } catch {
          showStill(canvas);
        }
      }
    })
    .catch(() => canvases.forEach(showStill));
}
