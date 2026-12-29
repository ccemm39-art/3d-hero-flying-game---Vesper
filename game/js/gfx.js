// Renderer: PCSS sun cascades, planar reflection, half-res AO + volumetrics, motion blur, bloom, grading.
import * as THREE from 'three';
import { fetchBytes, gunzip } from './pack.js';

export const QUALITY = {
  low:    { scale: .7,  msaa: 0, sh: [1024, 1024, 2048], refl: 0,   vol: 8,  ao: 4, crowd: .45, tex: 512,  blur: 6,  farShadow: 3, lod: .6 },
  medium: { scale: .85, msaa: 2, sh: [1536, 1536, 4096], refl: .33, vol: 14, ao: 6, crowd: .75, tex: 512,  blur: 8,  farShadow: 2, lod: .8 },
  high:   { scale: 1,   msaa: 4, sh: [2048, 2048, 4096], refl: .5,  vol: 20, ao: 8, crowd: 1,   tex: 1024, blur: 10, farShadow: 2, lod: 1 },
  ultra:  { scale: 1.25,msaa: 4, sh: [3072, 3072, 4096], refl: .75, vol: 32, ao: 12, crowd: 1,  tex: 1024, blur: 14, farShadow: 1, lod: 1.5 }
};
export const SUN_EL = 10.5, SUN_AZ = 2.5;
const v3 = (x, y, z) => new THREE.Vector3(x, y, z), rad = Math.PI / 180;
export const U = {
  uTime: { value: 0 }, uSunDir: { value: v3(-Math.cos(SUN_AZ * rad) * Math.cos(SUN_EL * rad), Math.sin(SUN_EL * rad), Math.sin(SUN_AZ * rad) * Math.cos(SUN_EL * rad)) }, uSunCol: { value: new THREE.Color(1, .60, .30).multiplyScalar(9) },
  uShC0: { value: null }, uShC1: { value: null }, uShD0: { value: null }, uShD1: { value: null }, uShD2: { value: null },
  uShM: { value: [new THREE.Matrix4(), new THREE.Matrix4(), new THREE.Matrix4()] }, uShE: { value: v3(24, 110, 760) }, uShOn: { value: 1 },
  uRefl: { value: 0 }, uPLp: { value: Array.from({ length: 6 }, () => new THREE.Vector4(0, -999, 0, 1)) }, uPLc: { value: Array.from({ length: 6 }, () => v3(0, 0, 0)) },
  uHoles: { value: Array.from({ length: 16 }, () => new THREE.Vector4(0, -9999, 0, 0)) }, uPower: { value: 1 }, uSwim: { value: new THREE.Vector4(0, 0, 0, 0) }, uFogD: { value: .00080 }, uFogH: { value: 85 }, uFogCol: { value: new THREE.Color(.50, .42, .42) }, uFogSun: { value: new THREE.Color(2.3, 1.15, .52) },
  uSky: { value: null }, uCube: { value: null }, uInside: { value: 0 }, uFrame: { value: 0 }
};
export const PARS = /* glsl */`
#define VS_LIT
uniform float uTime, uRefl, uPower, uFogD, uFogH, uShOn, uFrame, uInside; uniform vec3 uSunDir, uSunCol, uShE, uFogCol, uFogSun; uniform highp sampler2D uShC0, uShC1; uniform highp sampler2DShadow uShD0, uShD1, uShD2; uniform mat4 uShM[3];
uniform vec4 uPLp[6]; uniform vec3 uPLc[6]; uniform vec4 uHoles[16];
float vsAO = 1.0; float vsSkin = 0.0; vec3 vsBounce = vec3(0.0);
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
vec2 vogel(int i, float n, float r){ float a = float(i) * 2.39996323 + r; return vec2(cos(a), sin(a)) * sqrt((float(i) + .5) / n); }
float pcss(highp sampler2D C, highp sampler2DShadow D, vec3 p, float ext, float range, float rot, float dz){
  float search = .42 / ext * .5, b = 0., n = 0.;
  for (int i = 0; i < 10; i++) { float d = texture(C, p.xy + vogel(i, 10., rot) * search).r; if (d < p.z - dz) { b += d; n += 1.; } }
  if (n < .5) return 1.;
  float pen = clamp((p.z - b / n) * range * .022, .014, .42) / ext * .5, s = 0.;
  for (int i = 0; i < 14; i++) s += texture(D, vec3(p.xy + vogel(i, 14., rot) * pen, p.z - dz * .6));
  return s / 14.;
}
float inb(vec3 p){ vec2 q = abs(p.xy * 2. - 1.); return 1. - smoothstep(.88, .97, max(q.x, q.y)); }
float sunShadow(vec3 wp, vec3 n){
  if (uShOn < .5) return 1.;
  float rot = ign(gl_FragCoord.xy) * 6.2832; float nl = max(0., dot(n, uSunDir)), k = 1. - nl;
  vec3 p2 = (uShM[2] * vec4(wp + n * (.5 + 1.1 * k), 1.)).xyz; float s = 0.;
  for (int i = 0; i < 6; i++) s += texture(uShD2, vec3(p2.xy + vogel(i, 6., rot) * (1.3 / uShE.z * .5), p2.z - .0002)); s /= 6.;
  vec2 e2 = abs(p2.xy * 2. - 1.); if (max(e2.x, e2.y) > .99) s = 1.;
  if (uRefl > .5) return s;
  vec3 p1 = (uShM[1] * vec4(wp + n * (.05 + .16 * k), 1.)).xyz; float w1 = inb(p1);
  if (w1 > 0.) { vec3 p0 = (uShM[0] * vec4(wp + n * (.03 + .05 * k), 1.)).xyz; float w0 = inb(p0); float a = 1.;
    if (w0 < 1.) a = pcss(uShC1, uShD1, p1, uShE.y, 2200., rot, .00006);
    if (w0 > 0.) a = mix(a, pcss(uShC0, uShD0, p0, uShE.x, 2200., rot, .000016), w0);
    s = mix(s, a, w1); }
  return s;
}
float fogOD(float h, float dy, float t){ float k = dy / uFogH; float a = exp(-max(h, 0.) / uFogH); return uFogD * a * (abs(k * t) < 1e-3 ? t : (1. - exp(-clamp(k * t, -8., 80.))) / k); }
vec3 fogIn(vec3 d){ float m = max(dot(d, uSunDir), 0.); return uFogCol + uFogSun * (.05 + .16 * pow(m, 3.) + .55 * pow(m, 24.)); }
vec3 aerial(vec3 c, vec3 wp, vec3 eye){ vec3 r = wp - eye; float t = length(r); vec3 d = r / t; float T = exp(-fogOD(eye.y, d.y, t)); return mix(fogIn(d), c, T); }
`;
// --- three's own light loop is redirected to the custom shadows ---
const C = THREE.ShaderChunk;
C.lights_pars_begin = PARS + C.lights_pars_begin;
C.lights_fragment_begin = C.lights_fragment_begin.replace('getDirectionalLightInfo( directionalLight, directLight );', `getDirectionalLightInfo( directionalLight, directLight ); directLight.color *= vsSun;
#ifdef VS_SKIN
 { float w = .32 * vsSkin; float nd = dot(geometryNormal, directLight.direction); float wr = clamp((nd + w) / (1. + w), 0., 1.) - clamp(nd, 0., 1.); reflectedLight.directDiffuse += wr * directLight.color * material.diffuseColor * vec3(1., .32, .16) * .3183; }
#endif`).replace('IncidentLight directLight;', `IncidentLight directLight; vec3 vsWP = cameraPosition - transpose(mat3(viewMatrix)) * vViewPosition; float vsSun = sunShadow(vsWP, normalize(transpose(mat3(viewMatrix)) * geometryNormal)); vec3 vsDL = vec3(0.);
 for (int i = 0; i < 6; i++) { vec3 L = uPLp[i].xyz - vsWP; float d = length(L); if (d < uPLp[i].w) { float f = 1. - d / uPLp[i].w; directLight.direction = normalize(mat3(viewMatrix) * L); directLight.color = uPLc[i] * f * f / (1. + d * d * .06); RE_Direct(directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight); } }`);
