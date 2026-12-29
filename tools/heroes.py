import json, io, struct, sys, numpy as np
from PIL import Image
from mhlib import *
from sculpt import *
import people
C, F, A = 'caucasian', 'african', 'asian'
blobs = []; off = 0; META = []
def put(a):
    global off
    a = np.ascontiguousarray(a); r = [{'int16': 'i2', 'int8': 'i1', 'uint8': 'u1', 'uint16': 'u2', 'uint32': 'u4', 'float32': 'f4'}[str(a.dtype)], off, int(a.size)]; b = a.tobytes(); b += b'\0' * (-len(b) % 4); blobs.append(b); off += len(b); return r
q16 = lambda p, s: np.round(np.clip(p / s, -1, 1) * 32767).astype('i2')
def q8(n): return np.concatenate([np.round(np.clip(n, -1, 1) * 127), np.zeros((len(n), 1))], 1).astype('i1')
def webp(a, q=88):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')); b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=5); return put(np.frombuffer(b.getvalue(), 'u1'))
def lerp(a, b, k): k = np.asarray(k)[..., None] if np.ndim(k) else k; return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k
class Body:
    def __init__(s, gender, race, age=.5, muscle=.5, weight=.5, H=1.85, face=None, extra=None, skin=None, prop=.9):
        v = make_body(gender, race, age, muscle, weight, .5, prop, face, extra); v *= H * 10 / (v[:13380, 1].max() - v[:13380, 1].min()); s.raw = v; s.y0 = v[:13380, 1].min(); s.v = v * .1 - [0, s.y0 * .1, 0]; s.W = base_weights(); s.J = skeleton(v) * .1 - [0, s.y0 * .1, 0]; s.H = H; s.skin = skin
        ids = people.FACES_BODY; s.f = [BASE['f'][i] for i in ids]; s.ft = [BASE['ft'][i] for i in ids]
        used = np.unique(np.array(s.f)); mp = -np.ones(len(v), int); mp[used] = np.arange(len(used)); s.V0 = s.v[used]; s.W0 = s.W[used]; s.F0 = mp[np.array(s.f)]; s.FT0 = np.array(s.ft)
    def j(s, n): return s.J[BI[n]]
    def w(s, W, *names):
        r = 0
        for n in names:
            for b in ([n] if n in BI else [n + '.L', n + '.R']): r = r + W[:, BI[b]]
        return r
class Pt:
    """coordinates handed to the material designers"""
    def __init__(s, b, P, N, W):
        s.b, s.P, s.N, s.W = b, P, N, W; s.x, s.y, s.z = P.T; s.ax = np.abs(s.x); s.sd = np.where(s.x > 0, 1, -1)
        L = b.j('neck')[1] - b.j('hips')[1]; s.L = L; s.u = s.ax / L; s.v = (s.y - b.j('hips')[1]) / L
        s.front = N[:, 2] > 0; w = lambda *n: b.w(W, *n)
        s.arm = w('upperarm', 'forearm', 'hand', 'fing1', 'fing2', 'thumb1', 'thumb2'); s.leg = w('thigh', 'shin', 'foot', 'toe'); s.head = w('head', 'jaw'); s.hand = w('hand', 'fing1', 'fing2', 'thumb1', 'thumb2'); s.foot = w('foot', 'toe'); s.torso = np.clip(1 - s.arm - s.leg - s.head, 0, 1)
        s.tua, s.aua = s.limb('upperarm', 'forearm'); s.tfa, s.afa = s.limb('forearm', 'hand'); s.tth, s.ath = s.limb('thigh', 'shin'); s.tsh, s.ash = s.limb('shin', 'foot')
    def limb(s, a, c):
        t = np.zeros(len(s.P)); an = np.zeros(len(s.P))
        for S, m in (('L', s.x > 0), ('R', s.x <= 0)):
            p, q = s.b.j(a + '.' + S), s.b.j(c + '.' + S); d = q - p; l = np.linalg.norm(d); d = d / l; r = s.P[m] - p; t[m] = r @ d / l; out = np.array([1. if S == 'L' else -1., 0, 0]); out -= d * (out @ d); out /= np.linalg.norm(out); fw = np.cross(d, out) * (1 if S == 'L' else -1); fw = fw if fw[2] > 0 else -fw
            an[m] = np.arctan2(r @ out, r @ fw)   # 0 = front, +pi/2 = outer side
        return t, an
