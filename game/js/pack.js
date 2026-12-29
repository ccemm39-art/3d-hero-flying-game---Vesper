// Binary containers: small JSON header + typed sections, gzip where it helps.
const TA = { u1: Uint8Array, i1: Int8Array, u2: Uint16Array, i2: Int16Array, u4: Uint32Array, f4: Float32Array };
export const progress = { done: 0, total: 1, cb: null };
export async function fetchBytes(url) {
  const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const rd = r.body?.getReader?.(); if (!rd) return new Uint8Array(await r.arrayBuffer());
  const parts = []; let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; progress.done += value.length; progress.cb?.(); }
  const o = new Uint8Array(n); let p = 0; for (const x of parts) { o.set(x, p); p += x.length; } return o;
}
export async function gunzip(b) {
  if (b[0] !== 0x1f || b[1] !== 0x8b) return b;            // some hosts already decode gzip
  const s = new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip')); return new Uint8Array(await new Response(s).arrayBuffer());
}
export async function loadPack(url) {
  const b = await gunzip(await fetchBytes(url)), dv = new DataView(b.buffer, b.byteOffset), n = dv.getUint32(4, true);
  const meta = JSON.parse(new TextDecoder().decode(b.subarray(8, 8 + n))), base = 8 + n;
  return { meta, get: r => new TA[r[0]](b.buffer, b.byteOffset + base + r[1], r[2]), blob: r => b.subarray(base + (r.off ?? r[0]), base + (r.off ?? r[0]) + (r.len ?? r[1])) };
}
export const toBitmap = (bytes, opt = {}) => createImageBitmap(new Blob([bytes], { type: 'image/webp' }), { premultiplyAlpha: 'none', colorSpaceConversion: 'none', ...opt });
const cv = document.createElement('canvas'); let cx = null;
export async function pixels(bytes, size) {
  const bm = await toBitmap(bytes); if (cv.width !== size) { cv.width = cv.height = size; cx = null; } cx ||= cv.getContext('2d', { willReadFrequently: true });
  cx.clearRect(0, 0, size, size); cx.imageSmoothingQuality = 'high'; cx.drawImage(bm, 0, 0, size, size); bm.close(); return cx.getImageData(0, 0, size, size).data;
}
