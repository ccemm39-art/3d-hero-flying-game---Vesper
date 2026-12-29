import json, struct, gzip, numpy as np
from mhlib import *
G = json.load(open(SRC + '/ual/AnimationLibrary_Godot_Standard.gltf')); B = open(SRC + '/ual/AnimationLibrary_Godot_Standard.bin', 'rb').read()
CT = {5126: ('f4', 4), 5123: ('u2', 2), 5121: ('u1', 1)}; NC = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = G['accessors'][i]; bv = G['bufferViews'][a['bufferView']]; t, s = CT[a['componentType']]
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); return np.frombuffer(B, t, a['count'] * NC[a['type']], o).reshape(a['count'], -1).astype(float)
# --- quaternions xyzw
def qm(a, b):
    x1, y1, z1, w1 = np.moveaxis(np.asarray(a, float), -1, 0); x2, y2, z2, w2 = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2, w1*w2-x1*x2-y1*y2-z1*z2], -1)
def qc(q): return np.asarray(q) * [-1, -1, -1, 1]
def qr(q, v): v = np.asarray(v, float); t = np.broadcast_to(np.concatenate([v, np.zeros(v.shape[:-1] + (1,))], -1), np.broadcast_shapes(np.shape(q), v.shape[:-1] + (4,))); return qm(qm(q, t), qc(q))[..., :3]
def qfrom(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); c = np.cross(a, b); q = np.append(c, 1 + a @ b); return q / np.linalg.norm(q)
def axis(ax, deg): a = np.radians(deg) / 2; ax = np.array(ax, float); ax /= np.linalg.norm(ax); return np.append(ax * np.sin(a), np.cos(a))
def euler(p, y, r): return qm(axis([0, 1, 0], y), qm(axis([1, 0, 0], p), axis([0, 0, 1], r)))   # pitch forward +, yaw left +, roll
def mat2q(m):
    from scipy.spatial.transform import Rotation as R; return R.from_matrix(m).as_quat()
