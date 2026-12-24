// Each instrument is a pure function of u in [0, 1), so every loop can be recorded frame by frame.
import * as THREE from 'three';

const TAU = Math.PI * 2, FLOOR = -3;
const V = (x, y, z = 0) => new THREE.Vector3(x, y, z);
const clamp = x => Math.min(1, Math.max(0, x));
export const ease = (u, a, b) => { const x = clamp((u - a) / (b - a)); return x * x * x * (x * (6 * x - 15) + 10); };
const mix = THREE.MathUtils.lerp, hash = (i, k = 0) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };
const PORCELAIN = new THREE.Color(0xefe4d2), BRASS = new THREE.Color(0xd79a45), CARMINE = new THREE.Color(0xc80a2c);
const during = (a, b, w = 0.04) => u => ease(u, a, a + w) * (1 - ease(u, b - w, b));

const brass = o => new THREE.MeshPhysicalMaterial({ color: 0xc9954a, metalness: 1, roughness: 0.24, clearcoat: 0.6, clearcoatRoughness: 0.2, ...o });
const china = o => new THREE.MeshPhysicalMaterial({ color: 0xefe6d8, roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.06, sheen: 0.4, ...o });
const red = o => new THREE.MeshPhysicalMaterial({ color: 0xb80a2a, roughness: 0.22, clearcoat: 1, emissive: 0x7a0318, emissiveIntensity: 0.5, ...o });
const bead = o => new THREE.MeshPhysicalMaterial({ roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.08, ...o });
// Real refraction. Whatever stands behind the glass is bent by it, and dispersion splits the light.
const glass = o => new THREE.MeshPhysicalMaterial({ color: 0xffffff, transmission: 1, roughness: 0.03, ior: 1.46, thickness: 0.5, dispersion: 4, attenuationColor: 0xf6e3d0, attenuationDistance: 7, ...o });

function mesh(geometry, material, at, shadow = true) {
  const m = new THREE.Mesh(geometry, material);
  if (at) m.position.copy(at);
  m.castShadow = shadow; m.receiveShadow = shadow;
  return m;
}
const ring = (r, w, m = brass()) => mesh(new THREE.TorusGeometry(r, w, 18, 220), m);
const flat = (r, w, y, m) => { const x = ring(r, w, m); x.rotation.x = Math.PI / 2; x.position.y = y; return x; };
const rod = (r, h, m, at) => mesh(new THREE.CylinderGeometry(r, r, h, 36), m, at);
function many(count, geometry, material) {
  const it = new THREE.InstancedMesh(geometry, material, count), o = new THREE.Object3D();
  it.frustumCulled = false; it.castShadow = true;
  for (let i = 0; i < count; i++) it.setColorAt(i, PORCELAIN);
  it.put = (i, p, s, c) => { o.position.copy(p); typeof s === 'number' ? o.scale.setScalar(Math.max(s, 1e-4)) : o.scale.copy(s); o.updateMatrix(); it.setMatrixAt(i, o.matrix); if (c) it.setColorAt(i, c); };
  it.done = () => { it.instanceMatrix.needsUpdate = true; it.instanceColor.needsUpdate = true; };
  return it;
}
function foot(g, r = 1.1, y = FLOOR) {
  const p = [[0, 0], [r, 0], [r, 0.08], [r * 0.94, 0.14], [r * 0.55, 0.2], [r * 0.3, 0.32], [0.12, 0.5], [0, 0.5]].map(([a, b]) => new THREE.Vector2(a, b));
  g.add(mesh(new THREE.LatheGeometry(p, 90), brass(), V(0, y)));
}
function arc(r0, r1, a0, a1, m, z = 0, depth = 0.08) {
  const s = new THREE.Shape(); s.absarc(0, 0, r1, a0, a1, false); s.absarc(0, 0, r0, a1, a0, true);
  return mesh(new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelSize: 0.012, bevelThickness: 0.012, curveSegments: 90 }), m, V(0, 0, z));
}

