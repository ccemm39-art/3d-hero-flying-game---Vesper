"""MakeHuman (CC0) loading helpers: morphs, clothes fitting, 31-bone rig."""
import os, json, glob, functools, numpy as np
SRC = os.environ.get('VSRC', os.environ.get('VESPER_WORK', '/tmp/vesper-work') + '/src')
MH = SRC + '/mhm/makehuman/data'
C0 = SRC + '/cc0c'

BONES = ['hips','spine1','spine2','spine3','neck','head','jaw']
for s in 'LR':
    BONES += [b + '.' + s for b in ('clavicle','upperarm','forearm','hand','fing1','fing2','thumb1','thumb2','thigh','shin','foot','toe')]
BI = {b: i for i, b in enumerate(BONES)}
PARENT = {'hips': None,'spine1':'hips','spine2':'spine1','spine3':'spine2','neck':'spine3','head':'neck','jaw':'head'}
for s in 'LR':
    PARENT.update({f'clavicle.{s}':'spine3', f'upperarm.{s}':f'clavicle.{s}', f'forearm.{s}':f'upperarm.{s}', f'hand.{s}':f'forearm.{s}',
      f'fing1.{s}':f'hand.{s}', f'fing2.{s}':f'fing1.{s}', f'thumb1.{s}':f'hand.{s}', f'thumb2.{s}':f'thumb1.{s}',
      f'thigh.{s}':'hips', f'shin.{s}':f'thigh.{s}', f'foot.{s}':f'shin.{s}', f'toe.{s}':f'foot.{s}'})

def mapbone(n):
    b, _, s = n.partition('.')
    f = lambda x: f'{x}.{s}'
    if b in ('root',): return 'hips'
    if b.startswith('pelvis'): return 'hips'
    if b in ('spine05',): return 'hips'
    if b == 'spine04': return 'spine1'
    if b == 'spine03': return 'spine2'
    if b in ('spine02','spine01','breast'): return 'spine3'
    if b in ('neck01','neck02'): return 'neck'
    if b == 'neck03': return 'neck'
    if b in ('clavicle','shoulder01'): return f('clavicle')
    if b.startswith('upperarm'): return f('upperarm')
    if b.startswith('lowerarm'): return f('forearm')
    if b == 'wrist' or b.startswith('metacarpal'): return f('hand')
    if b == 'finger1-1': return f('hand') if False else f('thumb1')
    if b in ('finger1-2','finger1-3'): return f('thumb2')
    if b.startswith('finger'): return f('fing1') if b.endswith('-1') else f('fing2')
    if b.startswith('upperleg'): return f('thigh')
    if b.startswith('lowerleg'): return f('shin')
    if b == 'foot': return f('foot')
    if b.startswith('toe'): return f('toe')
    if b in ('jaw','special04','oris05','oris06','oris07','tongue00','tongue01','tongue02','tongue03','tongue04','tongue05','tongue06','tongue07'): return 'jaw'
    return 'head'

@functools.lru_cache(None)
def load_obj(path):
    v, vt, f, ft, g = [], [], [], [], []
    cur = None
    for l in open(path):
        if l.startswith('v '): v.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt '): vt.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('g '): cur = l.split()[1]
        elif l.startswith('f '):
            a = [x.split('/') for x in l.split()[1:]]
            f.append([int(x[0]) - 1 for x in a]); ft.append([int(x[1]) - 1 if len(x) > 1 and x[1] else 0 for x in a]); g.append(cur)
    return dict(v=np.array(v), vt=np.array(vt) if vt else np.zeros((1, 2)), f=f, ft=ft, g=np.array(g))

@functools.lru_cache(None)
def target(rel):
    idx, d = [], []
    for l in open(f'{MH}/targets/{rel}.target'):
        if l[0] == '#' or not l.strip(): continue
        a = l.split(); idx.append(int(a[0])); d.append([float(x) for x in a[1:4]])
    return np.array(idx, int), np.array(d).reshape(-1, 3)

BASE = load_obj(MH + '/3dobjs/base.obj')

def tri(v, names):  # 0..1 -> weights on (min, avg, max)
    if v < .5: return {names[0]: 1 - 2 * v, names[1]: 2 * v}
    return {names[1]: 2 - 2 * v, names[2]: 2 * v - 1}

