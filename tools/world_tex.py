import os
import io, json, struct, gzip, numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import map_coordinates, gaussian_filter
S = os.environ.get('VESPER_WORK', '/tmp/vesper-work') + '/src/'; OUT = '../game/assets/'
# ---------- sky: Poly Haven kloppenheim_06_puresky (CC0) ----------
def rgbe(path):
    f = open(path, 'rb'); 
    while f.readline().strip(): pass
    h, w = [int(x) for x in f.readline().split()[1::2]]; d = np.frombuffer(f.read(), 'u1'); o = np.zeros((h, w, 4), 'u1'); p = 0
    for y in range(h):
        assert d[p] == 2 and d[p + 1] == 2; p += 4
        for c in range(4):
            x = 0
            while x < w:
                n = int(d[p]); p += 1
                if n > 128: o[y, x:x + n - 128, c] = d[p]; p += 1; x += n - 128
                else: o[y, x:x + n, c] = d[p:p + n]; p += n; x += n
    return o[..., :3].astype(np.float32) * np.exp2(o[..., 3:].astype(np.float32) - 136)
I = rgbe(S + 'hdr/k2.hdr'); h, w, _ = I.shape; L = I @ np.array([.2126, .7152, .0722]); sy, sx = np.unravel_index(gaussian_filter(L, 3).argmax(), L.shape); el0 = 90 - (sy + .5) / h * 180; print('sun elev', el0, 'x', sx / w, 'peak', L.max(), 'median sky', np.median(L[:h // 2]))
EL = 10.5   # game sun elevation, degrees
# lift the sun: piecewise monotone remap of elevation; rotate so the sun sits at u=.25 (dir -x, see gfx.js)
H2 = 640; el = 90 - (np.arange(H2) + .5) / H2 * 100   # keep down to -10 degrees
src = np.interp(el, [-10, 0, EL, 30, 90], [-3, .3, el0, 25, 90]); yy = np.clip((90 - src) / 180 * h - .5, 0, h - 1); xx = np.arange(w) + sx - w * .25
Y, X = np.meshgrid(yy, xx, indexing='ij'); R = np.stack([map_coordinates(I[..., c], [Y, X], order=1, mode='wrap') for c in range(3)], 2)
R = np.minimum(R, np.percentile(R @ np.array([.2126, .7152, .0722]), 99.9) * 2.2)       # the analytic sun replaces the clipped disc
e = np.radians(el)[:, None]; az = (np.arange(w) / w - .25) * 2 * np.pi; cosg = np.sin(e) * np.sin(np.radians(EL)) + np.cos(e) * np.cos(np.radians(EL)) * np.cos(az)[None]; g = np.degrees(np.arccos(np.clip(cosg, -1, 1)))
lum = (R @ np.array([.2126, .7152, .0722]))[..., None]; warm = np.exp(-(g / 48) ** 2)[..., None]; low = np.exp(-np.clip(np.degrees(e), 0, 90) / 11)[..., None]
tint = np.array([1.34, .93, .60]) * warm + np.array([1.0, .98, 1.04]) * (1 - warm); R = R * tint; R = R * (1 - .5 * low) + lum * np.array([1.36, .90, .60]) * .5 * low * (1 + .7 * warm)
R *= .55 / np.median(lum); print('graded median', np.median(R), 'max', R.max())
m = np.maximum(R.max(2), 1e-9); ex = np.ceil(np.log2(m)); q = np.concatenate([np.clip(R / np.exp2(ex)[..., None] * 256, 0, 255), (ex + 128)[..., None]], 2).astype('u1')
planes = np.moveaxis(q, 2, 0); d = np.diff(planes.astype(int), axis=2, prepend=0).astype('u1')      # delta coded planes compress far better
raw = struct.pack('<4I', 0x594B5356, w, H2, int(EL * 100)) + d.tobytes(); z = gzip.compress(raw, 9); open(OUT + 'sky.bin', 'wb').write(z); print('sky', len(z) / 1e6)
Image.fromarray((np.clip(1 - np.exp(-R * 1.1), 0, 1) ** (1 / 2.2) * 255).astype('u1')).resize((1024, 320)).save(S + '../sky.jpg')
# ---------- scanned surfaces ----------
M = S + 'mat/'; blobs = []; off = 0; meta = dict(size=1024, layers=[])
def webp(i, q): b = io.BytesIO(); i.save(b, 'WEBP', quality=q, method=6); return b.getvalue()
def put(b):
    global off
    r = [off, len(b)]; blobs.append(b); off += len(b); return r
L1 = [('red_brick', 2.2), ('factory_brick', 2.0), ('red_brick_03', 1.6), ('whitewashed_brick', 2.6), ('concrete_pavement', 3.2), ('white_sandstone_bricks_03', 2.4), ('brushed_concrete', 4.0), ('granite_tile', 2.6), ('Asphalt010', 3.), ('Asphalt004', 2.2), ('gravel_floor', 2.5), ('Grass001', 2.4), ('Bark001', .8), ('Bark007', .9), ('dark_brick_wall', 1.6), ('concrete_wall_006', 4.)]
for n, metres in L1:
    ac = n[0].isupper(); g = lambda a, b: Image.open(f'{M}{n}_{b if ac else a}.jpg')
    c = g('diff', 'Color').convert('RGB').resize((1024, 1024), 3); nn = np.asarray(g('nor_gl', 'NormalGL').convert('RGB').resize((1024, 1024), 3)); r = np.asarray(g('rough', 'Roughness').convert('L').resize((1024, 1024), 3))
    C = (np.asarray(c) / 255.) ** 2.2; avg = C.mean((0, 1)); low_ = np.stack([gaussian_filter(C[..., k], 170, mode='wrap') for k in range(3)], 2); C = C / np.maximum(low_, 1e-3) * (low_ * .25 + avg * .75)    # flatten big stains so tiling is not visible
    c = Image.fromarray((np.clip(C, 0, 1) ** (1 / 2.2) * 255).astype('u1')); nr = np.dstack([nn[..., 0], nn[..., 1], r])
    meta['layers'].append(dict(name=n, metres=metres, avg=[round(float(x), 4) for x in avg], c=put(webp(c, 82)), n=put(webp(Image.fromarray(nr), 84)))); print(n, off // 1000)
# ---------- leaf clusters built from scanned leaves ----------
rs = np.random.RandomState(5)
def cluster(name, cols, rows, count, tint, size=(.06, .10)):
    c = np.asarray(Image.open(f'{M}{name}_Color.jpg').convert('RGB')).astype(np.float32) / 255; a = np.asarray(Image.open(f'{M}{name}_Opacity.jpg').convert('L')).astype(np.float32) / 255; hh, ww = a.shape
    cells = [np.dstack([c, a])[r * hh // rows:(r + 1) * hh // rows, k * ww // cols:(k + 1) * ww // cols] for r in range(rows) for k in range(cols)]; N = 1024; O = np.zeros((N, N, 4), np.float32); acc = Image.new('RGBA', (N, N))
    stems = [(rs.rand() * 2 * np.pi, .27 + .17 * rs.rand()) for _ in range(19)]
    for i in range(count):
        t, l = stems[i % 19]; q = (i // 19 + 1) / (count / 19); x = .5 + np.cos(t) * l * q + rs.normal(0, .035); y = .5 + np.sin(t) * l * q + rs.normal(0, .035); lf = cells[rs.randint(len(cells))].copy(); sh = .62 + .5 * (i / count) + rs.normal(0, .07); lf[..., :3] = np.clip(lf[..., :3] * sh * np.array(tint[rs.randint(len(tint))]), 0, 1); im = Image.fromarray((lf * 255).astype('u1'), 'RGBA'); s = int(N * rs.uniform(*size)); im = im.resize((s, int(s * im.height / im.width)), 3).rotate(np.degrees(-t) - 90 + rs.normal(0, 38), 3, True); acc.alpha_composite(im, (int(np.clip(x * N - im.width / 2, 0, N - im.width)), int(np.clip(y * N - im.height / 2, 0, N - im.height))))
    A = np.asarray(acc).astype(np.float32) / 255; m = A[..., 3:]; col = (A[..., :3] * m).sum((0, 1)) / m.sum(); blur = np.asarray(acc.filter(ImageFilter.GaussianBlur(12))).astype(np.float32) / 255; bg = np.where(blur[..., 3:] > .05, blur[..., :3], col); A = np.dstack([A[..., :3] * m + bg * (1 - m), m]); return Image.fromarray((np.clip(A, 0, 1) * 255).astype('u1'), 'RGBA')
meta['leaf'] = []
for n, c, r, k, t in (('LeafSet024', 3, 3, 420, [(1, 1, .8), (1.15, 1.05, .6), (.85, .95, .75)]), ('LeafSet010', 2, 2, 330, [(1.35, .95, .4), (1.5, .72, .3), (1.1, 1.05, .5), (1.3, .5, .25)])):
    i = cluster(n, c, r, k, t); i.save(S + f'../leaf_{n}.png'); b = io.BytesIO(); i.save(b, 'WEBP', quality=82, method=6); meta['leaf'].append(put(b.getvalue()))
g = Image.open(M + 'GraffitiSet001_Opacity.jpg').convert('L').resize((1024, 1024)); gc = Image.open(M + 'GraffitiSet001_Color.jpg').convert('RGB').resize((1024, 1024)); gc.putalpha(g); b = io.BytesIO(); gc.save(b, 'WEBP', quality=80); meta['graffiti'] = put(b.getvalue())
js = json.dumps(meta).encode(); js += b' ' * (-(len(js) + 8) % 4); open(OUT + 'world.bin', 'wb').write(struct.pack('<II', 0x58544556, len(js)) + js + b''.join(blobs)); print('world', off / 1e6)