// ------------------------------------------------ 160 measured heights on an astrolabe, and two in metres
export function heights({ evidence }) {
  const g = new THREE.Group(), band = evidence.bands['human.height.adult'], seen = evidence.beads['human.height.adult'];
  const start = Math.PI * 1.17, sweep = Math.PI * 1.34, at = cm => start - cm / 310 * sweep, y0 = -0.45;
  const dial = new THREE.Group(); dial.position.y = y0; g.add(dial);
  dial.add(arc(2.98, 3.12, at(310), at(0), brass(), -0.06, 0.12), arc(0.42, 0.5, 0, TAU, brass()));
  dial.add(arc(2.8, 2.95, at(band.low), at(0), red()), arc(2.8, 2.95, at(310), at(band.high), red()), arc(2.8, 2.95, at(band.rare_high), at(band.rare_low), china()));
  const ticks = many(32, new THREE.BoxGeometry(0.018, 1, 0.03), brass());
  for (let i = 0; i < 32; i++) { const a = at(i * 10), o = new THREE.Object3D(), long = i % 5 ? 0.12 : 0.24; o.position.set(Math.cos(a) * (3.16 + long / 2), Math.sin(a) * (3.16 + long / 2), 0); o.rotation.z = a - Math.PI / 2; o.scale.y = long; o.updateMatrix(); ticks.setMatrixAt(i, o.matrix); ticks.setColorAt(i, new THREE.Color(1, 1, 1)); }
  dial.add(ticks);
  const boss = mesh(new THREE.SphereGeometry(0.36, 64, 48), glass({ thickness: 0.6, dispersion: 8 }), V(0, 0, 0.12)); dial.add(boss);
  const stem = rod(0.09, 2.2, brass(), V(0, FLOOR + 1.25, -0.12)); g.add(stem); foot(g, 1.3);
  const needle = mesh(new THREE.ConeGeometry(0.055, 2.5, 24), brass(), V(0, 1.25, 0)), hand = new THREE.Group(); hand.add(needle); hand.position.z = 0.16; dial.add(hand);
  const bins = {}, places = seen.map(cm => { const k = Math.round(cm / 2.4), d = bins[k] = (bins[k] ?? -1) + 1; return { a: at(k * 2.4), r: 2.66 - d * 0.112 }; });
  const it = many(162, new THREE.SphereGeometry(0.054, 20, 16), bead()); dial.add(it);
  const slips = [[1.72, 172], [1.58, 158]], p = V(0, 0), c = new THREE.Color();
  const tags = [
    { text: '0', at: V(...polar(at(0), 3.62, y0)), show: () => 0.8 }, { text: '300 cm', at: V(...polar(at(300), 3.72, y0)), show: () => 0.8 },
    { text: 'usual', at: V(...polar(at(169), 3.62, y0)), show: () => 1 },
    { text: '1.72, 1.58 cm', cls: 'big carmine', at: V(1.2, -1.6, 0.4), show: during(0.12, 0.42) },
    { text: '172, 158 cm', cls: 'big brass', at: V(1.2, -1.6, 0.4), show: during(0.62, 0.96) },
  ];
  return { group: g, tags, z: 11.6, update(u) {
    const back = 1 - ease(u, 0.95, 1);
    places.forEach(({ a, r }, i) => { const t = ease(u, hash(i) * 0.06, 0.05 + hash(i) * 0.1) * back; it.put(i, p.set(Math.cos(a) * r, Math.sin(a) * r, 0.05), mix(0.25, 1, t), PORCELAIN); });
    const move = ease(u, 0.42, 0.62);
    slips.forEach(([cm, true_], i) => { const a = mix(at(cm + i * 9), at(true_), move), r = 2.62 - Math.sin(move * Math.PI) * 1.2 - move * (i ? 1.35 : 1.6); it.put(160 + i, p.set(Math.cos(a) * r, Math.sin(a) * r, 0.2), 1.9, c.copy(CARMINE).lerp(BRASS, move)); });
    it.done();
    hand.rotation.z = mix(at(2), at(172), move * back) - Math.PI / 2; g.rotation.y = Math.sin(u * TAU) * 0.13;
  } };
}
const polar = (a, r, y) => [Math.cos(a) * r, Math.sin(a) * r + y, 0.1];

