RS = np.random.RandomState(11)
def B_vesper():
    b = Body('male', {C: .85, A: .15}, .53, .93, .47, 1.88, skin='young_caucasian_male', face={'head/head-square': .35, 'chin/chin-prominent-incr': .35, 'chin/chin-width-incr': .3, 'chin/chin-cleft-incr': .5, 'cheek/l-cheek-bones-incr': .5, 'cheek/r-cheek-bones-incr': .5, 'nose/nose-width2-decr': .3}, extra={'torso/torso-vshape-incr': .55, 'torso/torso-muscle-pectoral-incr': .35, 'torso/torso-muscle-dorsi-incr': .4})
    k = Parts(); G = GOLD
    for S, s in (('L', 1), ('R', -1)):
        sh = b.j('upperarm.' + S); W1 = np.zeros((1, len(BONES))); W1[0, BI['upperarm.' + S]] = .5; W1[0, BI['clavicle.' + S]] = .5
        # layered pauldrons
        for i, (r, c, me, ro) in enumerate(((.082, (.13, .20, .42), .35, .35), (.074, G, 1, .25), (.066, (.13, .20, .42), .35, .35))):
            v, t = sphere(r, 36, 14, 0, .46); M = TR(sh + [s * (.012 + i * .022), .004 - i * .024, 0], d=(s * (.75 + i * .22), 1 - i * .25, 0), s=(1, .8, 1.06)); k.add(v, t, None, c, ro, me, M=M, W=np.repeat(W1, len(v), 0))
            v, t = torus(r * .985, .0038, 48, 8); k.add(v, t, None, G, .22, 1, M=M @ TR((0, r * np.cos(np.pi * .46), 0)), W=np.repeat(W1, len(v), 0))
        v, t = sphere(.019, 24, 12); k.add(v, t, None, GOLD, .2, 1, .06, M=TR(sh + [s * .03, .055, .058]), W=np.repeat(W1, len(v), 0))   # cape clasp
        # gauntlet fins
        a, h = b.j('forearm.' + S), b.j('hand.' + S); d = (h - a) / np.linalg.norm(h - a); out = np.array([s, 0, 0]) - d * (d[0] * s); out /= np.linalg.norm(out)
        for i in range(3):
            c = a + d * (.135 + i * .042); L = .06 - i * .012; v = np.array([(-.004, 0, -.018), (.004, 0, -.018), (.004, 0, .018), (-.004, 0, .018), (0, L, -.03)]); t = [(0, 1, 2), (0, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)]
            k.add(v, t, 'forearm.' + S, G, .25, 1, smooth=False, M=TR(c + out * .040, d=out, up=-d))
    # high collar
    n = b.j('neck'); v = []
    for i, (h, r) in enumerate(((-.004, .088), (.014, .082), (.036, .086), (.039, .090), (.016, .089), (-.006, .096))):
        for a in np.linspace(.55, 2 * np.pi - .55, 44): v.append((np.sin(a) * r * 1.0, h - .012 * np.cos(a), np.cos(a) * r * 1.02 + .004))
    t = grid(44, 6, False); W1 = np.zeros((1, len(BONES))); W1[0, BI['spine3']] = .7; W1[0, BI['neck']] = .3; k.add(np.array(v) + n + [0, .004, .008], t, None, (.12, .18, .38), .35, .3, W=np.repeat(W1, len(v), 0))
    face, hs = people.build_person(b.raw, b.W, None, None, 'eyebrow006', ['short02', 'short01', 'short04'])
    keep = face['s'] != 0; mp = np.cumsum(keep) - 1; t = face['t'][keep[face['t']].all(1)]; dy = [0, 0, 0]
    # build_person grounds on the lowest vertex, which is the same body here
    ex = lambda q, sel, t: dict(n=int(sel.sum()), p=put(q16(q['p'][sel], 4)), nrm=put(q8(q['n'][sel])), uv=put(np.round(np.clip(q['uv'][sel], 0, 1) * 65535).astype('u2')), b=put(q['b'][sel]), w=put(q['w'][sel]), s=put(q['s'][sel].astype('u1')), t=put(t.astype('u2')))
    h = hs['short04']; finish('vesper', b, vesper, 2048, k, sub=1, extra=dict(face=ex(face, keep, mp[t]), hair=ex(h, np.ones(len(h['p']), bool), h['t'])))

