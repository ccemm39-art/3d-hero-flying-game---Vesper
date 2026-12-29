# Collects CC0 effects + music from the OpenGameArt mirrors, adds synthesised ones, packs them as one file.
import csv, glob, json, os, re, subprocess, urllib.parse, numpy as np
from concurrent.futures import ThreadPoolExecutor
S = os.environ.get('VESPER_WORK', '/tmp/vesper-work') + '/src/snd/'; D = S + 'dl/'; O = os.path.dirname(os.path.abspath(__file__)) + '/../game/assets/'; SR = 44100; os.makedirs(D, exist_ok=True)
idx = []
for f in glob.glob(S + 's*.tsv') + glob.glob(S + 'mus/m*.tsv'):
    b = os.path.basename(f)[:-4]; repo = 'opengameart-' + ('sound-effect' if b[0] == 's' else 'music') + b[1:]
    for l in open(f, errors='replace'): idx.append((repo, l.split('\t')[0]))
def get(pat):
    h = [x for x in idx if re.search(pat, x[1])]
    if not h: print('NONE', pat); return None
    r, p = h[0]; o = D + re.sub(r'[^\w.]', '_', p)
    if not os.path.exists(o) or os.path.getsize(o) < 500: subprocess.run(['curl', '-sfL', '--retry', '3', '-m', '180', '-o', o, f'https://raw.githubusercontent.com/zuujis-cc0/{r}/HEAD/' + urllib.parse.quote(p)])
    if not os.path.exists(o): print('FAIL', p); return None
    return o
def dec(p, ch=1): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-'], capture_output=True).stdout, 'f4').copy()
def trim(a, th=.012):
    m = np.abs(a).max() + 1e-9; i = np.nonzero(np.abs(a) > m * th)[0]; a = a[max(0, i[0] - 60):i[-1] + 400] / m * .92; n = min(400, len(a) // 4); a[-n:] *= np.linspace(1, 0, n); return a
M = {'punch': [r'37-hits.*hit%02d\.' % i for i in (3, 7, 11, 14, 16)], 'heavy': [r'5-break.*crunch0%d' % i for i in (1, 2, 5)], 'whoosh': [r'swishes/swish-%d\.wav' % i for i in (7, 9, 3, 4)], 'crash': [r'rock_breaking_0%d' % i for i in (1, 2, 3)] + ['bfh1_breaking_01'], 'glass': [r'bfh1_glass_breaking_0%d' % i for i in (1, 4, 6)] + ['glass_breaking.wav'], 'slam': [r'cannon_0[2]\.ogg', r'100-CC0-SFX_0/explosion.ogg'], 'explosion': ['synthetic_explosion_1', 'explosion1_0.ogg', 'cannon_01.ogg'], 'metal': [r'100-CC0-SFX_0/metal_0%d' % i for i in (4, 7, 8)] + ['bfh1_metal_hit_02', 'qubodupImpactMetal.ogg'], 'step': [r'DifferentSteps_0/stone01.ogg', r'fantozzis.*[Ss]tone.*1', r'fantozzis.*[Ss]tone.*2', r'fantozzis.*[Ss]tone.*3'], 'land': ['bfh1_hit_01', 'bfh1_hit_02'], 'jump': [r'swishes/swish-1\.wav'], 'splash': ['water_splash-01.flac', 'water_splash-04.flac'], 'zap': [r'electricity.*/snaploop.wav', r'electricity.*/hit.wav', r'electricity.*/groundhit'], 'crackle': ['crackleelectricityloop'], 'charge': [r'electricity.*/chargestart'], 'powerdown': [r'qubodup-PowerDrain.ogg'], 'powerup': [r'electricity.*/powerup.wav'], 'teleport': ['teleport_02.ogg'], 'steam': [r'steam hisses.*#1', r'steam hisses.*#3'], 'flap': ['wings_flap_large.ogg'], 'hurt': [r'3grunt1.wav', '3grunt4.wav', '3grunt5.wav'], 'scream': [r'high_pitch_scream.mp3', r'1yell3.wav', r'2yell4.wav', '3yell11.wav'], 'bell': ['100-CC0-SFX_0/bell_03'], 'gong': ['gong_01.ogg'], 'click': ['100-CC0-SFX_0/plop_01'], 'debris': ['bfh1_rock_falling_01', 'bfh1_rock_falling_03'], 'engine': [r'racing-car.*loop_1_0'], 'sting': ['dark_stinger_0.ogg'], 'win': ['win-fanfare/winmelody.ogg'], 'warp': ['warp engine engage_0-16bit']}
A = {}
jobs = [(n, i, p) for n, l in M.items() for i, p in enumerate(l)]
def run(j): 
    o = get(j[2]); return j, (trim(dec(o)) if o else None)
with ThreadPoolExecutor(8) as ex:
    for (n, i, p), a in ex.map(run, jobs):
        if a is not None and len(a) > 100: A.setdefault(n, []).append(a[:int(SR * 5)])
t = lambda s: np.arange(int(SR * s)) / SR
R = np.random.default_rng(1)
def filt(x, lo, hi):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); F *= 1 / (1 + (f / hi) ** 4) * (1 - 1 / (1 + (f / max(lo, 1)) ** 4)); return np.fft.irfft(F, len(x))
def loop(x, k=.3): n = int(SR * k); w = np.linspace(0, 1, n); y = x[:-n].copy(); y[:n] = y[:n] * np.sqrt(w) + x[-n:] * np.sqrt(1 - w); return y
def horn(a, b, d):
    T = t(d); x = sum(np.tanh(3 * np.sin(2 * np.pi * f * T + .3 * np.sin(2 * np.pi * f * 2 * T))) for f in (a, b)); e = np.clip(T * 60, 0, 1) * np.clip((d - T) * 25, 0, 1); return trim(filt(x * e, 250, 3600))
