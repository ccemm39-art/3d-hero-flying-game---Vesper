# NPC recordings -> one mp3 bundle per ten residents
import json, os, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
W = os.environ.get('VESPER_WORK', '/tmp/vesper-work') + '/tts/wav/'; O = os.path.dirname(os.path.abspath(__file__)) + '/../game/assets/'
def one(k):
    h = {}; B = b''
    for i in range(k * 10, k * 10 + 10):
        h[i] = []
        for j in range(4):
            p = f'{W}{i}_{j}.wav'
            m = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-af', 'highpass=f=80,loudnorm=I=-18:TP=-2', '-ar', '22050', '-ac', '1', '-b:a', '24k', '-f', 'mp3', '-'], capture_output=True).stdout if os.path.exists(p) else b''
            h[i].append([len(B), len(m)]); B += m
    j = json.dumps(h).encode(); open(f'{O}vo_{k:02d}.bin', 'wb').write(struct.pack('<I', len(j)) + j + B); return len(B)
with ThreadPoolExecutor(3) as ex: s = list(ex.map(one, range(int(sys.argv[1]) if len(sys.argv) > 1 else 0, 50)))
print(sum(s), len(s))
