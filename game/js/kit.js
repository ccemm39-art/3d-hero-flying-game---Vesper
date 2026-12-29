// Small modelling kit: primitives with per-vertex colour, roughness, metalness and glow, merged into one mesh.
import * as THREE from 'three';
import { std, hook, PARS, U } from './gfx.js';
export const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const M = new THREE.Matrix4(), E = new THREE.Euler(), Q = new THREE.Quaternion(), S = new THREE.Vector3(), P = new THREE.Vector3(), N3 = new THREE.Matrix3(), v = new THREE.Vector3();
export class Kit {
  constructor() { this.p = []; this.n = []; this.c = []; this.m = []; this.u = []; this.i = []; }
  add(g, col, o = {}) {
    const { at = [0, 0, 0], rot = [0, 0, 0], s = [1, 1, 1], rough = .6, metal = 0, glow = 0, tint = 0, mat } = o; M.compose(P.set(...at), Q.setFromEuler(E.set(...rot)), S.set(...(typeof s === 'number' ? [s, s, s] : s))); if (mat) M.premultiply(mat); N3.getNormalMatrix(M); const c = col.isColor ? col : new THREE.Color(col), b = this.p.length / 3, pos = g.attributes.position, nor = g.attributes.normal, uv = g.attributes.uv, flip = M.determinant() < 0;
    for (let i = 0; i < pos.count; i++) { v.fromBufferAttribute(pos, i).applyMatrix4(M); this.p.push(v.x, v.y, v.z); v.fromBufferAttribute(nor, i).applyMatrix3(N3).normalize(); this.n.push(v.x, v.y, v.z); this.c.push(c.r, c.g, c.b, tint); this.m.push(rough, metal, glow); this.u.push(uv ? uv.getX(i) : 0, uv ? uv.getY(i) : 0); }
    const ix = g.index ? g.index.array : null, n = ix ? ix.length : pos.count; for (let i = 0; i < n; i += 3) { const a = ix ? ix[i] : i, d = ix ? ix[i + 1] : i + 1, e = ix ? ix[i + 2] : i + 2; flip ? this.i.push(b + a, b + e, b + d) : this.i.push(b + a, b + d, b + e); } return this;
  }
  box(w, h, d, col, o) { return this.add(new THREE.BoxGeometry(w, h, d), col, o); }
  bbox(w, h, d, r, col, o) { return this.add(rbox(w, h, d, r), col, o); }
  cyl(r0, r1, h, col, o = {}) { return this.add(new THREE.CylinderGeometry(r1, r0, h, o.seg || 14, 1, !!o.open), col, o); }
  sph(r, col, o = {}) { return this.add(new THREE.SphereGeometry(r, o.seg || 16, o.seg2 || 10), col, o); }
  tor(R, r, col, o = {}) { return this.add(new THREE.TorusGeometry(R, r, 8, o.seg || 24, o.arc || 6.2832), col, o); }
  lathe(pts, col, o = {}) { const g = new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(...p)), o.seg || 20); return this.add(g, col, o); }
  tube(pts, r, col, o = {}) { const c = new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p)), false, 'catmullrom', .3); return this.add(new THREE.TubeGeometry(c, o.n || pts.length * 4, r, o.seg || 6), col, o); }
  bar(a, b, r, col, o = {}) { const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), l = d.length(); const m = new THREE.Matrix4().compose(A.clone().add(B).multiplyScalar(.5), new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()), new THREE.Vector3(1, 1, 1)); return this.add(o.sq ? new THREE.BoxGeometry(r * 2, l, r * 2) : new THREE.CylinderGeometry(r, r, l, o.seg || 6), col, { ...o, mat: m }); }
  build() { const g = new THREE.BufferGeometry(), f = a => new Float32Array(a); g.setAttribute('position', new THREE.BufferAttribute(f(this.p), 3)); g.setAttribute('normal', new THREE.BufferAttribute(f(this.n), 3)); g.setAttribute('aC', new THREE.BufferAttribute(f(this.c), 4)); g.setAttribute('aM', new THREE.BufferAttribute(f(this.m), 3)); g.setAttribute('aUv', new THREE.BufferAttribute(f(this.u), 2)); g.setIndex(this.p.length / 3 > 65535 ? new THREE.BufferAttribute(new Uint32Array(this.i), 1) : new THREE.BufferAttribute(new Uint16Array(this.i), 1)); g.computeBoundingSphere(); return g; }
}
export function rbox(w, h, d, r = .05, seg = 2) {         // rounded box with smooth normals
  const g = new THREE.BoxGeometry(w, h, d, seg * 2 + 1, seg * 2 + 1, seg * 2 + 1), p = g.attributes.position, n = g.attributes.normal, H = [w / 2 - r, h / 2 - r, d / 2 - r], k = seg * 2 + 1, sz = [w, h, d];
  for (let i = 0; i < p.count; i++) { const a = [p.getX(i), p.getY(i), p.getZ(i)]; for (let c = 0; c < 3; c++) { const t = Math.round((a[c] / sz[c] + .5) * k); a[c] = t <= seg ? -H[c] - r * Math.cos(t / seg * Math.PI / 2) ** .8 : H[c] + r * Math.cos((k - t) / seg * Math.PI / 2) ** .8; } const q = a.map((x, c) => Math.max(-H[c], Math.min(H[c], x))), e = a.map((x, c) => x - q[c]), l = Math.hypot(...e) || 1; if (Math.hypot(...e) > 1e-6) { p.setXYZ(i, q[0] + e[0] / l * r, q[1] + e[1] / l * r, q[2] + e[2] / l * r); n.setXYZ(i, e[0] / l, e[1] / l, e[2] / l); } }
  return g;
}
const NO = `float h3(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); } float n3(vec3 p){ vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y), mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }\n`;
export const NOISE = NO;
export function kitMat(p = {}, key = '', frag = '') {
  return hook(new THREE.MeshPhysicalMaterial(p), s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aC; attribute vec3 aM; varying vec4 kC; varying vec3 kM, kP; varying vec3 kI;').replace('#include <begin_vertex>', '#include <begin_vertex>\nkC = aC; kM = aM; kP = position; kI = vec3(1.);\n#ifdef USE_INSTANCING_COLOR\nkI = instanceColor;\n#endif').replace('#include <color_vertex>', '');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 kC; varying vec3 kM, kP; varying vec3 kI;' + NO).replace('#include <color_fragment>', '').replace('#include <map_fragment>', `float kw = n3(kP * 7.) * .6 + n3(kP * 31.) * .4; diffuseColor.rgb = kC.rgb * mix(vec3(1.), kI, kC.a) * (.80 + .36 * kw);`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp(kM.x + (kw - .5) * .22 * (1. - step(kM.x, .12)), .03, 1.);').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = kM.y;').replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance = kC.rgb * kM.z * mix(1., uPower, .9);\n' + frag);
  }, 'kit' + key);
}
export const depthMat = new THREE.ShaderMaterial({ vertexShader: `void main(){ vec4 p = vec4(position, 1.);
#ifdef USE_INSTANCING
 p = instanceMatrix * p;
#endif
 gl_Position = projectionMatrix * modelViewMatrix * p; }`, fragmentShader: 'void main(){ gl_FragColor = vec4(gl_FragCoord.z); }', side: THREE.DoubleSide });
