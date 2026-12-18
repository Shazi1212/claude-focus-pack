"""The long video's sound: the machine (t/focus.wav) with the intro and end voice on top, the machine
ducked under the voice, then two-pass loudnorm to -16 LUFS. Writes t/long-mix.wav."""
import json, os, re, subprocess
import numpy as np
from scipy.io import wavfile

here = os.path.dirname(os.path.abspath(__file__))
SR = 48000
M = json.load(open(os.path.join(here, 't', 'focus.json')))
END, TD = M['end'], M['t_done']
VO = {'a': .6, 'b': 4.0, 'c': 8.0, 'd': 12.7, 'e': 18.7, 'f': TD + 4.5}


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).T.copy()


N = int(END * SR)
music = load(os.path.join(here, 't', 'focus.wav'))[:, :N]
voice = np.zeros((2, N), np.float32); duck = np.zeros(N, np.float32)
for k, off in VO.items():
    if not os.path.exists(os.path.join(here, 'audio', f'{k}.mp3')): continue   # the voice is optional
    v = load(os.path.join(here, 'audio', f'{k}.mp3'))
    i = int(off * SR); j = min(N, i + v.shape[1])
    voice[:, i:j] += v[:, :j - i]; duck[max(0, i - 2400):j + 4800] = 1
duck = np.convolve(duck, np.ones(9600, np.float32) / 9600, mode='same')
fade = np.ones(N, np.float32); fade[-int(3 * SR):] = np.linspace(1, 0, int(3 * SR))
out = music * (1 - .55 * duck) * fade * .8 + voice * 1.3
pre = os.path.join(here, 't', 'long-pre.wav')
wavfile.write(pre, SR, (out.T / max(1, np.abs(out).max() / .95)).astype(np.float32))
r = subprocess.run(['ffmpeg', '-i', pre, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
d = dict(re.findall(r'"(\w+)"\s*:\s*"([-\d.]+)"', r))
f = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}"
     f":measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")
dst = os.path.join(here, 't', 'long-mix.wav')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', pre, '-af', f, '-ar', '48000', '-c:a', 'pcm_s16le', dst], check=True)
r = subprocess.run(['ffmpeg', '-i', dst, '-af', 'loudnorm=print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
d = dict(re.findall(r'"(\w+)"\s*:\s*"([-\d.]+)"', r)); print('long-mix.wav', round(END / 60, 2), 'min, LUFS', d['input_i'], 'peak', d['input_tp'])
