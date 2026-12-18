"""The focus machine: a 25/5 focus timer played by a marble machine.

1. Writes calm music for the whole session (pentatonic, so no two notes ever clash), seeded so it
   never loops but is the same on every run.
2. Builds the machine: 18 tuned bars hit from below by marbles fired out of glass tubes, a cascade
   of 8 bells (the alarm) whose angles the code chooses, and a glass column on the right. Every
   minute one marble leaves the hopper, glances off a felt pad and drops onto the stack in the column.
   The minute marbles are silent on purpose: nothing marks the minutes but what you see.
   After 25 marbles the bells ring for the break; 5 more and the round is done.
3. Runs a 2D physics simulation (gravity, collisions, restitution, friction) for every marble and
   records every contact. sound.py turns those contacts, not the score, into audio.

Change FOCUS_MIN / BREAK_MIN for another rhythm (50/10, 90/20...). Writes t/focus.json.
"""
import json, math, os
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
G, R, DT, SUB = 2600.0, 9.0, 1 / 2400, 10            # gravity px/s^2, marble radius, step, samples every SUB steps (240 Hz)
W, H = 1920, 1080
FOCUS_MIN, BREAK_MIN = 25, 5
T_FOCUS = 22.5                                         # focus starts (after a short intro)
T_BREAK = T_FOCUS + 60 * FOCUS_MIN
T_DONE = T_BREAK + 60 * BREAK_MIN
END = T_DONE + 20.0
rng = np.random.default_rng(2026)

# ---------------------------------------------------------------- the music
NAMES = ['E3', 'F3', 'G3', 'A3', 'B3', 'C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4', 'C5', 'D5', 'E5', 'F5', 'G5', 'A5']
MIDI = {'E3': 52, 'F3': 53, 'G3': 55, 'A3': 57, 'B3': 59, 'C4': 60, 'D4': 62, 'E4': 64, 'F4': 65, 'G4': 67,
        'A4': 69, 'B4': 71, 'C5': 72, 'D5': 74, 'E5': 76, 'F5': 77, 'G5': 79, 'A5': 81}
CHORD = {'C': 'CEG', 'Am': 'ACE', 'F': 'FAC', 'G': 'GBD', 'Em': 'EGB', 'Dm': 'DFA'}
ROOT = {'C': 'C4', 'Am': 'A3', 'F': 'F3', 'G': 'G3', 'Em': 'E3', 'Dm': 'D4'}
FIFTH = {'C': 'G3', 'Am': 'E3', 'F': 'C4', 'G': 'D4', 'Em': 'B3', 'Dm': 'A3'}
PROGS = [['C', 'Am', 'F', 'G'], ['Am', 'F', 'C', 'G'], ['F', 'C', 'G', 'Am'], ['C', 'G', 'Am', 'F'], ['Am', 'Em', 'F', 'C'],
         ['F', 'G', 'Em', 'Am'], ['C', 'Em', 'F', 'G'], ['Dm', 'G', 'C', 'Am']]
BELLS = [93, 91, 88, 86, 84, 81, 79, 76]               # cascade: A6 G6 E6 D6 C6 A5 G5 E5
I = NAMES.index
score = []                                             # (time, instrument, note-or-None, velocity 0..1)


def note(t, n, v): score.append((round(t, 4), 'bar', n, v))
def hit(t, kind): score.append((round(t, 4), kind, None, 1.))


def pool(lo, hi, ch=None):
    """Pentatonic notes (C D E G A) in range, plus the chord's own tones."""
    return [n for n in NAMES[I(lo):I(hi) + 1] if n[0] in 'CDEGA' or (ch and n[0] in CHORD[ch])]


def nearest_tone(n, ch, lo, hi):
    c = [m for m in NAMES[I(lo):I(hi) + 1] if m[0] in CHORD[ch]]
    return min(c, key=lambda m: abs(I(m) - I(n)))


RHYTHM = {                                              # eighth-note slots in a 2-bar phrase (16 slots)
    'sparse': [[0, 6, 8], [0, 3, 8, 12], [0, 4, 10], [2, 8, 11], [0, 5, 8, 13]],
    'flow': [[0, 2, 3, 6, 8, 10, 12], [0, 1, 4, 6, 8, 11, 14], [0, 3, 4, 6, 8, 9, 12, 14], [0, 2, 4, 7, 8, 12, 13]],
}