class Mat:
    def __init__(s, n, col, rough, metal): s.h = np.zeros(n); s.c = np.tile(np.array(col, float), (n, 1)); s.r = np.full(n, float(rough)); s.m = np.full(n, float(metal)); s.g = np.zeros(n)
    def lay(s, k, col=None, rough=None, metal=None, glow=None):
        k = np.clip(k, 0, 1)
        if col is not None: s.c = s.c * (1 - k[:, None]) + np.asarray(col, float) * k[:, None]
        if rough is not None: s.r = s.r * (1 - k) + rough * k
        if metal is not None: s.m = s.m * (1 - k) + metal * k
        if glow is not None: s.g = s.g * (1 - k) + glow * k
    def plate(s, d, h, bev=.004, **kw): k = ss(bev, 0, d); s.h += h * k; s.lay(ss(.0012, -.0008, d), **kw); return k
    def groove(s, d, w=.002, h=.0025, dark=.35): k = ss(w, w * .3, np.abs(d)); s.h -= h * k; s.c *= (1 - dark * k)[:, None]
    def pipe(s, d, w=.004, h=.0035, **kw): k = ss(w, w * .55, np.abs(d)); s.h += h * np.sqrt(np.clip(1 - (d / w) ** 2, 0, 1)); s.lay(k, **kw)

