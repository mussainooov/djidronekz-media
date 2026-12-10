import numpy as np, wave, sys
from scipy.signal import butter, lfilter
sys.path.insert(0, __import__('os').path.dirname(__file__))
from render import SKULL_SHOTS, HITS1, HITS2, FINAL, DUR

SR = 48000
N = int(SR * (DUR + 0.5))
mus = np.zeros((N, 2)); sfx = np.zeros((N, 2))
rng = np.random.default_rng(1)


def tt(d): return np.arange(int(d * SR)) / SR


def lp(x, f, o=2): b, a = butter(o, f / (SR / 2)); return lfilter(b, a, x)
def hp(x, f, o=2): b, a = butter(o, f / (SR / 2), 'high'); return lfilter(b, a, x)
def bp(x, f1, f2): b, a = butter(2, [f1 / (SR / 2), f2 / (SR / 2)], 'band'); return lfilter(b, a, x)


def add(buf, t0, x, g=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N: return
    x = x[:N - i]
    l, r = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
    buf[i:i + len(x), 0] += x * g * l * 1.41
    buf[i:i + len(x), 1] += x * g * r * 1.41


def env(t, a, d): return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def nf(m): return 440 * 2 ** ((m - 69) / 12)


def saw(f, t): return 2 * ((f * t) % 1) - 1
def sq(f, t, w=0.5): return np.where((f * t) % 1 < w, 1.0, -1.0)


# ------------------------------------------------ music
BPM = 128; B = 60 / BPM
prog = [(50, [50, 53, 57]), (46, [46, 50, 53]), (43, [43, 46, 50]), (45, [45, 49, 52])]  # Dm Bb Gm A


def kick():
    t = tt(0.35); f = 45 + 110 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(t, 0.002, 0.12)


def snare():
    t = tt(0.25)
    return (bp(rng.standard_normal(len(t)), 1500, 7000) * env(t, 0.001, 0.07) + np.sin(2 * np.pi * 190 * t) * env(t, 0.001, 0.05) * 0.5)


def hat():
    t = tt(0.06); return hp(rng.standard_normal(len(t)), 7000) * env(t, 0.001, 0.015)


K, S, Hh = kick(), snare(), hat()
end_battle = 26.0
nbeats = int(end_battle / B)
for b in range(nbeats):
    t0 = b * B
    slow = 22.8 <= t0 < FINAL
    intro = t0 < 1.6
    if slow:
        continue
    if not intro or b % 2 == 0:
        add(mus, t0, K, 0.9)
    if not intro and b % 2 == 1:
        add(mus, t0, S, 0.35)
    if not intro:
        add(mus, t0 + B / 2, Hh, 0.18, 0.3)
        add(mus, t0 + B / 4 * 3, Hh, 0.08, -0.3)
    # bass 8ths
    root, chord = prog[(b // 8) % 4]
    for h in range(2):
        tb = tt(B / 2 * 0.95)
        f = nf(root - 12)
        x = lp(saw(f, tb) * 0.6 + sq(f / 2, tb) * 0.4, 700) * env(tb, 0.005, 0.18)
        add(mus, t0 + h * B / 2, x, 0.32 if not intro else 0.2)
    # arp 16ths
    if t0 >= 8.6:
        for q in range(4):
            n = chord[(b * 4 + q) % 3] + 12 + (12 if q == 3 else 0)
            ta = tt(B / 4)
            x = lp(sq(nf(n), ta, 0.25), 3500) * env(ta, 0.003, 0.08)
            add(mus, t0 + q * B / 4, x, 0.07, 0.4 if q % 2 else -0.4)
# pads (whole battle)
for c in range(int(end_battle / (8 * B)) + 1):
    t0 = c * 8 * B
    root, chord = prog[c % 4]
    d = min(8 * B, end_battle - t0)
    if d <= 0: break
    tp = tt(d + 0.3)
    x = sum(saw(nf(n) * (1 + dt), tp) for n in chord for dt in (-0.004, 0.004))
    x = lp(x, 1200) * np.minimum(1, tp / 0.4) * np.minimum(1, (d + 0.3 - tp) / 0.4) * 0.05
    add(mus, t0, x, 1.0)
# slow-mo drone
td = tt(FINAL - 22.8 + 0.2)
drone = lp(saw(nf(26), td) + saw(nf(26) * 1.006, td), 300) * np.minimum(1, td / 0.3) * 0.35
add(mus, 22.8, drone)
# victory section: D major, triumphant
vt0 = 26.5
for i, (n, d) in enumerate([(62, 0.4), (66, 0.4), (69, 0.4), (74, 1.6)]):
    t = tt(d + 1.5)
    x = (np.sin(2 * np.pi * nf(n) * t) + 0.4 * np.sin(2 * np.pi * nf(n) * 2 * t) + 0.2 * np.sin(2 * np.pi * nf(n) * 3.01 * t)) * env(t, 0.005, 0.7)
    add(mus, vt0 + 0.2 + i * 0.22, x, 0.2)
vb = vt0 + 1.4
for c, (root, chord) in enumerate([(50, [62, 66, 69]), (47, [59, 62, 66]), (43, [59, 62, 67]), (45, [61, 64, 69])]):
    t0 = vb + c * 4 * B * 1.0
    d = 4 * B
    tp = tt(d + 0.3)
    x = sum(saw(nf(n) * (1 + dt), tp) for n in chord for dt in (-0.004, 0.004))
    x = lp(x, 2000) * np.minimum(1, tp / 0.05) * np.minimum(1, (d + 0.3 - tp) / 0.3) * 0.045
    add(mus, t0, x)
    for b in range(4):
        add(mus, t0 + b * B, K, 0.8)
        add(mus, t0 + b * B + B / 2, Hh, 0.15)
        if b % 2: add(mus, t0 + b * B, S, 0.3)
        tb = tt(B * 0.95)
        add(mus, t0 + b * B, lp(saw(nf(root - 12), tb), 800) * env(tb, 0.005, 0.25), 0.3)
    for q in range(16):
        n = chord[q % 3] + 12
        ta = tt(B / 4)
        add(mus, t0 + q * B / 4, lp(sq(nf(n), ta, 0.25), 4000) * env(ta, 0.003, 0.08), 0.06, 0.4 if q % 2 else -0.4)
# final hit at end
t = tt(2.5)
add(mus, vb + 16 * B, sum(saw(nf(n), t) for n in (50, 62, 66, 69)) * env(t, 0.005, 0.8) * 0.08)
add(mus, vb + 16 * B, K, 1.0)


# ------------------------------------------------ sfx
def noise(d): return rng.standard_normal(int(d * SR))


def boom(size=1.0, d=1.2):
    t = tt(d)
    n = lp(noise(d), 900 * size ** 0.3) * env(t, 0.002, 0.25 * size)
    n2 = bp(noise(d), 300, 3000) * env(t, 0.001, 0.06) * 0.6
    f = 35 + 90 * np.exp(-t * 12)
    th = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(t, 0.002, 0.2 * size)
    return (n * 1.4 + n2 + th * 1.2) * 0.8


def whoosh(d=0.45, f0=400, f1=2500):
    t = tt(d)
    n = noise(d)
    out = np.zeros_like(n)
    segs = 12
    for s in range(segs):
        a, b = s * len(n) // segs, (s + 1) * len(n) // segs
        f = f0 + (f1 - f0) * s / segs
        out[a:b] = bp(n, f * 0.7, f * 1.3)[a:b]
    return out * np.sin(np.pi * t / d) ** 2


def roar():
    t = tt(1.5)
    f = 140 - 60 * t / 1.5 + 8 * np.sin(2 * np.pi * 11 * t)
    x = lp(saw(1, np.cumsum(f) / SR) + 0.5 * saw(1, np.cumsum(f * 1.5) / SR), 1200)
    n = bp(noise(1.5), 200, 1500) * 0.6
    return (x + n) * np.minimum(1, t / 0.08) * np.exp(-t / 0.9) * 0.8


def hit(crit=False):
    t = tt(0.3)
    x = bp(noise(0.3), 800, 5000) * env(t, 0.001, 0.03) + np.sin(2 * np.pi * np.cumsum(120 + 200 * np.exp(-t * 40)) / SR) * env(t, 0.001, 0.07)
    if crit:
        x = x * 1.3 + np.sin(2 * np.pi * 2093 * t) * env(t, 0.002, 0.15) * 0.4 + np.sin(2 * np.pi * 3136 * t) * env(t, 0.002, 0.12) * 0.3
    return x


def hurt():
    t = tt(0.18)
    f = 420 - 250 * t / 0.18
    return lp(sq(1, np.cumsum(f) / SR), 2500) * env(t, 0.003, 0.08) * 0.5


def chime(notes, step=0.07, d=0.6):
    out = np.zeros(int((step * len(notes) + d) * SR))
    for i, n in enumerate(notes):
        t = tt(d); x = np.sin(2 * np.pi * nf(n) * t) * env(t, 0.002, d / 3) + 0.3 * np.sin(2 * np.pi * nf(n) * 2 * t) * env(t, 0.002, d / 5)
        a = int(i * step * SR); out[a:a + len(x)] += x
    return out


def gulp():
    t = tt(0.16); f = 160 + 120 * np.sin(np.pi * t / 0.16)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.16) * 0.7 + lp(noise(0.16), 600) * 0.2 * np.sin(np.pi * t / 0.16)


def crunch():
    t = tt(0.12); return bp(noise(0.12), 1500, 6000) * env(t, 0.001, 0.03) * 0.7


add(sfx, 0.05, roar(), 0.9)
add(sfx, 0.05, boom(1.5, 1.5), 0.5)
for n, (t0, (hx, hy), tx) in enumerate(SKULL_SHOTS):
    pan = (tx - 540) / 600
    add(sfx, t0 - 0.05, whoosh(0.5, 300, 1500), 0.35, pan)
    add(sfx, t0 + 0.45, boom(1.0), 0.75, pan)
add(sfx, 4.25, hurt(), 0.7); add(sfx, 4.72, hurt(), 0.6)
for k in np.arange(4.9, 7.5, 0.8):
    add(sfx, k, hurt(), 0.35)
for g in (7.65, 7.9, 8.15):
    add(sfx, g, gulp(), 0.6)
add(sfx, 8.3, chime([62, 66, 69, 74], 0.06), 0.35)
for i, h in enumerate(HITS1):
    add(sfx, h - 0.15, whoosh(0.18, 900, 3000), 0.25)
    add(sfx, h, hit(i == 3), 0.8 if i != 3 else 1.0, 0.2)
# armor shimmer
t = tt(1.0)
sh = sum(np.sin(2 * np.pi * (600 + 900 * t + 30 * k) * t) for k in range(4)) * np.sin(np.pi * t) ** 2 * 0.15
add(sfx, 12.95, sh, 1.0)
# bow
add(sfx, 14.88, whoosh(0.2, 1500, 4000), 0.25)
t = tt(0.25); add(sfx, 14.88, np.sin(2 * np.pi * 110 * t) * env(t, 0.002, 0.06) * 0.6)
t = tt(0.4); add(sfx, 15.08, (np.sin(2 * np.pi * 2600 * t) + np.sin(2 * np.pi * 3900 * t)) * env(t, 0.001, 0.08) * 0.35, 1.0, 0.3)
# charge + huge explosion
t = tt(0.65)
add(sfx, 15.8, bp(noise(0.65), 300, 2500) * (t / 0.65) ** 2 * 0.6 + np.sin(2 * np.pi * np.cumsum(100 + 500 * t) / SR) * (t / 0.65) ** 2 * 0.3)
add(sfx, 16.4, boom(2.2, 2.0), 1.0)
add(sfx, 16.45, hurt(), 0.8)
# heartbeat
for hb in (16.9, 17.6, 18.3, 19.0):
    for o, g in ((0, 1), (0.18, 0.7)):
        t = tt(0.2); add(sfx, hb + o, lp(np.sin(2 * np.pi * 55 * t) * env(t, 0.005, 0.05), 200) * g, 0.9)
for c in (18.35, 18.6, 18.85, 19.1):
    add(sfx, c, crunch(), 0.6)
add(sfx, 19.2, chime([69, 74, 78, 81], 0.05), 0.35)
for i, h in enumerate(HITS2):
    add(sfx, h - 0.15, whoosh(0.18, 900, 3000), 0.25)
    add(sfx, h, hit(), 0.8, 0.2)
# slow-mo
add(sfx, 22.8, lp(whoosh(1.4, 150, 600), 800), 0.7)
add(sfx, FINAL, hit(True), 1.0)
add(sfx, FINAL, boom(1.6, 1.5), 0.6)
# death whine
d = 26.0 - (FINAL + 0.3)
t = tt(d)
add(sfx, FINAL + 0.3, saw(1, np.cumsum(200 + 900 * (t / d) ** 2 + 20 * np.sin(2 * np.pi * 15 * t)) / SR) * 0.12 * (t / d) + bp(noise(d), 500, 4000) * 0.2 * (t / d) ** 2)
add(sfx, 26.0, boom(3.0, 3.0), 1.1)
# star reveal
add(sfx, 26.55, chime([74, 78, 81, 86, 90, 93], 0.06, 1.2), 0.35)
t = tt(2.0)
add(sfx, 26.55, sum(np.sin(2 * np.pi * f * t) for f in (1760, 2217, 2637)) * env(t, 0.3, 0.8) * 0.05)
# kill pop + subscribe pop
add(sfx, FINAL + 2.3, chime([79, 86], 0.05, 0.3), 0.25)
t = tt(0.12); pop = np.sin(2 * np.pi * np.cumsum(500 + 900 * t / 0.12) / SR) * env(t, 0.002, 0.04)
add(sfx, 31.5, whoosh(0.25, 600, 2500), 0.3)
add(sfx, 31.85, pop, 0.5)

mix = mus * 0.55 + sfx * 0.8
# glue: soft clip + normalize
mix = np.tanh(mix * 1.3) / np.tanh(1.3)
mix = mix / np.max(np.abs(mix)) * 0.95
fade = int(0.4 * SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
pcm = (mix * 32767).astype(np.int16)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