def motif(dens):
    rh = list(RHYTHM[dens][rng.integers(len(RHYTHM[dens]))])
    steps = [int(rng.choice([-2, -1, 1, 2], p=[.15, .35, .35, .15])) for _ in rh]
    return rh, steps


def play_phrase(t0, e8, chs, mot, start, lo, hi, vel):
    """Render a motif on two bars (chords chs[0], chs[1]); strong slots snap to chord tones."""
    rh, steps = mot
    sc = pool(lo, hi)
    cur = nearest_tone(start, chs[0], lo, hi)
    out = []
    for k, (slot, st) in enumerate(zip(rh, steps)):
        ch = chs[0] if slot < 8 else chs[1]
        if k:
            j = sc.index(min(sc, key=lambda m: abs(I(m) - I(cur)))) + st
            if j < 0 or j >= len(sc): j = sc.index(min(sc, key=lambda m: abs(I(m) - I(cur)))) - st
            cur = sc[max(0, min(len(sc) - 1, j))]
        if slot in (0, 8): cur = nearest_tone(cur, ch, lo, hi)
        v = vel + (.08 if slot in (0, 8) else 0) + float(rng.uniform(-.04, .04))
        note(t0 + slot * e8, cur, v)
        out.append(cur)
    return out


def section(t0, bpm, prog, tex, reg):
    """8 bars, 2 per chord, form A A' B A''. Returns the end time."""
    spb = 60 / bpm; bar = 4 * spb; e8 = spb / 2
    lo, hi = reg
    A, B = motif('flow' if tex in ('flow', 'high') else 'sparse'), motif('sparse')
    start = pool(lo, hi)[len(pool(lo, hi)) // 2]
    for p in range(4):
        chs = [prog[p], prog[p]]
        ts = t0 + p * 2 * bar
        mot = B if p == 2 else A
        if p == 3:                                     # small variation on the return
            rh, st = list(A[0]), list(A[1]); st[int(rng.integers(len(st)))] *= -1; mot = (rh, st)
        if tex == 'arp':
            tones = [n for n in NAMES[I('C4'):I('C5') + 1] if n[0] in CHORD[prog[p]]]
            seq = tones + tones[-2:0:-1]
            for b in range(2):
                for s in range(8):
                    if s % 2 == 0 or rng.random() < .55:
                        note(ts + b * bar + s * e8, seq[s % len(seq)], .42 + (.06 if s == 0 else 0))
            if p != 1: play_phrase(ts, e8, chs, motif('sparse'), 'E5', 'C5', 'A5', .5)
        else:
            out = play_phrase(ts, e8, chs, mot, start, lo, hi, .5 if tex == 'sparse' else .48)
            start = out[0]
        for b in range(2):                             # bass
            note(ts + b * bar, ROOT[prog[p]], .55)
            if tex in ('flow', 'arp') and b == 1: note(ts + b * bar + 2 * spb, FIFTH[prog[p]], .45)
        if tex == 'sparse' and rng.random() < .7:       # a soft chord when the harmony changes
            for n in [m for m in NAMES[I('E4'):I('B4') + 1] if m[0] in CHORD[prog[p]]][:2]:
                note(ts + spb * .5, n, .42)
    return t0 + 8 * bar


# intro: six quiet bars while the voice explains
spb = 60 / 66
for b, (ch, mel) in enumerate([('C', ['E5', 'G4']), ('Am', ['C5', 'E4']), ('F', ['A4', 'C5']), ('G', ['D5', 'G4']),
                               ('C', ['E5', 'C5']), ('Am', ['A4'])]):
    tb = 0.6 + b * 4 * spb
    note(tb, ROOT[ch], .5)
    for k2, n in enumerate(mel): note(tb + spb * (1 + 1.5 * k2), n, .47)
# focus: chapters of about three minutes, each with its own texture and register
CHAPTERS = [('sparse', ('C4', 'G5')), ('flow', ('C4', 'A5')), ('arp', ('C4', 'A5')), ('flow', ('E4', 'A5')),
            ('high', ('G4', 'A5')), ('sparse', ('C4', 'E5')), ('arp', ('C4', 'A5')), ('flow', ('C4', 'G5')),
            ('sparse', ('C4', 'G5'))]
t = T_FOCUS + 2.0
k = 0
while True:
    ch = min(len(CHAPTERS) - 1, int((t - T_FOCUS) / 170))
    tex, reg = CHAPTERS[ch]
    if t + 8 * 4 * 60 / 66 > T_BREAK - 35: break
    t = section(t, 66, PROGS[int(rng.integers(len(PROGS)))], tex, reg); k += 1
# the last half minute thins out to a few notes
spb = 60 / 66
for b, (n, ch) in enumerate([('E5', 'C'), ('C5', 'Am'), ('A4', 'F'), ('G4', 'G'), ('E4', 'C')]):
    tb = t + b * 4 * spb
    if tb > T_BREAK - 6: break
    note(tb, ROOT[ch], .5); note(tb + spb, n, .46)
hit(T_FOCUS, 'cascade')                                # start signal
# alarm: two cascades, then a chord
hit(T_BREAK, 'cascade'); hit(T_BREAK + 1.2, 'cascade')
for n in ['C4', 'E4', 'G4', 'C5', 'E5']: note(T_BREAK + 2.4, n, .7)
# break: brighter and a little faster
t = T_BREAK + 6.0
while t + 8 * 4 * 60 / 76 < T_DONE - 8:
    t = section(t, 76, PROGS[int(rng.integers(len(PROGS)))], ['arp', 'flow', 'high'][int(rng.integers(3))], ('E4', 'A5'))
# done: one cascade, the last chord, a few notes to end on
hit(T_DONE, 'cascade')
for n in ['A3', 'E4', 'A4', 'C5', 'E5']: note(T_DONE + 1.3, n, .66)
for k2, n in enumerate(['E5', 'C5', 'A4', 'E4']): note(T_DONE + 5 + k2 * 1.4, n, .45)
note(T_DONE + 11, 'A3', .45); note(T_DONE + 11, 'A4', .42)
score.sort(key=lambda s: s[0])

# ---------------------------------------------------------------- the machine
segs, objs = [], []                                    # segment = [ax, ay, bx, by, obj, e, mu]


def obj(**k):
    objs.append(k)
    return len(objs) - 1


def seg(ax, ay, bx, by, o=-1, e=.5, mu=.2, to=None):
    (segs if to is None else to).append([ax, ay, bx, by, o, e, mu])


BAR_Y0, BAR_Y1, BW = 402, 430, 46
TUBE_TOP, LAUNCH_Y = 640, 720
RAIL_Y = 340
bars = []
for j, n in enumerate(NAMES):
    x = 620 + 58 * j
    o = obj(kind='bar', note=n, midi=MIDI[n], x=x, y0=BAR_Y0, y1=BAR_Y1, w=BW)
    for a, b in [((x - BW / 2, BAR_Y0), (x + BW / 2, BAR_Y0)), ((x + BW / 2, BAR_Y0), (x + BW / 2, BAR_Y1)),
                 ((x + BW / 2, BAR_Y1), (x - BW / 2, BAR_Y1)), ((x - BW / 2, BAR_Y1), (x - BW / 2, BAR_Y0))]:
        seg(*a, *b, o, .5, .1)
    bars.append(o)
    for wx in (x - 21, x, x + 21):                     # glass tube walls (felt-lined, silent)
        seg(wx, TUBE_TOP, wx, TUBE_TOP + 240, -1, .1, .5)

# the column on the right: one marble per minute lands on the stack
COL_X, COL_TOP, COL_FLOOR, STACK = 1800, 330, 952, 2 * R
for wx in (COL_X - 12, COL_X + 12): seg(wx, COL_TOP, wx, COL_FLOOR, -1, .1, .5)
seg(COL_X - 70, 252, COL_X - 12, COL_TOP, -1, .1, .5); seg(COL_X + 70, 252, COL_X + 12, COL_TOP, -1, .1, .5)
NSTACK = FOCUS_MIN + BREAK_MIN
stack_objs = [obj(kind='stack', n=n, x=COL_X, y=COL_FLOOR - STACK * n) for n in range(NSTACK)]
CHIME_X, CHIME_Y, HOP_Y = COL_X - 46, 196, 104


# ---------------------------------------------------------------- physics
def simulate(p, v, tmax=3.0, cap=None, extra=()):
    """Integrate one marble. Returns (samples [[x,y]...] at 240 Hz, events [[t, obj, vn, x, y]...], end reason)."""
    S = np.array(segs + list(extra), dtype=float)
    A, B = S[:, 0:2], S[:, 2:4]
    AB = B - A
    L2 = (AB ** 2).sum(1)
    p, v = np.array(p, float), np.array(v, float)
    pts, ev, steps = [], [], int(tmax / DT)
    for i in range(steps):
        t = i * DT
        if i % SUB == 0: pts.append([round(p[0], 1), round(p[1], 1)])
        v[1] += G * DT
        p += v * DT
        u = np.clip(((p - A) * AB).sum(1) / L2, 0, 1)
        Q = A + AB * u[:, None]
        d = p - Q
        dist = np.sqrt((d ** 2).sum(1))
        for k in np.nonzero(dist < R)[0]:
            n = d[k] / max(dist[k], 1e-9)
            vn = v @ n
            p += n * (R - dist[k])
            if vn < 0:
                e, mu = S[k, 5], S[k, 6]
                if -vn < 60: e = 0
                vt = v - vn * n
                sp = np.linalg.norm(vt)
                dv = (1 + e) * -vn
                if sp > 1e-9: vt = vt * max(0, 1 - mu * dv / sp)
                v = vt - e * vn * n
                o = int(S[k, 4])
                if o >= 0 and -vn > 40:
                    if not ev or ev[-1][1] != o or t - ev[-1][0] > .02:
                        ev.append([round(t + DT, 4), o, round(-vn, 1), round(Q[k, 0], 1), round(Q[k, 1], 1)])
        if cap and cap(p, v, t): return pts + [[round(p[0], 1), round(p[1], 1)]], ev, 'caught'
        if p[1] > H + 40 or p[0] < -40 or p[0] > W + 40: return pts, ev, 'out'
    return pts, ev, 'time'


def chime_seg(ang, to):
    a = math.radians(ang)
    tx, ty = math.cos(a), math.sin(a)
    seg(CHIME_X - tx * 22, CHIME_Y - ty * 22, CHIME_X + tx * 22, CHIME_Y + ty * 22, -2, .2, .3, to=to)
    return tx, ty


def minute_run(n, ang, dx=0.0):
    ex = []
    chime_seg(ang, ex)
    ex[-1][4] = chime_obj
    ystop = COL_FLOOR - STACK * n
    seg(COL_X - 12, ystop, COL_X + 12, ystop, stack_objs[n], .2, .3, to=ex)
    rest = lambda p, v, t: t > .4 and abs(v[0]) < 20 and abs(v[1]) < 20 and p[1] > ystop - R - 2
    return simulate((CHIME_X + dx, HOP_Y), (0, 0), tmax=3.0, cap=rest, extra=ex)


# the code chooses the felt pad's angle: the marble must glance off it and drop cleanly into the column
chime_obj = obj(kind='pad', x=CHIME_X, y=CHIME_Y, ang=0, tx=1, ty=0)
best = None
for ang in np.arange(14, 46, 1.0):
    pts, ev, why = minute_run(0, ang)
    if why != 'caught' or not ev or objs[ev[0][1]]['kind'] != 'pad': continue
    cross = next((p[0] for p, q in zip(pts, pts[1:]) if p[1] < COL_TOP <= q[1]), None)
    if cross is None: continue
    sc = abs(cross - COL_X) + 2 * len([e for e in ev if objs[e[1]]['kind'] == 'pad'])
    if best is None or sc < best[0]: best = (sc, ang)
CHIME_ANG = float(best[1])
tx, ty = math.cos(math.radians(CHIME_ANG)), math.sin(math.radians(CHIME_ANG))
objs[chime_obj].update(ang=CHIME_ANG, tx=tx, ty=ty)
print('felt pad angle chosen by the code:', CHIME_ANG)

# cascade (the alarm): the code places 8 bells so one marble hits a bell every 1/8 s
CASC_X, RELEASE_Y, CASC_EVERY = 470, 104, .125


def design_cascade():
    p = np.array([CASC_X, RELEASE_Y], float); v = np.zeros(2)
    t_fall = .32
    p = p + np.array([0, .5 * G * t_fall ** 2]); v = v + np.array([0, G * t_fall])
    plates, side = [], 1
    for k in range(8):
        best = None
        for ang in np.linspace(12, 62, 101):
            a = math.radians(ang) * side
            n = np.array([math.sin(a), -math.cos(a)])
            vn = v @ n
            e, mu = .3, .15
            vt = v - vn * n
            sp = np.linalg.norm(vt); dv = (1 + e) * -vn
            if sp > 1e-9: vt = vt * max(0, 1 - mu * dv / sp)
            v2 = vt - e * vn * n
            q = p + v2 * CASC_EVERY + np.array([0, .5 * G * CASC_EVERY ** 2])
            dx = q[0] - CASC_X
            sc = abs((q[1] - p[1]) - 62) + 3 * max(0, abs(dx) - 70) + (0 if dx * side > 0 else 200)
            if best is None or sc < best[0]: best = (sc, ang, n, v2, q)
        _, ang, n, v2, q = best
        c = p - n * R
        tdir = np.array([-n[1], n[0]])
        plates.append(dict(x=c[0], y=c[1], ang=float(ang * side), tx=tdir[0], ty=tdir[1], midi=BELLS[k]))
        p, v = q, v2 + np.array([0, G * CASC_EVERY])
        side = -side
    return plates


plates = design_cascade()
for pl in plates:
    o = obj(kind='bell', midi=pl['midi'], x=pl['x'], y=pl['y'], ang=pl['ang'])
    pl['obj'] = o
    seg(pl['x'] - pl['tx'] * 30, pl['y'] - pl['ty'] * 30, pl['x'] + pl['tx'] * 30, pl['y'] + pl['ty'] * 30, o, .3, .15)
pts, ev, _ = simulate((CASC_X, RELEASE_Y), (0, 0))
yl = plates[-1]['y'] + 64
last = [e for e in ev if e[1] == plates[-1]['obj']]
i0 = int(last[0][0] * 240) + 2
cx = next(pts[i + 1][0] for i in range(i0, len(pts) - 1) if pts[i][1] < yl <= pts[i + 1][1])
catcher = dict(x=cx, y=yl)
seg(cx - 30, yl - 26, cx - 22, yl + 18, -1, .05, .8); seg(cx + 30, yl - 26, cx + 22, yl + 18, -1, .05, .8)
in_catch = lambda p, v, t: v[1] > 0 and abs(p[0] - cx) < 24 and yl - 6 < p[1] < yl + 30

# ---------------------------------------------------------------- templates
templates, tkey = [], {}
LEVELS = [1670, 1850, 2090]                            # launch speeds (px/s): soft, medium, loud
for j, o in enumerate(bars):
    x = objs[o]['x']
    for side in (-1, 1):
        for lv, v0 in enumerate(LEVELS):
            pts, ev, why = simulate((x + 10 * side, LAUNCH_Y), (0, -v0), cap=lambda p, v, t: v[1] > 0 and p[1] > TUBE_TOP + 30)
            tkey[('lane', j, side, lv)] = len(templates)
            templates.append(dict(pts=pts, ev=ev, why=why, kind='lane', bar=j, side=side))
pts, ev, why = simulate((CASC_X, RELEASE_Y), (0, 0), cap=in_catch)
tkey['cascade'] = len(templates)
templates.append(dict(pts=pts, ev=ev, why=why, kind='cascade'))
for n in range(NSTACK):
    pts, ev, why = minute_run(n, CHIME_ANG)
    pts[-1] = [COL_X, round(COL_FLOOR - STACK * n - R, 1)]
    tkey[('minute', n)] = len(templates)
    templates.append(dict(pts=pts, ev=ev, why=why, kind='minute', n=n))

for tp in templates:                                   # check: every template hits only what it was built for
    kinds = [objs[e[1]]['kind'] for e in tp['ev']]
    want = {'lane': {'bar'}, 'cascade': {'bell'}, 'minute': {'pad', 'stack'}}[tp['kind']]
    if not set(kinds) <= want or tp['why'] != 'caught' or not tp['ev']:
        print('CHECK', tp['kind'], tp.get('bar', tp.get('n')), kinds, tp['why'])
casc = templates[tkey['cascade']]
print('cascade:', len(casc['ev']), 'bell hits, gaps', [round(b[0] - a[0], 3) for a, b in zip(casc['ev'], casc['ev'][1:])])

# ---------------------------------------------------------------- schedule: one marble per note, one per minute
marbles, moved, dropped = [], [], []
lane_free = {}
for t, kind, n, vel in score:
    if kind == 'bar':
        lv = 0 if vel < .66 else 1 if vel < .86 else 2
        tries = [n] + sorted([m for m in NAMES if m[0] == n[0] and m != n], key=lambda m: abs(I(m) - I(n)))
        done = False
        for m in tries:
            j = I(m)
            for side in (-1, 1):
                ti = tkey[('lane', j, side, lv)]; tp = templates[ti]
                t0 = t - tp['ev'][0][0]
                if lane_free.get((j, side), -9) <= t0 - .01:
                    lane_free[(j, side)] = t0 + len(tp['pts']) / 240
                    marbles.append([ti, round(t0, 4)]); done = True
                    if m != n: moved.append((t, n, m))
                    break
            if done: break
        if not done: dropped.append((t, n))
    else:
        ti = tkey['cascade']
        marbles.append([ti, round(t - templates[ti]['ev'][0][0], 4)])
minutes = []                                           # each minute marble lands exactly on its minute
for n in range(NSTACK):
    tland = T_FOCUS + 60 * (n + 1) if n < FOCUS_MIN else T_BREAK + 60 * (n - FOCUS_MIN + 1)
    ti = tkey[('minute', n)]; tp = templates[ti]
    first_stack = next(e[0] for e in tp['ev'] if objs[e[1]]['kind'] == 'stack')
    t0 = round(tland - first_stack, 4)
    marbles.append([ti, t0]); minutes.append([round(tland, 3), t0, n, 'focus' if n < FOCUS_MIN else 'break'])
marbles.sort(key=lambda m: m[1])

events = []
for mi, (ti, t0) in enumerate(marbles):
    for e in templates[ti]['ev']:
        events.append([round(t0 + e[0], 4), e[1], e[2], e[3], e[4], mi])
events.sort(key=lambda e: e[0])

# marble-marble overlap check (marbles do not collide with each other in the sim, so none may touch)
iv = sorted([(t0, t0 + len(templates[ti]['pts']) / 240, ti) for ti, t0 in marbles])
close, act, k = 0, [], 0
for s in np.arange(0, END, 1 / 60):
    while k < len(iv) and iv[k][0] <= s: act.append(iv[k]); k += 1
    act = [a for a in act if a[1] > s]
    if len(act) < 2: continue
    P = np.array([templates[ti]['pts'][min(len(templates[ti]['pts']) - 1, int((s - t0) * 240))] for t0, _, ti in act])
    D = np.sqrt(((P[:, None] - P[None]) ** 2).sum(2)); np.fill_diagonal(D, 99)
    close += int((D < 2 * R - 1).sum() // 2)
print('overlapping marble pairs (samples):', close)

per_sec = np.histogram([e[0] for e in events], bins=int(END), range=(0, END))[0]
nbar = len([s for s in score if s[1] == 'bar'])
out = dict(W=W, H=H, R=R, end=END, t_focus=T_FOCUS, t_break=T_BREAK, t_done=T_DONE, focus_min=FOCUS_MIN, break_min=BREAK_MIN,
           objs=objs, plates=plates, catcher=catcher, casc_x=CASC_X, release_y=RELEASE_Y, tube_top=TUBE_TOP, launch_y=LAUNCH_Y,
           rail_y=RAIL_Y, col=dict(x=COL_X, top=COL_TOP, floor=COL_FLOOR, stack=STACK), chime=dict(x=CHIME_X, y=CHIME_Y, hop=HOP_Y, obj=chime_obj),
           templates=[dict(pts=sum(tp['pts'], []), kind=tp['kind'], bar=tp.get('bar'), side=tp.get('side'), n=tp.get('n'))
                      for tp in templates],
           marbles=marbles, minutes=minutes, events=events,
           stats=dict(marbles=len(marbles), hits=len(events), peak=int(per_sec.max()), notes=nbar, moved=len(moved), dropped=len(dropped),
                      minutes=len(minutes)))
json.dump(out, open(os.path.join(here, 't', 'focus.json'), 'w'), separators=(',', ':'))
print(f"{nbar} notes + {len(minutes)} minute marbles + {len([s for s in score if s[1] == 'cascade'])} cascades -> {len(marbles)} marbles -> "
      f"{len(events)} hits (peak {per_sec.max()}/s), moved {len(moved)}, dropped {len(dropped)}")
for d in dropped[:8]: print('  dropped', d)
