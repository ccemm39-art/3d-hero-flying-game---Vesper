import fs from 'fs'; import zlib from 'zlib';
import { MeshoptSimplifier as S } from 'meshoptimizer';
await S.ready; S.useExperimentalFeatures = true; export { S };
export const T = { float32: Float32Array, uint32: Uint32Array, uint8: Uint8Array, uint16: Uint16Array, int16: Int16Array, int8: Int8Array };
export function loadRaw(name) {
  const meta = JSON.parse(fs.readFileSync(name + '.json')); const b = fs.readFileSync(name + '.bin'); const ab = b.buffer.slice(b.byteOffset, b.byteOffset + b.length);
  return { meta, get: r => new T[r[0]](ab, r[1], r[2]) };
}
export class Packer {
  constructor() { this.parts = []; this.off = 0; }
  put(a) { const n = { Uint8Array: 'u1', Int8Array: 'i1', Uint16Array: 'u2', Int16Array: 'i2', Uint32Array: 'u4', Float32Array: 'f4' }[a.constructor.name];
    const b = Buffer.from(a.buffer, a.byteOffset, a.byteLength); const pad = (4 - b.length % 4) % 4; const r = [n, this.off, a.length];
    this.parts.push(b, Buffer.alloc(pad)); this.off += b.length + pad; return r; }
  save(file, json) { const j = Buffer.from(JSON.stringify(json)); const jp = Buffer.alloc((4 - (j.length + 8) % 4) % 4, 32); const h = Buffer.alloc(8); h.writeUInt32LE(0x50534556, 0); h.writeUInt32LE(j.length + jp.length, 4);
    const raw = Buffer.concat([h, j, jp, ...this.parts]); const z = zlib.gzipSync(raw, { level: 9 }); fs.writeFileSync(file, z); console.log(file.split('/').pop(), (raw.length / 1e6).toFixed(2), 'MB ->', (z.length / 1e6).toFixed(2), 'MB'); }
}
export function qpos(p, S0 = 4) { const o = new Int16Array(p.length); for (let i = 0; i < p.length; i++) { const x = p[i] / S0; if (Math.abs(x) > 1) throw new Error('range ' + p[i]); o[i] = Math.round(x * 32767); } return o; }
export function qnrm(n) { const o = new Int8Array(n.length / 3 * 4); for (let i = 0, j = 0; i < n.length; i += 3, j += 4) for (let k = 0; k < 3; k++) o[j + k] = Math.round(Math.max(-1, Math.min(1, n[i + k])) * 127); return o; }
export function quv(u) { const o = new Uint16Array(u.length); for (let i = 0; i < u.length; i++) o[i] = Math.round(Math.max(0, Math.min(1, u[i])) * 65535); return o; }
export function lod(idx, pos, nrm, uv, target, err = .02, sloppy = false) {
  const n = pos.length / 3, attr = new Float32Array(n * 5); for (let i = 0; i < n; i++) { attr[i*5]=nrm[i*3]*.5; attr[i*5+1]=nrm[i*3+1]*.5; attr[i*5+2]=nrm[i*3+2]*.5; attr[i*5+3]=uv[i*2]; attr[i*5+4]=uv[i*2+1]; }
  const t = Math.floor(target / 3) * 3; const I = new Uint32Array(idx);
  let [r] = S.simplifyWithAttributes(I, pos, 3, attr, 5, [.6,.6,.6,.8,.8], null, t, err, []);
  if (sloppy && r.length > t * 1.3) r = cluster(r, pos, nrm, t);
  return r;
}
export const shrink = (a, n) => n < 65536 ? new Uint16Array(a) : new Uint32Array(a);

// far LOD: vertex clustering that keeps front/back shells apart
export function cluster(I, pos, nrm, target) {
  let lo = .002, hi = .4, best = I;
  for (let it = 0; it < 14; it++) { const c = Math.sqrt(lo * hi), m = new Map(), rep = new Uint32Array(pos.length / 3);
    for (const v of new Set(I)) { const k = Math.round(pos[v*3]/c) + ',' + Math.round(pos[v*3+1]/c) + ',' + Math.round(pos[v*3+2]/c) + (nrm[v*3+2] > 0 ? 'f' : 'b'); if (!m.has(k)) m.set(k, v); rep[v] = m.get(k); }
    const seen = new Set(), o = []; for (let i = 0; i < I.length; i += 3) { const a = rep[I[i]], b = rep[I[i+1]], d = rep[I[i+2]]; if (a === b || b === d || a === d) continue; const k = [a, b, d].sort((x, y) => x - y).join(); if (seen.has(k)) continue; seen.add(k); o.push(a, b, d); }
    if (o.length > target) lo = c; else { hi = c; best = new Uint32Array(o); } }
  return best;
}