C.lights_fragment_end += `
{ float cy = mix(.42, 1., smoothstep(0., 75., vsWP.y)); vec3 wn = transpose(mat3(viewMatrix)) * geometryNormal; reflectedLight.indirectDiffuse *= vsAO * cy; reflectedLight.indirectSpecular *= clamp(vsAO * mix(.55, 1., cy), 0., 1.);
  reflectedLight.indirectDiffuse += material.diffuseColor * vsAO * (vec3(.20, .115, .06) * (1. - .75 * smoothstep(0., 120., vsWP.y)) * (.6 - .4 * wn.y) + vsBounce); }`;
C.fog_fragment = `
#ifdef VS_LIT
if (uRefl > .5) { vec3 rp = cameraPosition - transpose(mat3(viewMatrix)) * vViewPosition; if (rp.y < -.05) discard; gl_FragColor.rgb = aerial(gl_FragColor.rgb, rp, cameraPosition); }
if (any(isnan(gl_FragColor)) || any(isinf(gl_FragColor))) gl_FragColor = vec4(.2, .15, .12, 1.);
#endif`;
export function hook(mat, fn, key = '') {      // attach the shared uniforms and optional shader edits
  const prev = mat.onBeforeCompile;
  mat.onBeforeCompile = s => { Object.assign(s.uniforms, U, mat.userData.uniforms || {}); fn?.(s); prev?.call(mat, s); };
  mat.customProgramCacheKey = () => key || mat.type; return mat;
}
export const std = (p, fn, key) => hook(new THREE.MeshStandardMaterial(p), fn, key || 'std');

// ------------------------------------------------------------------ passes
const FSV = `out vec2 vUv; void main(){ vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); vUv = p; gl_Position = vec4(p * 2. - 1., 0., 1.); }`;
const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)); tri.setDrawRange(0, 3);
const fsCam = new THREE.Camera();
class Pass {
  constructor(frag, uniforms, defines = {}, extra = {}) {
    this.u = uniforms; this.mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: FSV, fragmentShader: `precision highp float; precision highp int; precision highp sampler2D; precision highp sampler3D; in vec2 vUv; layout(location=0) out vec4 o;\n` + frag, uniforms, defines, depthTest: false, depthWrite: false, ...extra });
    this.mesh = new THREE.Mesh(tri, this.mat); this.mesh.frustumCulled = false; this.scene = new THREE.Scene(); this.scene.add(this.mesh);
  }
  run(r, rt) { r.setRenderTarget(rt); r.render(this.scene, fsCam); }
}
const RECON = `uniform sampler2D tDepth; uniform mat4 uIVP; uniform vec3 uEye; vec3 wpos(vec2 uv, float d){ vec4 p = uIVP * vec4(uv * 2. - 1., d * 2. - 1., 1.); return p.xyz / p.w; } uniform vec2 uNF; float lin(float d){ return uNF.x * uNF.y / (uNF.y - d * (uNF.y - uNF.x)); }\n`;