def headless(b, V, W): return V[:, 1] > b.j('neck')[1] + .05
def B_gridlock():
    b = Body('male', {C: .5, F: .5}, .55, 1., .82, 2.9, extra={'torso/torso-vshape-incr': 1, 'torso/torso-muscle-dorsi-incr': 1, 'torso/torso-muscle-pectoral-incr': 1, 'torso/torso-scale-horiz-incr': 1}, prop=.3); k = Parts(); YE = (.93, .62, .05); BLK = (.05, .05, .055)
    n = b.j('neck'); hd = n + [0, .30, .09]
    # traffic-signal head: housing, backplate, three lenses with visors
    v, t = box(.30, .74, .26, .03); k.add(v, t, 'head', YE, .45, .15, smooth=False, M=TR(hd)); v, t = box(.46, .90, .02, .01); k.add(v, t, 'head', BLK, .6, .2, smooth=False, M=TR(hd + [0, 0, -.05]))
    for i, c in enumerate(((1, .10, .05), (1, .62, .08), (.12, 1, .45))):
        o = hd + [0, .23 - i * .23, .13]; v, t = sphere(.093, 32, 10, 0, .5); k.add(v, t, 'head', c, .15, 0, 1 if i == 0 else .22, M=TR(o, d=(0, 0, 1), s=(1, .35, 1)), tag=i + 1)
        v, t = torus(.098, .012, 40, 10); k.add(v, t, 'head', BLK, .5, .3, M=TR(o, d=(0, 0, 1)))
        a = np.linspace(-.35, np.pi + .35, 26); vv = [((.107 + e) * np.cos(x), (.107 + e) * np.sin(x), z * (.5 + .5 * np.sin(x) ** 1 if np.sin(x) > 0 else .5)) for z, e in ((0, 0), (.17, 0), (.17, .007), (0, .007)) for x in a]; k.add(vv, grid(26, 4, False), 'head', BLK, .5, .3, M=TR(o))
    v, t = cyl(.10, .16, 24); k.add(v, t, 'neck', (.2, .2, .21), .4, 1, M=TR(n + [0, -.02, .03]))
    # shoulders: car bonnets, rebar and a jersey barrier
    for S, s in (('L', 1), ('R', -1)):
        sh = b.j('upperarm.' + S); col = (.62, .06, .05) if s > 0 else YE
        g = np.linspace(-1, 1, 17); vv = [(x * .30, .16 * (1 - x * x) ** .5 * (1 - .35 * z * z) + .02 * (abs(x) < .3) + .03, z * .33 * (1 - .15 * abs(x))) for z in g for x in g]; vv += [(x, y - .025, z) for x, y, z in vv]; t = grid(17, 17, False); t = np.concatenate([t, t[:, ::-1] + 289]); k.add(vv, t, 'clavicle.' + S, col, .28, .5, M=TR(sh + [s * .05, .12, 0], r=(0, 0, -s * 28), s=1.15))
        for z in (-.16, .16): v, t = sphere(.075, 24, 10, 0, .55); k.add(v, t, 'clavicle.' + S, (1, .93, .78), .1, .2, .9, M=TR(sh + [s * .30, .02, z], d=(s, -.1, 0), s=(1, .6, 1)))
        for i in range(7): a = RS.uniform(-.9, .9); p0 = sh + [s * RS.uniform(-.12, .15), .15, RS.uniform(-.2, .2)]; d = np.array([s * RS.uniform(.1, .7), 1, a * .6]); d /= np.linalg.norm(d); l = RS.uniform(.18, .42); pts = [p0 + d * l * q + np.array([.03 * np.sin(q * 5 + i), 0, .03 * np.cos(q * 4)]) for q in np.linspace(0, 1, 7)]; v, t = tube(pts, .011, 8); k.add(v, t, 'clavicle.' + S, (.30, .15, .08), .7, .8)
        # manhole-cover fists
        h, f0 = b.j('hand.' + S), b.j('fing1.' + S); d = f0 - h; d /= np.linalg.norm(d); v, t = cyl(.19, .05, 40); M = TR(h + d * .10 + [s * .055, .05, 0], d=np.array([s, .8, 0])); k.add(v, t, 'hand.' + S, (.24, .22, .2), .5, 1, M=M)
        for r in (.05, .1, .15): v, t = torus(r, .008, 36, 8); k.add(v, t, 'hand.' + S, (.32, .3, .27), .4, 1, M=M @ TR((0, .05, 0)))
        a, e = b.j('forearm.' + S), b.j('hand.' + S); 
        for i in range(4): c = a + (e - a) * (.25 + i * .19); v, t = torus(.155 - i * .012, .022, 36, 10); k.add(v, t, 'forearm.' + S, BLK if i % 2 else YE, .6, .1, M=TR(c, d=e - a))
        a, e = b.j('shin.' + S), b.j('foot.' + S); v, t = box(.26, .30, .12, .02); k.add(v, t, 'shin.' + S, (.95, .42, .04), .55, 0, smooth=False, M=TR(a + [0, -.05, .15]))
        for y in (-.07, .06): v, t = box(.27, .05, .125, .008); k.add(v, t, 'shin.' + S, (.9, .9, .88), .3, 0, smooth=False, M=TR(a + [0, -.05 + y, .152]))
    # stop sign on the back, licence-plate chest, hazard lamps
    s3 = b.j('spine3'); v, t = lathe(hard([(0, 0), (.27, 0), (.27, .02), (0, .02)]), 8); M = TR(s3 + [.05, .1, -.40], d=(.1, .15, -1), r=(0, 22.5, 0)); k.add(v, t, 'spine3', (.70, .04, .04), .4, .3, smooth=False, M=M); v, t = torus(.255, .008, 8, 6); k.add(v, t, 'spine3', (.95, .95, .95), .4, .2, M=M @ TR((0, .02, 0)))
    for i, x in enumerate((-.16, .16)): v, t = sphere(.055, 24, 12, 0, .6); k.add(v, t, 'spine3', (1, .5, .05), .15, 0, 1, M=TR(s3 + [x, .10, .33], d=(0, .1, 1), s=(1, .7, 1)), tag=4)
    v, t = box(.36, .19, .02, .01); k.add(v, t, 'spine2', (.92, .74, .22), .4, .3, smooth=False, M=TR(b.j('spine2') + [0, .06, .34], r=(-8, 0, 0)))
    finish('gridlock', b, gridlock, 1024, k, sub=1, scale=5, bodyfilter=headless, glowcol=(1, .35, .06))

