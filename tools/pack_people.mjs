import { loadRaw, Packer, qpos, qnrm, quv, lod, shrink } from './packlib.mjs';
const { meta, get } = loadRaw('../build/people'); const P = new Packer(); const out = { bones: meta.bones, parent: meta.parent, arch: [], hair: {} };
const hairIdx = {};
for (const [h, m] of Object.entries(meta.hair)) { hairIdx[h] = m; }
for (const [h, m] of Object.entries(meta.hair)) {
  const src = meta.arch.find(a => a.hair[h]).hair[h], uv = get(m.uv), t = get(m.t), p = get(src.p), n = get(src.nrm);
  const l1 = lod(t, p, n, uv, Math.min(2400, t.length * .4), .08), l2 = lod(t, p, n, uv, 540, .3, true);
  out.hair[h] = { n: m.n, uv: P.put(quv(uv)), lod: [t, l1, l2].map(x => P.put(shrink(x, m.n))) }; console.log(h, t.length / 3, l1.length / 3, l2.length / 3);
}
meta.arch.forEach((a, i) => { const m = a.mesh, p = get(m.p), n = get(m.nrm), uv = get(m.uv), t = get(m.t);
  const l1 = lod(t, p, n, uv, 9000 * 3, .01), l2 = lod(t, p, n, uv, 2600 * 3, .05), l3 = lod(t, p, n, uv, 500 * 3, .3, true);
  const o = { ...a, mesh: { n: m.n, p: P.put(qpos(p)), nrm: P.put(qnrm(n)), uv: P.put(quv(uv)), b: P.put(get(m.b)), w: P.put(get(m.w)), s: P.put(get(m.s)), lod: [t, l1, l2, l3].map(x => P.put(shrink(x, m.n))) }, hair: {} };
  for (const [h, hm] of Object.entries(a.hair)) o.hair[h] = { p: P.put(qpos(get(hm.p))), nrm: P.put(qnrm(get(hm.nrm))), b: P.put(get(hm.b)), w: P.put(get(hm.w)) };
  delete o.dirs; out.arch.push(o); console.log(i, [t, l1, l2, l3].map(x => x.length / 3).join(' ')); });
P.save('../game/assets/people.bin', out);