// ------------------------------------------------ 98.6 in a Celsius column
export function thermometer({ evidence }) {
  const g = new THREE.Group(), band = evidence.bands['human.temperature.body'], y = t => -2.0 + t / 105 * 4.6;
  const readings = [36.8, 37.1, 98.6, 36.5, 99.1, 39.9, 36.9];
  foot(g, 1.5);
  const outer = mesh(new THREE.CapsuleGeometry(0.42, 4.7, 24, 72), glass({ thickness: 0.35 }), V(0, 0.32)), bulb = mesh(new THREE.SphereGeometry(0.62, 64, 48), glass({ thickness: 0.6 }), V(0, -2.12));
  const core = mesh(new THREE.SphereGeometry(0.4, 48, 32), red({ emissiveIntensity: 0.9 }), V(0, -2.12)), column = rod(0.13, 1, red({ emissiveIntensity: 0.9 }));
  g.add(outer, bulb, core, column);
  for (const x of [-1.15, 1.15]) g.add(rod(0.045, 5.6, brass(), V(x, -0.1, -0.25)));
  const top = mesh(new THREE.TorusGeometry(0.62, 0.05, 20, 90), red({ emissiveIntensity: 1.1 }), V(0, y(band.high))); top.rotation.x = Math.PI / 2; g.add(top);
  const usual = mesh(new THREE.CylinderGeometry(0.57, 0.57, y(band.rare_high) - y(band.rare_low), 64, 1, true), brass({ side: THREE.DoubleSide }), V(0, y(36.5))); g.add(usual);
  for (let i = 0; i <= 10; i++) for (const x of [-1, 1]) g.add(mesh(new THREE.BoxGeometry(i % 5 ? 0.18 : 0.34, 0.022, 0.03), brass(), V(x * (i % 5 ? 1.02 : 0.95), y(i * 10), -0.2), false));
  const it = many(readings.length, new THREE.SphereGeometry(0.13, 32, 24), bead()); g.add(it);
  const p = V(0, 0), c = new THREE.Color(), show = during(0.62, 0.95);
  const tags = [
    { text: `limit ${band.high} °C`, cls: 'carmine', at: V(-2.05, y(band.high) + 0.12), show: () => 1 },
    { text: '98.6, 99.1', cls: 'big carmine', at: V(2.25, y(98.6)), show: during(0.08, 0.44) },
    { text: '37.0, 37.3 °C', cls: 'big brass', at: V(-2.35, y(26)), show },
  ];
  return { group: g, tags, z: 11.4, small: 1.3, update(u) {
    const fall = ease(u, 0.42, 0.6) * (1 - ease(u, 0.95, 1)), level = mix(98.6, 37, fall), bottom = -2.12, h = y(level) - bottom;
    column.scale.y = h; column.position.y = bottom + h / 2;
    readings.forEach((t, i) => { const wrong = t > 50, v = wrong ? mix(t, (t - 32) / 1.8, fall) : t, a = i / readings.length * TAU + u * TAU; it.put(i, p.set(Math.cos(a) * 0.86, y(v), Math.sin(a) * 0.86), wrong ? 1.25 : 1, wrong ? c.copy(CARMINE).lerp(BRASS, fall) : PORCELAIN); });
    it.done(); top.scale.setScalar(1 + 0.05 * Math.sin(u * TAU * 3) * (1 - fall));
  } };
}

