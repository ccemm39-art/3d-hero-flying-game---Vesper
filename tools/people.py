import os
import json, random, sys, numpy as np
from mhlib import *
OUT = os.path.dirname(os.path.abspath(__file__)) + '/../build/'
CL = {'fc1':'female_casualsuit01','fc2':'female_casualsuit02','fe1':'female_elegantsuit01','fs1':'female_sportsuit01','mc1':'male_casualsuit01','mc2':'male_casualsuit02',
      'mc3':'male_casualsuit03','mc4':'male_casualsuit04','mc5':'male_casualsuit05','mc6':'male_casualsuit06','me1':'male_elegantsuit01','mw1':'male_worksuit01'}
C, F, A = 'caucasian', 'african', 'asian'
# gender, race, skin, age, muscle, weight, height, outfit, shoes, hairs, seed
MH_ = ['short01','short02','short03','short04']
ARCH = [
 ('male',{C:1},'young_caucasian_male',.5,.55,.45,.6,'mc2','shoes02',MH_,1),
 ('male',{F:1},'young_african_male',.5,.75,.5,.7,'mc4','shoes02',['afro01','short03','short02'],2),
 ('male',{A:1},'middleage_asian_male',.68,.5,.5,.45,'mc3','shoes01',['short04','short01','short03'],3),
 ('male',{C:1},'old_caucasian_male',.93,.4,.75,.5,'me1','shoes03',['short03','short04','fedora'],4),
 ('male',{F:1},'middleage_african_male',.65,.6,.4,.65,'me1','shoes03',['short03','short02','fedora'],5),
 ('male',{A:1},'young_asian_male',.5,.5,.35,.5,'mc6','shoes02',MH_,6),
 ('male',{C:1},'middleage_caucasian_male',.7,.6,.88,.55,'mw1','shoes04',['short04','short03','short02'],7),
 ('male',{F:1},'old_african_male',.9,.45,.55,.5,'mc5','shoes01',['short03','fedora','short02'],8),
 ('male',{C:.8,A:.2},'young_caucasian_male2',.52,.55,.4,.7,'mc1','shoes01',['short01','short02','short04'],9),
 ('male',{C:.5,F:.5},'middleage_african_male',.66,.6,.8,.55,'mc3','shoes04',['short03','afro01','short02'],10),
 ('male',{A:1},'middleage_asian_male',.7,.5,.62,.4,'me1','shoes03',['short02','short04','short03'],11),
 ('male',{A:.8,C:.2},'old_asian_male',.92,.35,.45,.35,'mc5','shoes04',['short03','short04','fedora'],12),
 ('male',{C:.6,F:.4},'young_caucasian_male',.55,.8,.5,.6,'mw1','shoes02',['short02','short03','afro01'],13),
 ('female',{C:1},'young_caucasian_female',.5,.5,.42,.55,'fc1','shoes02',['long01','ponytail01','bob01'],14),
 ('female',{F:1},'young_african_female',.5,.6,.5,.6,'fc2','shoes02',['afro01','braid01','ponytail01'],15),
 ('female',{A:1},'middleage_asian_female',.62,.45,.42,.45,'fe1','shoes03',['bob02','bob01','long01'],16),
 ('female',{A:1},'young_asian_female',.5,.6,.4,.5,'fs1','shoes02',['ponytail01','bob02','long01'],17),
 ('female',{F:1},'middleage_african_female',.65,.5,.68,.55,'fe1','shoes03',['afro01','bob01','braid01'],18),
 ('female',{C:1},'old_caucasian_female',.92,.4,.6,.4,'mc3','shoes01',['short04','bob02','bob01'],19),
 ('female',{C:1},'middleage_caucasian_female',.68,.45,.85,.5,'fc1','shoes01',['bob02','ponytail01','short04'],20),
 ('female',{C:.5,F:.5},'young_caucasian_female2',.52,.55,.45,.6,'mc6','shoes02',['long01','afro01','braid01'],21),
 ('female',{F:1},'old_african_female',.9,.45,.72,.4,'fe1','shoes03',['short04','afro01','bob02'],22),
 ('female',{C:.7,A:.3},'middleage_caucasian_female',.6,.5,.42,.65,'me1','shoes03',['bob01','ponytail01','long01'],23),
 ('female',{A:.9,C:.1},'young_asian_female',.54,.45,.55,.45,'mc5','shoes01',['bob01','braid01','bob02'],24),
]
FACE = ['nose/nose-width2','nose/nose-scale-vert','nose/nose-hump','nose/nose-volume','nose/nose-width1','nose/nose-scale-depth','chin/chin-width','chin/chin-height','chin/chin-prominent','chin/chin-bones',
        'mouth/mouth-scale-horiz','mouth/mouth-lowerlip-volume','mouth/mouth-upperlip-volume','head/head-scale-horiz','head/head-scale-vert','head/head-fat','cheek/l-cheek-bones','cheek/l-cheek-volume','forehead/forehead-temple','neck/neck-scale-horiz']
