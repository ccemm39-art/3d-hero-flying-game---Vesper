import json, io, struct, gzip, numpy as np
from PIL import Image, ImageFilter
from mhlib import SRC, C0
from people import CL, ARCH, PARTS
def im(p, m='RGBA'): return Image.open(p).convert(m)
def arr(i): return np.asarray(i).astype(np.float32) / 255
blobs = []; off = 0; meta = dict(big=[], small=[], normal=[], lum={})
def add(kind, name, img, q=84):
    global off
    b = io.BytesIO(); a = img.getchannel('A') if img.mode == 'RGBA' else None
    if a is not None and a.getextrema()[0] > 250: img = img.convert('RGB')
    img.save(b, 'WEBP', quality=q, method=6, **({'exact': True} if img.mode == 'RGBA' else {})); d = b.getvalue(); meta[kind].append(dict(name=name, off=off, len=len(d))); blobs.append(d); off += len(d)
def bleed(img):  # spread colour under transparent texels so mips do not go black
    a = arr(img); al = a[..., 3:]; c = a[..., :3] * al; w = al.copy(); out = c.copy(); 
    base = Image.fromarray((np.concatenate([c, al], 2) * 255).astype('u1'), 'RGBA')
    res = c.copy(); cov = al.copy()
    for r in (4, 16, 64):
        bl = arr(base.filter(ImageFilter.GaussianBlur(r))); k = (1 - cov) * (bl[..., 3:] > .004); res += k * bl[..., :3] / np.maximum(bl[..., 3:], .004); cov += k
    m = (c.sum((0, 1)) / max(al.sum(), 1)); res += (1 - cov) * m
    return Image.fromarray((np.clip(np.concatenate([res, al], 2), 0, 1) * 255).astype('u1'), 'RGBA')
def logo(a, cx, cy, rx, ry, dx, dy=0):
    """cover a disc with cloth copied from elsewhere on the same garment"""
    h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w]; d = np.sqrt(((x / w - cx) / rx) ** 2 + ((y / h - cy) / ry) ** 2); k = np.clip((1.18 - d) / .16, 0, 1)[..., None]
    s = np.roll(a, (int(-dy * h), int(-dx * w)), (0, 1)); a[:] = a * (1 - k) + s * k
LOGO = {'fc1': [(.79, .23, .085, .085, -.54)], 'fc2': [(.79, .23, .085, .085, -.54)], 'mc2': [(.56, .165, .072, .072, -.38)], 'mc4': [(.558, .165, .072, .072, -.38)],
        'mc6': [(.245, .135, .06, .035, 0, .1), (.53, .16, .13, .06, 0, .13), (.742, .165, .03, .03, 0, .1)]}
skins = sorted({a[2] for a in ARCH})
for s in skins: add('big', 'skin:' + s, im(f'{SRC}/p3/resources/skins/{s}.jpg', 'RGB').resize((1024, 1024), 3), 86)
def nrm_from(lum, s):
    gx = np.gradient(lum, axis=1) * s; gy = np.gradient(lum, axis=0) * s; n = np.stack([-gx, gy, np.ones_like(gx)], 2); n /= np.linalg.norm(n, axis=2, keepdims=True); return Image.fromarray(((n * .5 + .5) * 255).astype('u1'))