// ------------------------------------------------ one rod for each of 160 pressure readings
export function pressure({ evidence }) {
  const g = new THREE.Group(), band = evidence.bands['weather.pressure.sea_level'], seen = evidence.beads['weather.pressure.sea_level'];
  const y = p => -2.35 + (p - 840) / 270 * 4.9, R = 3.05;
  const it = many(seen.length, new THREE.CylinderGeometry(0.036, 0.036, 1, 14), brass({ roughness: 0.3 })), caps = many(seen.length, new THREE.SphereGeometry(0.066, 20, 14), bead()); g.add(it, caps);
  g.add(flat(R, 0.045, y(band.low), red({ emissiveIntensity: 1 })), flat(R, 0.045, y(band.high), red({ emissiveIntensity: 1 })), flat(R + 0.14, 0.012, y(band.rare_low), china()), flat(R + 0.14, 0.012, y(band.rare_high), china()));
  const base = mesh(new THREE.CylinderGeometry(R + 0.35, R + 0.5, 0.28, 140), brass({ roughness: 0.35 }), V(0, FLOOR + 0.14)); g.add(base);
  const flask = mesh(new THREE.SphereGeometry(1.18, 96, 64), glass({ thickness: 1.8, ior: 1.42 }), V(0, 0.1)); g.add(flask, rod(0.1, 2.1, brass(), V(0, -1.95)));
  const tags = [
    { text: `${band.high.toLocaleString('en')} hPa, never exceeded`, cls: 'carmine', at: V(0, y(band.high) + 0.62, 0), show: () => 1 },
    { text: `${band.low} hPa, never reached`, cls: 'carmine', at: V(0, FLOOR - 0.5, R + 0.8), show: () => 1 },
    { text: `usual, ${band.rare_low} to ${band.rare_high.toLocaleString('en')}`, at: V(0, y(1072), 0), show: during(0.35, 0.92) },
  ];
  const p = V(0, 0), s = V(1, 1, 1), bottom = FLOOR + 0.28;
  return { group: g, tags, z: 16.2, lift: 3.4, mid: -0.45, update(u) {
    const turn = u * TAU / 4;
    seen.forEach((v, i) => {
      const a = i / seen.length * TAU + turn, grow = ease(u, hash(i, 2) * 0.12, 0.12 + hash(i, 2) * 0.16) * (1 - ease(u, 0.94, 1)), top = mix(bottom + 0.1, y(v), grow), rare = v < band.rare_low || v > band.rare_high;
      it.put(i, p.set(Math.cos(a) * R, (top + bottom) / 2, Math.sin(a) * R), s.set(1, top - bottom, 1), new THREE.Color(1, 1, 1));
      caps.put(i, p.set(Math.cos(a) * R, top, Math.sin(a) * R), rare ? 1.5 : 1, rare ? BRASS : PORCELAIN);
    });
    it.done(); caps.done(); flask.position.y = 0.1 + Math.sin(u * TAU) * 0.05;
  } };
}

// ------------------------------------------------ the same patient, clipped and explained
export function balance({ evidence }) {
  const g = new THREE.Group(), clipped = evidence.clinops.height_after[1], told = evidence.demo.columns[0].guesses[0].readings[0], per = 2.5 / 172;
  foot(g, 1.15); g.add(rod(0.1, 5.0, brass(), V(0, -0.4)), mesh(new THREE.SphereGeometry(0.2, 48, 32), glass({ thickness: 0.4 }), V(0, 2.32)));
  const beam = new THREE.Group(); beam.position.y = 2.0; g.add(beam);
  const bar = rod(0.06, 5.0, brass()); bar.rotation.z = Math.PI / 2; beam.add(bar);
  const pans = [-1, 1].map(k => {
    const pan = new THREE.Group(), n = 3; g.add(pan);
    pan.add(mesh(new THREE.CylinderGeometry(0.98, 0.72, 0.12, 90), glass({ thickness: 0.3 }), V(0, -3.62)), flat(0.98, 0.025, -3.55));
    for (let i = 0; i < n; i++) { const a = i / n * TAU + 0.5, from = V(0, 0), to = V(Math.cos(a) * 0.96, -3.55, Math.sin(a) * 0.96), w = rod(0.012, from.distanceTo(to), brass(), from.clone().add(to).multiplyScalar(0.5)); w.quaternion.setFromUnitVectors(V(0, 1), to.clone().sub(from).normalize()); pan.add(w); }
    const h = (k < 0 ? clipped : told) * per, body = mesh(new THREE.CylinderGeometry(0.3, 0.3, 1, 8), k < 0 ? red({ flatShading: true }) : china({ flatShading: true })); pan.add(body);
    return { k, pan, body, h };
  });
  const tags = [
    { text: `${clipped} cm`, cls: 'big carmine', at: V(-2.55, FLOOR - 0.1, 0.6), show: during(0.24, 0.95) },
    { text: `${told} cm`, cls: 'big brass', at: V(2.55, FLOOR - 0.1, 0.6), show: during(0.44, 0.95) },
    { text: 'the file says 1.72', at: V(0, 3.05), show: () => 1 },
  ];
  return { group: g, tags, z: 12.2, update(u) {
    const down = 1 - ease(u, 0.94, 1), a = ease(u, 0.08, 0.24) * down, b = ease(u, 0.28, 0.46) * down, tilt = 0.13 * a - 0.24 * b + Math.sin(u * TAU * 3) * 0.012;
    beam.rotation.z = tilt;
    pans.forEach(({ k, pan, body, h }) => { pan.position.set(k * 2.45 * Math.cos(tilt), 2 + k * 2.45 * Math.sin(tilt) + 0.75, 0); const s = Math.max(0.001, h * (k < 0 ? a : b)); body.scale.y = s; body.position.y = -3.55 + s / 2; });
    pans.forEach(({ pan }) => { pan.position.y -= 0.75; }); g.rotation.y = Math.sin(u * TAU) * 0.1;
  } };
}