SHAPE = ['head/head-oval','head/head-round','head/head-square','head/head-rectangular','head/head-diamond','head/head-triangular','head/head-invertedtriangular']
def rface(seed):
    r = random.Random(seed); f = {}
    for t in r.sample(FACE, 11):
        a = r.uniform(-.65, .65); s = '-incr' if a > 0 else '-decr'
        f[t + s] = abs(a)
        if '/l-' in t: f[t.replace('/l-', '/r-') + s] = abs(a)
    f[r.choice(SHAPE)] = r.uniform(.3, .7)
    return f

PARTS = dict(skin=0, top=1, bottom=2, shoes=3, eye=4, brow=5, teeth=6, hair=7, lash=8)
FACES_BODY = [i for i, g in enumerate(BASE['g']) if g == 'body']

def body_part(v, W, delete):
    fs = [BASE['f'][i] for i in FACES_BODY]; ft = [BASE['ft'][i] for i in FACES_BODY]
    n = normals(v, fs)
    keep = [i for i, q in enumerate(fs) if not all(a in delete for a in q)]
    return unweld(v, n, W, [fs[i] for i in keep], BASE['vt'], [ft[i] for i in keep])

def cloth_part(path, v, W):
    c = load_mhclo(path); o = c['obj']; p = fit(c, v)
    m = unweld(p, normals(p, o['f']), fit_weights(c, W), o['f'], o['vt'], o['ft'])
    m['comp'] = comps(len(p), o['f'])[m['src']]; m['dele'] = c['dele']; return m

def region(code, m, v):
    """top/bottom slot per vertex"""
    waist = joint(v, 'spine05')[1]
    r = np.zeros(len(m['p']), int)
    if code == 'mc1':
        u, w = m['uv'][:, 0], 1 - m['uv'][:, 1]
        r[:] = PARTS['top']; r[(u > .36) & (u < .72)] = PARTS['bottom']; r[(u < .32) & (w < .28) | (u > .7) & (w < .22) & (m['p'][:, 1] < v[:, 1].min() + 1.5)] = PARTS['shoes']
        return r
    for c in np.unique(m['comp']):
        k = m['comp'] == c; y = m['p'][k, 1]
        r[k] = PARTS['top'] if y.mean() > waist else PARTS['bottom']
        if code == 'mw1': r[k] = PARTS['top'] if y.max() - y.min() < 6 and y.min() > waist and (y.max() - y.min()) > 2 else PARTS['bottom']
    return r

def pack_mesh(ms, H0):
    P = np.concatenate([m['p'] for m in ms]) * .1; P[:, 1] -= H0 * .1
    N = np.concatenate([m['n'] for m in ms]); U = np.concatenate([m['uv'] for m in ms]); W = np.concatenate([m['W'] for m in ms]); S = np.concatenate([m['slot'] for m in ms])
    off = 0; T = []
    for m in ms: T.append(m['t'] + off); off += len(m['p'])
    b, w = top4(W)
    return dict(p=P, n=N, uv=U % 1.00001, b=b, w=w, s=S, t=np.concatenate(T))

def eye_weights(W, n): 
    w = np.zeros((n, len(BONES))); w[:, BI['head']] = 1; return w