// instanced set with distance culling and a linked shadow proxy
const fr = new THREE.Frustum(), pm = new THREE.Matrix4(), sp = new THREE.Sphere();
export class Inst {
  constructor(g, geo, mat, items, o = {}) {
    this.items = items; this.max = o.max || 400; this.r = o.r || geo.boundingSphere.radius; this.near = o.near || 0; const n = this.cap = o.cap || Math.max(1, items.length); this.mesh = new THREE.InstancedMesh(geo, mat, n); this.mesh.frustumCulled = false; this.mesh.count = 0; if (o.color) this.mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(n * 3).fill(1), 3); g.scene.add(this.mesh); if (o.noRefl) g.reflHide.push(this.mesh);
    if (o.shadow) { const d = o.depth || depthMat; this.sh = new THREE.InstancedMesh(o.shGeo || geo, d, n); this.sh.frustumCulled = false; this.sh.count = 0; this.shMax = o.shadow; g.shadowScene.add(this.sh); if (o.stat) { const st = new THREE.InstancedMesh(o.shGeo || geo, d, n); st.frustumCulled = false; items.forEach((it, i) => st.setMatrixAt(i, it.m)); st.count = items.length; g.staticShadow.add(st); } }
    for (const it of items) it.p ||= new THREE.Vector3().setFromMatrixPosition(it.m);
  }
  cull(cam, all) {
    const a = this.mesh.instanceMatrix.array, c = this.mesh.instanceColor?.array, p = cam.position; let n = 0, k = 0; const s = this.sh?.instanceMatrix.array; pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); fr.setFromProjectionMatrix(pm);
    for (const it of this.items) { if (it.off) continue; const dx = it.p.x - p.x, dy = it.p.y - p.y, dz = it.p.z - p.z, d = dx * dx + dy * dy + dz * dz; if (s && d < this.shMax * this.shMax) { s.set(it.m.elements, 16 * k++); } if (d > this.max * this.max || d < this.near * this.near) continue; sp.center.copy(it.p); sp.radius = this.r * 1.15 + 2; if (!all && !fr.intersectsSphere(sp)) continue; if (n >= this.cap) break; a.set(it.m.elements, n * 16); if (c && it.c) { c[n * 3] = it.c.r; c[n * 3 + 1] = it.c.g; c[n * 3 + 2] = it.c.b; } n++; }
    const up = (m, n) => { m.count = n; m.visible = n > 0; m.instanceMatrix.clearUpdateRanges(); m.instanceMatrix.addUpdateRange(0, n * 16); m.instanceMatrix.needsUpdate = true; }; up(this.mesh, n); if (c) this.mesh.instanceColor.needsUpdate = true; if (s) up(this.sh, k);
  }
}
export const mtx = (x, y, z, ry = 0, s = 1, rx = 0, rz = 0) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')), typeof s === 'number' ? new THREE.Vector3(s, s, s) : new THREE.Vector3(...s));