GOLD = (.93, .66, .30); NAVY = (.10, .145, .30); INK = (.055, .07, .14)
def vesper(b, p):
    m = Mat(len(p.P), NAVY, .5, .0); u, v, L = p.u, p.v, p.L; T = p.torso > .4; f = p.front
    m.lay(ss(.45, .2, v) * T + (p.leg > .5) * 1., INK)     # darker lower body
    big = lambda d, k: np.where(k, d, 1.)
    # chest plates with the setting-sun emblem between them
    pec = big(poly(u, v, [(.035,.70),(.10,.60),(.27,.63),(.335,.74),(.33,.88),(.20,.965),(.06,.93),(.035,.86)]) * L, T & f)
    m.plate(pec, .006, .007, col=(.13, .20, .42), rough=.34, metal=.25); m.pipe(pec, .0045, .003, col=GOLD, rough=.25, metal=1)
    ey = (v - .775) * L; r = np.sqrt(p.x ** 2 + ey ** 2); T2 = T & f
    halo = big(poly(p.x, ey, [(-.105,-.008),(-.075,.05),(-.04,.082),(0,.095),(.04,.082),(.075,.05),(.105,-.008),(.06,-.052),(0,-.078),(-.06,-.052)]), T2); m.plate(halo, .004, .004, col=(.05, .07, .15), rough=.3, metal=.4); m.pipe(halo, .003, .0025, col=GOLD, rough=.22, metal=1)
    sun = big(np.maximum(r - .040, -ey), T2); m.plate(sun, .004, .003, col=(1, .74, .36), rough=.3, metal=.3, glow=1)
    for k, wd in enumerate((.078, .058, .038, .019)): m.lay(ss(.0008, -.0008, big(np.maximum(np.abs(ey + .010 + k * .0135) - .0036 + k * .0004, p.ax - wd), T2)), (1, .62, .24), .3, .3, 1 - k * .14)
    for a in (-72, -48, -24, 0, 24, 48, 72): a = np.radians(a); m.lay(ss(.0028, .0014, big(seg(p.x, ey, (.049 * np.sin(a), .049 * np.cos(a)), (.066 * np.sin(a), .066 * np.cos(a))), T2)), (1, .74, .36), .3, .3, 1.)
    # abdominal lames
    for i in range(4):
        c = .53 - i * .125; d = big(poly(u, v, [(.012, c - .045),(.012, c + .045),(.115 - i * .008, c + .055),(.135 - i * .01, c - .02),(.10 - i * .008, c - .052)]) * L, T & f); m.plate(d, .0045, .006, col=(.11, .16, .33), rough=.4, metal=.2)
    side = big(poly(u, v, [(.17,.54),(.30,.60),(.27,.30),(.24,.12),(.17,.14)]) * L, T & f); m.plate(side, .003, .006, col=(.07, .09, .18), rough=.55); 
    back = big(poly(u, v, [(.03,.95),(.20,.98),(.33,.84),(.24,.60),(.10,.42),(.03,.36)]) * L, T & ~f); m.plate(back, .006, .007, col=(.12, .18, .38), rough=.36, metal=.25); m.pipe(back, .004, .003, col=GOLD, rough=.25, metal=1)
    for i in range(6): m.plate(big(poly(u, v, [(-.01, .30 - i * .07),(-.01, .34 - i * .07),(.028, .35 - i * .07),(.028, .31 - i * .07)]) * L, T & ~f), .005, .004, col=GOLD, rough=.3, metal=1)
    # glowing horizon seam: emblem -> shoulder -> arm -> gauntlet
    sm = big(np.minimum(seg(u, v, (.0, .985), (.18, 1.0)), seg(u, v, (.18, 1.0), (.36, .93))) * L, T); m.lay(ss(.003, .0015, sm), (1, .62, .22), .3, 0, .9)
    armk = p.arm > .5; m.lay(ss(.09, .05, np.abs(p.aua - 1.35)) * armk * (p.tua > .12) * (p.tua < 1.02), (1, .62, .22), .3, 0, .85)
    # belt
    be = big(np.abs((v + .015 + .05 * (u ** 2) * 4)) * L - .021, (p.torso + p.leg > .6) & (p.arm < .3)); m.plate(be, .007, .004, col=(.10, .075, .05), rough=.45, metal=.1); m.pipe(be, .0035, .003, col=GOLD, rough=.25, metal=1)
    bk = big(np.maximum(p.ax - .036, np.abs(v + .015) * L - .027) + np.maximum(0, p.ax * .4 - .006), f & (p.arm < .3)); m.plate(bk, .008, .005, col=GOLD, rough=.22, metal=1)
    # gauntlets
    g = big(np.maximum(.36 + .12 * np.cos(p.afa - 1.5) - p.tfa, p.tfa - 1.02) * .26, p.arm > .5); m.plate(g, .007, .005, col=(.82, .57, .25), rough=.33, metal=1)
    for t0 in (.55, .68, .81, .93): m.groove(big((p.tfa - t0 + .05 * np.cos(p.afa - 1.5)) * .26, (p.arm > .5) & (g < 0)), .0028, .003)
    m.lay(ss(.12, .07, np.abs(p.afa - 1.45)) * (g < -.004) * (p.arm > .5), (1, .62, .22), .3, 0, 1.)
    m.lay((p.hand > .5) * 1., (.035, .035, .05), .55, 0)
    # thigh + knee + boots
    th = big(np.maximum(np.abs(p.tth - .45) - .28, np.abs(p.ath - 1.5) / 1.0 - .55) * .16, p.leg > .6); m.plate(th, .005, .006, col=(.11, .16, .33), rough=.4, metal=.2)
    kn = big((np.sqrt(((p.tth - 1.0) / .11) ** 2 + (p.ath / .85) ** 2) - 1) * .05, (p.leg > .6) & (np.abs(p.ath) < 1.4)); m.plate(kn, .008, .007, col=(.82, .57, .25), rough=.33, metal=1); m.groove(big(kn + .012, p.leg > .6), .002, .002)
    bo = big((.30 - .13 * np.cos(p.ash) - p.tsh) * .4, p.leg > .6); m.plate(bo, .006, .005, col=(.09, .12, .24), rough=.38, metal=.15); m.pipe(bo, .005, .004, col=GOLD, rough=.25, metal=1)
    sh = big(np.maximum(np.maximum(.36 - p.tsh, p.tsh - .86) * .4, (np.abs(p.ash) - .55) * .05), p.leg > .6); m.plate(sh, .005, .005, col=(.82, .57, .25), rough=.33, metal=1); m.lay(ss(.07, .04, np.abs(p.ash)) * (sh < -.006), (1, .62, .22), .3, 0, .9)
    so = big(p.y - .028, p.foot > .5); m.plate(so, .004, .004, col=(.02, .02, .025), rough=.8); m.pipe(so, .003, .002, col=GOLD, rough=.3, metal=1)
    # neck line: skin above the collar
    col_y = b.j('neck')[1] + .030 - .030 * np.clip((p.z - b.j('neck')[2]) / .06, -1, 1.2); nk = big(p.y - col_y, (p.head + b.w(p.W, 'neck') > .45)); m.skin = ss(-.001, .001, np.where(nk < .9, nk, -1)); m.h[m.skin > .5] = 0; m.pipe(big(np.abs(nk + .004), p.arm < .2), .005, .004, col=GOLD, rough=.25, metal=1)
    m.weave = np.clip(1 - m.m * 1.5 - m.g - m.skin, 0, 1) * (m.r > .43); return m

