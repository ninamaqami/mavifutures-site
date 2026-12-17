// The delta as live points. public/delta/points.bin holds 76,000 points taken from the
// drawing by art/delta_points.py: uint16 x, y, distance downstream and ink for each.

import {
  BufferAttribute,
  BufferGeometry,
  Color,
  Group,
  PerspectiveCamera,
  Points,
  Scene,
  ShaderMaterial,
  Vector2,
  WebGLRenderer,
} from 'three';

const ASPECT = 1920 / 1080;
const REVEAL_SECONDS = 2.6;
const STILL_TIME = 13;

const VERTEX = /* glsl */ `
  attribute vec4 aData; // distance downstream, ink, seed, seed2
  uniform float uTime;
  uniform float uScale;
  uniform float uDist;
  uniform float uReveal;
  uniform vec2 uPointer;
  varying float vGlow;
  varying float vAlpha;

  void main() {
    float d = aData.x;
    float ink = aData.y;
    float seed = aData.z;
    float seed2 = aData.w;

    vec3 p = position;
    p.x += sin(uTime * 0.55 + seed * 43.0 + p.y * 7.0) * 0.0016;
    p.y += cos(uTime * 0.47 + seed2 * 37.0 + p.x * 6.0) * 0.0016;
    p.z += (ink - 0.3) * 0.03 + sin(uTime * 0.4 + seed * 51.0) * 0.002;

    // Light travels downstream: bands of brightness move along the channels.
    float phase = fract(d * 4.5 - uTime * 0.07 + seed * 0.03);
    float pulse = smoothstep(0.0, 0.07, phase) * (1.0 - smoothstep(0.07, 0.3, phase));
    float channel = smoothstep(0.18, 0.6, ink);
    vGlow = pulse * channel;

    float near = 1.0 - smoothstep(0.0, 0.2, distance(p.xy, uPointer));
    p.z += near * 0.025;
    vGlow = max(vGlow, near * 0.5 * channel);

    vec4 mv = modelViewMatrix * vec4(p, 1.0);
    gl_Position = projectionMatrix * mv;
    float size = 2.1 * (0.5 + ink * 0.75 + vGlow * 0.55) * (0.7 + seed2 * 0.6);
    gl_PointSize = max(1.0, size * uScale * uDist / -mv.z);

    // The drawing appears from the source outward and fades toward its edges.
    float reveal = smoothstep(d - 0.02, d + 0.1, uReveal * 1.15);
    vec2 e = abs(position.xy) / vec2(${(ASPECT / 2).toFixed(4)}, 0.5);
    float edge = (1.0 - smoothstep(0.7, 1.0, e.x)) * (1.0 - smoothstep(0.68, 1.0, e.y));
    vAlpha = reveal * edge * (0.2 + ink * 0.52 + vGlow * 0.42);
  }
`;

const FRAGMENT = /* glsl */ `
  precision mediump float;
  uniform vec3 uBase;
  uniform vec3 uPulse;
  varying float vGlow;
  varying float vAlpha;

  void main() {
    float disc = smoothstep(0.5, 0.12, length(gl_PointCoord - 0.5));
    gl_FragColor = vec4(mix(uBase, uPulse, clamp(vGlow, 0.0, 1.0)), disc * vAlpha);
  }
`;

function buildGeometry(bytes) {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const count = bytes.byteLength / 8;
  const positions = new Float32Array(count * 3);
  const data = new Float32Array(count * 4);
  let s = 1234567;
  const rand = () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
  for (let i = 0; i < count; i += 1) {
    positions[i * 3] = (view.getUint16(i * 8, true) / 65535 - 0.5) * ASPECT;
    positions[i * 3 + 1] = 0.5 - view.getUint16(i * 8 + 2, true) / 65535;
    data[i * 4] = view.getUint16(i * 8 + 4, true) / 65535;
    data[i * 4 + 1] = view.getUint16(i * 8 + 6, true) / 65535;
    data[i * 4 + 2] = rand();
    data[i * 4 + 3] = rand();
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(positions, 3));
  geometry.setAttribute('aData', new BufferAttribute(data, 4));
  return geometry;
}