// ------------------------------------------------ every genuine value of the unseen survey, a hundred to a bead
export function genuine({ evidence }) {
  const g = new THREE.Group(), t = evidence.people.total, n = Math.floor(t.values / 100), rare = Math.round(t.rare / 100), R = 2.25;
  const it = many(n, new THREE.SphereGeometry(0.052, 14, 10), bead()); g.add(it); foot(g, 1.3);
  g.add(rod(0.08, 0.6, brass(), V(0, FLOOR + 0.6)), mesh(new THREE.SphereGeometry(1.25, 96, 64), glass({ thickness: 2.2, ior: 1.5, dispersion: 6 }), V(0, 0.12)));
  const rings = [[2.62, 0.04, 0.35, 0.2], [2.78, 0.025, -0.6, 0.5], [2.92, 0.05, 1.2, -0.3]].map(([r, w, x, z]) => { const o = ring(r, w); o.position.y = 0.12; o.rotation.set(x, 0, z); g.add(o); return o; });
  const p = V(0, 0), step = Math.floor(n / rare);
  const tags = [
    { text: `${rare} beads of rare values`, cls: 'brass', at: V(0, 3.45), show: during(0.4, 0.94) },
  ];
  return { group: g, tags, z: 12.4, update(u) {
    const turn = u * TAU / 2;
    for (let i = 0; i < n; i++) {
      const h = 1 - 2 * (i + 0.5) / n, a = i * 2.399963 + turn, r = Math.sqrt(1 - h * h), odd = i % step === 7 && i / step < rare, come = ease(u, hash(i) * 0.14, 0.12 + hash(i) * 0.16) * (1 - ease(u, 0.95, 1)), q = mix(3.4 + hash(i, 3), R, come), hot = odd ? ease(u, 0.32, 0.42) : 0;
      it.put(i, p.set(Math.cos(a) * r * q, h * q + 0.12, Math.sin(a) * r * q), come * (1 + hot * 1.5), hot > 0.5 ? BRASS : PORCELAIN);
    }
    it.done(); rings.forEach((o, i) => { o.rotation.y = u * TAU * (i % 2 ? -1 : 1); });
  } };
}

