# Villain and hero lines from ElevenLabs takes: cut on the returned word timings, light character processing, packed into cast.bin.
import json, os, re, subprocess, numpy as np
S = os.environ.get('VESPER_WORK', '/tmp/vesper-work') + '/el/'; O = os.path.dirname(os.path.abspath(__file__)) + '/../game/assets/'; SR = 44100
LOG = os.environ['VESPER_LOG']  # transcript that holds the ElevenLabs word timings
FX = {
 'gridlock': 'asetrate=44100*0.88,aresample=44100,atempo=1.08,aecho=0.8:0.5:38|61:0.25|0.15,bass=g=5',
 'murmur': 'asplit[a][b];[b]asetrate=44100*0.95,aresample=44100,atempo=1.0526,adelay=24,volume=0.6[c];[a][c]amix=2:normalize=0,aecho=0.8:0.7:70|140:0.3|0.2,treble=g=2',
 'brownout': 'asplit[a][b];[b]tremolo=f=60:d=0.8,acrusher=bits=8:mix=0.5,volume=0.45[c];[a][c]amix=2:normalize=0,aecho=0.8:0.4:15:0.3,treble=g=2',
 'pane': 'aecho=0.8:0.7:19|37|53:0.4|0.28|0.2,highpass=f=160,treble=g=3',
 'steamfitter': 'asetrate=44100*0.94,aresample=44100,atempo=1.04,aecho=0.8:0.6:90|170:0.2|0.12,bass=g=4',
 'hero': 'acompressor=ratio=2.5,treble=g=1,bass=g=2'}
KEY = {'gridlock': 'Nobody moves', 'murmur': 'Hush now', 'brownout': 'electric bill', 'pane': 'every window', 'steamfitter': 'built the pipes', 'hero': "I've got you"}
def ff(a, *f, out=('-f', 'f32le')): return subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', *f, *out, '-'], input=a.astype('f4').tobytes(), capture_output=True).stdout
takes = {}
def walk(o):
    if isinstance(o, str) and '"words"' in o:
        try: walk(json.loads(o))
        except ValueError: pass
    elif isinstance(o, dict):
        if o.get('words') and o.get('master_url'): takes[o['generation_id']] = o
        else: [walk(v) for v in o.values()]
    elif isinstance(o, list): [walk(v) for v in o]
for l in open(LOG + '.jsonl'):
    if 'words' in l: walk(json.loads(l))
for f in os.listdir(LOG + '/tool-results'):
    if f.endswith('.txt'):
        t = open(LOG + '/tool-results/' + f).read()
        if '"words"' in t: walk(t)
b0 = open(S + 'cast_old.bin', 'rb').read() if os.path.exists(S + 'cast_old.bin') else open(O + 'cast.bin', 'rb').read()
open(S + 'cast_old.bin', 'wb').write(b0); h = int.from_bytes(b0[:4], 'little'); J0 = json.loads(b0[4:4 + h]); base = b0[4 + h:]
norm = lambda t: re.sub(r'[^a-z]', '', t.lower()); J = {}; B = b''; new = []
for who, old in J0.items():
    T = next((t for t in takes.values() if KEY[who] in t['prompt']), None); J[who] = []
    if not T:
        for o, n, t in old: J[who].append([len(B), n, t]); B += base[o:o + n]
        continue
    p = S + T['generation_id'] + '.mp3'
    if not os.path.exists(p): subprocess.run(['curl', '-sfL', '--retry', '3', '-m', '60', '-o', p, T['master_url']], check=True)
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout, 'f4'); W = []; tag = False
    for w in T['words']:  # drop [stage directions]
        if w['text'].startswith('['): tag = True
        if not tag: W.append(w)
        if w['text'].endswith(']'): tag = False
    k = 0; e = np.sqrt(np.convolve(a ** 2, np.ones(882) / 882, 'same')); spans = []
    for o, n, t in old:
        m = len(t.split()); ws = W[k:k + m]; assert norm(''.join(w['text'] for w in ws)) == norm(t), (who, t, [w['text'] for w in ws]); k += m; spans.append((ws[0]['start'], ws[-1]['end']))
    for i, ((s, f), (o, n, t)) in enumerate(zip(spans, old)):
        lo = (spans[i - 1][1] + s) / 2 if i else 0; hi = (f + spans[i + 1][0]) / 2 if i + 1 < len(spans) else len(a) / SR
        lo = max(lo, s - .35); hi = min(hi, f + .5); x = a[int(lo * SR):int(hi * SR)]; q = e[int(lo * SR):int(hi * SR)]; on = np.nonzero(q > q.max() * .03)[0]; x = x[max(0, on[0] - 1300):on[-1] + 3000].copy()
        x[:200] *= np.linspace(0, 1, 200); x[-900:] *= np.linspace(1, 0, 900); fx = FX[who]; y = np.frombuffer(ff(x, *(['-filter_complex', fx] if '[' in fx else ['-af', fx]), '-ar', str(SR), '-ac', '1'), 'f4')
        g = min(.16 / np.sqrt((y ** 2)[np.abs(y) > np.abs(y).max() * .05].mean()), 1.6 / np.abs(y).max()); y = y * g; m_ = np.abs(y); y = np.where(m_ > .75, np.sign(y) * (.75 + .2 * np.tanh((m_ - .75) / .2)), y)
        m = ff(y, '-ar', '44100', out=('-b:a', '64k', '-f', 'mp3')); J[who].append([len(B), len(m), t]); B += m; print(f'{who:12}{len(y)/SR:5.2f}s peak {np.abs(y).max():.2f}  {t}')
    new.append(who)
H = json.dumps(J).encode(); open(O + 'cast.bin', 'wb').write(len(H).to_bytes(4, 'little') + H + B); print(len(B), 'elevenlabs:', new)