def make_body(gender, race, age=.5, muscle=.5, weight=.5, height=.5, prop=.7, face=None, extra=None):
    """age: .5 young .. 1 old; race: dict of weights"""
    v = BASE['v'].copy()
    def add(rel, w):
        if abs(w) < 1e-4 or not os.path.exists(f'{MH}/targets/{rel}.target'): return
        i, d = target(rel); v[i] += d * w
    ages = {'young': 1 - (age - .5) * 2, 'old': (age - .5) * 2}
    ms = tri(muscle, ['minmuscle', 'averagemuscle', 'maxmuscle'])
    ws = tri(weight, ['minweight', 'averageweight', 'maxweight'])
    for a, aw in ages.items():
        for r, rw in race.items(): add(f'macrodetails/{r}-{gender}-{a}', aw * rw)
        for m, mw in ms.items():
            for w, ww in ws.items():
                add(f'macrodetails/universal-{gender}-{a}-{m}-{w}', aw * mw * ww)
                h = 'maxheight' if height > .5 else 'minheight'
                add(f'macrodetails/height/{gender}-{a}-{m}-{w}-{h}', aw * mw * ww * abs(height - .5) * 2)
                p = 'idealproportions' if prop > .5 else 'uncommonproportions'
                add(f'macrodetails/proportions/{gender}-{a}-{m}-{w}-{p}', aw * mw * ww * abs(prop - .5) * 2)
    for rel, w in (face or {}).items(): add(rel, w)
    for rel, w in (extra or {}).items(): add(rel, w)
    return v

@functools.lru_cache(None)
def base_weights():
    W = np.zeros((len(BASE['v']), len(BONES)))
    js = json.load(open(MH + '/rigs/default_weights.mhw'))['weights']
    for bn, lst in js.items():
        k = BI[mapbone(bn)]
        a = np.array(lst); W[a[:, 0].astype(int), k] += a[:, 1]
    s = W.sum(1); bad = s < 1e-6
    if bad.any():  # helpers without weights: copy nearest weighted vertex
        from scipy.spatial import cKDTree
        t = cKDTree(BASE['v'][~bad]); _, n = t.query(BASE['v'][bad]); W[bad] = W[~bad][n]; s = W.sum(1)
    return W / s[:, None]

_sk = json.load(open(MH + '/rigs/default.mhskel'))
def joint(v, name, end='head'):
    return v[_sk['joints'][_sk['bones'][name][end]]].mean(0)

def skeleton(v):
    J = np.zeros((len(BONES), 3))
    def s(b, src, end='head'): J[BI[b]] = joint(v, src, end)
    s('spine1', 'spine04'); s('spine2', 'spine03'); s('spine3', 'spine02'); s('neck', 'neck01'); s('head', 'head'); s('jaw', 'jaw')
    J[BI['hips']] = (joint(v, 'upperleg01.L') + joint(v, 'upperleg01.R')) / 2 + [0, .35, 0]
    for S in 'LR':
        for b, src in (('clavicle','clavicle'),('upperarm','upperarm01'),('forearm','lowerarm01'),('hand','wrist'),('thumb1','finger1-1'),('thumb2','finger1-2'),('thigh','upperleg01'),('shin','lowerleg01'),('foot','foot')):
            s(f'{b}.{S}', f'{src}.{S}')
        J[BI[f'fing1.{S}']] = np.mean([joint(v, f'finger{k}-1.{S}') for k in (2,3,4,5)], 0)
        J[BI[f'fing2.{S}']] = np.mean([joint(v, f'finger{k}-2.{S}') for k in (2,3,4,5)], 0)
        J[BI[f'toe.{S}']] = joint(v, f'toe2-1.{S}')
    return J

def rest_dirs(v):
    """bind direction for each bone (used by the retargeter)"""
    J = skeleton(v); D = {}
    ch = {'hips':'spine1','spine1':'spine2','spine2':'spine3','spine3':'neck','neck':'head'}
    for S in 'LR':
        ch.update({f'clavicle.{S}':f'upperarm.{S}',f'upperarm.{S}':f'forearm.{S}',f'forearm.{S}':f'hand.{S}',f'hand.{S}':f'fing1.{S}',f'fing1.{S}':f'fing2.{S}',f'thumb1.{S}':f'thumb2.{S}',f'thigh.{S}':f'shin.{S}',f'shin.{S}':f'foot.{S}',f'foot.{S}':f'toe.{S}'})
    for a, b in ch.items(): D[a] = J[BI[b]] - J[BI[a]]
    D['head'] = np.array([0, 1., 0])
    for S in 'LR':
        D[f'fing2.{S}'] = np.mean([joint(v, f'finger{k}-3.{S}', 'tail') for k in (2,3,4,5)], 0) - J[BI[f'fing2.{S}']]
        D[f'thumb2.{S}'] = joint(v, f'finger1-3.{S}', 'tail') - J[BI[f'thumb2.{S}']]
        D[f'toe.{S}'] = np.array([D[f'foot.{S}'][0], 0, D[f'foot.{S}'][2]])
    return {k: d / np.linalg.norm(d) for k, d in D.items()}