def feather(L, w, curl=.12):
    v, t = [], []
    for i, q in enumerate(np.linspace(0, 1, 7)):
        ww = w * (np.sin(np.pi * min(1, q * .86 + .1)) ** .7) * (1 if q < .99 else .15); y = curl * L * q * q
        for x, z in ((-1, -.12), (0, 0), (1, -.12)): v.append((x * ww, -L * q, -y + z * ww))
    for i in range(6):
        for j in range(2): a = i * 3 + j; t += [(a, a + 3, a + 1), (a + 1, a + 3, a + 4)]
    n = len(v); return np.array(v + [(x, y, z - .0012) for x, y, z in v]), np.array(t + [(c + n, b_ + n, a + n) for a, b_, c in t])
def B_murmur():
    b = Body('female', {C: 1}, .72, .45, .25, 2.05, extra={'neck/neck-scale-vert-incr': .9, 'head/head-invertedtriangular': .8}); k = Parts(); V, W, Fs, _a, _b = subdivide(b.V0, b.W0, b.F0, b.FT0, BASE['vt']); N = normals(V, Fs.tolist()); p = Pt(b, V, N, W)
    greys = [(.13, .135, .16), (.20, .21, .24), (.30, .31, .34), (.07, .07, .09), (.42, .42, .44)]
    def fe(i, L, w, col, lift=.25, out=None):
        n = N[i]; dn = np.array([0, -1., 0]) + n * lift; d = dn if out is None else out; d = d / np.linalg.norm(d); v, t = feather(L, w); y = -d; z = n - y * (n @ y); z /= np.linalg.norm(z); x = np.cross(y, z); v = v @ np.stack([x, y, z]) + V[i] + n * .012; g = np.linspace(.75, 1.15, 21)[:, None].reshape(-1); cc = np.array(col) * np.tile(np.repeat(np.linspace(1.15, .7, 7), 3), 2)[:, None]; cc[[1, 4, 7, 10, 13, 16, 19]] *= 1.6; k.add(v, t, None, cc, .5, .1, W=np.repeat(W[i:i + 1], len(v), 0))
    pick = lambda m, n: RS.choice(np.nonzero(m)[0], min(n, int(m.sum())), replace=False)
    for i in pick((p.torso > .5) & (p.v > .78), 420): c = [(.03, .26, .18), (.26, .05, .30), (.05, .12, .30), (.12, .04, .16)][RS.randint(4)]; fe(i, RS.uniform(.07, .12), .017, c, .45)
    for i in pick((p.torso > .5) & (p.v > .1) & (p.v < .82), 520): fe(i, RS.uniform(.10, .17), .022, greys[RS.randint(4)], .35)
    for i in pick((p.v < .22) & (p.v > -.12) & (p.arm < .1), 520): fe(i, RS.uniform(.45, .95), .042, greys[RS.choice(5, p=[.35, .25, .2, .15, .05])], .5)       # gown
    for i in pick((p.arm > .6) & (p.tfa < .9) & (p.hand < .3), 460): fe(i, RS.uniform(.09, .15), .02, greys[RS.randint(3)], .35)
    # wings that open with the arms
    for S, s in (('L', 1), ('R', -1)):
        for a, c, L0, L1, cnt in (('upperarm', 'forearm', .55, .75, 13), ('forearm', 'hand', .75, .95, 15), ('hand', 'fing2', .95, .8, 8)):
            P0, P1 = b.j(f'{a}.{S}'), b.j(f'{c}.{S}'); ax = P1 - P0; ax /= np.linalg.norm(ax); dn = np.array([0, -1, 0]) + ax * .45; dn -= ax * (dn @ ax) * .5
            for q in np.linspace(0, 1, cnt):
                for lay in range(3):
                    L = (L0 + (L1 - L0) * q) * (1, .62, .34)[lay]; v, t = feather(L, .045 - lay * .008, .05); y = -dn / np.linalg.norm(dn); z = np.array([0, 0, 1.]) - y * y[2]; z /= np.linalg.norm(z); x = np.cross(y, z); ang = (RS.rand() - .5) * .12; v = v @ np.stack([x, y, z]) + P0 + (P1 - P0) * q + [0, -.01, -.03 + lay * .012]; bc = greys[(0, 1, 2)[lay]]; cc = np.array(bc) * np.tile(np.repeat(np.array([1, 1, 1, .3, 1.1, .3, .3]) if lay == 0 else np.ones(7), 3), 2)[:, None]; k.add(v, t, f'{a}.{S}', cc, .5, .1)
        for f_ in ('fing2', 'thumb2'):
            pf = b.j(f'{f_}.{S}'); d = pf - b.j(f'{f_[:-1]}1.{S}'); d /= np.linalg.norm(d)
            for o in ((-.012, .006) if f_ == 'thumb2' else (-.03, -.01, .01, .03)): v, t = tube([pf + d * q * .1 + np.array([0, -.03 * q * q, o]) for q in np.linspace(0, 1, 7)], np.linspace(.008, .001, 7), 8); k.add(v, t, f'{f_}.{S}', (.05, .04, .04), .3, 0)
    # beaked mask, orange lamp eyes, crest
    h = b.j('head') + [0, .075, .03]; v, t = sphere(.103, 36, 22); k.add(v, t, 'head', (.12, .13, .16), .4, .2, M=TR(h + [0, .02, -.015], s=(.86, 1.2, 1.05)))
    for y, s_, c in ((0, 1, (.07, .06, .06)), (-.028, .72, (.10, .08, .07))): v, t = tube([h + [0, y - .015 - .07 * q ** 2.2 * s_, .075 + .25 * q * s_] for q in np.linspace(0, 1, 14)], .034 * s_ * (1 - np.linspace(0, 1, 14)) ** .75 + .001, 18); k.add(v, t, 'head', c, .28, .1)
    v, t = sphere(.026, 20, 12); k.add(v, t, 'head', (.88, .86, .82), .6, 0, M=TR(h + [0, .022, .10], s=(1.25, .7, 1)))
    for s in (1, -1):
        for r, y, c, g, tg in ((.031, 0, (.62, .60, .60), 0, 0), (.025, .004, (1, .36, .04), 1, 0), (.011, .010, (.01, .01, .01), 0, 0)): v, t = sphere(r, 24, 10, 0, .5); k.add(v, t, 'head', c, .15, 0, g, M=TR(h + [s * .072, .035, .052], d=(s, .12, .55), s=(1, .55 + y * 30, 1)))
    for i in range(26): a = (i / 25 - .5) * 2.2; v, t = feather(RS.uniform(.14, .24), .014, -.25); d = np.array([np.sin(a) * .8, 1, -.75 - .3 * RS.rand()]); k.add(v, t, 'head', [(.03, .26, .18), (.26, .05, .30), greys[0]][i % 3], .35, .3, M=TR(h + [np.sin(a) * .06, .10 * np.cos(a * .6), -.05], d=-d))
    finish('murmur', b, murmur, 1024, k, sub=1, scale=4, glowcol=(1, .36, .04))