A['horn'] = [horn(415, 523, .45), horn(349, 440, .9), horn(311, 392, .28)]
T = t(1.7); A['boom'] = [trim(np.sin(2 * np.pi * (38 * T + 26 * (1 - np.exp(-T * 9)))) * np.exp(-T * 3.2) + filt(R.normal(size=len(T)), 30, 900) * np.exp(-T * 7) * 1.1 + filt(R.normal(size=len(T)), 800, 6000) * np.exp(-T * 30))]
T = t(1.1); A['takeoff'] = [trim(filt(R.normal(size=len(T)), 90, 1500) * np.clip(T * 12, 0, 1) * np.exp(-T * 3.6) + .5 * np.sin(2 * np.pi * (60 * T + 40 * T * T)) * np.exp(-T * 4))]
T = t(3.3); x = sum(np.sin(2 * np.pi * f * T + 1.5 * np.sin(2 * np.pi * m * T)) / k for k, (f, m) in enumerate([(110, 6), (165.5, 7.3), (220, 11), (331, 5), (880, 23)], 1)) + filt(R.normal(size=len(T)), 1400, 9000) * .5; A['beam'] = [loop(np.tanh(x * .7), .3)]
T = t(6.4); n = filt(R.normal(size=len(T)), 120, 800); A['wind'] = [loop(n * (1 + .3 * np.sin(2 * np.pi * T / 3.2)), .4)]
T = t(5); A['siren'] = [filt(np.tanh(2 * np.sin(2 * np.pi * np.cumsum(700 + 350 * np.sin(2 * np.pi * T / 5 - 1.57)) / SR)), 300, 2600)]
T = t(1.4); A['chime'] = [trim(sum(np.sin(2 * np.pi * f * T) * np.exp(-T * k) for f, k in ((659, 4), (988, 5), (1319, 6), (1976, 9))))]
T = t(.5); A['shard'] = [trim(sum(np.sin(2 * np.pi * f * T) * np.exp(-T * k) for f, k in ((2637, 14), (3951, 18), (5274, 22), (3136, 12))) + filt(R.normal(size=len(T)), 3000, 12000) * np.exp(-T * 40) * .3)]
T = t(.35); A['tick'] = [trim(np.sin(2 * np.pi * 1200 * T) * np.exp(-T * 60))]
for k, v in A.items(): A[k] = [a / (np.abs(a).max() + 1e-9) * .9 for a in v]
def mp3(a, br, ch=1, out='-', sr=SR): return subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(sr), '-ac', str(ch), '-i', '-', '-b:a', br, '-ar', str(44100 if sr > 30000 else 22050), '-f', 'mp3', out], input=a.astype('f4').tobytes(), capture_output=True).stdout
if __name__ == '__main__':
    J = {}; B = b''
    for k, v in A.items():
        J[k] = []
        for a in v: m = mp3(a, '72k'); J[k].append([len(B), len(m)]); B += m
    h = json.dumps(J).encode(); open(O + 'sfx.bin', 'wb').write(len(h).to_bytes(4, 'little') + h + B); print({k: [round(len(a) / SR, 2) for a in v] for k, v in A.items()}); print(len(B))
    c = [dec(get(p), 2) for p in (r'gatve Varniu_2', r'StreetAmbience \(2\)')]; print([len(x) / SR / 2 for x in c]); 
    L = min(int(SR * 2 * 42), len(c[0])); a = c[0][:L] / np.sqrt((c[0][:L] ** 2).mean()) * .07; b = np.resize(c[1], L); b = b / np.sqrt((b ** 2).mean()) * .035; mp3(np.clip(a + b, -1, 1), '88k', 2, O + 'city.mp3')
    for n, p, s, e in (('explore', r'after-the-storm.*mp3', 0, 170), ('title', r'Up in the Sky_0.ogg', 0, 110), ('fight', r'A Legend Will Rise.mp3', 0, 170), ('boss', r'final_chance.ogg', 0, 170)):
        o = get(p); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(s), '-t', str(e), '-i', o, '-af', f'loudnorm=I=-17:TP=-2', '-ar', '44100', '-b:a', '96k', O + f'mu_{n}.mp3']); print(n, os.path.getsize(O + f'mu_{n}.mp3'), subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', O + f'mu_{n}.mp3'], capture_output=True, text=True).stdout.strip())