import os
RAW = json.load(open('../build/people.json')); BIN = np.fromfile('../build/people.bin', 'u1')
def get(r): return np.frombuffer(BIN, {'float32': 'f4', 'uint8': 'u1', 'uint32': 'u4'}[r[0]], r[2], r[1])
for k, n in CL.items():
    d = f'{C0}/clothes/{n}/{n}'; I = im(d + '_diffuse.png').resize((1024, 1024), 3); a = arr(I).copy()
    if os.path.exists(d + '_ao.png'): a[..., :3] *= arr(im(d + '_ao.png', 'L').resize((1024, 1024), 3))[..., None] ** .8
    for l in LOGO.get(k, []): logo(a, *l)
    a[-24:, -330:, :3] = a[-60:-36, -330:, :3]
    I = Image.fromarray((np.clip(a, 0, 1) * 255).astype('u1'), 'RGBA'); hasa = a[..., 3].min() < .9
    add('big', 'cloth:' + k, bleed(I) if hasa else I, 86)
    p = d + '_normal.png'
    N = im(p, 'RGB').resize((1024, 1024), 3) if os.path.exists(p) else nrm_from(np.asarray(I.convert('L').filter(ImageFilter.GaussianBlur(1))).astype(float) / 255, 9)
    add('normal', 'cloth:' + k, N, 88)
    lums = {}
    for ar in RAW['arch']:
        if ar['outfit'] != k: continue
        uv = get(ar['mesh']['uv']).reshape(-1, 2); s = get(ar['mesh']['s'])
        for sl in (1, 2, 3):
            m = uv[s == sl]
            if sl == 3 and k != 'mc1' or not len(m): continue
            c = a[(np.clip(1 - m[:, 1], 0, .999) * 1024).astype(int), (np.clip(m[:, 0], 0, .999) * 1024).astype(int), :3] ** 2.2; L = c @ [.2126, .7152, .0722]; lums[sl] = round(float(np.median(L)), 4)
        break
    meta['lum'][k] = lums
HAIR = ['short01','short02','short03','short04','afro01','bob01','bob02','braid01','long01','ponytail01']
for h in HAIR:
    p = f'{C0}/hair/{h}/{h}_diffuse.png'; p = p if os.path.exists(p) else f'{SRC}/p3/resources/textures/hair_{h}.png'
    I = bleed(im(p).resize((1024, 1024), 3)); a = arr(I); meta['lum'][h] = round(float(((a[..., :3] ** 2.2 @ np.array([.2126, .7152, .0722])) * a[..., 3]).sum() / a[..., 3].sum()), 4); add('big', 'hair:' + h, I, 84)
small = lambda p, m='RGBA': im(p, m).resize((512, 512), 3)
for s in ('shoes01','shoes02','shoes03','shoes04'):
    I = small(f'{C0}/clothes/{s}/{s}_diffuse.png', 'RGB'); add('small', s, I, 86); L = arr(I) ** 2.2 @ np.array([.2126, .7152, .0722]); meta['lum'][s] = round(float(np.median(L[L > .003])), 4)
for e in ('blue','bluegreen','brown','brownlight','deepblue','green','grey','ice'): add('small', 'eye:' + e, small(f'{SRC}/p3/resources/textures/eye_{e}.png', 'RGB'), 90)
for i in ('001','002','004','006','008','010','012'): add('small', 'brow:eyebrow' + i, bleed(small(f'{C0}/eyebrows/eyebrow{i}/eyebrow{i}.png')), 84)
add('small', 'lash', bleed(small(f'{SRC}/p3/resources/textures/eyelashes_eyelashes01.png')), 84)
add('small', 'fedora', small(f'{C0}/clothes/fedora01/fedora_diffuse.png', 'RGB'), 86); meta['lum']['fedora'] = .1
add('small', 'white', Image.new('RGB', (512, 512), (225, 214, 196)), 80)
js = json.dumps(meta).encode(); js += b' ' * (-(len(js) + 8) % 4)
open('../game/assets/chartex.bin', 'wb').write(struct.pack('<II', 0x58544556, len(js)) + js + b''.join(blobs)); print(off / 1e6, {k: len(v) for k, v in meta.items()}, meta['lum'])
if __name__ == '__main__':  # contact sheet
    t = [x for x in meta['big'] if x['name'].startswith('cloth')]; S = Image.new('RGB', (6 * 256, 512))
    for i, x in enumerate(t): S.paste(Image.open(io.BytesIO(blobs[meta['big'].index(x)])).convert('RGB').resize((256, 256)), (i % 6 * 256, i // 6 * 256))
    S.save(os.environ.get('VESPER_WORK', '/tmp/vesper-work') + '/ct.jpg')
