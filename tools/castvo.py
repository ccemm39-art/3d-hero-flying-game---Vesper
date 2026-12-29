# Villain and hero lines: unused LibriTTS speakers + character processing.
import json, os, subprocess, numpy as np
from piper_tts import PiperVoice, SynthesisConfig
T = os.environ.get('VESPER_WORK', '/tmp/vesper-work') + '/tts/'; O = os.path.dirname(os.path.abspath(__file__)) + '/../game/assets/'; SR = 22050
v = PiperVoice.load(T + 'voice-en-us-libritts-high/en-us-libritts-high.onnx', config_path=T + 'voice-en-us-libritts-high/en-us-libritts-high.onnx.json')
P = {int(k): x for k, x in json.load(open(T + 'f0.json')).items()}; used = set(json.load(open(T + 'spk.json')).values())
def pick(f, k=0): return sorted((s for s in P if s not in used and P[s] > 60), key=lambda s: abs(P[s] - f))[k]
C = {
 'gridlock': (pick(84), 1.12, 'asetrate=22050*0.80,aresample=22050,atempo=1.12,acrusher=bits=9:mix=0.25,aecho=0.8:0.5:38|61:0.35|0.2,bass=g=6', ["Nobody moves. Nobody moves until I say green.", "Eleven years I sat in your traffic. Now you sit in mine.", "Red light, flyboy!", "You are blocking the intersection.", "Green means go. Go through a wall.", "All lanes... closed."]),
 'murmur': (pick(196), 1.2, 'asplit[a][b];[b]asetrate=22050*0.94,aresample=22050,atempo=1.06,adelay=28[c];[a][c]amix=2,aecho=0.8:0.7:70|140:0.4|0.25,treble=g=3', ["Hush now. My little ones are listening.", "This city feeds me crumbs. Tonight we eat the loaf.", "Fly with us, child. Fly until you forget your name.", "Ten thousand eyes, and every one of them is on you.", "Shhh. Let them peck.", "My flock... scatter, my darlings. Scatter."]),
 'brownout': (pick(128), .92, 'tremolo=f=60:d=0.55,acrusher=bits=8:mix=0.35,aphaser=speed=1.2,aecho=0.8:0.4:15:0.4,treble=g=4', ["Somebody has to pay the electric bill.", "Lights out, sunshine.", "You glow. I collect things that glow.", "Forty thousand volts and not one thank you.", "Try running on empty!", "Who... who turned off the..."]),
 'pane': (pick(210, 2), 1.1, 'aecho=0.8:0.75:19|37|53:0.5|0.35|0.25,highpass=f=260,chorus=0.6:0.8:40|55:0.35|0.3:0.3|0.4:1.5|2,treble=g=5', ["I have been every window you ever looked into.", "Look at yourself. No, really look.", "Which one of me would you like to break first?", "Seven years of bad luck. I counted.", "Careful. I cut both ways.", "Finally. Something that shows... my good side."]),
 'steamfitter': (pick(96, 3), 1.08, 'asetrate=22050*0.90,aresample=22050,atempo=1.05,aecho=0.8:0.6:90|170:0.3|0.2,bass=g=5,volume=6,asoftclip=type=tanh', ["I built the pipes under this town. I can unbuild them too.", "Pressure is a promise, boy. And I always keep mine.", "Mind the grate!", "You hear that hiss? That's the city breathing. I taught it how.", "A hundred years of steam behind this fist.", "Well now. That's... all she wrote."]),
 'hero': (pick(112, 1), .97, 'acompressor=ratio=3,treble=g=2,bass=g=2', ["Easy. I've got you.", "Street's closed. Find another one.", "You picked my favourite hour of the day.", "That's enough.", "Everybody get inside!", "Sorry about the building.", "I'm still standing. Your turn.", "Not one more step.", "Stay down. Please.", "It didn't have to end like this."])}
J = {}; B = b''
for n, (s, ls, fx, L) in C.items():
    J[n] = []
    for t in L:
        a = np.concatenate([c.audio_float_array for c in v.synthesize(t, SynthesisConfig(speaker_id=s, length_scale=ls, noise_scale=.8, noise_w_scale=.9))]); f = ['-filter_complex', fx] if '[' in fx else ['-af', fx]
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', '22050', '-ac', '1', '-i', '-', *f, '-ar', '22050', '-ac', '1', '-f', 'f32le', '-'], input=a.astype('f4').tobytes(), capture_output=True).stdout, 'f4'); x = x / (np.abs(x).max() + 1e-9) * .9
        m = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', '22050', '-ac', '1', '-i', '-', '-b:a', '40k', '-f', 'mp3', '-'], input=x.tobytes(), capture_output=True).stdout; J[n].append([len(B), len(m), t]); B += m; print(n, s, round(len(x) / SR, 1), len(m))
h = json.dumps(J).encode(); open(O + 'cast.bin', 'wb').write(len(h).to_bytes(4, 'little') + h + B)
