import json, os, subprocess, sys, numpy as np, wave
from concurrent.futures import ThreadPoolExecutor
from piper_tts import PiperVoice, SynthesisConfig
T = os.environ.get('VESPER_WORK', '/tmp/vesper-work') + '/tts/'; W = T + 'wav/'; os.makedirs(W, exist_ok=True)
v = PiperVoice.load(T + 'voice-en-us-libritts-high/en-us-libritts-high.onnx', config_path=T + 'voice-en-us-libritts-high/en-us-libritts-high.onnx.json'); SR = 22050
def say(t, s, ls=1., n=.667, nw=.8): return np.concatenate([c.audio_float_array for c in v.synthesize(t, SynthesisConfig(speaker_id=s, length_scale=ls, noise_scale=n, noise_w_scale=nw))])
def f0(a):
    r = []
    for i in range(0, len(a) - 1024, 512):
        x = a[i:i + 1024] * np.hanning(1024)
        if np.sqrt((x ** 2).mean()) < .02: continue
        c = np.fft.irfft(np.abs(np.fft.rfft(x, 4096)) ** 2)[:600]; k = np.argmax(c[SR // 400:SR // 65]) + SR // 400
        if c[k] > .45 * c[0]: r.append(SR / k)
    return float(np.median(r)) if len(r) > 4 else 0
if not os.path.exists(T + 'f0.json'):
    P = {}
    for s in range(904): P[s] = f0(say("Good evening. The weather is lovely today.", s))
    json.dump(P, open(T + 'f0.json', 'w'))
P = {int(k): x for k, x in json.load(open(T + 'f0.json')).items()}; m = [s for s, x in P.items() if 70 < x < 148]; f = [s for s, x in P.items() if x > 172]; print('male', len(m), 'female', len(f), flush=True)
N = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/../build/npcs.json')); import random; R = random.Random(7); R.shuffle(m); R.shuffle(f); im = iter(m); if_ = iter(f)
import re
for n in N:
    s = next(im) if n['g'] == 'm' else next(if_); n['spk'] = s
json.dump({n['id']: n['spk'] for n in N}, open(T + 'spk.json', 'w'))
for n in N:
    for k, t in enumerate(n['say']):
        o = f"{W}{n['id']}_{k}.wav"
        if os.path.exists(o): continue
        a = say(t, n['spk'], (1.12 if n['old'] else R.uniform(.88, 1.06)) if k < 3 else .8, .667 if k < 3 else .85, .8 if k < 3 else .95); a = np.trim_zeros(np.where(np.abs(a) < .004, 0, a)); a = a / max(1e-3, np.abs(a).max()) * .9
        with wave.open(o, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype('i2').tobytes())
    if n['id'] % 25 == 0: print(n['id'], flush=True)
print('done')
