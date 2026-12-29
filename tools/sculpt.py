"""Subdivision, UV baking, primitives."""
import numpy as np
from mhlib import *
def subdivide(v, W, faces, ft, vt):
    """one Catmull-Clark step on all-quad mesh; uv subdivided linearly per corner"""
    F = np.array(faces); FT = np.array(ft); n = len(v)
    fp = v[F].mean(1); fw = W[F].mean(1); E = np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2); S = np.sort(E, 1)
    ue, inv, cnt = np.unique(S, axis=0, return_inverse=True, return_counts=True); inv = inv.reshape(-1); fid = np.repeat(np.arange(len(F)), 4)
    mid = v[ue].mean(1); fs = np.zeros((len(ue), 3)); np.add.at(fs, inv, fp[fid]); inn = cnt == 2
    ep = mid.copy(); ep[inn] = (v[ue[inn]].sum(1) + fs[inn]) / 4; ew = W[ue].mean(1)
    val = np.zeros(n); Fq = np.zeros((n, 3)); np.add.at(val, F.reshape(-1), 1); np.add.at(Fq, F.reshape(-1), np.repeat(fp, 4, 0)); val1 = np.maximum(val, 1)
    Rq = np.zeros((n, 3)); ne = np.zeros(n); 
    for k in (0, 1): np.add.at(Rq, ue[:, k], mid); np.add.at(ne, ue[:, k], 1)
    q = Fq / val1[:, None]; r = Rq / np.maximum(ne, 1)[:, None]; nv = (q + 2 * r + (val1 - 3)[:, None] * v) / val1[:, None]
    bnd = np.zeros(n, bool); be = ue[~inn]; bnd[be.reshape(-1)] = True; bs = np.zeros((n, 3)); bc = np.zeros(n)
    for k in (0, 1): np.add.at(bs, be[:, k], mid[~inn]); np.add.at(bc, be[:, k], 1)
    nv[bnd] = v[bnd] * .5 + bs[bnd] / np.maximum(bc[bnd], 1)[:, None] * .5; nv[val == 0] = v[val == 0]
    V2 = np.concatenate([nv, ep, fp]); W2 = np.concatenate([W, ew, fw]); ei = inv.reshape(-1, 4) + n; ci = np.arange(len(F)) + n + len(ue)
    nf = np.concatenate([np.stack([F[:, k], ei[:, k], ci, ei[:, k - 1]], 1) for k in range(4)])
    ET = np.stack([FT, np.roll(FT, -1, 1)], 2).reshape(-1, 2); ut, it = np.unique(np.sort(ET, 1), axis=0, return_inverse=True); it = it.reshape(-1, 4) + len(vt)
    VT2 = np.concatenate([vt, vt[ut].mean(1), vt[FT].mean(1)]); ct = np.arange(len(F)) + len(vt) + len(ut)
    nt = np.concatenate([np.stack([FT[:, k], it[:, k], ct, it[:, k - 1]], 1) for k in range(4)])
    return V2, W2, nf, nt, VT2

def bake_uv(size, tris, uv, attrs):
    """rasterise vertex attributes to texture space; returns maps + coverage"""
    A = np.concatenate(attrs, 1).astype(np.float32); out = np.zeros((size, size, A.shape[1]), np.float32); cov = np.zeros((size, size), bool)
    P = uv * [size, size]; P[:, 1] = size - P[:, 1]
    for t in tris:
        a, b, c = P[t]; x0, y0 = np.floor(np.minimum(np.minimum(a, b), c) - 1).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c) + 1).astype(int)
        x0 = max(x0, 0); y0 = max(y0, 0); x1 = min(x1, size); y1 = min(y1, size)
        if x1 <= x0 or y1 <= y0: continue
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        w0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d; w1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d; w2 = 1 - w0 - w1
        m = (w0 > -.12) & (w1 > -.12) & (w2 > -.12)
        if not m.any(): continue
        ww = np.stack([w0[m], w1[m], w2[m]], 1); val = ww @ A[t]; yy, xx = Y[m].astype(int), X[m].astype(int); strict = (ww > -.01).all(1); put = strict | ~cov[yy, xx]
        out[yy[put], xx[put]] = val[put]; cov[yy[strict], xx[strict]] = True
    any_ = np.abs(out).sum(2) > 0
    return out, any_