def B_brownout():
    b = Body('male', {F: .6, A: .4}, .55, .68, .2, 2.0, extra={'torso/torso-vshape-incr': .4}); k = Parts(); CU = (.78, .36, .15); CE = (.86, .82, .74); IR = (.11, .11, .12)
    def insul(M, bone, n=5, r=.045, col=CE):
        for i in range(n): v, t = lathe([(.012, 0), (r * .55, .002), (r, .010), (r * .96, .014), (r * .5, .013), (.014, .022)], 28); k.add(v, t, bone, col, .12, 0, M=M @ TR((0, i * .022, 0)))
        v, t = cyl(.013, n * .022 + .02, 16); k.add(v, t, bone, CU, .25, 1, M=M)
    def coil(M, bone, R, r, turns, h, col=CU):
        a = np.linspace(0, turns * 2 * np.pi, turns * 22); v, t = tube(np.stack([R * np.cos(a), a / a[-1] * h, R * np.sin(a)], 1), r, 8); k.add(v, t, bone, col, .24, 1, M=M)
    for S, s in (('L', 1), ('R', -1)):
        sh = b.j('upperarm.' + S); M = TR(sh + [s * .01, .035, 0], d=(s * .55, 1, 0)); v, t = cyl(.062, .15, 32); k.add(v, t, 'clavicle.' + S, IR, .35, .9, M=M); coil(M @ TR((0, .015, 0)), 'clavicle.' + S, .068, .0065, 9, .12); insul(M @ TR((0, .15, 0)), 'clavicle.' + S, 4, .042)
        v, t = sphere(.034, 26, 16); k.add(v, t, 'clavicle.' + S, (.85, .84, .82), .08, 1, M=M @ TR((0, .275, 0)))
        a, h = b.j('forearm.' + S), b.j('hand.' + S); insul(TR(a + (h - a) * .02, d=a - b.j('upperarm.' + S)), 'forearm.' + S, 3, .05); v, t = torus(.047, .012, 36, 10); k.add(v, t, 'hand.' + S, (.6, .85, 1), .2, 0, .8, M=TR(h, d=h - a))
        kn = b.j('shin.' + S); insul(TR(kn + [0, .0, .045], d=(0, 0, 1)), 'shin.' + S, 2, .05)
    # back: transformer tank with cooling fins and bushings
    s3 = b.j('spine3'); v, t = box(.27, .33, .13, .015); k.add(v, t, 'spine3', IR, .45, .8, smooth=False, M=TR(s3 + [0, .05, -.20]))
    for i in range(9): v, t = box(.008, .29, .055, .002); k.add(v, t, 'spine3', (.15, .15, .16), .45, .8, smooth=False, M=TR(s3 + [-.12 + i * .03, .05, -.285]))
    for x in (-.085, 0, .085): M = TR(s3 + [x, .21, -.20], d=(x * 2.2, 1, -.25)); insul(M, 'spine3', 7, .036, (.45, .16, .08)); v, t = sphere(.021, 20, 12); k.add(v, t, 'spine3', (.6, .85, 1), .1, 0, .9, M=M @ TR((0, .185, 0)))
    for x in (-.1, .1): v, t = tube([s3 + [x, .20, -.2], s3 + [x * 1.4, .30, -.12], s3 + [x * 1.6, .25, .02], s3 + [x * .9, .12, .13]], .011, 10); k.add(v, t, 'spine3', (.03, .03, .03), .5, 0)
    # tesla crown
    h = b.j('head') + [0, .15, -.005]; M = TR(h); v, t = cyl(.052, .05, 32); k.add(v, t, 'head', IR, .3, .9, M=M); coil(M @ TR((0, .045, 0)), 'head', .036, .004, 12, .10); v, t = cyl(.033, .11, 24); k.add(v, t, 'head', (.12, .05, .03), .4, 0, M=M @ TR((0, .04, 0))); v, t = torus(.060, .024, 48, 18); k.add(v, t, 'head', (.88, .87, .86), .07, 1, M=M @ TR((0, .165, 0)))
    for s in (1, -1): insul(TR(b.j('head') + [s * .07, .055, 0], d=(s, .2, 0)), 'head', 2, .034)
    v, t = torus(.088, .010, 40, 10, np.pi); k.add(v, t, 'head', CU, .25, 1, M=TR(b.j('head') + [0, .068, .005], r=(0, 0, 0), s=(.92, 1, 1.12)))
    finish('brownout', b, brownout, 1024, k, sub=1, glowcol=(.45, .75, 1))