// ------------------------------------------------ 73 ways to get the unit wrong
export function mistakes({ evidence }) {
  const g = new THREE.Group(), each = [...evidence.planted.each].sort((a, b) => b.named / b.planted - a.named / a.planted), n = each.length;
  g.add(mesh(new THREE.CylinderGeometry(3.7, 3.85, 0.2, 140), brass({ roughness: 0.38, color: 0x7d5a2c }), V(0, FLOOR + 0.1)));
  const shape = new THREE.CylinderGeometry(0.15, 0.15, 1, 6), missed = each.filter(e => e.named / e.planted < 0.1).length;
  const sets = [[china({ flatShading: true, color: 0xcdbfae }), e => e >= 0.95], [brass({ flatShading: true }), e => e >= 0.1 && e < 0.95], [red({ flatShading: true, emissiveIntensity: 0.9 }), e => e < 0.1]].map(([m, own]) => { const items = each.map((e, i) => ({ share: e.named / e.planted, i })).filter(e => own(e.share)); const it = many(items.length, shape, m); g.add(it); return { it, items }; });
    const p = V(0, 0), s = V(1, 1, 1), white = new THREE.Color(1, 1, 1);
  const tags = [
    { text: `${each.filter(e => e.named / e.planted >= 0.95).length} kinds, nearly always named`, cls: 'big', at: V(0, 0.95, 0), show: during(0.3, 0.92) },
    { text: `${missed} kinds slip through`, cls: 'big carmine', at: V(0, FLOOR - 0.5, 3.9), show: during(0.45, 0.94) },
  ];
  return { group: g, tags, z: 14.4, lift: 3.2, mid: -1.35, update(u) {
    for (const { it, items } of sets) {
      items.forEach(({ share, i }, k) => { const q = Math.sqrt((i + 1.5) / (n + 1)), a = i * 2.399963 + u * TAU / 6, up = ease(u, 0.02 + i / n * 0.2, 0.14 + i / n * 0.2) * (1 - ease(u, 0.95, 1)), h = 0.1 + 2.5 * share * up; it.put(k, p.set(Math.cos(a) * q * 3.4, FLOOR + 0.2 + h / 2, Math.sin(a) * q * 3.4), s.set(1, h, 1), white); });
      it.done();
    }
  } };
}

// ------------------------------------------------ 80 quantities, one planet each
export function registry({ evidence }) {
  const g = new THREE.Group(), domains = Object.entries(evidence.registry.domains).sort((a, b) => a[1] - b[1]), y = 0.1;
  foot(g, 1.5); g.add(rod(0.09, 2.6, brass(), V(0, FLOOR + 1.5)));
  const sun = mesh(new THREE.SphereGeometry(0.72, 96, 64), glass({ thickness: 1.3, ior: 1.6, dispersion: 8 }), V(0, y)), heart = mesh(new THREE.SphereGeometry(0.13, 48, 32), red({ emissiveIntensity: 2.2 }), V(0, y)); g.add(sun, heart);
  const orbits = domains.map(([name, count], k) => {
    const r = 1.15 + k * 0.47, o = new THREE.Group(), it = many(count, new THREE.SphereGeometry(name === 'human' ? 0.12 : 0.15, 32, 24), bead()); o.position.y = y; o.rotation.set(0.1 * Math.sin(k * 2.1), 0, 0.12 * Math.cos(k * 1.7)); o.add(flat(r, 0.014, 0), it); g.add(o); return { r, o, it, count, k };
  });
  const p = V(0, 0), tags = [{ text: `${evidence.registry.domains.human} describe people`, cls: 'big', at: V(-2.0, -1.9, 0), show: during(0.12, 0.92) }, { text: 'weather, geography, money', cls: 'brass', at: V(0, 1.95, -2.4), show: during(0.3, 0.92) }];
  return { group: g, tags, z: 12.6, lift: 3.4, small: 1.15, mid: -0.3, update(u) {
    for (const { r, it, count, k } of orbits) { for (let i = 0; i < count; i++) { const a = (i / count + u / (count < 4 ? 1 : count) * (count < 4 ? 1 : 3)) * TAU * (1); it.put(i, p.set(Math.cos(a) * r, 0, Math.sin(a) * r), 1, k === orbits.length - 1 ? PORCELAIN : k % 2 ? BRASS : CARMINE); } it.done(); }
    heart.scale.setScalar(1 + 0.08 * Math.sin(u * TAU * 2));
  } };
}