export class Gfx {
  constructor(canvas, q = 'high') {
    const r = this.r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false, depth: false });
    r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.autoClear = false; r.info.autoReset = false; r.shadowMap.enabled = false;
    this.maxAniso = Math.min(8, r.capabilities.getMaxAnisotropy()); this.qname = q; this.q = { ...QUALITY[q] }; this.dyn = 1; this.debug = 0; this.frame = 0;
    this.scene = new THREE.Scene(); this.fxScene = new THREE.Scene(); this.shadowScene = new THREE.Scene(); this.staticShadow = new THREE.Scene();
    this.scene.matrixWorldAutoUpdate = true; this.camera = new THREE.PerspectiveCamera(62, 1, .12, 6000);
    const sun = this.sun = new THREE.DirectionalLight(0xffffff, 1); sun.position.copy(U.uSunDir.value).multiplyScalar(100); sun.color.copy(U.uSunCol.value); this.scene.add(sun, sun.target);
    this.reflHide = []; this.prevVP = new THREE.Matrix4(); this.first = true; this.fx = { blur: 1, dof: 0, dofDist: 5, flash: 0, sat: 1, hurt: 0, dark: 0, ca: 0 };
    this.#shadows(); this.#passes(); this.resize();
  }
  setQuality(q) { this.qname = q; Object.assign(this.q, QUALITY[q]); this.dyn = 1; this.#shadows(); this.staticDirty = true; this.w = 0; this.resize(); }
  #shadows() {
    this.sh?.forEach(s => { s.rt.depthTexture.dispose(); s.rt.dispose(); });
    this.sh = this.q.sh.map((n, i) => {
      const rt = new THREE.WebGLRenderTarget(n, n, { format: THREE.RedFormat, type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true });
      const d = rt.depthTexture = new THREE.DepthTexture(n, n, THREE.FloatType); d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter;
      const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 2201); return { rt, cam, n };
    });
    U.uShC0.value = this.sh[0].rt.texture; U.uShC1.value = this.sh[1].rt.texture; this.sh.forEach((s, i) => U['uShD' + i].value = s.rt.depthTexture); this.staticDirty = true;
  }
  #fit(i, c, ext) {
    const s = this.sh[i], cam = s.cam, d = U.uSunDir.value; if (cam.right !== ext) { cam.left = cam.bottom = -ext; cam.right = cam.top = ext; cam.updateProjectionMatrix(); }
    cam.up.set(0, 1, 0); cam.position.copy(d).multiplyScalar(1400).add(c); cam.lookAt(c); cam.updateMatrixWorld();
    // snap to texels so edges do not crawl
    const t = ext * 2 / s.n, l = c.clone().applyMatrix4(cam.matrixWorldInverse.copy(cam.matrixWorld).invert()), rx = l.x, ry = l.y; const o = v3(0, 0, 0).applyMatrix4(cam.matrixWorldInverse); const fx = o.x - Math.round(o.x / t) * t, fy = o.y - Math.round(o.y / t) * t;
    cam.position.add(v3(1, 0, 0).applyQuaternion(cam.quaternion).multiplyScalar(fx)).add(v3(0, 1, 0).applyQuaternion(cam.quaternion).multiplyScalar(fy)); cam.updateMatrixWorld(); cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
    U.uShM.value[i].set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(cam.projectionMatrix).multiply(cam.matrixWorldInverse);
  }
  shadows(focus) {
    const r = this.r, col = new THREE.Color(1, 1, 1); r.setClearColor(col, 1);
    const go = (i, sc) => { r.setRenderTarget(this.sh[i].rt); r.clear(true, true, false); r.render(sc, this.sh[i].cam); };
    const f = v3(0, 0, -1).applyQuaternion(this.camera.quaternion), E = U.uShE.value, hi = Math.max(0, this.camera.position.y - 20);
    E.x = 22 + Math.min(20, hi * .15); E.y = 100 + Math.min(120, hi * .8);
    if (this.staticDirty) { this.#fit(2, v3(0, 60, 0), E.z); go(2, this.staticShadow); this.staticDirty = false; }
    this.shadowLevel = 0; this.onShadow?.(0); this.#fit(0, v3().copy(focus).addScaledVector(f, E.x * .35), E.x); go(0, this.shadowScene);
    if (this.frame % this.q.farShadow === 0 || this.first) { this.onShadow?.(1); this.#fit(1, v3().copy(focus).addScaledVector(f, E.y * .55), E.y); go(1, this.shadowScene); }
  }
  async loadSky(url) {
    const b = await gunzip(await fetchBytes(url)), dv = new DataView(b.buffer, b.byteOffset), w = dv.getUint32(4, true), h = dv.getUint32(8, true), n = w * h, H = w / 2, P = b.subarray(16);
    for (let c = 0; c < 4; c++) for (let y = 0; y < h; y++) { let i = c * n + y * w, a = 0; for (let x = 0; x < w; x++, i++) P[i] = a = (a + P[i]) & 255; }
    const out = new Uint16Array(w * H * 4), roll = Math.round(w * (.25 + SUN_AZ / 360)), hf = THREE.DataUtils.toHalfFloat, one = hf(1), pw = Float32Array.from({ length: 256 }, (_, e) => 2 ** (e - 136)), rows = 100 / 180 * H, low = [hf(.10), hf(.075), hf(.065)];
    for (let y = 0; y < H; y++) { const Y = H - 1 - y, sy = Math.min(h - 1, Math.floor(y / rows * h)), below = y > rows - 2;
      for (let x = 0; x < w; x++) { const o = (Y * w + x) * 4; if (below) { out[o] = low[0]; out[o + 1] = low[1]; out[o + 2] = low[2]; } else { const s = sy * w + (x + roll) % w, k = pw[P[3 * n + s]]; out[o] = hf(P[s] * k); out[o + 1] = hf(P[n + s] * k); out[o + 2] = hf(P[2 * n + s] * k); } out[o + 3] = one; } }
    const t = new THREE.DataTexture(out, w, H, THREE.RGBAFormat, THREE.HalfFloatType); t.mapping = THREE.EquirectangularReflectionMapping; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = THREE.RepeatWrapping; t.needsUpdate = true; U.uSky.value = t; this.sky = t;
    this.pmrem = new THREE.PMREMGenerator(this.r); this.envSky = this.pmrem.fromEquirectangular(t).texture; this.scene.environment = this.envSky; this.scene.environmentIntensity = 1.3;
    const m = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { ...U }, vertexShader: `varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); gl_Position = p.xyww; }`,
      fragmentShader: `varying vec3 vD; uniform sampler2D uSky; uniform vec3 uSunDir, uFogCol, uFogSun; uniform float uTime;
      void main(){ vec3 d = normalize(vD); vec2 uv = vec2(atan(d.z, d.x) * .15915494 + .5, asin(clamp(d.y, -1., 1.)) * .31830989 + .5); vec3 c = textureLod(uSky, uv, 0.).rgb; float m = max(dot(d, uSunDir), 0.); float a = acos(min(m, 1.)) * 57.2958;
      c += vec3(1., .74, .42) * 190. * (1. - smoothstep(.42, .62, a)) + vec3(1., .55, .22) * (2.4 * exp(-a * .55) + .30 * exp(-a * .09)); 
      vec3 hz = uFogCol + uFogSun * (.05 + .16 * pow(m, 3.) + .55 * pow(m, 24.)); c = mix(c, hz, exp(-max(d.y, 0.) * 13.) * .92); gl_FragColor = vec4(c, 1.); }` })); m.frustumCulled = false; m.renderOrder = 1000; m.onBeforeRender = () => {}; this.skyMesh = m; this.scene.add(m);
  }
  captureEnv(pos) {             // city surroundings for glass, cars and suits
    const mk = () => new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.cubes ||= [mk(), mk()]; const rt = this.cubes[this.cubeI = 1 - (this.cubeI || 0)], cc = new THREE.CubeCamera(.5, 5000, rt); cc.position.copy(pos); this.scene.add(cc); U.uRefl.value = 1;
    this.r.setClearColor(0, 1); const ac = this.r.autoClear; this.r.autoClear = true; cc.update(this.r, this.scene); this.r.autoClear = ac; U.uRefl.value = 0; this.scene.remove(cc); U.uCube.value = rt.texture; this.envCity?.dispose?.(); this.envCityRT?.dispose(); this.envCityRT = this.pmrem.fromCubemap(rt.texture); this.envCity = this.envCityRT.texture;
  }
  resize() {
    const cw = innerWidth, ch = innerHeight, dpr = Math.min(devicePixelRatio || 1, this.qname === 'ultra' ? 2 : 1.5), k = this.q.scale * this.dyn * dpr, w = Math.max(320, Math.round(cw * k)), h = Math.max(200, Math.round(ch * k));
    this.camera.aspect = cw / ch; if (w === this.w && h === this.h && this.main?.samples === this.q.msaa) return; this.w = w; this.h = h;
    this.r.setPixelRatio(1); this.r.setSize(w, h, false); [this.main, this.a, this.b, this.half1, this.half2, this.refl, this.ldr, ...(this.bl || [])].forEach(t => { t?.depthTexture?.dispose(); t?.dispose(); });
    const HF = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }, RT = (w, h, o = {}) => new THREE.WebGLRenderTarget(Math.max(1, w | 0), Math.max(1, h | 0), { ...HF, ...o });
    this.main = RT(w, h, { depthBuffer: true, samples: this.q.msaa }); this.main.depthTexture = new THREE.DepthTexture(w, h, THREE.UnsignedIntType); this.a = RT(w, h); this.b = RT(w, h); this.half1 = RT(w / 2, h / 2); this.half2 = RT(w / 2, h / 2); this.ldr = RT(w, h, { type: THREE.UnsignedByteType });
    const rs = this.q.refl || .1; this.refl = RT(w * rs, h * rs, { depthBuffer: true }); this.bl = []; let bw = w / 2, bh = h / 2; for (let i = 0; i < 6; i++) { this.bl.push(RT(bw, bh)); bw /= 2; bh /= 2; } this.first = true;
  }
  #passes() {
    const N = { value: null }, cam = this.camU = { tDepth: { value: null }, uIVP: { value: new THREE.Matrix4() }, uPVP: { value: new THREE.Matrix4() }, uVP: { value: new THREE.Matrix4() }, uEye: { value: v3() }, uNF: { value: new THREE.Vector2(.12, 6000) }, uRes: { value: new THREE.Vector2() } };
    const t = k => ({ value: null });
    this.pHalf = new Pass(PARS.replace('#pragma', '') + RECON + `uniform vec2 uRes; uniform mat4 uVP;
      float hg(float c, float g){ float k = 1. - g * g; return k / pow(1. + k * 0. + g * g - 2. * g * c, 1.5) * .0796; }
      void main(){ float d = texture(tDepth, vUv).r; vec3 P = wpos(vUv, d); float z = lin(d); float n0 = ign(gl_FragCoord.xy + mod(uFrame, 8.) * 5.588); float ao = 1.;
        if (d < .99999 && z < 900.) { vec2 px = 1. / uRes; vec3 dx1 = wpos(vUv + vec2(px.x, 0), texture(tDepth, vUv + vec2(px.x, 0)).r) - P, dx2 = P - wpos(vUv - vec2(px.x, 0), texture(tDepth, vUv - vec2(px.x, 0)).r), dy1 = wpos(vUv + vec2(0, px.y), texture(tDepth, vUv + vec2(0, px.y)).r) - P, dy2 = P - wpos(vUv - vec2(0, px.y), texture(tDepth, vUv - vec2(0, px.y)).r);
          vec3 N = normalize(cross(dot(dx1, dx1) < dot(dx2, dx2) ? dx1 : dx2, dot(dy1, dy1) < dot(dy2, dy2) ? dy1 : dy2)); if (dot(N, uEye - P) < 0.) N = -N;
          float R = clamp(z * .055, .45, 5.), sr = R / z * .55 * uRes.y / uRes.x; float occ = 0.; float asp = uRes.x / uRes.y;
          for (int i = 0; i < AO_N; i++) { vec2 o = vogel(i, float(AO_N), n0 * 6.2832) * sr; o.y *= asp; vec2 u = vUv + o; vec3 q = wpos(u, texture(tDepth, u).r) - P; float l = length(q); occ += max(0., dot(q / l, N) - .09) * smoothstep(R * 1.6, R * .3, l); } ao = clamp(1. - occ / float(AO_N) * 2.3, 0., 1.); ao = mix(ao, 1., smoothstep(500., 900., z)); }
        vec3 V = P - uEye; float L = min(length(V), 5000.); V = normalize(V); float M = min(L, 520.); float s = 0., Tr = 1., st = 0.; 
        for (int i = 0; i < VOL_N; i++) { float a = (float(i) + n0) / float(VOL_N); float x = M * a * a; float dx = M * (2. * a) / float(VOL_N); vec3 q = uEye + V * x; float rho = uFogD * exp(-max(q.y, 0.) / uFogH); float w; vec3 p1 = (uShM[1] * vec4(q, 1.)).xyz; vec2 e = abs(p1.xy * 2. - 1.); if (max(e.x, e.y) < .98) w = texture(uShD1, vec3(p1.xy, p1.z - .0001)); else { vec3 p2 = (uShM[2] * vec4(q, 1.)).xyz; w = texture(uShD2, vec3(p2.xy, p2.z - .0002)); }
          s += w * rho * dx * Tr; Tr *= exp(-rho * dx); }
        float c = dot(V, uSunDir); s *= (hg(c, .62) * 1.0 + hg(c, .1) * .55) * 3.4; if (uInside > 0.) s *= 1. - uInside;
        o = vec4(ao, s, d < .99999 ? exp(-fogOD(uEye.y, V.y, L)) : 1., min(z, 6000.) / 6000.); }`, { ...U, ...cam }, { AO_N: 8, VOL_N: 20 });
    this.pBlur = new Pass(`uniform sampler2D tIn; uniform vec2 uDir; void main(){ vec4 c = texture(tIn, vUv); vec4 s = c * .28; float w = .28; for (int i = 1; i < 4; i++) for (int k = -1; k < 2; k += 2) { vec4 q = texture(tIn, vUv + uDir * float(i * k)); float g = exp(-float(i * i) * .13) * .28 * exp(-abs(q.a - c.a) / (c.a * .06 + 1e-5)); s += q * g; w += g; } o = vec4((s / w).rgb, c.a); }`, { tIn: t(), uDir: { value: new THREE.Vector2() } });
    this.pComp = new Pass(PARS + RECON + `uniform sampler2D tCol, tHalf; uniform vec2 uRes; uniform float uDbg;
      void main(){ vec4 c = texture(tCol, vUv); float d = texture(tDepth, vUv).r; vec3 P = wpos(vUv, d); vec3 V = normalize(P - uEye); float z = min(lin(d), 6000.) / 6000.; vec2 hp = 2. / uRes; vec4 h = vec4(0.); float w = 0.;
        for (int i = 0; i < 4; i++) { vec2 u = vUv + (vec2(i & 1, i >> 1) - .5) * hp; vec4 q = texture(tHalf, u); float g = 1e-4 + exp(-abs(q.a - z) / (z * .04 + 1e-6)); h += q * g; w += g; } h /= w;
        float lum = dot(c.rgb, vec3(.3, .6, .1)); float ao = mix(h.r, 1., clamp(lum * .28 - .1, 0., .75)); vec3 k = c.rgb * mix(vec3(ao), vec3(1.), vec3(.10, .03, 0.) * (1. - ao));
        k = d < .99999 ? mix(uFogCol * .92 + uFogSun * .03, k, h.b) : k; k += uFogSun * h.g * 1.15; o = vec4(max(k, 0.), c.a); }`, { ...U, ...cam, tCol: t(), tHalf: t() });
    this.pMB = new Pass(RECON + `uniform sampler2D tCol; uniform mat4 uPVP; uniform float uBlur, uDof, uFocus, uFr; uniform vec2 uRes; float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
      void main(){ vec4 c = texture(tCol, vUv); float d = texture(tDepth, vUv).r; float n = ign(gl_FragCoord.xy + uFr * 5.588);
        if (uDof > .01) { float z = lin(d); float coc = clamp(abs(z - uFocus) / z * uDof * 14. - .6, 0., 9.) / uRes.y; coc = max(coc, 0.); vec3 s = c.rgb; float w = 1.; for (int i = 0; i < 22; i++) { float a = float(i) * 2.39996 + n * 6.28; vec2 o2 = vec2(cos(a) * uRes.y / uRes.x, sin(a)) * sqrt((float(i) + .5) / 22.) * 9. / uRes.y * uDof; float zz = lin(texture(tDepth, vUv + o2).r); float cc = clamp(abs(zz - uFocus) / zz * uDof * 14. - .6, 0., 9.) / uRes.y; float g = step(length(o2 * vec2(uRes.x / uRes.y, 1.)), max(zz < z - .3 ? cc : min(cc, coc + 1e-4), 0.) + 5e-4); vec3 q = texture(tCol, vUv + o2).rgb; g *= 1. + min(dot(q, vec3(.33)), 6.) * .5; s += q * g; w += g; } o = vec4(s / w, 1.); return; }
        vec3 P = wpos(vUv, d); vec4 pp = uPVP * vec4(P, 1.); vec2 pu = pp.xy / pp.w * .5 + .5; vec2 v = (vUv - pu) * uBlur * c.a; float l = length(v); float mx = .045; if (l > mx) v *= mx / l; if (l * uRes.y < 1.2) { o = c; return; }
        vec3 s = vec3(0.); float w = 0.; for (int i = 0; i < MB_N; i++) { float k = (float(i) + n) / float(MB_N) - .5; vec4 q = texture(tCol, vUv + v * k); float g = q.a * .97 + .03; s += min(q.rgb, vec3(60.)) * g; w += g; } o = vec4(s / w, 1.); }`, { ...cam, tCol: t(), uBlur: { value: 1 }, uDof: { value: 0 }, uFocus: { value: 5 }, uFr: { value: 0 } }, { MB_N: 10 });
    this.pDown = new Pass(`uniform sampler2D tIn; uniform vec2 uPx; uniform float uFirst; vec3 S(float x, float y){ vec3 c = texture(tIn, vUv + vec2(x, y) * uPx).rgb; if (uFirst > .5) { c = min(c, vec3(220.)); c /= 1. + max(c.r, max(c.g, c.b)) * .035; } return c; } void main(){ vec3 c = S(0.,0.) * .125 + (S(-2.,2.) + S(2.,2.) + S(-2.,-2.) + S(2.,-2.)) * .03125 + (S(0.,2.) + S(-2.,0.) + S(2.,0.) + S(0.,-2.)) * .0625 + (S(-1.,1.) + S(1.,1.) + S(-1.,-1.) + S(1.,-1.)) * .125; o = vec4(c, 1.); }`, { tIn: t(), uPx: { value: new THREE.Vector2() }, uFirst: { value: 0 } });
    this.pUp = new Pass(`uniform sampler2D tIn; uniform vec2 uPx; uniform float uK; void main(){ vec3 s = texture(tIn, vUv).rgb * 4.; for (int x = -1; x < 2; x++) for (int y = -1; y < 2; y++) if (x != 0 || y != 0) s += texture(tIn, vUv + vec2(x, y) * uPx).rgb * (x == 0 || y == 0 ? 2. : 1.); o = vec4(s / 16. * uK, 1.); }`, { tIn: t(), uPx: { value: new THREE.Vector2() }, uK: { value: 1 } }, {}, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true });
    const e = () => new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false }); this.exp = [e(), e()];
    this.pExp = new Pass(`uniform sampler2D tIn, tPrev; uniform float uK; void main(){ float s = 0., w = 0.; for (int x = 0; x < 12; x++) for (int y = 0; y < 8; y++) { vec2 u = (vec2(x, y) + .5) / vec2(12., 8.); float g = 1. - .6 * length(u - .5); s += g * log(clamp(dot(texture(tIn, u).rgb, vec3(.2126, .7152, .0722)), .03, 12.)); w += g; } float t = clamp(.46 / exp(s / w), .55, 2.4); t = mix(1., t, .72); float p = texture(tPrev, vec2(.5)).r; o = vec4(p > 0. && p < 99. ? mix(p, t, uK) : t); }`, { tIn: t(), tPrev: t(), uK: { value: 1 } });
    // colour grade baked to a 3D LUT: teal shadows, amber highlights, soft shoulder
    const n = 32, L = new Uint8Array(n * n * n * 4), m = (a, b, k) => a + (b - a) * k, sm = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
    for (let b = 0, i = 0; b < n; b++) for (let g = 0; g < n; g++) for (let r = 0; r < n; r++, i += 4) { let c = [r / (n - 1), g / (n - 1), b / (n - 1)]; const Y = c[0] * .2126 + c[1] * .7152 + c[2] * .0722, s = 1 - sm(0, .42, Y), h = sm(.45, 1, Y); c = c.map(x => m(Y, x, 1.17)); c = c.map(x => m(x, x * x * (3 - 2 * x), .52));
      c[0] += -.018 * s + .022 * h; c[1] += .004 * s + .004 * h; c[2] += .026 * s - .030 * h; c = c.map(x => .010 + x * .985); for (let k = 0; k < 3; k++) L[i + k] = Math.round(Math.min(1, Math.max(0, c[k])) * 255); L[i + 3] = 255; }
    const lut = this.lut = new THREE.Data3DTexture(L, n, n, n); lut.format = THREE.RGBAFormat; lut.minFilter = lut.magFilter = THREE.LinearFilter; lut.needsUpdate = true;
    this.pFin = new Pass(PARS + RECON + `uniform sampler2D tCol, tBloom, tExp, tHalf, tRefl; uniform sampler3D tLut; uniform vec2 uRes, uSunUV; uniform float uSunVis, uFlash, uSat, uHurt, uCA, uDbg, uBars;
      vec3 aces(vec3 v){ v = mat3(.59719, .076, .0284, .35458, .90834, .13383, .04823, .01566, .83777) * v; vec3 a = v * (v + .0245786) - .000090537, b = v * (.983729 * v + .4329510) + .238081; return clamp(mat3(1.60475, -.10208, -.00327, -.53108, 1.10813, -.07276, -.07367, -.00605, 1.07602) * (a / b), 0., 1.); }
      float h1(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      void main(){ vec2 q = vUv - .5; float r2 = dot(q, q); vec2 ca = q * (r2 * .0045 + uCA * .012); vec3 c = vec3(texture(tCol, vUv - ca).r, texture(tCol, vUv).g, texture(tCol, vUv + ca).b); vec3 bl = texture(tBloom, vUv).rgb; c = c + bl * .085;
        if (uSunVis > .001) { vec2 s = uSunUV - .5; vec3 f = vec3(0.); float asp = uRes.x / uRes.y; for (int i = 0; i < 6; i++) { float k = float[6](-.35, -.62, .42, -1.05, .75, -1.4)[i], sz = float[6](.035, .07, .02, .13, .045, .05)[i]; vec2 g = (q - s * -k * -1.) * vec2(asp, 1.); float l = length(g) / sz; float a = smoothstep(1., .82, l) * (.35 + .65 * smoothstep(.4, 1., l)); f += a * mix(vec3(1., .5, .2), vec3(.3, .7, .8), h1(vec2(float(i), 3.))) * .05; } vec2 st = (vUv - uSunUV) * vec2(asp, 1.); f += vec3(1., .55, .25) * .10 * exp(-abs(st.y) * 130.) * exp(-abs(st.x) * 3.2); c += f * uSunVis * 1.6; }
        c *= texture(tExp, vec2(.5)).r * 1.04; c *= 1. - r2 * .62; c = mix(c, vec3(1.6, 1.3, 1.), uFlash); c = aces(c); c = pow(c, vec3(1. / 2.2)); c = texture(tLut, c * (31. / 32.) + .5 / 32.).rgb; float Y = dot(c, vec3(.3, .6, .1)); c = mix(vec3(Y), c, uSat); c = mix(c, c * vec3(1.05, .25, .2), uHurt * smoothstep(.12, .5, r2)); c += (h1(gl_FragCoord.xy + fract(uTime) * 91.) - .5) * mix(.030, .012, Y);
        if (uDbg > .5) { float d = texture(tDepth, vUv).r; vec4 h = texture(tHalf, vUv); if (uDbg < 1.5) { float z = lin(d); float v = 1. - log2(1. + z) / log2(1. + 1500.); c = mix(vec3(.03, .05, .16), vec3(1., .82, .55), clamp(v, 0., 1.)); c *= .85 + .15 * smoothstep(.02, .05, abs(fract(log2(1. + z) * 2.) - .5)); if (d > .99999) c = vec3(.02, .02, .07); } else if (uDbg < 2.5) c = vec3(h.r); else if (uDbg < 3.5) c = vec3(1., .7, .4) * h.g * 3.; else if (uDbg < 4.5) { vec3 P = wpos(vUv, d); vec3 a = (uShM[0] * vec4(P, 1.)).xyz, b = (uShM[1] * vec4(P, 1.)).xyz; vec3 tint = max(abs(a.x - .5), abs(a.y - .5)) < .47 ? vec3(1., .4, .3) : max(abs(b.x - .5), abs(b.y - .5)) < .47 ? vec3(.4, 1., .4) : vec3(.4, .5, 1.); c = tint * (.25 + .75 * (d > .99999 ? 1. : texture(uShD2, (uShM[2] * vec4(P + uSunDir, 1.)).xyz))); } else c = pow(texture(tRefl, vUv).rgb, vec3(1. / 2.2)); }
        o = vec4(c, dot(c, vec3(.299, .587, .114))); }`, { ...U, ...cam, tCol: t(), tBloom: t(), tExp: t(), tHalf: t(), tRefl: t(), tLut: { value: lut }, uSunUV: { value: new THREE.Vector2() }, uSunVis: { value: 0 }, uFlash: { value: 0 }, uSat: { value: 1 }, uHurt: { value: 0 }, uCA: { value: 0 }, uDbg: { value: 0 } });
    this.pAA = new Pass(`uniform sampler2D tIn; uniform vec2 uPx; void main(){ vec4 m = texture(tIn, vUv); float a = texture(tIn, vUv + uPx * vec2(-1., -1.)).a, b = texture(tIn, vUv + uPx * vec2(1., -1.)).a, c = texture(tIn, vUv + uPx * vec2(-1., 1.)).a, d = texture(tIn, vUv + uPx).a; float mn = min(m.a, min(min(a, b), min(c, d))), mx = max(m.a, max(max(a, b), max(c, d))); vec3 r = m.rgb;
        if (mx - mn > max(.05, mx * .13)) { vec2 dir = vec2(-((a + b) - (c + d)), (a + c) - (b + d)); float k = max((a + b + c + d) * .03125, .0078); dir = clamp(dir / (min(abs(dir.x), abs(dir.y)) + k), -8., 8.) * uPx; vec3 A = .5 * (texture(tIn, vUv - dir / 6.).rgb + texture(tIn, vUv + dir / 6.).rgb), B = A * .5 + .25 * (texture(tIn, vUv - dir * .5).rgb + texture(tIn, vUv + dir * .5).rgb); float l = dot(B, vec3(.299, .587, .114)); r = l < mn || l > mx ? A : B; }
        else { vec3 n = texture(tIn, vUv + vec2(uPx.x, 0)).rgb + texture(tIn, vUv - vec2(uPx.x, 0)).rgb + texture(tIn, vUv + vec2(0, uPx.y)).rgb + texture(tIn, vUv - vec2(0, uPx.y)).rgb; r = clamp(r + (r - n * .25) * .22, 0., 1.); } o = vec4(r, 1.); }`, { tIn: t(), uPx: { value: new THREE.Vector2() } });
  }
  reflect() {
    const c = this.camera, m = this.rcam ||= new THREE.PerspectiveCamera(); if (!this.q.refl || c.position.y > 90 || this.noRefl) { this.reflOn = 0; return; } this.reflOn = 1;
    // mirror about y = 0: view' = view * S, flipped winding handled by negative-determinant projection
    m.matrixAutoUpdate = false; m.matrixWorldAutoUpdate = false; const e = c.matrixWorld.elements, p = v3(e[12], -e[13], e[14]), f = v3(-e[8], e[9], -e[10]), u = v3(e[4], -e[5], e[6]);
    m.position.copy(p); m.up.copy(u).negate(); m.matrix.lookAt(p, v3().copy(p).add(f), m.up); m.matrix.setPosition(p); m.matrixWorld.copy(m.matrix); m.matrixWorldInverse.copy(m.matrix).invert(); m.projectionMatrix.copy(c.projectionMatrix); m.projectionMatrixInverse.copy(c.projectionMatrixInverse); m.near = c.near; m.far = c.far; m.layers.mask = 1;
    const vis = this.reflHide.map(o => o.visible); this.reflHide.forEach(o => o.visible = false); U.uRefl.value = 1; const r = this.r; r.setRenderTarget(this.refl); r.setClearColor(0, 1); r.clear(true, true, false); r.render(this.scene, m); U.uRefl.value = 0; this.reflHide.forEach((o, i) => o.visible = vis[i]);
  }
  render(dt, focus) {
    const r = this.r, c = this.camera, f = this.fx, F = this.camU; r.info.reset(); this.frame++; U.uFrame.value = this.frame; c.updateProjectionMatrix(); c.updateMatrixWorld(); this.scene.updateMatrixWorld();
    this.shadows(focus); this.reflect();
    r.setRenderTarget(this.main); r.setClearColor(0, 1); r.clear(true, true, false); r.render(this.scene, c); this.calls = r.info.render.calls; this.tris = r.info.render.triangles;
    F.tDepth.value = this.main.depthTexture; F.uEye.value.copy(c.position); F.uNF.value.set(c.near, c.far); F.uRes.value.set(this.w, this.h); F.uVP.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); F.uIVP.value.copy(F.uVP.value).invert(); if (this.first) this.prevVP.copy(F.uVP.value); F.uPVP.value.copy(this.prevVP);
    const D = this.pHalf.mat.defines; if (D.AO_N !== this.q.ao || D.VOL_N !== this.q.vol) { D.AO_N = this.q.ao; D.VOL_N = this.q.vol; this.pHalf.mat.needsUpdate = true; } if (this.pMB.mat.defines.MB_N !== this.q.blur) { this.pMB.mat.defines.MB_N = this.q.blur; this.pMB.mat.needsUpdate = true; }
    this.pHalf.run(r, this.half1); this.pBlur.u.tIn.value = this.half1.texture; this.pBlur.u.uDir.value.set(2 / this.w, 0); this.pBlur.run(r, this.half2); this.pBlur.u.tIn.value = this.half2.texture; this.pBlur.u.uDir.value.set(0, 2 / this.h); this.pBlur.run(r, this.half1);
    this.pComp.u.tCol.value = this.main.texture; this.pComp.u.tHalf.value = this.half1.texture; this.pComp.run(r, this.a);
    if (this.fxScene.children.length) { r.setRenderTarget(this.a); r.render(this.fxScene, c); }
    const mb = this.pMB.u; mb.tCol.value = this.a.texture; mb.uBlur.value = f.blur * Math.min(2, (1 / 60) / Math.max(dt, 1e-3)) * .55; mb.uDof.value = f.dof; mb.uFocus.value = f.dofDist; mb.uFr.value = this.frame % 8; this.pMB.run(r, this.b);
    let src = this.b; this.bl.forEach((t, i) => { this.pDown.u.tIn.value = src.texture; this.pDown.u.uPx.value.set(1 / src.width, 1 / src.height); this.pDown.u.uFirst.value = i ? 0 : 1; this.pDown.run(r, t); src = t; });
    this.pExp.u.tIn.value = this.bl[3].texture; this.pExp.u.tPrev.value = this.exp[0].texture; this.pExp.u.uK.value = this.first ? 1 : 1 - Math.exp(-dt * 1.6); this.pExp.run(r, this.exp[1]); this.exp.reverse();
    for (let i = this.bl.length - 1; i > 0; i--) { this.pUp.u.tIn.value = this.bl[i].texture; this.pUp.u.uPx.value.set(1 / this.bl[i].width, 1 / this.bl[i].height); this.pUp.u.uK.value = [0, .9, .9, .85, .8, .7][i]; this.pUp.run(r, this.bl[i - 1]); }
    const s = v3().copy(U.uSunDir.value).multiplyScalar(3000).add(c.position).project(c), k = this.pFin.u; k.uSunUV.value.set(s.x * .5 + .5, s.y * .5 + .5); const on = s.z < 1 && Math.abs(s.x) < 1.15 && Math.abs(s.y) < 1.15; this.sunVis = (this.sunVis || 0) + ((on ? this.sunClear ?? 1 : 0) - (this.sunVis || 0)) * Math.min(1, dt * 9); k.uSunVis.value = this.sunVis;
    k.tCol.value = this.b.texture; k.tBloom.value = this.bl[0].texture; k.tExp.value = this.exp[0].texture; k.tHalf.value = this.half1.texture; k.tRefl.value = this.refl.texture; k.uFlash.value = f.flash; k.uSat.value = f.sat; k.uHurt.value = f.hurt; k.uCA.value = f.ca; k.uDbg.value = this.debug; this.pFin.run(r, this.ldr);
    this.pAA.u.tIn.value = this.ldr.texture; this.pAA.u.uPx.value.set(1 / this.w, 1 / this.h); this.pAA.run(r, null); this.prevVP.copy(F.uVP.value); this.first = false; this.allCalls = r.info.render.calls; this.allTris = r.info.render.triangles;
  }
}