def gridlock(b, p):
    n = len(p.P); m = Mat(n, (.085, .085, .09), .93, 0); f1, e = voronoi(p.P, 5.2); f3, e3 = voronoi(p.P + 3, 15, 4); nz = fbm(p.P, 6); fine = noise(p.P, 90)
    m.h += (nz - .5) * .05 + (fine - .5) * .004 + .02 + .05 * ss(.3, .8, p.leg) * (1 - ss(.75, 1., p.tsh)) + .035 * ss(.4, .8, p.arm) * (p.hand < .4) + .03 * (p.foot > .5); m.c *= (.6 + .9 * nz + .25 * (fine - .5))[:, None]
    ck = ss(.10, .0, e); m.h -= .022 * ck; m.h -= .006 * ss(.08, 0, e3); m.c *= (1 - .55 * ss(.08, 0, e3))[:, None]
    hot = ss(.045, .005, e) * ss(.42, .62, nz); m.lay(hot, (1, .35, .06), .6, 0, 1); m.lay(ck * (1 - hot) * .7, (.02, .02, .02))
    # lane paint, crossing bars and a chevron belt
    T = p.torso > .4; paint = (1.2, 1.2, 1.1); wear = ss(.36, .5, fbm(p.P + 9, 14) + .06)
    cl = T & ((np.abs(p.ax - .035) < .017)); m.lay(cl * wear, (.95, .62, .06), .7)
    m.lay(((p.arm > .5) & (np.abs((p.tua * 3) % 1 - .5) < .22) & (p.tua > .25) & (p.tua < .98)) * wear, (.8, .8, .76), .7)
    m.lay(((p.leg > .5) & (p.tsh > .2) & (p.tsh < .75) & ((p.tsh * 7 + p.ash * .8) % 1 < .5)) * wear, (.95, .55, .05), .7)
    m.lay(((p.leg > .5) & (np.abs(p.ath - 1.5) < .16)) * wear, (.8, .8, .76), .7)
    m.weave = np.zeros(n); m.skin = np.zeros(n); return m