def B_pane():
    """a skyscraper that got up and walked: the body is re-cut into flat curtain-wall panes"""
    b = Body('female', {C: .4, A: .6}, .5, .5, .3, 2.15, extra={'neck/neck-scale-vert-incr': .4}); V, W = b.V0, b.W0; N = normals(V, b.F0.tolist()); k = Parts(); V = V + N * .006
    # cluster vertices into facets
    from scipy.cluster.vq import kmeans2; tri = np.concatenate([b.F0[:, [0, 1, 2]], b.F0[:, [0, 2, 3]]])
    hw = b.w(W, 'head', 'jaw'); hn = b.w(W, 'hand', 'fing1', 'fing2', 'thumb1', 'thumb2'); cell = np.where(hw > .5, .042, np.where(hn > .4, .02, np.where(b.w(W, 'foot', 'toe') > .4, .045, .098)))
    q = np.round((V + RS.rand(3)) / cell[:, None]).astype(int); key = {}; rep = np.zeros(len(V), int)
    nb = (N[:, 2] > 0).astype(int); db = W.argmax(1)
    for i in range(len(V)): kk = (*q[i], nb[i], round(cell[i], 3), db[i] if hn[i] > .4 else 0); rep[i] = key.setdefault(kk, len(key))
    cnt = np.bincount(rep); P = np.stack([np.bincount(rep, V[:, a]) for a in range(3)], 1) / cnt[:, None]; WW = np.stack([np.bincount(rep, W[:, a]) for a in range(W.shape[1])], 1) / cnt[:, None]
    t = rep[tri]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; t = np.unique(np.sort(t, 1), axis=0, return_index=True)[1]; tt = rep[tri]; tt = tt[(tt[:, 0] != tt[:, 1]) & (tt[:, 1] != tt[:, 2]) & (tt[:, 0] != tt[:, 2])][t]
    c = P[tt].mean(1); shade = .75 + .25 * RS.rand(len(tt)); col = np.repeat(np.array([[.60, .72, .80]]) * shade[:, None], 3, 0); k.add(P, tt, None, col, .03, 1, 0, smooth=False, W=WW, tag=9)
    # steel mullions along facet edges
    e = np.unique(np.sort(np.concatenate([tt[:, [0, 1]], tt[:, [1, 2]], tt[:, [2, 0]]]), 1), axis=0); el = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1); e = e[(el > .035)]
    for a, c_ in e: r = .0022; v, t = tube([P[a], P[c_]], r, 5, False); k.add(v, t, None, (.08, .09, .10), .35, 1, W=np.repeat(WW[[a, c_]], 5, 0))
    def shard(base, d, L, w, bone, col=(.62, .74, .82), up=None, glow=0):
        v = np.array([(-w, 0, 0), (0, 0, w * .28), (w, 0, 0), (0, 0, -w * .28), (w * .55, L * .55, 0), (0, L * .5, w * .22), (-w * .8, L * .4, 0), (0, L * .5, -w * .22), (w * .1, L, 0)]); t = [(0, 1, 5), (0, 5, 6), (1, 2, 4), (1, 4, 5), (2, 3, 7), (2, 7, 4), (3, 0, 6), (3, 6, 7), (6, 5, 8), (5, 4, 8), (4, 7, 8), (7, 6, 8), (0, 2, 1), (0, 3, 2)]
        k.add(v, t, bone, col, .02, 1, glow, smooth=False, M=TR(base, d=d, up=up), tag=9)
    h = b.j('head') + [0, .14, -.01]
    for i in range(15): a = (i - 7) / 7 * 1.5; shard(h + [np.sin(a) * .075, .03 * np.cos(a), -.02 - .02 * (i % 2)], (np.sin(a) * .9, 1 + .3 * np.cos(a), -.25 - .25 * (i % 2)), .16 + .16 * np.cos(a) + .05 * (i % 2), .020, 'head')
    for S, s in (('L', 1), ('R', -1)):
        a, e_ = b.j('forearm.' + S), b.j('hand.' + S); d = (e_ - a) / np.linalg.norm(e_ - a); shard(a + [s * .04, .01, 0], d + [s * .12, 0, -.05], .52, .05, 'forearm.' + S, up=(0, 0, 1)); shard(a + [s * .045, -.01, -.03], d + [s * .3, 0, -.25], .30, .035, 'forearm.' + S)
        sh = b.j('upperarm.' + S)
        for i in range(6): q_ = i / 5; shard(sh + [s * (.0 + .03 * q_), .05 - .03 * q_, -.05 + .10 * q_], (s * (.5 + q_), 1.2 - q_ * .7, -.5 + q_ * .9), .20 + .10 * np.sin(q_ * 3), .034, 'clavicle.' + S)
        hp = b.j('thigh.' + S)
        for i in range(8): q_ = i / 7; an = -.6 + q_ * 2.4; o = np.array([s * np.sin(an) * .16, .06, np.cos(an) * .11]); shard(hp + o - [s * .07, 0, 0], (o[0] * 1.5, -1, o[2] * 1.5), .24 + .16 * q_, .034, 'hips')
    he = b.j('head'); 
    for s in (1, -1): v, t = tube([he + [s * .055, .085, .083], he + [s * .02, .066, .115]], .005, 8); k.add(v, t, 'head', (1, .55, .75), .1, 0, 1)
    core = b.j('spine3') + [0, .06, .125]; v, t = lathe(hard([(0, -.035), (.026, 0), (0, .035)]), 6); k.add(v, t, 'spine3', (1, .5, .72), .1, 0, 1, smooth=False, M=TR(core))
    q = k.out(); o = dict(name='pane', H=b.H, J=np.round(b.J, 5).tolist(), scale=4, glow=(1, .5, .72), parts=dict(n=len(q['p']), p=put(q16(q['p'], 4)), nrm=put(q8(q['n'])), c=put(q['c']), m=put(q['m']), b=put(q['b']), w=put(q['w']), t=put(q['t'].astype('u4')))); META.append(o); print('pane', len(q['p']), len(q['t']), off // 1000)

def B_steam():
    b = Body('male', {C: 1}, .85, .75, 1., 2.25, extra={'stomach/stomach-pregnant-incr': .35} if os.path.exists(f'{MH}/targets/stomach/stomach-pregnant-incr.target') else None, prop=.4); k = Parts(); BR = (.83, .57, .25); IR = (.16, .14, .13); s3 = b.j('spine3')
    # organ of steam pipes
    for i in range(9):
        x = (i - 4) * .085; L = .95 - abs(i - 4) * .10 + (i % 2) * .05; r = .034 - abs(i - 4) * .002; base = s3 + [x, -.18, -.30 + abs(i - 4) * .012]; d = np.array([x * .35, 1, -.08]); M = TR(base, d=d)
        v, t = lathe(hard([(r, 0), (r, L * .2), (r * 1.18, L * .2 + .004), (r * 1.18, L * .2 + .03), (r, L * .2 + .034), (r, L), (r * 1.35, L + .05), (r * 1.2, L + .055), (r * .82, L), (r * .8, L * .3)]), 26); k.add(v, t, 'spine3', BR if i % 2 else (.62, .34, .18), .26, 1, M=M)
        v, t = sphere(r, 20, 10, 0, 1); k.add(v, t, 'spine3', IR, .5, 1, M=M)
        v, t = box(r * .9, .05, .012, .002); k.add(v, t, 'spine3', (.02, .02, .02), .9, 0, smooth=False, M=M @ TR((0, L * .32, -r)))
    for y in (-.1, .16): v, t = tube([s3 + [x, y - abs(x) * .1, -.36 + abs(x) * .3] for x in np.linspace(-.42, .42, 15)], .020, 12); k.add(v, t, 'spine3', IR, .45, 1)
    # shoulder boilers with hand wheels
    for S, s in (('L', 1), ('R', -1)):
        sh = b.j('upperarm.' + S); v, t = sphere(.135, 36, 14, 0, .5); M = TR(sh + [s * .035, .0, 0], d=(s * .9, 1, 0), s=(1, .85, 1.1)); k.add(v, t, 'clavicle.' + S, (.42, .22, .13), .38, .95, M=M)
        for a in np.arange(12) * np.pi / 6: v, t = sphere(.011, 12, 6, 0, .5); k.add(v, t, 'clavicle.' + S, BR, .25, 1, M=M @ TR((np.cos(a) * .128, .028, np.sin(a) * .128), d=(np.cos(a), .4, np.sin(a))))
        v, t = torus(.137, .012, 44, 10); k.add(v, t, 'clavicle.' + S, BR, .25, 1, M=M)
        h, f0 = b.j('hand.' + S), b.j('fing1.' + S); a = b.j('forearm.' + S); d = (h - a) / np.linalg.norm(h - a)
        for i in range(3): v, t = torus(.075 - i * .006, .013, 32, 10); k.add(v, t, 'forearm.' + S, BR, .28, 1, M=TR(a + (h - a) * (.5 + i * .2), d=d))
        v, t = tube([sh + [s * .10, .02, -.12], sh + [s * .24, -.05, -.17], a + [s * .10, .05, -.11], a + d * .12 + [s * .05, .02, -.04]], .022, 12); k.add(v, t, 'upperarm.' + S, (.05, .045, .04), .6, 0)
    h, f0 = b.j('hand.R'), b.j('fing1.R'); M = TR(f0 + (f0 - h) * .5, d=f0 - h)          # valve-wheel knuckles
    v, t = torus(.17, .018, 48, 12); k.add(v, t, 'hand.R', (.62, .07, .05), .35, .6, M=M)
    for a in np.arange(5) * 2 * np.pi / 5: v, t = tube([(0, .02, 0), (np.cos(a) * .09, .012, np.sin(a) * .09), (np.cos(a) * .168, 0, np.sin(a) * .168)], .011, 8); k.add(v, t, 'hand.R', (.62, .07, .05), .35, .6, M=M)
    v, t = cyl(.036, .06, 6, .1); k.add(v, t, 'hand.R', BR, .3, 1, smooth=False, M=M @ TR((0, -.02, 0)))
    # respirator, goggles, whistle and flat cap
    he = b.j('head'); zf = b.V0[(np.abs(b.V0[:, 0]) < .02) & (np.abs(b.V0[:, 1] - he[1] - .06) < .02), 2].max()
    for s in (1, -1):
        M = TR([s * .036, he[1] + .078, zf - .020], d=(s * .15, 0, 1)); v, t = lathe(hard([(.022, 0), (.036, 0), (.036, .026), (.040, .028), (.040, .036), (.030, .038), (.028, .030)]), 30); k.add(v, t, 'head', BR, .25, 1, M=M); v, t = sphere(.030, 24, 10, 0, .5); k.add(v, t, 'head', (1, .55, .12), .08, 0, 1, M=M @ TR((0, .026, 0), s=(1, .35, 1)))
        M = TR([s * .062, he[1] - .012, zf - .028], d=(s * .8, -.25, .7)); v, t = cyl(.038, .045, 30); k.add(v, t, 'jaw', IR, .4, .9, M=M); v, t = torus(.031, .005, 30, 8); k.add(v, t, 'jaw', BR, .25, 1, M=M @ TR((0, .046, 0)))
    v, t = lathe(hard([(.0, .05), (.03, .05), (.052, 0), (.058, -.03), (.0, -.03)]), 30); k.add(v, t, 'jaw', (.45, .25, .14), .35, .95, M=TR([0, he[1] + .002, zf - .012], d=(0, -.12, 1)))
    for i in range(7): v, t = box(.045, .0045, .012, .001); k.add(v, t, 'jaw', (.02, .02, .02), .8, 0, smooth=False, M=TR([0, he[1] - .022 + i * .0085, zf + .039]))
    v, t = torus(.094, .009, 44, 8); k.add(v, t, 'head', (.10, .06, .04), .7, 0, M=TR(he + [0, .078, .0], s=(.92, 1.6, 1.15)))
    v, t = lathe([(0, .055), (.06, .05), (.108, .028), (.120, .004), (.112, -.006), (.09, -.004)], 40); k.add(v, t, 'head', (.12, .11, .105), .9, 0, M=TR(he + [0, .150, .006], r=(8, 0, 0), s=(1, 1, 1.18)))
    g = np.linspace(-1.05, 1.05, 21); vv = [(np.sin(a) * r, -.012 * (r - .1) * 20 * np.cos(a) ** 2 + e, np.cos(a) * r * 1.18) for e in (0, -.005) for r in (.10, .135, .165) for a in g]; k.add(vv, np.concatenate([grid(21, 3, False), grid(21, 3, False)[:, ::-1] + 63]), 'head', (.10, .09, .085), .85, 0, M=TR(he + [0, .150, .006], r=(8, 0, 0)))
    finish('steamfitter', b, steam, 1024, k, sub=1, glowcol=(1, .55, .15))
