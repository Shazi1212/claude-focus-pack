"""Every sound from the physics: reads the contacts in t/focus.json (time, object, impact speed, x) and
synthesizes each one. No samples. Bars are felt-mallet tones (sums of decaying partials), the alarm bells
are inharmonic partials. A synthetic room adds reverb. The minute marbles (felt pad, stack) stay silent on
purpose, so nothing interrupts your focus. Writes t/focus.wav (float32, 48 kHz)."""
import json, os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, oaconvolve

here = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(here, 't', 'focus.json')))
SR = 48000
N = int((M['end'] + 3) * SR)
dry = np.zeros((2, N), np.float32); wet = np.zeros((2, N), np.float32)
rng = np.random.default_rng(11)


def hz(m): return 440 * 2 ** ((m - 69) / 12)
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
def hp(x, f): return sosfilt(butter(2, f, 'high', fs=SR, output='sos'), x)
def lp(x, f): return sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x)


def attack(x, ms=2.0):
    k = int(SR * ms / 1000); x[:k] *= np.sin(np.linspace(0, np.pi / 2, k)) ** 2
    return x


def bar(f0, a):                                        # soft felt mallet on a tuned bar
    n = int(SR * 3.0); t = np.arange(n) / SR
    tau = float(np.clip(1.7 * (262 / f0) ** .6, .55, 2.4))
    x = (np.sin(2 * np.pi * f0 * t) + .45 * np.sin(2 * np.pi * (f0 + .3) * t)) * np.exp(-t / tau) / 1.45
    x += .13 * a * np.sin(2 * np.pi * f0 * 3.98 * t) * np.exp(-t / (tau * .14))
    x += .025 * a * a * np.sin(2 * np.pi * f0 * 9.9 * t) * np.exp(-t / (tau * .04))
    k = int(SR * .006)
    x[:k] += .05 * a * lp(rng.standard_normal(k), 2500) * np.linspace(1, 0, k)
    return attack(x, 3) * a


def bell(f0, a, length=3.0, bright=1.0):
    n = int(SR * length); t = np.arange(n) / SR
    x = np.zeros(n)
    for r, amp, tau in [(.5, .18, 2.2), (1, 1, 1.6), (1.19, .45 * bright, 1.0), (1.5, .3, .8), (2, .28 * bright, .6),
                        (2.51, .16 * bright, .4), (3.01, .1 * bright, .25)]:
        x += amp * np.sin(2 * np.pi * f0 * r * t) * np.exp(-t / tau)
    return attack(x / 2.2, 1) * a




GAIN = {'bar': .55, 'bell': .30}
SEND = {'bar': .38, 'bell': .34}
SILENT = {'pad', 'stack'}                             # the minute marbles make no sound
objs = M['objs']
ref = {}
for e in M['events']:
    ref.setdefault(objs[e[1]]['kind'], []).append(e[2])
ref = {k: float(np.median(v)) for k, v in ref.items()}

for t, o, vn, x, y, mi in M['events']:
    ob = objs[o]; kind = ob['kind']
    if kind in SILENT: continue
    a = float(np.clip(vn / ref[kind] * .85, 0, 1.25)) ** .9
    if kind == 'bar': s = bar(hz(ob['midi']), a)
    else: s = bell(hz(ob['midi']), a)
    s = (s * GAIN[kind]).astype(np.float32)
    pan = (x / M['W'] - .5) * 1.1
    th = (pan + 1) * np.pi / 4
    g = np.array([np.cos(th), np.sin(th)], np.float32)
    i = int(t * SR); j = min(N, i + len(s))
    dry[:, i:j] += g[:, None] * s[:j - i]
    wet[:, i:j] += g[:, None] * s[:j - i] * SEND[kind]

# room: a synthetic stereo impulse response (decaying noise, a few early reflections), applied in blocks
n = int(SR * 3.0); t = np.arange(n) / SR
ir = np.zeros((2, n))
for c in range(2):
    ir[c] = lp(rng.standard_normal(n), 4800) * np.exp(-t / .42)
    ir[c, :int(SR * .018)] = 0
    for d, g_ in [(.013, .5), (.021, .35), (.031, .3), (.047, .22)]:
        ir[c, int(SR * (d + .005 * c))] += g_
ir /= np.abs(ir).sum(1, keepdims=True) ** .5 * 8
B = SR * 60
for b0 in range(0, N, B):
    b1 = min(N, b0 + B)
    for c in range(2):
        y = oaconvolve(wet[c, b0:b1].astype(np.float64), ir[c])
        e = min(N, b0 + len(y))
        dry[c, b0:e] += y[:e - b0].astype(np.float32)
del wet
for c in range(2):
    dry[c] = hp(dry[c].astype(np.float64), 35).astype(np.float32)
dry /= np.abs(dry).max() / .9
np.tanh(1.2 * dry, out=dry); dry /= np.tanh(1.2)
wavfile.write(os.path.join(here, 't', 'focus.wav'), SR, (dry.T * .95).astype(np.float32))
print('focus.wav', round(N / SR / 60, 2), 'min from', len(M['events']), 'hits; median impact speeds', {k: round(v) for k, v in ref.items()})