def murmur(b, p):
    n = len(p.P); m = Mat(n, (.10, .105, .125), .55, .0); q = p.P.copy(); a = np.arctan2(p.N[:, 0], p.N[:, 2])
    # overlapping barbs, iridescent throat
    s = (q[:, 1] * 38); row = np.floor(s); fr = s - row; c = (a * 5.0 + row * .5) % 1; d = np.abs(c - .5) * 2; sc = fr + d ** 2 * .55; m.h += .006 * (1 - np.clip(sc, 0, 1)); edge = ss(.8, 1.05, sc); m.c *= (.55 + .7 * (1 - np.clip(sc, 0, 1)))[:, None]; m.c *= (1 - .5 * edge)[:, None]
    t = ss(.62, .95, p.v) * (p.arm < .4) * (1 - ss(1.42, 1.5, p.v)); ph = .5 + .5 * np.sin(q[:, 1] * 30 + a * 2); irid = lerp((.03, .30, .20), (.32, .05, .36), ph); m.c = lerp(m.c, irid * (.5 + .8 * (1 - np.clip(sc, 0, 1)))[:, None], t); m.lay(t, None, .25, .55)
    ba = ((p.arm > .5) & (np.abs(p.tfa - .35) < .06) | (p.arm > .5) & (np.abs(p.tfa - .6) < .06)); m.lay(ba * 1., (.02, .02, .03))
    claw = (p.hand > .5) | (p.tsh > .72) & (p.leg > .5); vs = voronoi(q, 95, 5)[1]; m.lay(claw * 1., (.52, .16, .13), .5, 0); m.c *= (1 - .5 * claw * ss(.12, 0, vs))[:, None]
    hd = p.v > 1.4; m.lay(hd * 1., (.10, .11, .14), .5, 0); m.weave = np.zeros(n); m.skin = np.zeros(n); return m

def brownout(b, p):
    n = len(p.P); m = Mat(n, (.035, .035, .04), .42, 0); q = p.P; f = p.front; T = p.torso > .4; cu = (.72, .33, .14)
    rib = np.sin(q[:, 1] * 2 * np.pi / .021); m.h += .0016 * rib * ((p.arm < .3) & (np.abs(p.v - .28) < .28)); 
    # veins of current
    w = q + (np.stack([noise(q, 9), noise(q + 5, 9), noise(q + 9, 9)], -1) - .5) * .11; e = voronoi(w, 7.5, 7)[1]; k = ss(.05, .012, e) * (p.head < .4); m.h += .003 * ss(.13, .03, e); m.lay(ss(.13, .05, e) * (p.head < .4), cu, .3, 1); m.lay(k, (.45, .75, 1), .3, 0, 1)
    core = np.where(T & f, np.sqrt(p.x ** 2 + ((p.v - .72) * p.L) ** 2), 1); m.plate(core - .062, .012, .008, col=(.12, .12, .13), rough=.35, metal=1); m.plate(np.abs(core - .045) - .008, .006, .004, col=cu, rough=.25, metal=1); m.lay(ss(.032, .026, core), (.6, .85, 1), .2, 0, 1)
    for t0 in (.15, .3, .45, .6, .75, .9): d = np.where(p.arm > .5, np.abs(p.tfa - t0) * .26, 1); m.pipe(d, .012, .009, col=cu, rough=.28, metal=1)
    for t0 in (.2, .32, .44, .56): d = np.where(p.leg > .5, np.abs(p.tsh - t0) * .42, 1); m.pipe(d, .014, .009, col=cu, rough=.28, metal=1)
    m.lay((p.leg > .5) * (p.tsh > .62), (.05, .045, .04), .6, 0)
    fc = (p.head > .5); m.lay(fc * 1., (.09, .085, .085), .3, .9); m.lay(fc * ss(.02, .012, np.abs(q[:, 1] - (b.j('head')[1] + .068))) * f, (.6, .85, 1), .2, 0, 1)
    m.weave = np.zeros(n); m.skin = np.zeros(n); return m

