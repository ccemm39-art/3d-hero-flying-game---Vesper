// Texture arrays filled straight from ImageBitmaps (no giant CPU-side copies).
import * as THREE from 'three';
import { toBitmap } from './pack.js';
export function arrayTexture(r, size, layers, srgb = true, aniso = 4) {
  const gl = r.getContext(), g = gl.createTexture(), lv = Math.floor(Math.log2(size)) + 1, T = gl.TEXTURE_2D_ARRAY; r.resetState(); gl.bindTexture(T, g);
  gl.texStorage3D(T, lv, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, size, size, layers); gl.texParameteri(T, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(T, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  const ex = gl.getExtension('EXT_texture_filter_anisotropic'); if (ex) gl.texParameterf(T, ex.TEXTURE_MAX_ANISOTROPY_EXT, aniso); r.resetState();
  const t = new THREE.DataArrayTexture(null, size, size, layers); t.isRenderTargetTexture = false; const p = r.properties.get(t); p.__webglTexture = g; p.__webglInit = true; p.__version = t.version;
  return { tex: t, async set(i, bytes) {
      let bm; try { bm = await toBitmap(bytes, { resizeWidth: size, resizeHeight: size, resizeQuality: 'high' }); } catch { bm = await toBitmap(bytes); }
      gl.bindTexture(T, g); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texSubImage3D(T, 0, 0, 0, i, size, size, 1, gl.RGBA, gl.UNSIGNED_BYTE, bm); bm.close(); r.resetState(); },
    done() { gl.bindTexture(T, g); gl.generateMipmap(T); r.resetState(); } };
}
export async function tex2D(bytes, srgb, aniso = 4, wrap = false) {
  const bm = await toBitmap(bytes), t = new THREE.Texture(bm); t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = aniso; if (wrap) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true; return t;
}