def slerp(a, b, t):
    d = (a * b).sum(-1, keepdims=True); b = np.where(d < 0, -b, b); d = np.clip(np.abs(d), 0, 1); th = np.arccos(d); s = np.sin(th)
    r = np.where(s < 1e-5, a * (1 - t) + b * t, (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / np.where(s < 1e-5, 1, s)); return r / np.linalg.norm(r, axis=-1, keepdims=True)

N = G['nodes']; NM = {n['name']: i for i, n in enumerate(N)}; par = {}
for i, n in enumerate(N):
    for c in n.get('children', []): par[c] = i
def globals_(tr):
    """tr: node -> (T[f,3], R[f,4]); returns global rot/pos"""
    R, P = {}, {}
    def go(i):
        if i in R: return
        t, r = tr[i]
        if i in par: go(par[i]); p = par[i]; R[i] = qm(R[p], r); P[i] = P[p] + qr(R[p], t)
        else: R[i], P[i] = r, t
    for i in range(len(N)): go(i)
    return R, P
rest = {i: (np.array([n.get('translation', [0, 0, 0])], float), np.array([n.get('rotation', [0, 0, 0, 1])], float)) for i, n in enumerate(N)}
R0, P0 = globals_(rest)
SM = {'hips':'hips','spine1':'spine.001','spine2':'spine.002','spine3':'spine.003','neck':'neck','head':'head','jaw':'head'}
for s in 'LR': SM.update({f'{a}.{s}': f'{b}.{s}' for a, b in dict(clavicle='shoulder',upperarm='upper_arm',forearm='forearm',hand='hand',fing1='f_middle.01',fing2='f_middle.02',thumb1='thumb.01',thumb2='thumb.02',thigh='thigh',shin='shin',foot='foot',toe='toe').items()})
SI = {b: NM['DEF-' + SM[b]] for b in BONES}
sp = lambda n: P0[NM['DEF-' + n]][0]
print('src: toe-foot', sp('toe.L') - sp('foot.L'), 'left hand x', sp('hand.L')[0], 'hips h', sp('hips')[1])
V = make_body('male', {'caucasian': .5, 'african': .5}, .5, .6, .45, .5); D = rest_dirs(V)
SD = {}
for s in 'LR':
    for a, b, c in (('upperarm','upper_arm','forearm'),('forearm','forearm','hand'),('hand','hand','f_middle.01'),('fing1','f_middle.01','f_middle.02'),('fing2','f_middle.02','f_middle.03'),('thumb1','thumb.01','thumb.02'),('thumb2','thumb.02','thumb.03'),('thigh','thigh','shin'),('shin','shin','foot'),('clavicle','shoulder','upper_arm')):
        SD[f'{a}.{s}'] = sp(f'{c}.{s}') - sp(f'{b}.{s}')
ALIGN = {b: qfrom(D[b], SD[b]) if b in SD else np.array([0, 0, 0, 1.]) for b in BONES}
for s in 'LR': ALIGN['clavicle.' + s] = np.array([0, 0, 0, 1.])
SH = sp('hips')[1]; FPS = 30
def lerpk(t, k, v, rot):
    i = np.clip(np.searchsorted(k, t, 'right') - 1, 0, len(k) - 2) if len(k) > 1 else np.zeros(len(t), int)
    if len(k) == 1: return np.repeat(v[:1], len(t), 0)
    u = np.clip((t - k[i]) / np.maximum(k[i + 1] - k[i], 1e-6), 0, 1)[:, None]
    return slerp(v[i], v[i + 1], u) if rot else v[i] * (1 - u) + v[i + 1] * u
CLIPS = {}
def bake(name, out, loop=False, rate=1):
    a = next(x for x in G['animations'] if x['name'] == name); ch = {}; T = 0
    for c in a['channels']:
        s = a['samplers'][c['sampler']]; k = acc(s['input'])[:, 0]; v = acc(s['output']); T = max(T, k[-1])
        if c['target']['path'] in ('translation', 'rotation'): ch[(c['target']['node'], c['target']['path'])] = (k, v, s.get('interpolation', 'LINEAR'))
    n = int(round(T * FPS)) + 1; t = np.linspace(0, T, n); tr = {}
    for i in rest:
        tt = lerpk(t, *ch[(i, 'translation')][:2], False) if (i, 'translation') in ch else np.repeat(rest[i][0], n, 0)
        rr = lerpk(t, *ch[(i, 'rotation')][:2], True) if (i, 'rotation') in ch else np.repeat(rest[i][1], n, 0)
        tr[i] = (tt, rr)
    R, P = globals_(tr); Q = np.zeros((n, len(BONES), 4))
    for b in BONES: Q[:, BI[b]] = qm(qm(R[SI[b]], qc(R0[SI[b]])), ALIGN[b])
    H = (P[SI['hips']] - P0[SI['hips']]) / SH
    sp_ = 0
    if loop:
        ys = []
        for s in 'LR':
            f = P[NM['DEF-toe.' + s]]; vz = np.gradient(f[:, 2], t); low = f[:, 1] < np.percentile(f[:, 1], 30); ys.append(-np.median(vz[low]))
        sp_ = float(np.mean(ys) / SH)
    CLIPS[out] = dict(q=Q, h=H, loop=loop, speed=sp_); print(out, n, 'speed/hip', round(sp_, 2), flush=True)
for a, b, l in (('Walk_Loop','walk',1),('Walk_Formal_Loop','walkf',1),('Jog_Fwd_Loop','jog',1),('Sprint_Loop','sprint',1),('Idle_Loop','idle',1),('Idle_Talking_Loop','talk',1),('Crouch_Idle_Loop','crouch',1),('Dance_Loop','dance',1),
   ('Death01','death',0),('Driving_Loop','drive',1),('Hit_Chest','hit',0),('Hit_Head','hithead',0),('Interact','interact',0),('Jump_Start','jump',0),('Jump_Loop','fall',1),('Jump_Land','land',0),('PickUp_Table','pickup',0),('Punch_Jab','jab',0),('Punch_Cross','cross',0),('Punch_Enter','guard',0),
   ('Roll','roll',0),('Sitting_Idle_Loop','sit',1),('Sitting_Talking_Loop','sittalk',1),('Spell_Simple_Shoot','cast',0),('Spell_Simple_Idle_Loop','castidle',1),('Swim_Fwd_Loop','swim',1),('Sword_Attack','swing',0),('Push_Loop','push',1),('Fixing_Kneeling','fix',1)): bake(a, b, bool(l))

# ------------ authored poses -------------
J = skeleton(V)
def frame(d, n): d = d / np.linalg.norm(d); n = n - d * (n @ d); n = n / np.linalg.norm(n); return np.stack([d, n, np.cross(d, n)], 1)
PALM = {}
for s in 'LR':
    k = np.cross(joint(V, f'finger5-1.{s}') - joint(V, f'finger2-1.{s}'), D[f'hand.{s}']); k /= np.linalg.norm(k); PALM[s] = k if k[1] < 0 else -k
def limb(b0, b1, u, f, pole, n0ref):
    u = np.array(u, float); u /= np.linalg.norm(u); f = np.array(f, float); f /= np.linalg.norm(f)
    c = np.cross(u, f); n = c if np.linalg.norm(c) > .12 else np.cross(u, pole)
    d0, d1 = D[b0], D[b1]; n0 = np.cross(d0, n0ref); n1 = np.cross(d1, n0ref)
    return mat2q(frame(u, n) @ frame(d0, n0).T), mat2q(frame(f, n) @ frame(d1, n1).T)
def pose(hips=(0,0,0), hpos=(0,0,0), spine=(0,0,0), head=(0,0,0), aL=((.35,-1,0),(.25,-1,.25)), aR=None, lL=((.08,-1,.02),(.05,-1,-.05)), lR=None, fist=(.25,.25), tw=(0,0), foot=(0,0), wrist=(0,0), jaw=0, shrug=(0,0), space='chest', ph=None):
    """arms in chest space, legs in hips space; *R mirrored in x when given as None"""
    mir = lambda a: tuple((-x[0], x[1], x[2]) for x in a)
    aR = mir(aL) if aR is None else mir(aR); lR = mir(lL) if lR is None else mir(lR)  # right side given in mirrored coords too
    Q = np.zeros((len(BONES), 4)); Q[:, 3] = 1; h = euler(*hips); Q[BI['hips']] = h
    for i, b in enumerate(('spine1','spine2','spine3')): Q[BI[b]] = qm(h, euler(*(np.array(spine) * (i + 1) / 3)))
    ch = Q[BI['spine3']]; hd = qm(ch, euler(*head)); Q[BI['neck']] = slerp(ch, hd, .45); Q[BI['head']] = hd; Q[BI['jaw']] = qm(hd, euler(jaw, 0, 0))
    base = ch if space == 'chest' else h
    for k, s, A, L in ((0, 'L', aL, lL), (1, 'R', aR, lR)):
        sg = 1 if s == 'L' else -1
        Q[BI['clavicle.' + s]] = qm(ch, axis([0, 0, 1], sg * shrug[k]))
        qu, qf = limb('upperarm.' + s, 'forearm.' + s, A[0], A[1], np.array([0, 0, 1.]), np.array([0, 0, 1.]))
        Q[BI['upperarm.' + s]] = qm(base, qu); fa = np.array(A[1], float) / np.linalg.norm(A[1])
        qh = qm(axis(fa, sg * tw[k]), qf); Q[BI['forearm.' + s]] = qm(base, slerp(qf, qh, .5))
        cx = np.cross(D['hand.' + s], PALM[s]); hq = qm(qh, qm(axis(cx, wrist[k]), qfrom(D['hand.' + s], D['forearm.' + s])))
        Q[BI['hand.' + s]] = qm(base, hq); c = fist[k]
        Q[BI['fing1.' + s]] = qm(base, qm(hq, axis(cx, 85 * c))); Q[BI['fing2.' + s]] = qm(base, qm(hq, axis(cx, 175 * c)))
        tq = axis(cx + D['hand.' + s] * .8 * sg, 35 * c); Q[BI['thumb1.' + s]] = qm(base, qm(hq, tq)); Q[BI['thumb2.' + s]] = qm(base, qm(hq, axis(cx + D['hand.' + s] * .8 * sg, 75 * c)))
        qt, qs = limb('thigh.' + s, 'shin.' + s, L[0], L[1], np.array([0, 0, -1.]), np.array([0, 0, -1.])); Q[BI['thigh.' + s]] = qm(h, qt); Q[BI['shin.' + s]] = qm(h, qs)
        fq = qm(qs, axis([1, 0, 0], foot[k])); Q[BI['foot.' + s]] = qm(h, fq); Q[BI['toe.' + s]] = qm(h, qm(fq, axis([1, 0, 0], min(0, -foot[k] * .3))))
    return Q, np.array(hpos, float)
LEG = np.linalg.norm(J[BI['shin.L']] - J[BI['thigh.L']]), np.linalg.norm(J[BI['foot.L']] - J[BI['shin.L']])
HH = J[BI['hips'], 1] - V[:13380, 1].min()
def ground(Q):
    """hip height offset (in hip heights) that puts the lowest foot on the floor"""
    P = fk(Q); lo = min(P[BI['foot.' + s], 1] - .55 for s in 'LR'); lo = min(lo, *(P[BI['toe.' + s], 1] - .22 for s in 'LR'), *(P[BI['shin.' + s], 1] - .5 for s in 'LR')); return -(lo + HH) / HH
def fk(Q):
    P = np.zeros((len(BONES), 3))
    for b in BONES:
        p = PARENT[b]
        if p: P[BI[b]] = P[BI[p]] + qr(Q[BI[p]], J[BI[b]] - J[BI[p]])
    return P
EASE = dict(s=lambda u: u * u * (3 - 2 * u), l=lambda u: u, i=lambda u: u ** 2.2, o=lambda u: 1 - (1 - u) ** 2.4)
def author(name, keys, loop=False, grounded=False, speed=0, hit=None):
    """keys: [(time, posekwargs, ease)]"""
    ks = [(t, *pose(**{k: v for k, v in p.items()}), e) for t, p, e in keys]
    if grounded: ks = [(t, Q, np.array([h[0], ground(Q) + h[1], h[2]]), e) for t, Q, h, e in ks]
    T = ks[-1][0]; n = int(round(T * FPS)) + 1; Qs = np.zeros((n, len(BONES), 4)); Hs = np.zeros((n, 3))
    for f in range(n):
        t = f / (n - 1) * T; i = max(0, min(len(ks) - 2, sum(k[0] <= t for k in ks) - 1)); a, b = ks[i], ks[i + 1]
        u = EASE[b[3]](np.clip((t - a[0]) / (b[0] - a[0]), 0, 1)); Qs[f] = slerp(a[1], b[1], u); Hs[f] = a[2] * (1 - u) + b[2] * u
    CLIPS[name] = dict(q=Qs, h=Hs, loop=loop, speed=speed, hit=hit); print('authored', name, n)
exec(open('moves.py').read())
# ------------ export -------------
meta = dict(bones=BONES, fps=FPS, clips={}); blobs = []; off = 0
def put(a):
    global off
    r = [{'int16': 'i2', 'float32': 'f4'}[str(a.dtype)], off, int(a.size)]; b = a.tobytes(); b += b'\0' * (-len(b) % 4); blobs.append(b); off += len(b); return r
for k, c in CLIPS.items():
    q = c['q'].copy()
    for f in range(1, len(q)): q[f] = np.where((q[f] * q[f - 1]).sum(-1, keepdims=True) < 0, -q[f], q[f])
    meta['clips'][k] = dict(n=len(q), loop=bool(c['loop']), speed=round(c['speed'], 3), hit=c.get('hit'), q=put(np.round(q * 32767).astype('i2')), h=put(c['h'].astype('f4')))
js = json.dumps(meta).encode(); js += b' ' * (-(len(js) + 8) % 4)
raw = struct.pack('<II', 0x50534556, len(js)) + js + b''.join(blobs); z = gzip.compress(raw, 9); open('../game/assets/anim.bin', 'wb').write(z); print('anim', len(raw) / 1e6, len(z) / 1e6)
