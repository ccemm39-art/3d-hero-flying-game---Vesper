# Pulls finished ElevenLabs effects listed in status dumps and merges them into sfx.bin in place of the CC0 / synthesised ones.
import json, glob, os, re, subprocess, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SR = 44100; D = os.environ.get('VESPER_WORK', '/tmp/vesper-work') + '/el/'; O = os.path.dirname(os.path.abspath(__file__)) + '/../game/assets/'; os.makedirs(D, exist_ok=True)
KEY = {'One heavy superhero': 'heavy', 'Single fast punch': 'punch', 'Single kick impact': 'punch', 'Fast arm swing': 'whoosh', 'Brick wall bursting': 'crash', 'Large plate glass': 'glass', 'Massive ground slam': 'slam', 'Car explosion': 'explosion', 'Car body panel': 'metal', 'One single boot': 'step', 'Heavy person landing': 'land', 'Quick jump': 'jump', 'Large body plunging': 'splash', 'Single high voltage': 'zap', 'Sustained electrical': 'crackle', 'Energy weapon': 'charge', 'City power grid': 'powerdown', 'Power coming back': 'powerup', 'Short teleport': 'teleport', 'High pressure steam': 'steam', 'Flock of pigeons': 'flap',
 'Man grunting': 'hurt', 'Woman screaming': 'scream', 'Concrete chunks': 'debris', 'Single sonic boom': 'boom', 'Powerful launch': 'takeoff', 'Continuous energy': 'beam', 'Steady strong wind': 'wind', 'New York police': 'siren', 'Single yellow taxi': 'horn', 'Single church bell': 'bell', 'Single huge gong': 'gong', 'Small glass wind': 'chime', 'Single soft menu': 'click', 'Single traffic light': 'tick', 'Car engine revving': 'engine', 'Villain reveal': 'sting', 'Short triumphant': 'win', 'Reality warping': 'warp', 'Sharp glass shard': 'shard'}
LOOP = {'beam', 'wind'}; KEEP = {'scream'}  # KEEP: the old takes stay as extra variants
MAX = {'step': .45, 'punch': .8, 'whoosh': .7, 'zap': 1.2, 'land': 1.0, 'jump': .8, 'metal': 1.6, 'heavy': 1.4, 'hurt': .7, 'scream': 2.5, 'horn': 1.2, 'click': .15, 'tick': .2, 'shard': .6, 'chime': 1.8, 'teleport': 1.4, 'debris': 2, 'siren': 6, 'sting': 6, 'win': 6, 'warp': 5, 'gong': 5, 'bell': 5}
VAR = {'step': (1, .92, 1.07, .97), 'punch': (1, 1.12), 'whoosh': (1, .88, 1.14), 'metal': (1, .85), 'heavy': (1, .9), 'crash': (1, .88), 'glass': (1, 1.1), 'zap': (1, 1.15), 'land': (1, .9), 'hurt': (1, .92, 1.08), 'horn': (1, .86, 1.12), 'debris': (1, .87), 'splash': (1, .9), 'steam': (1, .9), 'flap': (1, 1.1), 'shard': (1, 1.12)}
def dec(p): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout, 'f4').copy()
def enc(a): return subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', '80k', '-ar', '44100', '-f', 'mp3', '-'], input=a.astype('f4').tobytes(), capture_output=True).stdout
TG = {'crackle': .11, 'land': .13, 'step': .10, 'punch': .17, 'heavy': .19, 'glass': .11, 'zap': .13, 'crash': .15}
def seg(a, mx):
    w = 220; e = np.sqrt(np.convolve(a ** 2, np.ones(w) / w, 'same')); pk = int(np.argmax(e)); th = e[pk] * .08; k = pk
    while k > max(0, pk - int(.25 * SR)) and e[k] > th: k -= 1
    if mx >= 2: k = int(np.nonzero(e > th)[0][0])
    a = a[max(0, k - 60):][:int(SR * mx)]; e = e[max(0, k - 60):][:int(SR * mx)]; last = np.nonzero(e > e.max() * .02)[0][-1]; a = a[:last + 2500]; n = min(3000, len(a) // 4); a = a / np.abs(a).max(); a[-n:] *= np.linspace(1, 0, n); return a
def level(a, t):  # match the loudest 0.25 s to t, soft-limiting if the peak would clip
    def lv(x): w = min(len(x), int(.25 * SR)); return np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'valid').max())
    def lim(x): m = np.abs(x); return np.where(m > .7, np.sign(x) * (.7 + .25 * np.tanh((m - .7) / .25)), x)
    lo, hi = 0, 60
    for _ in range(24):
        g = (lo + hi) / 2
        if lv(lim(a * g)) < t: lo = g
        else: hi = g
    g = min(g, 2.2 / np.abs(a).max()); return lim(a * g)  # never more than ~7 dB of limiting