def steam(b, p):
    n = len(p.P); q = p.P; m = Mat(n, (.17, .14, .115), .85, 0); br = (.80, .55, .24); nz = fbm(q, 12); m.c *= (.55 + .9 * nz)[:, None]; T = p.torso > .4
    # riveted boiler over the torso
    bo = np.where((p.arm < .45) & (p.head < .3) & (p.leg < .7), np.maximum(p.v - .93, -.10 - p.v) * p.L, 1); m.plate(bo, .02, .012, col=(.20, .16, .14), rough=.5, metal=.9); ru = ss(.48, .66, fbm(q + 4, 9)) * (bo < 0); m.lay(ru, (.36, .15, .06), .85, .2)
    for v0 in (-.05, .22, .52, .88):
        d = np.where(bo < 0, np.abs(p.v - v0) * p.L - .017, 1); m.plate(d, .008, .003, col=br, rough=.32, metal=1); a = np.arctan2(q[:, 0], q[:, 2]); rv = np.sqrt((((a * 14 / np.pi) % 1 - .5) * .045) ** 2 + ((p.v - v0) * p.L) ** 2); m.plate(np.where(bo < 0, rv - .0085, 1), .007, .005, col=(.9, .66, .32), rough=.25, metal=1)
    ga = np.where(p.front & T, np.sqrt((p.x + .0) ** 2 + ((p.v - .68) * p.L) ** 2), 1); m.plate(ga - .078, .016, .006, col=br, rough=.25, metal=1); m.lay(ss(.062, .059, ga), (.95, .88, .7), .25, 0, .35); an = np.arctan2(p.x, (p.v - .68) * p.L)
    m.lay((ga < .055) & (ga > .043) & (np.abs(an) < 2.2) & ((an * 4) % 1 < .16), (.05, .04, .04)); m.lay((ga < .055) & (ga > .045) & (an > 1.3) & (an < 2.2), (.8, .08, .04)); nd = np.where(ga < .06, seg(p.x, (p.v - .68) * p.L, (0, 0), (.036, -.022)), 1); m.lay(ss(.003, .0015, nd), (.6, .05, .03))
    lg = (p.leg > .3) * 1.; fold = fbm(q * np.array([1, .35, 1]) + 3, 22); m.lay(lg, (.13, .11, .10), .9, 0); m.h += lg * (.016 + .014 * (fold - .5)); m.c *= (1 - lg * .5 * (.6 - fold))[:, None]
    ap = np.where(p.leg > .3, p.tth - .66 + .2 * (np.abs(p.ath) > 1.2), 1); m.plate(ap * .3, .014, .01, col=(.30, .155, .075), rough=.6); m.groove(np.where(ap < 1, ap * .3 + .015, 1), .002, .002)
    gl = np.where(p.arm > .5, (.45 - p.tfa) * .26, 1); m.plate(gl, .010, .008, col=(.26, .14, .07), rough=.65); m.pipe(gl, .008, .006, col=br, rough=.3, metal=1); bt = np.where(p.leg > .5, (.3 - p.tsh) * .4, 1); m.plate(bt, .012, .008, col=(.06, .045, .04), rough=.5); m.pipe(bt, .009, .006, col=br, rough=.3, metal=1)
    hd = p.head > .5; m.lay(hd * 1., (.26, .18, .12), .6, 0); m.weave = np.zeros(n); m.skin = np.zeros(n); return m

