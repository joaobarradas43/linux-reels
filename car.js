// An original single-seater and GT car. No real team, sponsor or helmet design.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
const std = (c, r = .45, m = .1, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, ...o });
const mesh = (g, m, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = true; o.receiveShadow = true; return o; };
const rbox = (w, h, d, m, x, y, z, r = .03) => mesh(new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2.01, h / 2.01, d / 2.01)), m, x, y, z);
const tube = (pts, r, m, seg = 40) => mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))), seg, r, 10), m);
const rod = (a, b, r, m) => { const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), o = mesh(new THREE.CylinderGeometry(r, r, A.distanceTo(B), 8), m); o.position.copy(A).lerp(B, .5); o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.sub(A).normalize()); return o; };
// loft: cross sections along z -> smooth body. sec = [z, halfWidth, yBottom, yTop, squareness]
function loft(secs, m, n = 28) {
  const V = [], I = [];
  secs.forEach(([z, w, b, t, q = .6]) => { for (let i = 0; i <= n; i++) { const a = i / n * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), e = v => Math.sign(v) * Math.abs(v) ** q; V.push(w * e(c), (b + t) / 2 + (t - b) / 2 * e(s), z); } });
  for (let j = 0; j < secs.length - 1; j++) for (let i = 0; i < n; i++) { const a = j * (n + 1) + i, b = a + n + 1; I.push(a, a + 1, b, b, a + 1, b + 1); }
  for (const [j, f] of [[0, 1], [secs.length - 1, 0]]) { const o = V.length / 3, [z, , b, t] = secs[j]; for (let i = 0; i <= n; i++) V.push(...V.slice((j * (n + 1) + i) * 3, (j * (n + 1) + i) * 3 + 3)); V.push(0, (b + t) / 2, z); for (let i = 0; i < n; i++) f ? I.push(o + i, o + i + 1, o + n + 1) : I.push(o + i + 1, o + i, o + n + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(V, 3)); g.setIndex(I); g.computeVertexNormals();
  m = m.clone(); m.side = THREE.DoubleSide; return mesh(g, m);
}
export function decal(txt, w, h, { fg = '#fff', bg = null, font = 'italic 900 92px "Arial Black", Arial, sans-serif' } = {}) {
  const c = document.createElement('canvas'); c.width = 512; c.height = Math.round(512 * h / w); const x = c.getContext('2d');
  if (bg) { x.fillStyle = bg; x.fillRect(0, 0, c.width, c.height); }
  x.font = font; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = fg; const k = Math.min(1.6, (c.width * .92) / x.measureText(txt).width, c.height * .8 / 92); x.translate(c.width / 2, c.height / 2); x.scale(k, k); x.fillText(txt, 0, 6);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const o = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, transparent: !bg, roughness: .5, polygonOffset: true, polygonOffsetFactor: -2 })); return o;
}
function wheel(r, w, band) {
  const g = new THREE.Group(), tyre = std('#141416', .85, 0), rim = std('#26262b', .35, .7);
  const pr = [[r * .62, -w / 2], [r * .93, -w / 2], [r * .985, -w * .44], [r, -w * .36], [r, w * .36], [r * .985, w * .44], [r * .93, w / 2], [r * .62, w / 2]].map(p => new THREE.Vector2(...p));
  const t = mesh(new THREE.LatheGeometry(pr, 44), tyre); t.rotation.z = Math.PI / 2; const spin = new THREE.Group(); spin.add(t);
  for (const s of [-1, 1]) { const b = mesh(new THREE.TorusGeometry(r * .82, .012, 6, 44, Math.PI * .78), new THREE.MeshStandardMaterial({ color: band, roughness: .6, emissive: band, emissiveIntensity: .25 })); b.rotation.y = Math.PI / 2; b.position.x = s * (w / 2 + .001); const b2 = b.clone(); b2.rotation.x = Math.PI; b2.rotation.order = 'YXZ'; spin.add(b); const g2 = new THREE.Group(); g2.rotation.x = Math.PI; g2.add(b2); b2.rotation.set(0, Math.PI / 2, 0); spin.add(g2); const cap = mesh(new THREE.CylinderGeometry(r * .63, r * .63, .012, 32), rim); cap.rotation.z = Math.PI / 2; cap.position.x = s * w * .44; spin.add(cap); }
  for (let i = 0; i < 6; i++) { const s = mesh(new THREE.BoxGeometry(w * .96, .035, r * 1.15), std('#55565e', .4, .6)); s.rotation.x = i * Math.PI / 6; spin.add(s); }
  g.add(spin); g.spin = spin; return g;
}
export function f1Car(P) { // P: {body, accent, dark, helmet, name, num}; forward is +z, origin on the ground between the axles
  const g = new THREE.Group(), body = std(P.body, .28, .35), acc = std(P.accent, .35, .1), dark = std('#0c0d10', .5, .3), carbon = std('#17181c', .55, .35), metal = std('#7b7e87', .3, .8);
  const add = (...o) => o.forEach(x => g.add(x));
  // floor, nose, tub, sidepods, engine cover
  add(rbox(1.42, .05, 3.0, carbon, 0, .07, -.35, .02));
  add(loft([[2.72, .07, .16, .24], [2.5, .13, .15, .30], [2.0, .19, .17, .43], [1.5, .24, .18, .55], [1.0, .30, .15, .64], [.62, .35, .12, .67], [.5, .36, .12, .60]], body));
  add(loft([[.5, .36, .1, .60], [.1, .37, .1, .56], [-.35, .38, .1, .58]], body)); // cockpit tub, open on top visually
  add(loft([[-.32, .24, .3, .74], [-.45, .23, .3, .98], [-.8, .22, .3, .96], [-1.5, .15, .28, .72], [-2.15, .08, .28, .5]], body));
  add(loft([[-.42, .10, .74, .99], [-.40, .085, .76, .97]], dark)); // airbox mouth
  for (const s of [-1, 1]) {
    const pod = loft([[.42, .20, .22, .55, .45], [.2, .27, .14, .60, .45], [-.5, .27, .12, .56, .5], [-1.2, .18, .12, .42, .6], [-1.85, .07, .14, .3, .7]], body); pod.position.x = s * .52; add(pod);
    const mouth = loft([[.445, .17, .27, .52, .45], [.43, .18, .25, .54, .45]], dark); mouth.position.x = s * .52; add(mouth);
    const str = rbox(.035, .02, 1.25, acc, s * .56, .585, -.35, .008); str.rotation.x = .05; add(str);
    const n1 = rbox(.03, .012, 1.5, acc, s * .16, .53, 1.42, .005); n1.rotation.x = .19; n1.rotation.y = s * .075; add(n1);
    // mirrors
    add(rod([s * .33, .58, .62], [s * .62, .72, .66], .012, carbon)); const mir = rbox(.19, .075, .07, body, s * .68, .74, .66, .02); add(mir); const gl = rbox(.16, .052, .01, std('#9fb4c8', .1, .9), s * .68, .74, .622, .004); add(gl);
    // front suspension
    for (const [a, b] of [[[.2, .42, 1.75], [.72, .42, 1.62]], [[.22, .42, 1.25], [.72, .42, 1.58]], [[.2, .2, 1.8], [.72, .24, 1.62]], [[.24, .2, 1.25], [.72, .24, 1.58]], [[.2, .47, 1.5], [.72, .25, 1.6]]]) add(rod([s * a[0], a[1], a[2]], [s * b[0], b[1], b[2]], .014, carbon));
    for (const [a, b] of [[[.12, .42, -1.5], [.66, .42, -1.72]], [[.1, .42, -1.95], [.66, .42, -1.75]], [[.12, .2, -1.6], [.66, .24, -1.72]]]) add(rod([s * a[0], a[1], a[2]], [s * b[0], b[1], b[2]], .016, carbon));
    // front wing end plates, rear wing end plates, floor edge
    add(rbox(.025, .22, .42, acc, s * .95, .19, 2.55, .01)); add(rbox(.03, .55, .5, body, s * .5, .72, -2.25, .01)); add(rbox(.031, .12, .4, acc, s * .5, .9, -2.27, .01)); add(rbox(.02, .10, 1.6, acc, s * .71, .12, -.4, .008));
  }
  for (let i = 0; i < 4; i++) { const f = rbox(1.88, .014, .13, i == 3 ? acc : carbon, 0, .10 + i * .045, 2.72 - i * .12, .006); f.rotation.x = .1 + i * .11; add(f); }
  for (let i = 0; i < 2; i++) { const f = rbox(.98, .02, .28 - i * .08, i ? acc : body, 0, .86 + i * .1, -2.2 - i * .16, .008); f.rotation.x = .16 + i * .3; add(f); }
  add(rbox(.05, .5, .22, carbon, 0, .6, -2.12, .01));
  const rain = rbox(.09, .16, .03, new THREE.MeshStandardMaterial({ color: '#ff2418', emissive: '#ff2418', emissiveIntensity: 1.2 }), 0, .34, -2.32, .01); add(rain);
  // halo
  const halo = std('#101116', .35, .4); add(tube([[.33, .62, -.28], [.36, .80, -.05], [.30, .87, .28], [.13, .875, .56], [0, .872, .62], [-.13, .875, .56], [-.30, .87, .28], [-.36, .80, -.05], [-.33, .62, -.28]], .034, halo, 80));
  add(tube([[0, .865, .62], [0, .76, .80], [0, .62, .93]], .026, halo, 20));
  const bar = tube([[.305, .895, .26], [.14, .905, .555], [0, .905, .615], [-.14, .905, .555], [-.305, .895, .26]], .010, acc, 40); add(bar);
  const hl = decal(P.name, .27, .05, { fg: '#ffffff' }); hl.position.set(0, .885, .66 - .075); hl.rotation.set(-1.0, Math.PI, 0, 'YXZ'); hl.rotation.order = 'YXZ'; hl.rotation.set(-.75, Math.PI, 0); hl.rotation.set(-.62, Math.PI, 0); hl.position.set(0, .925, .578); add(hl);
  // nose number and side names
  const nn = decal(P.num, .30, .24, { fg: P.accent }); nn.rotation.order = 'YXZ'; nn.rotation.set(-Math.PI / 2 + .19, Math.PI, 0); nn.position.set(0, .640, 1.12); add(nn);
  for (const s of [-1, 1]) { const q = decal(P.name, .95, .2, { fg: P.accent }); q.rotation.y = s * Math.PI / 2; q.position.set(s * .80, .35, -.25); add(q); const f = decal(P.num, .34, .3, { fg: P.accent }); f.rotation.y = s * Math.PI / 2; f.position.set(s * .245, .74, -.75); add(f);
}
  // cockpit: seat well, wheel, gloves, helmet
  add(rbox(.5, .06, .75, dark, 0, .575, .1, .05)); for (const s of [-1, 1]) add(rbox(.12, .10, .72, std('#1d1e23', .9), s * .27, .61, .05, .045));
  const st = new THREE.Group(); st.position.set(0, .715, .43); st.rotation.x = -.62; st.scale.setScalar(1.12); g.add(st);
  st.add(rbox(.27, .13, .03, carbon, 0, 0, 0, .012)); for (const s of [-1, 1]) { st.add(rbox(.045, .16, .045, std('#202127', .9), s * .145, 0, 0, .02)); const gl = mesh(new THREE.SphereGeometry(.052, 18, 14), std(P.accent, .7), s * .148, .012, -.022); gl.scale.set(.85, 1.15, 1); st.add(gl); }
  const dc = document.createElement('canvas'); dc.width = 256; dc.height = 128; const dt = new THREE.CanvasTexture(dc); dt.colorSpace = THREE.SRGBColorSpace; const ds = new THREE.Mesh(new THREE.PlaneGeometry(.125, .066), new THREE.MeshBasicMaterial({ map: dt })); ds.rotation.y = Math.PI; ds.position.set(0, .022, -.017); st.add(ds);
  for (let i = 0; i < 8; i++) st.add(mesh(new THREE.SphereGeometry(.007, 8, 6), std(['#ff4d3a', '#ffd23a', '#38d67a', '#3aa0ff'][i % 4], .5), (i % 2 ? 1 : -1) * (.082 + (i % 3) * .012), -.035 + Math.floor(i / 2) * .024, -.018));
  for (const s of [-1, 1]) add(tube([[s * .26, .60, -.12], [s * .27, .64, .1], [s * .17, .70, .37]], .05, std('#15161b', .85), 14));
  const hm = new THREE.Group(); hm.position.set(0, .725, -.14); g.add(hm);
  const hc = document.createElement('canvas'); hc.width = 1024; hc.height = 512; const hx = hc.getContext('2d'); hx.fillStyle = P.helmet; hx.fillRect(0, 0, 1024, 512); hx.fillStyle = P.accent; // chevrons over the crown
  for (let i = 0; i < 16; i++) { hx.beginPath(); const x0 = i * 64; hx.moveTo(x0, 60); hx.lineTo(x0 + 32, 150); hx.lineTo(x0 + 64, 60); hx.lineTo(x0 + 64, 105); hx.lineTo(x0 + 32, 195); hx.lineTo(x0, 105); hx.fill(); } hx.fillStyle = '#fff'; hx.fillRect(0, 238, 1024, 14); hx.fillStyle = P.accent; hx.fillRect(0, 0, 1024, 30);
  const ht = new THREE.CanvasTexture(hc); ht.colorSpace = THREE.SRGBColorSpace; const hs = mesh(new THREE.SphereGeometry(.142, 40, 28), new THREE.MeshPhysicalMaterial({ map: ht, roughness: .22, clearcoat: 1, clearcoatRoughness: .08 })); hs.scale.set(.94, 1.02, 1.12); hm.add(hs);
  const vis = mesh(new THREE.SphereGeometry(.144, 30, 12, Math.PI * .5 - 1.15, 2.3, 1.25, .5), std('#0b0c10', .08, .8)); vis.scale.set(.95, 1.02, 1.13); hm.add(vis);
  const W = []; for (const [x, z, r, w, fr] of [[.79, 1.6, .355, .31, 1], [-.79, 1.6, .355, .31, 1], [.76, -1.75, .36, .40, 0], [-.76, -1.75, .36, .40, 0]]) { const q = wheel(r, w, P.band || '#ff3b2f'); q.position.set(x, r, z); q.front = fr; q.r = r; g.add(q); W.push(q); if (fr) { const d = rbox(.30, .02, .34, carbon, 0, r + .055, -.04, .008); q.add(d); } }
  let last = ''; g.tick = (dist, steer, info) => {
    W.forEach(q => { q.spin.rotation.x = (dist / q.r) % (Math.PI * 2); if (q.front) q.rotation.y = steer; }); st.rotation.z = -steer * 5.5; hm.rotation.z = -info.g * .035; hm.rotation.y = steer * 1.2; rain.material.emissiveIntensity = info.brk > .1 ? 3 : .5;
    const k = info.gear + '|' + Math.round(info.v) + '|' + Math.round(info.rev * 12); if (k !== last) { last = k; const x = dc.getContext('2d'); x.fillStyle = '#05070a'; x.fillRect(0, 0, 256, 128); for (let i = 0; i < 12; i++) { x.fillStyle = i < info.rev * 12 ? (i < 5 ? '#33e07a' : i < 9 ? '#ff4433' : '#5a7bff') : '#1b1f27'; x.fillRect(8 + i * 20, 6, 16, 16); } x.fillStyle = '#fff'; x.textAlign = 'center'; x.font = '900 84px Arial'; x.fillText(info.gear, 128, 104); x.font = '700 30px Arial'; x.fillStyle = P.accent; x.fillText(Math.round(info.v), 45, 90); x.fillText('ERS', 212, 90); dt.needsUpdate = true; }
  };
  g.helmetGroup = hm; return g;
}
export function gtCar(P) {
  const g = new THREE.Group(), body = std(P.body, .28, .3), acc = std(P.accent, .4), glass = std('#0d1117', .08, .7), dark = std('#131419', .6);
  g.add(loft([[2.28, .72, .16, .42, .4], [2.1, .9, .12, .58, .4], [1.4, .97, .12, .78, .4], [.7, .95, .12, .84, .35], [-.6, .95, .12, .88, .35], [-1.5, .99, .12, .90, .4], [-2.1, .93, .2, .84, .4], [-2.26, .85, .3, .74, .4]], body));
  g.add(loft([[.85, .72, .7, .82, .5], [.2, .66, .7, 1.18, .45], [-.5, .64, .7, 1.22, .45], [-1.2, .58, .7, 1.08, .5], [-1.75, .5, .7, .88, .5]], glass)); g.add(loft([[.12, .56, 1.0, 1.20, .4], [-.5, .56, 1.0, 1.245, .4], [-1.0, .5, 1.0, 1.15, .4]], body));
  g.add(rbox(1.86, .03, .34, dark, 0, 1.22, -2.1, .01)); for (const s of [-1, 1]) { g.add(rbox(.03, .24, .4, acc, s * .92, 1.2, -2.1, .01)); g.add(rbox(.04, .36, .1, dark, s * .5, 1.04, -2.05, .01)); g.add(rbox(.36, .05, .02, new THREE.MeshStandardMaterial({ color: '#ff2a1c', emissive: '#ff2a1c', emissiveIntensity: 1.6 }), s * .62, .66, -2.275, .008)); g.add(rbox(.26, .08, .1, new THREE.MeshStandardMaterial({ color: '#fff', emissive: '#fff6da', emissiveIntensity: 1.4 }), s * .68, .52, 2.12, .02)); g.add(rbox(.12, .02, 3.6, acc, s * .3, .895, -.2, .005)); const q = decal(P.num, .55, .42, { fg: '#111', bg: '#ffffff' }); q.rotation.y = s * Math.PI / 2; q.position.set(s * .975, .52, 0); g.add(q); }
  const q = decal(P.num, .5, .34, { fg: '#111', bg: '#ffffff' }); q.rotation.y = Math.PI; q.position.set(0, .58, -2.29); g.add(q);
  const W = []; for (const [x, z, f] of [[.88, 1.38, 1], [-.88, 1.38, 1], [.89, -1.38, 0], [-.89, -1.38, 0]]) { const w = wheel(.35, .3, '#e9e9e9'); w.position.set(x, .35, z); w.front = f; g.add(w); W.push(w); }
  g.tick = (d, st) => W.forEach(w => { w.spin.rotation.x = (d / .35) % 6.28318; if (w.front) w.rotation.y = st; }); return g;
}
// A generic five-door hatchback for the road-car duels. No badge, no real model.
export function roadCar(P) {
  const g = new THREE.Group(), body = std(P.body, .25, .35), glass = std('#0e141b', .08, .7), dark = std('#15161a', .7), lamp = (c, e) => new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: e });
  g.add(loft([[2.06, .66, .30, .60, .4], [1.96, .80, .22, .70, .4], [1.55, .87, .18, .84, .4], [.95, .89, .18, .93, .35], [-.4, .89, .18, .95, .35], [-1.5, .88, .20, .96, .35], [-1.98, .82, .28, .94, .4], [-2.08, .74, .36, .86, .4]], body));
  g.add(loft([[1.02, .70, .86, .94, .5], [.35, .68, .86, 1.34, .4], [-.4, .67, .86, 1.42, .4], [-1.35, .64, .86, 1.36, .4], [-1.92, .60, .86, 1.00, .5]], glass));
  g.add(loft([[.26, .60, 1.28, 1.40, .4], [-.4, .61, 1.30, 1.465, .4], [-1.35, .58, 1.26, 1.42, .4], [-1.62, .55, 1.24, 1.34, .4]], body));
  g.add(rbox(1.16, .03, .2, body, 0, 1.40, -1.66, .01)); g.add(rbox(1.5, .16, .05, dark, 0, .34, -2.07, .02)); g.add(rbox(1.3, .16, .05, dark, 0, .36, 2.05, .02));
  for (const s of [-1, 1]) { g.add(rod([s * .74, .93, .62], [s * .64, 1.33, .12], .025, body)); g.add(rod([s * .70, .93, -.45], [s * .645, 1.38, -.45], .03, body)); g.add(rod([s * .70, .93, -1.72], [s * .60, 1.33, -1.42], .06, body)); g.add(rbox(.16, .11, .09, body, s * .98, .98, .62, .03)); g.add(rbox(.30, .13, .06, lamp('#ff2a1c', 1.3), s * .60, .78, -2.045, .02)); g.add(rbox(.30, .11, .12, lamp('#fff3d8', 1.2), s * .62, .64, 1.96, .03)); g.add(rbox(.02, .05, 2.6, P.accentMat || std(P.accent, .4), s * .892, .40, -.1, .005)); }
  const q = decal('GHOST', .52, .12, { fg: '#111', bg: '#f4f4ee' }); q.rotation.y = Math.PI; q.position.set(0, .60, -2.10); g.add(q);
  const W = []; for (const [x, z, f] of [[.80, 1.30, 1], [-.80, 1.30, 1], [.80, -1.30, 0], [-.80, -1.30, 0]]) { const w = wheel(.325, .22, '#3a3b40'); w.position.set(x, .325, z); w.front = f; g.add(w); W.push(w); }
  g.tick = (d, st) => W.forEach(w => { w.spin.rotation.x = (d / .325) % 6.28318; if (w.front) w.rotation.y = st; }); return g;
}
