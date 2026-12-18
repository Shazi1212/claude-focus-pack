"""Draws the focus machine from t/focus.json (the physics) as HyperFrames projects.

  python3 build.py long <start> <dur>   -> long/ : the 16:9 timer, one chunk of it (chunks are rendered and joined)
  python3 build.py reel                 -> reel/ : the 9:16 reel, cut from moments of the same session

The machine is a canvas drawn frame by frame from timeline time; nothing is keyframed by hand."""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
M = json.load(open(HERE / 't' / 'focus.json'))
GSAP = '<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>'
TF, TB, TD, END = M['t_focus'], M['t_break'], M['t_done'], M['end']
VO_LONG = {'a': .6, 'b': 4.0, 'c': 8.0, 'd': 12.7, 'e': 18.7, 'f': TD + 4.5}
KEY = {'focus', 'timer', 'marble', 'marbles', 'minute', 'glass', 'bells', 'break', 'sound', 'twenty-five', 'free', 'round'}

ref = {}
for e in M['events']: ref.setdefault(M['objs'][e[1]]['kind'], []).append(e[2])
REF = {k: sorted(v)[len(v) // 2] for k, v in ref.items()}
DATA = dict(W=M['W'], H=M['H'], tf=TF, tb=TB, td=TD, end=END, fmin=M['focus_min'], bmin=M['break_min'], objs=M['objs'],
            plates=M['plates'], catcher=M['catcher'], cx=M['casc_x'], ry=M['release_y'], tt=M['tube_top'], rail=M['rail_y'],
            col=M['col'], chime=M['chime'], ref=REF, minutes=M['minutes'],
            templates=[dict(p=t['pts'], k=t['kind'], b=t['bar'], s=t['side'], m=t['n']) for t in M['templates']],
            marbles=M['marbles'], events=[e[:5] for e in M['events']])


def words(k):
    return json.load(open(HERE / 't' / f'{k}.words.json'))


def cap_groups(lines):
    """lines: {id: offset}. Groups of up to 5 words or to punctuation: [start, end, [[word, start, key]]]."""
    out = []
    for k, off in lines.items():
        if not (HERE / 't' / f'{k}.words.json').exists(): continue   # the voice is optional
        clauses, cur = [], []
        for w, s, e in words(k):                       # split at punctuation, then into even groups of at most 5
            cur.append((w, s, e))
            if w[-1] in '.,?!': clauses.append(cur); cur = []
        if cur: clauses.append(cur)
        for cl in clauses:
            n = -(-len(cl) // 5); size = -(-len(cl) // n)
            grps = [cl[i:i + size] for i in range(0, len(cl), size)]
            iskey = lambda w: w[0].strip('.,?!').lower() in KEY
            for i in range(len(grps) - 1):                # never split two highlighted words ("focus timer")
                if iskey(grps[i][-1]) and iskey(grps[i + 1][0]) and len(grps[i + 1]) > 1: grps[i].append(grps[i + 1].pop(0))
            for grp in grps:
                ws = [[w, round(off + s, 3), int(w.strip('.,?!').lower() in KEY or w.isupper() and len(w) > 2)] for w, s, e in grp]
                out.append([ws[0][1] - .05, round(off + grp[-1][2] + .5, 3), ws])
    for i in range(len(out) - 1): out[i][1] = min(out[i][1], out[i + 1][0])
    return out


CORE = r"""
const D = __DATA__;
const cv = document.getElementById('cv'), g = cv.getContext('2d');
const SW = C.w, SH = C.h, R = 9;
const OB = D.objs, EV = D.events, MB = D.marbles, COL = D.col, CH = D.chime;
const TP = D.templates.map(t => ({p: t.p, n: t.p.length / 2, k: t.k, b: t.b, s: t.s, m: t.m}));
const objEv = OB.map(() => []); EV.forEach((e, i) => objEv[e[1]].push(i));
const BARS = OB.map((o, i) => [o, i]).filter(([o]) => o.kind === 'bar');
const PAL = [[0, [255, 177, 59]], [.34, [255, 94, 122]], [.68, [155, 107, 255]], [1, [63, 208, 255]]];
const AMBER = [255, 177, 59], CYAN = [63, 208, 255];
function pal(u) { u = Math.max(0, Math.min(1, u)); for (let i = 1; i < PAL.length; i++) if (u <= PAL[i][0]) { const [a, ca] = PAL[i - 1], [b, cb] = PAL[i]; const f = (u - a) / (b - a); return ca.map((c, k) => Math.round(c + (cb[k] - c) * f)); } return PAL[PAL.length - 1][1]; }
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
function objCol(o) { const ob = OB[o]; if (ob.kind === 'bar') return pal((ob.midi - 52) / 29); if (ob.kind === 'bell') return pal(.72 + (ob.midi - 76) / 17 * .28);
  if (ob.kind === 'pad') return [120, 135, 150]; return ob.n < D.fmin ? AMBER : CYAN; }
const MCOL = TP.map(t => t.k === 'lane' ? pal((OB[BARS[t.b][1]].midi - 52) / 29) : t.k === 'cascade' ? [200, 230, 255] : (t.m < D.fmin ? AMBER : CYAN));
const MIN_TP = {}; TP.forEach((t, i) => { if (t.k === 'minute') MIN_TP[t.m] = i; });
function lastEv(o, t) { const a = objEv[o]; let lo = 0, hi = a.length - 1, r = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (EV[a[m]][0] <= t) { r = a[m]; lo = m + 1; } else hi = m - 1; } return r; }
function countEv(t) { let lo = 0, hi = EV.length; while (lo < hi) { const m = (lo + hi) >> 1; if (EV[m][0] <= t) lo = m + 1; else hi = m; } return lo; }
function tpos(tp, s) { const f = s * 240, i = Math.floor(f); if (i < 0 || i > tp.n - 1) return null; if (i === tp.n - 1) return [tp.p[2 * i], tp.p[2 * i + 1]]; const a = f - i; return [tp.p[2 * i] * (1 - a) + tp.p[2 * i + 2] * a, tp.p[2 * i + 1] * (1 - a) + tp.p[2 * i + 3] * a]; }
function hitAmp(o, t, tau) { const e = lastEv(o, t); if (e < 0) return [0, 99]; const dt = t - EV[e][0]; return [Math.min(1.3, EV[e][2] / D.ref[OB[o].kind]) * Math.exp(-dt / tau), dt]; }
function rnd(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let x = Math.imul(s ^ (s >>> 15), 1 | s); x ^= x + Math.imul(x ^ (x >>> 7), 61 | x); return ((x ^ (x >>> 14)) >>> 0) / 4294967296; }; }
function rr(x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
function glow(x, y, r, c, a) { if (a < .01) return; const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, rgba(c, a)); gr.addColorStop(1, rgba(c, 0)); g.fillStyle = gr; g.fillRect(x - r, y - r, 2 * r, 2 * r); }
function marble(x, y, c, r) { const sg = g.createRadialGradient(x - 3, y - 4, 1, x, y, r + 1); sg.addColorStop(0, '#FFFFFF'); sg.addColorStop(.35, rgba(c.map(v => Math.round(v * .35 + 165)), 1)); sg.addColorStop(1, rgba(c.map(v => Math.round(v * .35)), 1)); g.fillStyle = sg; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
function gear(x, y, r, teeth, ang, col, w) {
  g.save(); g.translate(x, y); g.rotate(ang); g.beginPath();
  for (let i = 0; i < teeth * 2; i++) { const a0 = i / (teeth * 2) * Math.PI * 2, a1 = (i + 1) / (teeth * 2) * Math.PI * 2; g.arc(0, 0, i % 2 ? r : r + 12, a0, a1); }
  g.closePath(); g.fillStyle = 'rgba(30,38,54,.35)'; g.fill(); g.strokeStyle = col; g.lineWidth = w; g.stroke();
  g.beginPath(); g.arc(0, 0, r * .55, 0, Math.PI * 2); g.stroke();
  for (let k = 0; k < 5; k++) { const a = k / 5 * Math.PI * 2; g.beginPath(); g.moveTo(Math.cos(a) * r * .2, Math.sin(a) * r * .2); g.lineTo(Math.cos(a) * r * .55, Math.sin(a) * r * .55); g.stroke(); }
  g.beginPath(); g.arc(0, 0, r * .16, 0, Math.PI * 2); g.stroke(); g.restore();
}
function ratchet(mt, per) { const spb = 60 / (mt > D.tb && mt < D.td ? 76 : 66); const b = Math.max(0, mt / (spb * per)); const f = b - Math.floor(b); return Math.floor(b) + 1 - Math.pow(1 - Math.min(1, f * 4), 3); }
function released(kind, mt) { let n = 0; for (const m of D.minutes) if (m[1] <= mt) n++; return n; }

function world(mt) {
  g.lineWidth = 1;
  for (let x = -1200; x <= D.W + 1200; x += 40) { g.strokeStyle = x % 200 ? 'rgba(80,110,160,.05)' : 'rgba(80,110,160,.11)'; g.beginPath(); g.moveTo(x, -1200); g.lineTo(x, D.H + 1200); g.stroke(); }
  for (let y = -1200; y <= D.H + 1200; y += 40) { g.strokeStyle = y % 200 ? 'rgba(80,110,160,.05)' : 'rgba(80,110,160,.11)'; g.beginPath(); g.moveTo(-1200, y); g.lineTo(D.W + 1200, y); g.stroke(); }
  const gc = 'rgba(130,150,190,.26)';
  gear(230, 840, 110, 16, ratchet(mt, 1) * Math.PI * 2 / 16, gc, 3);
  gear(372, 960, 56, 9, -ratchet(mt, 1) * Math.PI * 2 / 9, gc, 3);
  gear(250, 190, 80, 12, -ratchet(mt, 2) * Math.PI * 2 / 12, gc, 3);
  gear(1590, 200, 58, 10, ratchet(mt, 2) * Math.PI * 2 / 10, gc, 3);
  gear(1020, 1010, 70, 11, ratchet(mt, .5) * Math.PI * 2 / 11, gc, 3);
  gear(1120, 1035, 38, 6, -ratchet(mt, .5) * Math.PI * 2 / 6, gc, 2);
  gear(1640, 1000, 52, 9, -ratchet(mt, 1) * Math.PI * 2 / 9, gc, 3);

  // cascade: release tube, gate, post and the 8 bells the code angled
  const rel = (k, x, y0, y1, col, glowc) => {
    const tg = g.createLinearGradient(x - 14, 0, x + 14, 0); tg.addColorStop(0, 'rgba(150,180,230,.22)'); tg.addColorStop(.5, 'rgba(150,180,230,.05)'); tg.addColorStop(1, 'rgba(150,180,230,.22)');
    g.fillStyle = tg; g.fillRect(x - 13, y0, 26, y1 - y0); g.strokeStyle = 'rgba(160,190,240,.35)'; g.lineWidth = 2; g.strokeRect(x - 13, y0, 26, y1 - y0);
    let open = 0, led = 0;
    for (let i = 0; i < MB.length; i++) { const tp = TP[MB[i][0]]; if (tp.k !== k) continue; const dt = mt - MB[i][1]; if (dt > -.06 && dt < .14) open = Math.max(open, 1 - Math.abs(dt - .02) / .12); if (dt >= 0 && dt < .6) led = Math.max(led, Math.exp(-dt / .18)); }
    g.save(); g.translate(x - 13, y1); g.rotate(open * 1.2); g.fillStyle = '#9AA6BA'; g.fillRect(0, -2, 26, 5); g.restore();
    g.fillStyle = rgba(col, .25 + .75 * led); g.beginPath(); g.arc(x, y0 + 14, 5, 0, 7); g.fill(); glow(x, y0 + 14, 26, col, .6 * led);
  };
  rel('cascade', D.cx, 14, D.ry - 6, [200, 230, 255]);
  g.strokeStyle = '#3A4458'; g.lineWidth = 8; g.beginPath(); g.moveTo(392, 200); g.lineTo(392, 560); g.stroke();
  for (const pl of D.plates) {
    const o = pl.obj; const [a] = hitAmp(o, mt, .5); const c = objCol(o);
    g.strokeStyle = '#3A4458'; g.lineWidth = 3; g.beginPath(); g.moveTo(392, pl.y); g.lineTo(pl.x, pl.y + 6); g.stroke();
    g.save(); g.translate(pl.x + Math.sin(mt * 90) * 2 * a, pl.y); g.rotate(Math.atan2(pl.ty, pl.tx));
    const bg2 = g.createLinearGradient(0, -6, 0, 8); bg2.addColorStop(0, '#E8D7A0'); bg2.addColorStop(1, '#7A6530');
    g.fillStyle = bg2; rr(-30, -2, 60, 9, 4); g.fill(); g.fillStyle = rgba(c, Math.min(1, a)); rr(-30, -2, 60, 9, 4); g.fill();
    g.restore();
    g.globalCompositeOperation = 'lighter'; glow(pl.x, pl.y, 120, c, .5 * a); g.globalCompositeOperation = 'source-over';
  }
  const ca = D.catcher; g.strokeStyle = '#7C879B'; g.lineWidth = 4; g.lineCap = 'round';
  g.beginPath(); g.moveTo(ca.x - 30, ca.y - 26); g.lineTo(ca.x - 22, ca.y + 18); g.lineTo(ca.x + 22, ca.y + 18); g.lineTo(ca.x + 30, ca.y - 26); g.stroke();

  // hopper with the marbles still to come, the minute bell, funnel and the glass column
  const left = D.minutes.length - released('m', mt);
  g.fillStyle = 'rgba(150,180,230,.07)'; rr(CH.x - 76, 10, 152, 80, 10); g.fill(); g.strokeStyle = 'rgba(160,190,240,.35)'; g.lineWidth = 2; rr(CH.x - 76, 10, 152, 80, 10); g.stroke();
  for (let k = 0; k < left; k++) {          // bottom rows drop first; the break marbles (cyan) sit on top
    const idx = D.minutes.length - left + k, row = Math.floor(k / 8), colm = k % 8;
    marble(CH.x - 63 + colm * 18, 79 - row * 18, idx < D.fmin ? AMBER : CYAN, 8);
  }
  rel('minute', CH.x, 90, CH.hop - 6, AMBER);
  { const o = CH.obj, ob = OB[o]; const [a] = hitAmp(o, mt, .6);
    g.strokeStyle = '#3A4458'; g.lineWidth = 3; g.beginPath(); g.moveTo(ob.x, ob.y + 3); g.lineTo(COL.x + 70, 252); g.stroke(); g.fillStyle = '#5A6476'; g.beginPath(); g.arc(ob.x, ob.y + 3, 4, 0, 7); g.fill();
    g.save(); g.translate(ob.x, ob.y + 2 * a); g.rotate(Math.atan2(ob.ty, ob.tx)); const b3 = g.createLinearGradient(0, -6, 0, 9); b3.addColorStop(0, '#4E5A52'); b3.addColorStop(1, '#2A322E');
    g.fillStyle = '#5A6476'; rr(-23, 4, 46, 4, 2); g.fill(); g.fillStyle = b3; rr(-22, -3, 44, 8, 4); g.fill(); g.restore(); }
  g.strokeStyle = 'rgba(170,200,250,.4)'; g.lineWidth = 3;
  g.beginPath(); g.moveTo(COL.x - 70, 252); g.lineTo(COL.x - 12, COL.top); g.lineTo(COL.x - 12, COL.floor); g.stroke();
  g.beginPath(); g.moveTo(COL.x + 70, 252); g.lineTo(COL.x + 12, COL.top); g.lineTo(COL.x + 12, COL.floor); g.stroke();
  g.fillStyle = 'rgba(150,180,230,.06)'; g.fillRect(COL.x - 12, COL.top, 24, COL.floor - COL.top);
  const wood = g.createLinearGradient(0, COL.floor, 0, COL.floor + 26); wood.addColorStop(0, '#8A5A2E'); wood.addColorStop(1, '#3A2A1A');
  g.fillStyle = wood; rr(COL.x - 34, COL.floor, 68, 26, 5); g.fill();
  g.font = '600 17px "JetBrains Mono"'; g.textAlign = 'left';
  for (let n = 5; n <= D.minutes.length; n += 5) {
    const y = COL.floor - COL.stack * n; const brk = n > D.fmin;
    g.strokeStyle = brk ? 'rgba(63,208,255,.55)' : 'rgba(255,177,59,.55)'; g.lineWidth = 2; g.beginPath(); g.moveTo(COL.x + 17, y); g.lineTo(COL.x + 31, y); g.stroke();
    g.fillStyle = brk ? 'rgba(63,208,255,.8)' : 'rgba(255,190,90,.8)'; g.fillText(brk ? '+' + (n - D.fmin) : String(n), COL.x + 37, y + 6);
  }
  for (const m of D.minutes) {             // marbles that have landed rest on the stack
    const tp = TP[MIN_TP[m[2]]]; if (mt < m[1] + tp.n / 240) continue;
    const y = COL.floor - COL.stack * m[2] - R, c = m[2] < D.fmin ? AMBER : CYAN;
    marble(COL.x, y, c, R);
  }
  for (let n = 0; n < D.minutes.length; n++) {
    const o = OB.findIndex(b => b.kind === 'stack' && b.n === n); const [a] = hitAmp(o, mt, .5);
    if (a > .01) { g.globalCompositeOperation = 'lighter'; glow(COL.x, COL.floor - COL.stack * n, 60, n < D.fmin ? AMBER : CYAN, .3 * a); g.globalCompositeOperation = 'source-over'; }
  }

  // rail, cords, bars
  const rail = g.createLinearGradient(0, D.rail - 12, 0, D.rail + 12); rail.addColorStop(0, '#5A6476'); rail.addColorStop(1, '#262C38');
  g.fillStyle = rail; g.fillRect(578, D.rail - 12, 1074, 24);
  for (let x = 600; x < 1650; x += 58) { g.fillStyle = '#7C879B'; g.beginPath(); g.arc(x, D.rail, 3, 0, 7); g.fill(); }
  for (const [ob, o] of BARS) {
    const [a, dt] = hitAmp(o, mt, .45); const c = objCol(o);
    const lift = -a * 6 * Math.exp(-dt / .25) * Math.cos(dt * 60);
    const x0 = ob.x - ob.w / 2, y0 = ob.y0 + lift;
    g.strokeStyle = 'rgba(200,205,215,.42)'; g.lineWidth = 1.5;
    for (const nx of [-.27, .27]) { g.beginPath(); g.moveTo(ob.x + nx * ob.w, D.rail + 12); g.lineTo(ob.x + nx * ob.w, y0); g.stroke(); }
    const bgr = g.createLinearGradient(0, y0, 0, y0 + 28); bgr.addColorStop(0, rgba(c.map(v => Math.round(v * .55 + 90)), 1)); bgr.addColorStop(1, rgba(c.map(v => Math.round(v * .3)), 1));
    g.fillStyle = bgr; rr(x0, y0, ob.w, 28, 5); g.fill();
    g.fillStyle = rgba([255, 255, 255], Math.min(.8, a * .75)); rr(x0, y0, ob.w, 28, 5); g.fill();
    g.globalCompositeOperation = 'lighter'; glow(ob.x, y0 + 14, 120, c, .55 * a); g.globalCompositeOperation = 'source-over';
  }

  // tubes, base, labels
  const tt = D.tt, bb = tt + 240;
  for (const [ob] of BARS) { g.fillStyle = 'rgba(120,150,200,.07)'; g.fillRect(ob.x - 21, tt, 42, 240); }
  const bgb = g.createLinearGradient(0, bb, 0, bb + 70); bgb.addColorStop(0, '#2A3242'); bgb.addColorStop(1, '#141922');
  g.fillStyle = bgb; g.fillRect(582, bb, 1066, 70); g.strokeStyle = '#3A4458'; g.lineWidth = 2; g.strokeRect(582, bb, 1066, 70);
  g.font = '600 15px "JetBrains Mono"'; g.textAlign = 'center';
  for (const [ob, o] of BARS) { const [a] = hitAmp(o, mt, .45); g.fillStyle = rgba(objCol(o), .45 + .55 * Math.min(1, a)); g.fillText(ob.note, ob.x, bb + 44); }

  // marbles in flight, with trails
  const pistons = {};
  for (let i = 0; i < MB.length; i++) {
    const [ti, t0] = MB[i]; const tp = TP[ti]; const s = mt - t0;
    if (tp.k === 'lane' && s > -.12 && s < .2) { const key = tp.b * 2 + (tp.s > 0 ? 1 : 0); const v = s < 0 ? -(s + .12) / .12 * .6 : Math.exp(-s / .05); pistons[key] = Math.abs(v) > Math.abs(pistons[key] || 0) ? v : pistons[key]; }
    if (s < 0 || s > tp.n / 240) continue;
    if (tp.k === 'minute' && s > tp.n / 240 - 1 / 240) continue;
    const p = tpos(tp, s); if (!p) continue;
    const c = MCOL[ti]; g.lineCap = 'round'; let prev = p;
    for (let k = 1; k <= 7; k++) { const q = tpos(tp, s - k * .008); if (!q) break; g.strokeStyle = rgba(c, .3 * (1 - k / 8)); g.lineWidth = 2 * R * (1 - k / 9); g.beginPath(); g.moveTo(prev[0], prev[1]); g.lineTo(q[0], q[1]); g.stroke(); prev = q; }
    g.globalCompositeOperation = 'lighter'; glow(p[0], p[1], 26, c, .32); g.globalCompositeOperation = 'source-over';
    marble(p[0], p[1], c, R);
  }
  for (let j = 0; j < BARS.length; j++) {
    const [ob, o] = BARS[j];
    g.strokeStyle = 'rgba(170,200,250,.28)'; g.lineWidth = 2;
    for (const wx of [-21, 0, 21]) { g.beginPath(); g.moveTo(ob.x + wx, tt); g.lineTo(ob.x + wx, bb); g.stroke(); }
    for (const sd of [0, 1]) {
      const v = pistons[j * 2 + sd] || 0; const px = ob.x + (sd ? 10 : -10), py = tt + 170 - Math.max(0, v) * 30 + Math.max(0, -v) * 12;
      g.fillStyle = '#9AA6BA'; g.fillRect(px - 7, py, 14, 8); g.fillStyle = '#4A5468'; g.fillRect(px - 2, py + 8, 4, bb - py - 8);
      if (v > 0) { g.globalCompositeOperation = 'lighter'; glow(px, tt, 40, objCol(o), .45 * v); g.globalCompositeOperation = 'source-over'; }
    }
  }

  // impacts: soft rings and a few sparks
  g.globalCompositeOperation = 'lighter';
  const n = countEv(mt);
  for (let i = n - 1; i >= 0; i--) {
    const e = EV[i], dt = mt - e[0]; if (dt > .6) break;
    const c = objCol(e[1]); const ob = OB[e[1]]; const a = Math.min(1.3, e[2] / D.ref[ob.kind]);
    if (ob.kind === 'pad' || ob.kind === 'stack') { glow(e[3], e[4], 34, c, .22 * Math.exp(-dt / .12) * a); continue; }   // silent: no ring, no sparks
    g.strokeStyle = rgba(c, .55 * (1 - dt / .6) * a); g.lineWidth = 2.5; g.beginPath(); g.arc(e[3], e[4], 8 + dt * 140 * a, 0, 7); g.stroke();
    glow(e[3], e[4], 56, [255, 255, 255], .4 * Math.exp(-dt / .06) * a);
    const r = rnd(i * 7919 + 17); const dir = ob.kind === 'bar' ? 1 : -1;
    for (let k = 0; k < 5; k++) {
      const ang = (r() - .5) * 2.2 + (dir > 0 ? Math.PI / 2 : -Math.PI / 2), sp = (150 + r() * 300) * a;
      const x = e[3] + Math.cos(ang) * sp * dt, y = e[4] + Math.sin(ang) * sp * dt + 800 * dt * dt;
      g.fillStyle = rgba(c, (1 - dt / .6) * .8); g.beginPath(); g.arc(x, y, 2 * (1 - dt / .7), 0, 7); g.fill();
    }
  }
  g.globalCompositeOperation = 'source-over';
}

function pad(n) { return String(n).padStart(2, '0'); }
function hud(mt, t) {
  const H_ = C.hud;
  let label, left, col, sub;
  if (mt < D.tf) { label = 'READY'; left = D.fmin * 60; col = [200, 210, 225]; sub = `${D.fmin} min focus · ${D.bmin} min break`; }
  else if (mt < D.tb) { label = 'FOCUS'; left = Math.ceil(D.tb - mt - 1e-6); col = AMBER; sub = `minute ${Math.min(D.fmin, Math.floor((mt - D.tf) / 60) + 1)} of ${D.fmin}`; }
  else if (mt < D.td) { label = 'BREAK'; left = Math.ceil(D.td - mt - 1e-6); col = CYAN; sub = `minute ${Math.min(D.bmin, Math.floor((mt - D.tb) / 60) + 1)} of ${D.bmin}`; }
  else { label = 'DONE'; left = 0; col = [140, 230, 170]; sub = 'round complete · play it again for the next one'; }
  const sw = [D.tf, D.tb, D.td].map(x => mt - x).filter(x => x >= 0 && x < 1).map(x => Math.exp(-x / .25))[0] || 0;
  g.textAlign = 'center';
  g.font = `700 ${H_.ls}px "JetBrains Mono"`; g.fillStyle = rgba(col, .95);
  g.save(); g.translate(H_.x, H_.ly); if (g.letterSpacing !== undefined) g.letterSpacing = `${Math.round(H_.ls * .45)}px`; g.fillText(label, 0, 0); g.restore();
  if (g.letterSpacing !== undefined) g.letterSpacing = '0px';
  g.save(); g.translate(H_.x, H_.dy - H_.ds * .35); g.scale(1 + .05 * sw, 1 + .05 * sw);
  g.font = `800 ${H_.ds}px "JetBrains Mono"`; g.fillStyle = '#EDEBE6'; g.shadowColor = rgba(col, .35 + .4 * sw); g.shadowBlur = 40;
  g.fillText(`${pad(Math.floor(left / 60))}:${pad(left % 60)}`, 0, H_.ds * .35); g.restore();
  g.shadowBlur = 0;
  g.font = `600 ${H_.ss}px "JetBrains Mono"`; g.fillStyle = 'rgba(160,170,188,.85)'; g.fillText(sub, H_.x, H_.sy);
}
function caps(t, mt) {
  const ct = C.capClock === 'mt' ? mt : t;
  const gr = C.caps.find(c => ct >= c[0] && ct < c[1]); if (!gr) return;
  g.font = `800 ${C.capSize}px Inter`; g.textAlign = 'left';
  const space = g.measureText(' ').width, ws = gr[2].map(w => [w, g.measureText(w[0]).width]);
  const lines = [[]]; let lw = 0;
  for (const w of ws) { if (lw + w[1] > C.capW && lines[lines.length - 1].length) { lines.push([]); lw = 0; } lines[lines.length - 1].push(w); lw += w[1] + space; }
  g.shadowColor = 'rgba(0,0,0,.85)'; g.shadowBlur = 26;
  lines.forEach((ln, li) => {
    const tw = ln.reduce((s, w) => s + w[1], 0) + space * (ln.length - 1); let x = C.capX - tw / 2;
    const y = C.capY + li * C.capSize * 1.12;
    for (const [w, wd] of ln) { const p = Math.max(0, Math.min(1, (ct - w[1] + .02) / .14));
      g.fillStyle = w[2] ? rgba([255, 199, 44], .3 + .7 * p) : rgba([237, 235, 230], .3 + .7 * p); g.fillText(w[0], x, y + 8 * (1 - p)); x += wd + space; }
  });
  g.shadowBlur = 0;
}
function draw(t) {
  const mt = C.map(t);
  g.setTransform(1, 0, 0, 1, 0, 0);
  const bg = g.createLinearGradient(0, 0, 0, SH); bg.addColorStop(0, '#0A0D14'); bg.addColorStop(.55, '#0D1220'); bg.addColorStop(1, '#07090E');
  g.fillStyle = bg; g.fillRect(0, 0, SW, SH);
  const [cx, cy, z, ax, ay] = C.cam(t, mt);
  g.translate(ax, ay); g.scale(z, z); g.translate(-cx, -cy);
  world(mt);
  g.setTransform(1, 0, 0, 1, 0, 0);
  const vg = g.createRadialGradient(SW / 2, SH / 2, Math.min(SW, SH) * .45, SW / 2, SH / 2, Math.max(SW, SH) * .72); vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(0,0,0,.55)');
  g.fillStyle = vg; g.fillRect(0, 0, SW, SH);
  C.shade(g);
  hud(mt, t); caps(t, mt);
}
draw(0);
"""


def comp(cid, w, h, dur, body, js, css=''):
    return f"""<template>
<style>#root{{position:absolute;inset:0;overflow:hidden;font-family:Inter,sans-serif;color:#EDEBE6}}
#root *{{box-sizing:border-box;margin:0;padding:0}}#cv{{position:absolute;left:0;top:0;width:{w}px;height:{h}px}}
.fl{{position:absolute;opacity:0}}{css}</style>
<div id="root" data-composition-id="{cid}" data-width="{w}" data-height="{h}" data-duration="{dur}">
{body}
</div>
<script>(function(){{const tl=gsap.timeline({{paused:true}});
{js}
window.__timelines["{cid}"]=tl;}})();</script>
</template>
"""


FONTS = ('<span class="fl" style="font-family:Inter;font-weight:800">Aa</span>'
         '<span class="fl" style="font-family:\'JetBrains Mono\';font-weight:800">00</span>'
         '<span class="fl" style="font-family:\'JetBrains Mono\';font-weight:700">AA</span>'
         '<span class="fl" style="font-family:\'JetBrains Mono\';font-weight:600">aa</span>')


def machine_comp(cid, w, h, dur, cfg_js):
    js = 'const C = {' + cfg_js + '};\n' + CORE.replace('__DATA__', json.dumps(DATA, separators=(',', ':'))) + \
        f'const q={{t:0}};tl.to(q,{{t:{dur},duration:{dur},ease:"none",onUpdate:()=>draw(q.t)}},0);'
    return comp(cid, w, h, dur, f'<canvas id="cv" width="{w}" height="{h}"></canvas>{FONTS}', js)


def root(w, h, dur, hosts, audio=''):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8"/><meta name="viewport" content="width={w}, height={h}"/>
<title>The focus machine</title>
{GSAP}
<style>*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:{w}px;height:{h}px;overflow:hidden;background:#07090E}}#root{{position:relative;width:100%;height:100%}}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{w}" data-height="{h}">
{hosts}
{audio}
</div><script>const mtl=gsap.timeline({{paused:true}});window.__timelines=window.__timelines||{{}};window.__timelines["main"]=mtl;</script></body></html>
"""


def host(cid, start, dur, track, w, h, kind='graphics', z=1):
    return (f'<div id="h{cid}" class="clip" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" data-start="{start}" '
            f'data-duration="{dur}" data-track-index="{track}" data-track-kind="{kind}" data-width="{w}" data-height="{h}" style="z-index:{z}"></div>')


def long(off, dur):
    caps = cap_groups(VO_LONG)
    cfg = f"""w: 1920, h: 1080, capClock: 'mt', caps: {json.dumps(caps)}, capX: 960, capY: 1000, capSize: 46, capW: 1500,
hud: {{x: 1112, ly: 92, dy: 268, ds: 190, ls: 26, ss: 24, sy: 318}},
map: t => t + {off},
cam: (t, mt) => [960 + 3 * Math.sin(mt / 37), 546 + 2 * Math.sin(mt / 29), 1.008 + .004 * Math.sin(mt / 53), 960, 540],
shade: g => {{ const b = g.createLinearGradient(0, 920, 0, 1080); b.addColorStop(0, 'rgba(6,8,12,0)'); b.addColorStop(1, 'rgba(6,8,12,.7)'); g.fillStyle = b; g.fillRect(0, 920, 1920, 160); }}"""
    L = HERE / 'long'; (L / 'compositions').mkdir(parents=True, exist_ok=True)
    (L / 'compositions' / 'machine.html').write_text(machine_comp('machine', 1920, 1080, dur, cfg))
    (L / 'index.html').write_text(root(1920, 1080, dur, host('machine', 0, dur, 1, 1920, 1080)))


# ---------------- the reel: moments of the same session, reframed for 9:16
MIN = lambda m: TF + 60 * m                                # landing time of minute marble m
WIDE, BELLS, COLM, BARSV = [1000, 470, 1.0], [720, 400, 1.3], [1500, 520, 1.3], [1112, 480, 1.0]
SHOTS = [  # reel start, reel end, machine time at reel start, camera keys (reel t, cx, cy, zoom)
    (0.0, 5.0, TF - 1.1, [(0.0, *BELLS), (2.6, *BELLS), (5.0, *WIDE)]),
    (5.0, 11.0, MIN(1) - 4.5, [(5.0, *WIDE), (6.6, *COLM)]),
] + [(11.0 + 2.1 * k, 13.1 + 2.1 * k, MIN(m) - 1.3, [(0, *COLM)]) for k, m in enumerate([5, 10, 15, 20, 24])] + [
    (21.5, 31.0, TB - 4.0, [(21.5, *COLM), (24.2, *COLM), (25.6, *BELLS), (28.6, *BELLS), (31.0, *WIDE)]),
    (31.0, 37.0, TB + 120 - 4.0, [(31.0, *BARSV), (37.0, *[1300, 500, 1.08])]),
]
REEL_END, ENDC = 42.0, 36.6
VO_REEL = {'a': .35, 'b': 5.5, 'c': 11.3, 'd': 15.9, 'g': 37.4}


def reel():
    caps = cap_groups({k: v for k, v in VO_REEL.items() if k != 'g'})
    shots = [[a, b, m, [[k[0] if k[0] >= a else a, k[1], k[2], k[3]] for k in keys]] for a, b, m, keys in SHOTS]
    cfg = f"""w: 1080, h: 1920, capClock: 't', caps: {json.dumps(caps)}, capX: 540, capY: 250, capSize: 64, capW: 940,
hud: {{x: 540, ly: 1640, dy: 1810, ds: 200, ls: 30, ss: 26, sy: 1868}},
shots: {json.dumps(shots)},
shot(t) {{ return this.shots.find(s => t >= s[0] && t < s[1]) || this.shots[this.shots.length - 1]; }},
map(t) {{ const s = this.shot(t); return s[2] + (t - s[0]); }},
cam(t, mt) {{ const k = this.shot(t)[3]; let c = k[0].slice(1);
  for (let i = 0; i < k.length - 1; i++) {{ if (t >= k[i][0] && t <= k[i + 1][0]) {{ let u = (t - k[i][0]) / Math.max(1e-6, k[i + 1][0] - k[i][0]); u = u * u * (3 - 2 * u);
    c = [0, 1, 2].map(j => k[i][j + 1] + (k[i + 1][j + 1] - k[i][j + 1]) * u); }} else if (t > k[i + 1][0]) c = k[i + 1].slice(1); }}
  let [cx, cy, z] = c; const hw = 540 / z; cx = Math.min(Math.max(cx, hw - 60), 1980 - hw); return [cx, cy, z, 540, 960]; }},
shade: g => {{ const a = g.createLinearGradient(0, 0, 0, 420); a.addColorStop(0, 'rgba(6,8,12,.9)'); a.addColorStop(1, 'rgba(6,8,12,0)'); g.fillStyle = a; g.fillRect(0, 0, 1080, 420);
  const b = g.createLinearGradient(0, 1420, 0, 1920); b.addColorStop(0, 'rgba(6,8,12,0)'); b.addColorStop(.36, 'rgba(6,8,12,.94)'); b.addColorStop(1, 'rgba(6,8,12,.97)'); g.fillStyle = b; g.fillRect(0, 1420, 1080, 500); }}"""
    Rr = HERE / 'reel'; (Rr / 'compositions').mkdir(parents=True, exist_ok=True)
    (Rr / 'compositions' / 'machine.html').write_text(machine_comp('machine', 1080, 1920, REEL_END, cfg))
    d = round(REEL_END - ENDC, 3)
    cta_at = round(VO_REEL['g'] - ENDC, 2)
    css = """#sh{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,rgba(7,9,14,.6),rgba(7,9,14,.92))}
#l1{position:absolute;left:80px;right:80px;top:560px;text-align:center;font-weight:800;font-size:96px;letter-spacing:-3px;line-height:1.0}
#l2{position:absolute;left:60px;right:60px;top:830px;text-align:center;font-family:'JetBrains Mono',monospace;font-size:30px;color:#8A93A3}
#chip{position:absolute;left:50%;top:1010px;transform:translateX(-50%);background:#FFC72C;color:#0B0E13;font-weight:800;font-size:58px;padding:26px 46px;border-radius:22px;white-space:nowrap}
.y{color:#FFC72C}"""
    body = f"""<div id="sh"></div><div id="l1">A focus timer<br>you can <span class="y">hear</span>.</div>
<div id="l2">{M['focus_min']} min focus · {M['break_min']} min break · 0 samples</div>
<div id="chipw"><div id="chip">Comment FOCUS ↓</div></div>"""
    js = f"""tl.fromTo("#sh",{{opacity:0}},{{opacity:1,duration:.6}},0);
tl.fromTo("#l1",{{opacity:0,y:40}},{{opacity:1,y:0,duration:.5,ease:"power3.out"}},.2);
tl.fromTo("#l2",{{opacity:0}},{{opacity:1,duration:.4}},.6);
tl.fromTo("#chipw",{{opacity:0,y:60}},{{opacity:1,y:0,duration:.5,ease:"back.out(2)"}},{cta_at});
tl.fromTo("#chipw",{{scale:1}},{{scale:1.06,duration:.4,ease:"sine.inOut",yoyo:true,repeat:5}},{cta_at + .8});"""
    (Rr / 'compositions' / 'endc.html').write_text(comp('endc', 1080, 1920, d, body, js, css))
    hosts = host('machine', 0, REEL_END, 1, 1080, 1920) + '\n' + host('endc', ENDC, d, 3, 1080, 1920, z=6)
    audio = f'<audio id="mix" class="clip" data-start="0" data-duration="{REEL_END}" data-track-index="9" data-volume="1" src="assets/mix.wav"></audio>'
    (Rr / 'index.html').write_text(root(1080, 1920, REEL_END, hosts, audio))
    json.dump(dict(shots=SHOTS, vo=VO_REEL, end=REEL_END), open(HERE / 't' / 'reel-plan.json', 'w'))


if __name__ == '__main__':
    if sys.argv[1] == 'long': long(float(sys.argv[2]), float(sys.argv[3]))
    else: reel()
    print('built', sys.argv[1:])