def build_person(v, W, outfit, shoes, brow, hairs, teeth=True):
    v = v.copy(); dele = set(); ms = []
    if outfit:
        m = cloth_part(f'{C0}/clothes/{CL[outfit]}/{CL[outfit]}.mhclo', v, W); m['slot'] = region(outfit, m, v); dele |= m['dele']; ms.append(m)
    if shoes:
        m = cloth_part(f'{C0}/clothes/{shoes}/{shoes}.mhclo', v, W); m['slot'] = np.full(len(m['p']), PARTS['shoes']); dele |= m['dele']; ms.append(m)
    b = body_part(v, W, dele); b['slot'] = np.zeros(len(b['p']), int); ms.insert(0, b)
    e = cloth_part(f'{C0}/eyes/low-poly/low-poly.mhclo', v, W); e['W'] = eye_weights(W, len(e['p'])); e['slot'] = np.full(len(e['p']), PARTS['eye']); ms.append(e)
    for d, s in ((f'eyebrows/{brow}/{brow}', 'brow'), ('eyelashes/eyelashes01/eyelashes01', 'lash')):
        m = cloth_part(f'{C0}/{d}.mhclo', v, W); m['slot'] = np.full(len(m['p']), PARTS[s]); ms.append(m)
    if teeth:
        for g, bn in (('helper-upper-teeth', 'head'), ('helper-lower-teeth', 'jaw')):
            ids = [i for i, x in enumerate(BASE['g']) if x == g]; fs = [BASE['f'][i] for i in ids]
            m = unweld(v, normals(v, fs), W, fs, BASE['vt'], [BASE['ft'][i] for i in ids]); m['W'] = np.zeros((len(m['p']), len(BONES))); m['W'][:, BI[bn]] = 1
            m['slot'] = np.full(len(m['p']), PARTS['teeth']); ms.append(m)
    H0 = min(m['p'][:, 1].min() for m in ms); H1 = v[:13380, 1].max()
    J = skeleton(v) * .1; J[:, 1] -= H0 * .1
    out = pack_mesh(ms, H0); out['J'] = J; out['H'] = (H1 - H0) * .1
    hs = {}
    for h in hairs:
        p = f'{C0}/clothes/fedora01/fedora.mhclo' if h == 'fedora' else f'{C0}/hair/{h}/{h}.mhclo'
        c = cloth_part(p, v, W); 
        w = c['W'].copy()  # hair follows head, long strands blend to the torso
        c['W'] = w
        c['slot'] = np.full(len(c['p']), PARTS['hair']); hs[h] = pack_mesh([c], H0)
    return out, hs

if __name__ == '__main__':
    W = base_weights(); blobs = []; off = 0; meta = dict(bones=BONES, parent=[-1 if PARENT[b] is None else BI[PARENT[b]] for b in BONES], arch=[], hair={})
    def put(a):
        global off
        r = [str(a.dtype), off, int(a.size)]; b = a.tobytes(); b += b'\0' * (-len(b) % 4); blobs.append(b); off += len(b); return r
    def dump(m):
        return dict(n=len(m['p']), p=put(m['p'].astype('f4')), nrm=put(m['n'].astype('f4')), uv=put(m['uv'].astype('f4')), b=put(m['b']), w=put(m['w']), s=put(m['s'].astype('u1')), t=put(m['t'].astype('u4')))
    dirs = {}
    for i, (g, race, skin, age, mu, we, he, outfit, shoes, hairs, seed) in enumerate(ARCH):
        v = make_body(g, race, age, mu, we, .5 + (he - .5) * .3, face=rface(seed))
        Hb = v[:13380, 1].max() - v[:13380, 1].min(); v *= ((17.6 if g == 'male' else 16.4) + (he - .5) * 5) / Hb
        brow = ['eyebrow001','eyebrow002','eyebrow004','eyebrow006','eyebrow008','eyebrow010','eyebrow012'][seed % 7]
        m, hs = build_person(v, W, outfit, shoes, brow, hairs)
        a = dict(gender=g, age=age, skin=skin, outfit=outfit, shoes=shoes, brow=brow, H=m['H'], J=np.round(m['J'], 5).tolist(), mesh=dump(m), hair={})
        a['dirs'] = {k: np.round(d, 5).tolist() for k, d in rest_dirs(v).items()}
        for h, hm in hs.items():
            if h not in meta['hair']: meta['hair'][h] = dict(n=len(hm['p']), uv=put(hm['uv'].astype('f4')), t=put(hm['t'].astype('u4')))
            a['hair'][h] = dict(p=put(hm['p'].astype('f4')), nrm=put(hm['n'].astype('f4')), b=put(hm['b']), w=put(hm['w']))
        meta['arch'].append(a); print(i, g, outfit, len(m['p']), len(m['t']), 'H', round(m['H'], 2), flush=True)
    json.dump(meta, open(OUT + 'people.json', 'w')); open(OUT + 'people.bin', 'wb').write(b''.join(blobs)); print(off / 1e6, 'MB')