def dilate(img, mask, it=6):
    img = img.copy(); m = mask.copy()
    for _ in range(it):
        s = np.zeros_like(img); c = np.zeros(m.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            r = np.roll(m, (dy, dx), (0, 1)); s += np.roll(img, (dy, dx), (0, 1)) * r[..., None]; c += r
        k = ~m & (c > 0); img[k] = s[k] / c[k][:, None]; m |= k
    return img

ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def poly(x, y, pts):
    """signed distance to polygon (<0 inside)"""
    d = np.full(x.shape, 1e9); s = np.ones(x.shape); n = len(pts); j = n - 1
    for i in range(n):
        ax, ay = pts[i]; bx, by = pts[j]; ex, ey = bx - ax, by - ay; wx, wy = x - ax, y - ay
        h = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1); d = np.minimum(d, (wx - ex * h) ** 2 + (wy - ey * h) ** 2)
        c1 = y >= ay; c2 = y < by; c3 = ex * wy > ey * wx; f = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3); s = np.where(f, -s, s); j = i
    return s * np.sqrt(d)
def seg(x, y, a, b):
    ex, ey = b[0] - a[0], b[1] - a[1]; wx, wy = x - a[0], y - a[1]; h = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1); return np.sqrt((wx - ex * h) ** 2 + (wy - ey * h) ** 2)
# value noise in 3d
_r = np.random.RandomState(3).rand(64, 64, 64).astype(np.float32)
def noise(P, f):
    q = P * f; i = np.floor(q).astype(int); u = q - i; u = u * u * (3 - 2 * u); r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[..., 0] if dx else 1 - u[..., 0]) * (u[..., 1] if dy else 1 - u[..., 1]) * (u[..., 2] if dz else 1 - u[..., 2]); r = r + w * _r[(i[..., 0] + dx) & 63, (i[..., 1] + dy) & 63, (i[..., 2] + dz) & 63]
    return r
def fbm(P, f, o=4): return sum(noise(P + k * 7.3, f * 2 ** k) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))
def voronoi(P, f, seed=1):
    """returns F1, F2-F1 in cell units"""
    q = P * f; i = np.floor(q).astype(int); f1 = np.full(q.shape[:-1], 9.); f2 = f1.copy(); R = np.random.RandomState(seed).rand(4096, 3)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                j = i + [a, b, c]; h = (j[..., 0] * 73856093 ^ j[..., 1] * 19349663 ^ j[..., 2] * 83492791) & 4095; d = np.linalg.norm(j + R[h] - q, axis=-1); f2 = np.where(d < f1, f1, np.minimum(f2, d)); f1 = np.minimum(f1, d)
    return f1, f2 - f1

class Parts:
    """hard-surface kit: every part has colour/roughness/metal/glow and one bone (or copied skin weights)"""
    def __init__(s): s.p, s.n, s.b, s.w, s.c, s.m, s.t, s.o = [], [], [], [], [], [], [], 0
    def add(s, v, tris, bone, col, rough=.4, metal=1., glow=0., smooth=True, M=None, W=None, tag=0):
        v = np.array(v, float); tris = np.array(tris)
        if M is not None: v = v @ M[:3, :3].T + M[:3, 3]; tris = tris[:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else tris
        f = v[tris]; fn = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]); 
        if (fn * (f.mean(1) - v[tris.reshape(-1)].mean(0))).sum() < 0: tris = tris[:, ::-1]
        if not smooth: v = v[tris.reshape(-1)]; W = None if W is None else W[tris.reshape(-1)]; tris = np.arange(len(v)).reshape(-1, 3)
        n = normals(v, tris.tolist()) if len(tris) else v; k = len(v)
        if W is None: b = np.zeros((k, 4), 'u1'); b[:, 0] = BI[bone]; w = np.zeros((k, 4), 'u1'); w[:, 0] = 255
        else: b, w = top4(W)
        s.p.append(v); s.n.append(n); s.b.append(b); s.w.append(w); s.t.append(tris + s.o); s.o += k
        col = np.broadcast_to(np.array(col, float), (k, 3)); s.c.append((np.clip(col, 0, 1) * 255).astype('u1')); s.c[-1] = np.concatenate([s.c[-1], np.full((k, 1), tag, 'u1')], 1)
        s.m.append((np.clip(np.broadcast_to(np.array([rough, metal, glow, 0]), (k, 4)), 0, 1) * 255).astype('u1'))
    def out(s): return dict(p=np.concatenate(s.p), n=np.concatenate(s.n), b=np.concatenate(s.b), w=np.concatenate(s.w), c=np.concatenate(s.c), m=np.concatenate(s.m), t=np.concatenate(s.t))
def grid(nu, nv, wrapu=True):
    t = []
    for i in range(nv - 1):
        for j in range(nu if wrapu else nu - 1):
            a = i * nu + j; b = i * nu + (j + 1) % nu; t += [(a, a + nu, b), (b, a + nu, b + nu)]
    return np.array(t)