def finish(name, b, design, size, parts, sub=1, scale=4, bodyfilter=None, glowcol=(1, .6, .2), facet=0, extra=None):
    V, W, Fa, FT, VT = b.V0, b.W0, b.F0, b.FT0, BASE['vt']
    for _ in range(sub): V, W, Fa, FT, VT = subdivide(V, W, Fa, FT, VT)
    N = normals(V, Fa.tolist()); m = design(b, Pt(b, V, N, W)); V2 = V + N * m.h[:, None]
    if bodyfilter is not None: k = ~bodyfilter(b, V, W)[Fa].all(1); Fa, FT = Fa[k], FT[k]
    N2 = normals(V2, Fa.tolist()); me = unweld(V2, N2, W, Fa.tolist(), VT, FT.tolist()); me['p0'] = V[me['src']]; me['n0'] = N[me['src']]
    # bake
    out, cov = bake_uv(size, me['t'], me['uv'], [me['p0'], me['n0'], me['W']]); idx = np.nonzero(cov); D = out[idx]; Pm, Nm, Wm = D[:, :3], D[:, 3:6], D[:, 6:]; Nm /= np.maximum(np.linalg.norm(Nm, axis=1, keepdims=True), 1e-6); Wm = np.clip(Wm, 0, 1); Wm /= np.maximum(Wm.sum(1, keepdims=True), 1e-6)
    t = design(b, Pt(b, Pm, Nm, Wm)); H = np.zeros((size, size), np.float32); H[idx] = t.h; full = lambda a, d=0: (lambda o: (o.__setitem__(idx, a), o)[1])(np.full((size, size) + np.shape(a)[1:], d, np.float32))
    col = np.clip(t.c, 0, 1)
    if b.skin:
        sk = np.asarray(Image.open(f'{SRC}/p3/resources/skins/{b.skin}.jpg').convert('RGB').resize((size, size), 3)) / 255.; col = lerp(col, sk[idx], t.skin); t.r = t.r * (1 - t.skin) + .52 * t.skin; t.m *= 1 - t.skin
    P3 = full(Pm); dx = np.linalg.norm(np.roll(P3, -1, 1) - np.roll(P3, 1, 1), axis=2); dy = np.linalg.norm(np.roll(P3, -1, 0) - np.roll(P3, 1, 0), axis=2); okx = np.roll(cov, -1, 1) & np.roll(cov, 1, 1) & cov; oky = np.roll(cov, -1, 0) & np.roll(cov, 1, 0) & cov
    gx = np.where(okx & (dx < .03), (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / np.maximum(dx, 2e-4), 0); gy = np.where(oky & (dy < .03), (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / np.maximum(dy, 2e-4), 0); gx, gy = np.clip(gx, -2, 2), np.clip(gy, -2, 2)
    # cavity from a high-passed height
    from scipy.ndimage import gaussian_filter as GF; cv = GF(cov.astype(np.float32), 5) + 1e-3; cav = np.clip(1 + (H - GF(H, 5) / cv) * 130, .45, 1.15) * cov; nn = np.stack([-gx, gy, np.ones_like(gx)], 2); nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    colm = full(col * np.clip(cav[idx], 0, 1)[:, None]); orm = np.stack([full(t.r), full(t.m), full(t.g)], 2); orm = dilate(orm, cov, 8); colm = dilate(colm, cov, 8); nn = dilate(nn, cov, 8)
    weave = full(t.weave); 
    o = dict(name=name, H=b.H, J=np.round(b.J, 5).tolist(), scale=scale, glow=glowcol, tex=dict(size=size, col=webp(colm, 90), nrm=webp(nn * .5 + .5, 92), orm=webp(np.concatenate([orm[..., :1], orm[..., 1:2], orm[..., 2:3]], 2), 88), weave=webp(np.repeat(dilate(weave[..., None], cov, 6), 3, 2), 70)))
    # tangent space needs the uv handedness only: the shader rebuilds it from derivatives
    B4, W4 = top4(me['W']); o['body'] = dict(n=len(me['p']), p=put(q16(me['p'], scale)), nrm=put(q8(me['n'])), uv=put(np.round(np.clip(me['uv'], 0, 1) * 65535).astype('u2')), b=put(B4), w=put(W4), t=put(me['t'].astype('u4')))
    if parts and parts.p: q = parts.out(); o['parts'] = dict(n=len(q['p']), p=put(q16(q['p'], scale)), nrm=put(q8(q['n'])), c=put(q['c']), m=put(q['m']), b=put(q['b']), w=put(q['w']), t=put(q['t'].astype('u4')))
    if extra: o.update(extra)
    META.append(o); print(name, 'body', len(me['p']), len(me['t']), 'parts', 0 if not parts or not parts.p else (sum(map(len, parts.p)), sum(map(len, parts.t))), 'bytes', off // 1000, flush=True)
exec(open('villains.py').read())
only = sys.argv[1:]
for f in (B_vesper, B_gridlock, B_murmur, B_brownout, B_pane, B_steam):
    if not only or f.__name__[2:] in only: f()
js = json.dumps(dict(chars=META)).encode(); js += b' ' * (-(len(js) + 8) % 4)
import gzip
raw = struct.pack('<II', 0x50534556, len(js)) + js + b''.join(blobs); z = gzip.compress(raw, 6); open('../game/assets/heroes.bin' if not only else '../build/heroes_part.bin', 'wb').write(z); print('heroes', len(raw) / 1e6, len(z) / 1e6)