/** Draws the delta on a canvas. `zoom` and `offset` (in drawing widths and heights) crop the view. */
export function mount(canvas, bytes, { zoom = 1, offset = [0, 0] } = {}) {
  const styles = getComputedStyle(document.documentElement);
  const token = (name) => new Color(styles.getPropertyValue(name).trim());

  const renderer = new WebGLRenderer({ canvas, alpha: true, antialias: false, powerPreference: 'high-performance' });
  renderer.setClearColor(0x000000, 0);
  const scene = new Scene();
  const camera = new PerspectiveCamera(32, 1, 0.01, 20);
  const group = new Group();
  scene.add(group);

  const uniforms = {
    uTime: { value: 0 },
    uScale: { value: 1 },
    uDist: { value: 2 },
    uReveal: { value: 0 },
    uPointer: { value: new Vector2(9, 9) },
    uBase: { value: token('--delta-point') },
    uPulse: { value: token('--delta-pulse') },
  };
  const material = new ShaderMaterial({
    uniforms,
    vertexShader: VERTEX,
    fragmentShader: FRAGMENT,
    transparent: true,
    depthTest: false,
    depthWrite: false,
  });
  const points = new Points(buildGeometry(bytes), material);
  points.frustumCulled = false;
  group.add(points);

  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const half = Math.tan((camera.fov * Math.PI) / 360);
  const pointer = { x: 0, y: 0, tx: 0, ty: 0, moved: false };
  let distance = 2;
  let width = 0;
  let height = 0;
  let visible = true;

  function resize() {
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    if (!w || !h || (w === width && h === height)) return;
    width = w;
    height = h;
    const dpr = Math.min(window.devicePixelRatio || 1, 1.75);
    renderer.setPixelRatio(dpr);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    // Far enough back that the drawing covers the canvas, then closer by the zoom.
    distance = Math.max(1 / (2 * half), ASPECT / (2 * half * camera.aspect)) / zoom;
    uniforms.uScale.value = dpr * Math.max(0.7, Math.min(1.5, h / 900));
    uniforms.uDist.value = distance;
  }

  function onPointer(event) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width) return;
    pointer.tx = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.ty = ((event.clientY - rect.top) / rect.height) * 2 - 1;
    pointer.moved = true;
  }

  const observer = new IntersectionObserver((entries) => {
    visible = entries[0].isIntersecting;
  });
  observer.observe(canvas);
  window.addEventListener('pointermove', onPointer, { passive: true });

  const started = performance.now();
  let frame = requestAnimationFrame(render);

  function render(now) {
    frame = requestAnimationFrame(render);
    if (!visible || document.hidden) return;
    resize();
    if (!width) return;
    const t = (now - started) / 1000;
    uniforms.uTime.value = still ? STILL_TIME : t;
    uniforms.uReveal.value = still ? 1 : Math.min(1, t / REVEAL_SECONDS);

    pointer.x += (pointer.tx - pointer.x) * 0.05;
    pointer.y += (pointer.ty - pointer.y) * 0.05;
    const rect = canvas.getBoundingClientRect();
    const scrolled = Math.max(0, Math.min(1, -rect.top / Math.max(1, rect.height)));
    const drift = still ? 0 : t;

    group.rotation.x = -scrolled * 0.25 + pointer.y * 0.035;
    group.rotation.y = pointer.x * 0.05;
    group.rotation.z = Math.sin(drift * 0.07) * 0.02 + pointer.x * 0.02;
    group.position.x = -offset[0] * ASPECT + Math.sin(drift * 0.05) * 0.012;
    group.position.y = offset[1] + scrolled * 0.12;
    camera.position.set(0, 0, distance * (1 - scrolled * 0.18) + Math.sin(drift * 0.11) * 0.02);
    camera.lookAt(0, 0, 0);

    if (pointer.moved && Math.abs(pointer.tx) <= 1 && Math.abs(pointer.ty) <= 1) {
      uniforms.uPointer.value.set(
        pointer.x * half * distance * camera.aspect - group.position.x,
        -pointer.y * half * distance - group.position.y,
      );
    }
    renderer.render(scene, camera);
  }

  return () => {
    cancelAnimationFrame(frame);
    window.removeEventListener('pointermove', onPointer);
    observer.disconnect();
    points.geometry.dispose();
    material.dispose();
    renderer.dispose();
  };
}