def lathe(prof, n=32):
    """profile [(r, y)] around +y; hard corners by duplicating points"""
    v = [(r * np.cos(a), y, -r * np.sin(a)) for r, y in prof for a in np.arange(n) * 2 * np.pi / n]; return np.array(v), grid(n, len(prof))[:, ::-1]
def hard(prof): 
    o = []
    for i, p in enumerate(prof): o += [p] if i in (0, len(prof) - 1) else [p, p]
    return o
def cyl(r, h, n=28, bev=.12, r2=None):
    r2 = r if r2 is None else r2; b = min(r, h) * bev; return lathe(hard([(0, 0), (r - b, 0), (r, b), (r2, h - b), (r2 - b, h), (0, h)]), n)
def tube(pts, r, n=14, cap=True):
    pts = np.array(pts, float); r = np.broadcast_to(r, len(pts)); T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); up = np.array([.31, .9, .3]); v = []
    a = np.cross(T[0], up); a /= np.linalg.norm(a)
    for p, t, q in zip(pts, T, r):
        a = a - t * (a @ t); a /= np.linalg.norm(a); b = np.cross(t, a); v += [p + q * (a * np.cos(x) + b * np.sin(x)) for x in np.arange(n) * 2 * np.pi / n]
    t = grid(n, len(pts)); v = np.array(v); k = len(v)
    if cap: v = np.concatenate([v, pts[:1], pts[-1:]]); t = np.concatenate([t, [(k, i, (i + 1) % n) for i in range(n)], [(k + 1, k - n + (i + 1) % n, k - n + i) for i in range(n)]])
    # orientation outward
    c = pts[0]; f = t[0]; nn = np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]]); 
    if nn @ (v[f[0]] - c) < 0: t = t[:, ::-1]
    return v, t
def torus(R, r, n=40, m=12, arc=2 * np.pi):
    a = np.linspace(0, arc, n, endpoint=arc < 6.28); 
    if arc < 6.28: return tube([(R * np.cos(x), 0, R * np.sin(x)) for x in a], r, m)
    v = np.array([((R + r * np.cos(b)) * np.cos(x), r * np.sin(b), (R + r * np.cos(b)) * np.sin(x)) for x in a for b in np.arange(m) * 2 * np.pi / m]); g = []
    for i in range(n):
        for j in range(m): p, q, s, t = i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m; g += [(p, q, s), (q, t, s)]
    return v, np.array(g)
def box(sx, sy, sz, b=.06):
    """bevelled box centred at the origin"""
    b = b * min(sx, sy, sz) if b < 1 else b; h = np.array([sx, sy, sz]) / 2; v = []; idx = {}; t = []
    for ax in range(3):
        for sg in (-1, 1):
            u, w = (ax + 1) % 3, (ax + 2) % 3; q = []
            for du, dw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = np.zeros(3); p[ax] = sg * h[ax]; p[u] = du * (h[u] - b); p[w] = dw * (h[w] - b); q.append(len(v)); idx[(ax, sg, du, dw)] = len(v); v.append(p)
            t += [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if sg > 0 else [(q[0], q[2], q[1]), (q[0], q[3], q[2])]
    v = np.array(v); from scipy.spatial import ConvexHull; H = ConvexHull(v); t = []
    for s_, e in zip(H.simplices, H.equations): a, bb, c = v[s_]; t.append(s_ if np.cross(bb - a, c - a) @ e[:3] > 0 else s_[::-1])
    return v, np.array(t)
def sphere(r, n=28, m=16, y0=0, y1=1): return lathe([(r * np.sin(np.pi * k), r * np.cos(np.pi * k)) for k in np.linspace(y1, y0, m)], n)
def TR(t=(0, 0, 0), d=None, r=(0, 0, 0), s=1, up=None):
    """place: scale, then euler xyz (deg), then point +y along d, then translate"""
    from scipy.spatial.transform import Rotation as Ro; R = Ro.from_euler('xyz', r, degrees=True).as_matrix()
    if d is not None:
        y = np.array(d, float); y /= np.linalg.norm(y); z = np.array(up if up is not None else (0, 0, 1) if abs(y[2]) < .9 else (0, 1, 0), float); x = np.cross(y, z); x /= np.linalg.norm(x); z = np.cross(x, y); R = np.stack([x, y, z], 1) @ R
    M = np.eye(4); M[:3, :3] = R * np.array(s); M[:3, 3] = t; return M