@functools.lru_cache(None)
def load_mhclo(path):
    idx, w, o, sc, dele = [], [], [], {}, set()
    mode = None; obj = None
    for l in open(path):
        a = l.split()
        if not a or a[0][0] == '#': continue
        if a[0] == 'obj_file': obj = a[1]
        elif a[0] in ('x_scale', 'y_scale', 'z_scale'): sc[a[0][0]] = (int(a[1]), int(a[2]), float(a[3]))
        elif a[0] == 'verts': mode = 'v'
        elif a[0] == 'delete_verts': mode = 'd'
        elif mode == 'v' and (a[0].lstrip('-').isdigit()):
            if len(a) >= 9: idx.append([int(x) for x in a[:3]]); w.append([float(x) for x in a[3:6]]); o.append([float(x) for x in a[6:9]])
            else: idx.append([int(a[0])] * 3); w.append([1, 0, 0]); o.append([0, 0, 0])
        elif mode == 'd' and a[0].isdigit():
            i = 0
            while i < len(a):
                if i + 2 < len(a) and a[i + 1] == '-': dele.update(range(int(a[i]), int(a[i + 2]) + 1)); i += 3
                else: dele.add(int(a[i])); i += 1
        # other keywords can sit between the header and the data
    d = os.path.dirname(path); p = f'{d}/{obj}' if obj else path
    if not os.path.exists(p): p = path[:-6] + '.obj'
    return dict(idx=np.array(idx), w=np.array(w), o=np.array(o), sc=sc, dele=dele, obj=load_obj(p))

def fit(clo, v):
    sc = np.ones(3)
    for k, ax in (('x', 0), ('y', 1), ('z', 2)):
        if k in clo['sc']:
            a, b, den = clo['sc'][k]; sc[ax] = abs(v[a, ax] - v[b, ax]) / den
    return (v[clo['idx']] * clo['w'][..., None]).sum(1) + clo['o'] * sc

def fit_weights(clo, W):
    w = np.clip(clo['w'], 0, None); w = w / np.maximum(w.sum(1, keepdims=True), 1e-6)
    return (W[clo['idx']] * w[..., None]).sum(1)

def comps(n, faces):
    p = np.arange(n)
    def fd(i):
        while p[i] != i: p[i] = p[p[i]]; i = p[i]
        return i
    for q in faces:
        r = fd(q[0])
        for b in q[1:]: p[fd(b)] = r
    return np.array([fd(i) for i in range(n)])

def normals(v, faces):
    """area weighted smooth normals for quad/tri faces"""
    n = np.zeros_like(v)
    t = np.array([(q[0], q[1], q[2]) for q in faces] + [(q[0], q[2], q[3]) for q in faces if len(q) > 3])
    fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    for k in range(3): np.add.at(n, t[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

def unweld(v, n, W, faces, vt, ft):
    """split by uv -> flat arrays + triangle indices"""
    key, out, tris = {}, [], []
    for q, qt in zip(faces, ft):
        ids = []
        for a, b in zip(q, qt):
            k = (a, b); i = key.get(k)
            if i is None: i = key[k] = len(out); out.append(k)
            ids.append(i)
        for j in range(1, len(ids) - 1): tris.append((ids[0], ids[j], ids[j + 1]))
    o = np.array(out)
    return dict(p=v[o[:, 0]], n=n[o[:, 0]], uv=vt[o[:, 1]], W=W[o[:, 0]], src=o[:, 0], t=np.array(tris))

def top4(W):
    o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); w[w < .01] = 0
    w /= w.sum(1, keepdims=True); q = np.floor(w * 255 + .5).astype(int)
    q[:, 0] += 255 - q.sum(1)
    return o.astype(np.uint8), q.astype(np.uint8)
