import numpy as np, wave, sys, os
from scipy.signal import butter, lfilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render2 as V

SR = 48000
DUR = V.DUR
N = int(SR * DUR)
mus = np.zeros((N, 2)); sfx = np.zeros((N, 2))
rng = np.random.default_rng(2)


def tt(d): return np.arange(int(d * SR)) / SR
def lp(x, f, o=2): b, a = butter(o, f / (SR / 2)); return lfilter(b, a, x)
def hp(x, f, o=2): b, a = butter(o, f / (SR / 2), 'high'); return lfilter(b, a, x)
def bp(x, f1, f2): b, a = butter(2, [f1 / (SR / 2), f2 / (SR / 2)], 'band'); return lfilter(b, a, x)
def env(t, a, d): return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def nf(m): return 440 * 2 ** ((m - 69) / 12)
def saw(f, t): return 2 * ((f * t) % 1) - 1
def sq(f, t, w=0.5): return np.where((f * t) % 1 < w, 1.0, -1.0)
def noise(d): return rng.standard_normal(int(d * SR))
def fm(f): return np.cumsum(f) / SR


def add(buf, t0, x, g=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N or i + len(x) <= 0: return
    if i < 0: x = x[-i:]; i = 0
    x = x[:N - i]
    buf[i:i + len(x), 0] += x * g * np.sqrt(1 - pan)
    buf[i:i + len(x), 1] += x * g * np.sqrt(1 + pan)


def boom(size=1.0, d=1.2):
    t = tt(d)
    n = lp(noise(d), 900 * size ** 0.3) * env(t, 0.002, 0.25 * size)
    n2 = bp(noise(d), 300, 3000) * env(t, 0.001, 0.06) * 0.6
    th = np.sin(2 * np.pi * fm(35 + 90 * np.exp(-t * 12))) * env(t, 0.002, 0.2 * size)
    return (n * 1.4 + n2 + th * 1.2) * 0.8


def whoosh(d=0.45, f0=400, f1=2500):
    t = tt(d); n = noise(d); out = np.zeros_like(n)
    for s in range(12):
        a, b = s * len(n) // 12, (s + 1) * len(n) // 12
        f = f0 + (f1 - f0) * s / 12
        out[a:b] = bp(n, f * 0.7, f * 1.3)[a:b]
    return out * np.sin(np.pi * t / d) ** 2


def hit(crit=False):
    t = tt(0.3)
    x = bp(noise(0.3), 800, 5000) * env(t, 0.001, 0.03) + np.sin(2 * np.pi * fm(120 + 200 * np.exp(-t * 40))) * env(t, 0.001, 0.07)
    if crit:
        x = x * 1.3 + np.sin(2 * np.pi * 2093 * t) * env(t, 0.002, 0.15) * 0.4 + np.sin(2 * np.pi * 3136 * t) * env(t, 0.002, 0.12) * 0.3
    return x


def hurt():
    t = tt(0.18); return lp(sq(1, fm(420 - 1400 * t)), 2500) * env(t, 0.003, 0.08) * 0.5


def chime(notes, step=0.07, d=0.6):
    out = np.zeros(int((step * len(notes) + d) * SR))
    for i, n in enumerate(notes):
        t = tt(d); x = np.sin(2 * np.pi * nf(n) * t) * env(t, 0.002, d / 3) + 0.3 * np.sin(2 * np.pi * nf(n) * 2 * t) * env(t, 0.002, d / 5)
        a = int(i * step * SR); out[a:a + len(x)] += x
    return out


def blockbreak():
    t = tt(0.15); return (bp(noise(0.15), 300, 2500) * env(t, 0.001, 0.04) + np.sin(2 * np.pi * 140 * t) * env(t, 0.001, 0.03)) * 0.8


def clang():
    t = tt(0.6)
    x = sum(np.sin(2 * np.pi * f * t) * env(t, 0.001, d) for f, d in ((523, 0.25), (1310, 0.12), (2093, 0.08), (3290, 0.05)))
    return x * 0.4 + bp(noise(0.6), 2000, 8000) * env(t, 0.001, 0.02) * 0.6


def kick():
    t = tt(0.35); return np.sin(2 * np.pi * fm(45 + 110 * np.exp(-t * 30))) * env(t, 0.002, 0.12)
def snare():
    t = tt(0.25); return bp(noise(0.25), 1500, 7000) * env(t, 0.001, 0.07) + np.sin(2 * np.pi * 190 * t) * env(t, 0.001, 0.05) * 0.5
def hat():
    t = tt(0.06); return hp(noise(0.06), 7000) * env(t, 0.001, 0.015)


K, S, Hh = kick(), snare(), hat()
BPM = 128; B = 60 / BPM
prog = [(50, [50, 53, 57]), (46, [46, 50, 53]), (43, [43, 46, 50]), (45, [45, 49, 52])]


def section(t0, t1, level, arp=False, lead=False, snr=True):
    nb = int((t1 - t0) / B + 1e-6)
    for b in range(nb):
        tb0 = t0 + b * B
        root, chord = prog[(b // 8) % 4]
        add(mus, tb0, K, 0.9 * level)
        if snr and b % 2: add(mus, tb0, S, 0.35 * level)
        add(mus, tb0 + B / 2, Hh, 0.18 * level, 0.3)
        add(mus, tb0 + B * 0.75, Hh, 0.08 * level, -0.3)
        for h in range(2):
            tbx = tt(B / 2 * 0.95); f = nf(root - 12)
            add(mus, tb0 + h * B / 2, lp(saw(f, tbx) * 0.6 + sq(f / 2, tbx) * 0.4, 700) * env(tbx, 0.005, 0.18), 0.32 * level)
        if arp:
            for q in range(4):
                n = chord[(b * 4 + q) % 3] + 12 + (12 if q == 3 else 0)
                ta = tt(B / 4)
                add(mus, tb0 + q * B / 4, lp(sq(nf(n), ta, 0.25), 3500) * env(ta, 0.003, 0.08), 0.07 * level, 0.4 if q % 2 else -0.4)
        if lead and b % 2 == 0:
            melody = [74, 72, 69, 72, 74, 77, 76, 73]
            n = melody[(b // 2) % 8]
            tl = tt(B * 2)
            x = (saw(nf(n), tl) + saw(nf(n) * 1.005, tl)) * np.minimum(1, tl / 0.02) * np.exp(-tl / 1.2)
            add(mus, tb0, lp(x, 3000) * 0.07 * level)
    # pad
    for c in range(int(np.ceil((t1 - t0) / (8 * B)))):
        tc = t0 + c * 8 * B; d = min(8 * B, t1 - tc)
        root, chord = prog[c % 4]
        tp = tt(d)
        x = sum(saw(nf(n) * (1 + dt), tp) for n in chord for dt in (-0.004, 0.004))
        add(mus, tc, lp(x, 1200) * np.minimum(1, tp / 0.3) * np.minimum(1, (d - tp) / 0.2 + 0.001) * 0.05 * level)


# ---- 0-4.3: rising hum + countdown ticks
d = V.T_BOOM
t = tt(d)
f = 45 + 35 * (t / d) ** 2
hum = (saw(1, fm(f)) + saw(1, fm(f * 1.01)) + 0.5 * np.sin(2 * np.pi * fm(f * 2))) * 0.5
kk = (t / d) ** 2
hum = (lp(hum, 300) * (1 - kk) + lp(hum, 1800) * kk) * (0.25 + 0.75 * (t / d) ** 1.5)
riser = bp(noise(d), 500, 6000) * (t / d) ** 3 * 0.35
add(mus, 0, hum * 0.55 + riser)
add(sfx, 0, boom(2.4, 2.0), 1.0)
ticks = [0.0, 1.0, 2.0] + [3.0 + i * 0.185 for i in range(7)]
for i, tk in enumerate(ticks):
    tt0 = tt(0.25)
    beep = np.sin(2 * np.pi * (880 if tk < 3 else 1320) * tt0) * env(tt0, 0.002, 0.05) + np.sin(2 * np.pi * 60 * tt0) * env(tt0, 0.002, 0.12)
    add(sfx, tk, beep, 0.55 if tk < 3 else 0.45)
    if tk < 3: add(mus, tk, K, 1.0)
# run footsteps
for st in np.arange(3.05, 3.9, 0.14):
    add(sfx, st, lp(noise(0.05), 800) * env(tt(0.05), 0.001, 0.015), 0.5)
add(sfx, V.T_BOOM, boom(3.5, 3.5), 1.2)
t = tt(3.0); add(sfx, V.T_BOOM, hp(noise(3.0), 3000) * env(t, 0.01, 0.4) * 0.3)  # ringing debris
t = tt(2.5); add(sfx, V.T_BOOM + 0.1, np.sin(2 * np.pi * 3500 * t) * env(t, 0.05, 0.7) * 0.05)  # ear ring
for i in range(6):  # chunks splashing
    add(sfx, V.T_BOOM + 0.7 + i * 0.25, lp(noise(0.3), 1200) * env(tt(0.3), 0.005, 0.08), 0.35, (i % 3 - 1) * 0.5)
# ---- music 7-19
section(7.0, 19.0, 0.8, arp=True)
for c in range(V.NCOL):
    add(sfx, V.DIG0 + c * V.DIG_STEP, blockbreak(), 0.7, -0.3)
for c in range(V.NCOL):
    add(sfx, V.DIG0 + c * V.DIG_STEP + 0.15, lp(noise(0.06), 2000) * env(tt(0.06), 0.001, 0.02), 0.3)
for n, sh in enumerate(V.SHOTS):
    t0, src, tgt, dur, kind = sh
    add(sfx, t0 - 0.05, whoosh(0.55, 300, 1500), 0.35, 0.4)
    if kind == 'block':
        add(sfx, t0 + dur, clang(), 0.8)
    else:
        add(sfx, t0 + dur, boom(1.0), 0.8, -0.2)
add(sfx, 11.32, hurt(), 0.8)
for k in np.arange(11.3, 15.0, 0.38):  # hearts turning black
    t = tt(0.2); add(sfx, k, np.sin(2 * np.pi * fm(300 - 600 * t)) * env(t, 0.002, 0.06) * 0.5 + lp(noise(0.2), 400) * env(t, 0.002, 0.05) * 0.5, 0.45)
# blue skull
t = tt(0.6); add(sfx, V.BLUE_FIRE - 0.5, np.sin(2 * np.pi * fm(200 + 1200 * t)) * (t / 0.6) * 0.25)
add(sfx, V.BLUE_FIRE, whoosh(0.9, 200, 900), 0.5)
add(sfx, V.BREACH_T, boom(0.8, 0.8), 0.6)
for i in range(4): add(sfx, V.BREACH_T + i * 0.05, blockbreak(), 0.6)
add(sfx, V.BLUE_HIT, boom(1.8, 1.6), 1.0)
add(sfx, V.BLUE_HIT + 0.02, hurt(), 0.8)
# ---- freeze 19-22: tape stop, click, bell
t = tt(0.4)
add(sfx, V.FREEZE0, lp(saw(1, fm(220 * (1 - t / 0.4) + 20)), 1500) * (1 - t / 0.4) * 0.3)
add(sfx, V.FREEZE0, hp(noise(0.08), 3000) * env(tt(0.08), 0.001, 0.02), 0.4)
click = hp(noise(0.03), 2000) * env(tt(0.03), 0.0005, 0.005)
add(sfx, V.FREEZE0 + 1.25, click, 0.9)
add(sfx, V.FREEZE0 + 1.3, click, 0.6)
for bt, g in ((V.FREEZE0 + 1.45, 0.5), (V.FREEZE0 + 1.75, 0.35)):
    t = tt(1.4)
    bell = sum(np.sin(2 * np.pi * f * t) * env(t, 0.001, dd) * a for f, dd, a in ((1568, 0.6, 1), (2349, 0.4, 0.5), (3951, 0.2, 0.3), (5274, 0.1, 0.2)))
    add(sfx, bt, bell, g)
# soft pad under freeze
t = tt(3.0); add(mus, V.FREEZE0, lp(sum(saw(nf(n), t) for n in (50, 57, 62)), 600) * np.sin(np.pi * t / 3.0) * 0.06)
# ---- 22-27 arrows + armor
section(22.0, 27.0, 0.85, arp=True)
for h in V.VOLLEY + V.BOUNCES:
    t = tt(0.25); add(sfx, h - 0.02, np.sin(2 * np.pi * 110 * t) * env(t, 0.002, 0.06) * 0.6 + whoosh(0.25, 1500, 4000) * 0.3, 0.8, 0.2)
    if h in V.BOUNCES:
        t = tt(0.4); add(sfx, h + 0.18, (np.sin(2 * np.pi * 2600 * t) + np.sin(2 * np.pi * 3900 * t)) * env(t, 0.001, 0.08) * 0.4, 1.0, 0.3)
    else:
        add(sfx, h + 0.18, hit(), 0.6, 0.3)
t = tt(1.0); add(sfx, V.ARMOR_T, sum(np.sin(2 * np.pi * (600 + 900 * t + 30 * k) * t) for k in range(4)) * np.sin(np.pi * t) ** 2 * 0.15)
# ---- 27-33.8 peak
section(27.0, V.FINAL, 1.0, arp=True, lead=True)
for i in range(16):  # heartbeat under the peak
    for o, g in ((0, 1), (0.18, 0.7)):
        t = tt(0.2); add(sfx, 27.0 + i * 0.45 + o, lp(np.sin(2 * np.pi * 55 * t) * env(t, 0.005, 0.05), 200) * g, 0.5)
for h in V.HITS:
    add(sfx, h - 0.15, whoosh(0.18, 900, 3000), 0.25)
    add(sfx, h, hit(), 0.9, 0.2)
add(sfx, V.FINAL - 0.8, lp(whoosh(0.9, 150, 600), 800), 0.7)
add(sfx, V.FINAL, hit(True), 1.0)
add(sfx, V.FINAL, boom(1.6, 1.5), 0.6)
d = V.LIGHT - (V.FINAL + 0.3); t = tt(d)
add(sfx, V.FINAL + 0.3, saw(1, fm(200 + 900 * (t / d) ** 2 + 20 * np.sin(2 * np.pi * 15 * t))) * 0.12 * (t / d) + bp(noise(d), 500, 4000) * 0.2 * (t / d) ** 2)
add(sfx, V.LIGHT, boom(3.0, 3.0), 1.1)
t = tt(2.5); add(mus, V.LIGHT, sum(saw(nf(n), t) for n in (50, 62, 66, 69)) * env(t, 0.005, 0.9) * 0.07)
# ---- 36-40 silence: lava ambience + star
amb_d = DUR - 35.8
t = tt(amb_d)
amb = lp(noise(amb_d), 250) * 0.5
for i in range(14):  # lava bubbles
    bt = rng.uniform(0, amb_d - 0.3); tb = tt(0.12)
    bub = np.sin(2 * np.pi * fm(150 + 500 * tb / 0.12)) * env(tb, 0.002, 0.03)
    a = int(bt * SR); amb[a:a + len(bub)] += bub * 0.6
add(sfx, 35.8, amb * np.minimum(1, t / 0.8), 0.35)
t = tt(3.0)
add(sfx, 36.3, sum(np.sin(2 * np.pi * f * t) for f in (1760, 2217, 2637)) * np.minimum(1, t / 1.5) * np.exp(-np.maximum(0, t - 2.5) * 6) * 0.03)
add(sfx, V.STAR_LAND, chime([74, 78, 81, 86, 90], 0.06, 1.0), 0.35)
# ---- 40-42 DAY 10 hit, hard cut (no fade) for the loop
add(sfx, 40.0, boom(1.4, 2.0), 0.8)
add(mus, 40.0, K, 1.0)
t = tt(2.0); add(mus, 40.0, lp(sum(saw(nf(n), t) for n in (38, 50, 57, 62)), 1800) * env(t, 0.003, 1.2) * 0.12)
t = tt(2.0); add(mus, 40.0, (t / 2.0) ** 2 * bp(noise(2.0), 800, 6000) * 0.25)  # riser into the loop's BAM

mix = mus * 0.55 + sfx * 0.8
mix = np.tanh(mix * 1.3) / np.tanh(1.3)
mix = mix / np.max(np.abs(mix)) * 0.95
mix[:int(0.003 * SR)] *= np.linspace(0, 1, int(0.003 * SR))[:, None]
mix[-int(0.01 * SR):] *= np.linspace(1, 0, int(0.01 * SR))[:, None]
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