def steady(a, k=.4):  # seamless loop from the middle of the take, slow level drift removed
    a = a[int(.12 * len(a)):int(.88 * len(a))]; w = int(.4 * SR); e = np.sqrt(np.convolve(np.pad(a ** 2, w, 'reflect'), np.ones(w) / w, 'same')[w:-w]) + 1e-4; a = a * (e.mean() / e) ** .8
    n = int(SR * k); w = np.linspace(0, 1, n); y = a[:-n].copy(); y[:n] = y[:n] * np.sqrt(w) + a[-n:] * np.sqrt(1 - w); return y
b = open(D + 'sfx_cc0.bin', 'rb').read() if os.path.exists(D + 'sfx_cc0.bin') else open(O + 'sfx.bin', 'rb').read(); h = int.from_bytes(b[:4], 'little'); J0 = json.loads(b[4:4 + h]); b0 = b[4 + h:]
def ref(n):  # loudest quarter second of the takes being replaced
    v = []
    for o, l in J0[n]: x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], input=b0[o:o + l], capture_output=True).stdout, 'f4'); w = min(len(x), int(.25 * SR)); v.append(np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'valid').max()))
    return float(np.clip(np.mean(v), .05, .4))
items = {}
for f in sys.argv[1:]:
    for g in json.load(open(f))['generations']:
        if g['status'] == 'completed': items[g['id']] = (g['prompt'], g['content_url'])
new = {}
for gid, (pr, url) in items.items():
    n = next((v for k, v in KEY.items() if pr.startswith(k)), None)
    if not n: print('?', pr); continue
    p = D + gid + '.mp3'
    if not os.path.exists(p): r = subprocess.run(['curl', '-sfL', '--retry', '3', '-m', '60', '-o', p, url]); print(n, r.returncode, os.path.getsize(p) if os.path.exists(p) else 0)
    a = dec(p); 
    if len(a) < 200: print('EMPTY', n); continue
    t = ref(n); s = level(steady(a) if n in LOOP else seg(a, MAX.get(n, 4)), t)
    print(f'{n:10} raw {len(a)/SR:.2f}s kept {len(s)/SR:.2f}s peak {np.abs(s).max():.2f} crest {np.abs(s).max() / np.sqrt((s**2).mean()):.1f} raw crest {np.abs(a).max() / np.sqrt((a**2).mean()):.1f} target {t:.3f}')
    for v in VAR.get(n, (1,)): new.setdefault(n, []).append(np.interp(np.arange(0, len(s), v), np.arange(len(s)), s))
b = open(O + 'sfx.bin', 'rb').read()
if not os.path.exists(D + 'sfx_cc0.bin'): open(D + 'sfx_cc0.bin', 'wb').write(b)
b = open(D + 'sfx_cc0.bin', 'rb').read(); h = int.from_bytes(b[:4], 'little'); J = json.loads(b[4:4 + h]); base = b[4 + h:]; R = {}; B = b''
for k, l in J.items():
    R[k] = []
    for m in [enc(a) for a in new.get(k, [])] + ([base[o:o + n] for o, n in l] if k not in new or k in KEEP else []): R[k].append([len(B), len(m)]); B += m
H = json.dumps(R).encode(); open(O + 'sfx.bin', 'wb').write(len(H).to_bytes(4, 'little') + H + B); print(len(B), 'elevenlabs:', sorted(new), 'still old:', sorted(set(J) - set(new)))
