"""全片声音，48 kHz 立体声，全部合成，没有一个采样。时间来自各幕脚本写出的 events_*.json。
v2：时间线多了开场（7.3 s）和尺度阶梯（场景时间 58.4–71.2），旧幕的时间经 TM() 平移。
用法： python score2.py  → out/score2.wav"""
import json, math, os
import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")
SR = 48000
DUR = 107.7
PRO = 7.3                       # 开场长度；第一幕从它的 0.5 s 处接入
OFF1 = PRO - 0.5                # 第一～三幕（含阶梯）的平移
OFF2 = OFF1 + (71.2 - 62.0)     # 第四幕以后的平移


def M(t):
    return t + (OFF1 if t < 62.0 else OFF2)


TM = M
N = int(SR * DUR)
rng = np.random.default_rng(1954)


def ev(name):
    p = os.path.join(OUT, f"events_{name}.json")
    return json.load(open(p)) if os.path.exists(p) else []


E1, E2, E34, E5, EC = ev("a1"), ev("a2"), ev("a34"), ev("a5"), ev("coda2")
EP, EL = ev("pro"), ev("lad")
foley = np.zeros((N, 2))
music = np.zeros((N, 2))
dry = np.zeros((N, 2))          # 不进混响的（近、干）


def place(bus, sig, t, gain=1.0, pan=0.0):
    i = int(TM(t) * SR)
    if i >= N or i + len(sig) <= 0:
        return
    if i < 0:
        sig = sig[-i:]; i = 0
    sig = sig[: N - i]
    a = (pan + 1) * math.pi / 4
    bus[i:i + len(sig), 0] += sig * gain * math.cos(a)
    bus[i:i + len(sig), 1] += sig * gain * math.sin(a)


def noise(n):
    return rng.standard_normal(n)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, min(hi, SR / 2 - 100)], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype="low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype="high", fs=SR, output="sos"), x)


def tt(d):
    return np.arange(int(d * SR)) / SR


def fade(x, a=0.003, r=0.01):
    n = len(x)
    na, nr = min(int(a * SR), n // 2), min(int(r * SR), n // 2)
    e = np.ones(n)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return x * e


def modal(freqs, taus, amps, d):
    t = tt(d)
    y = np.zeros_like(t)
    for f, tau, a in zip(freqs, taus, amps):
        y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / tau)
    return y


# ------------------------------------------------------------------ voices
def pencil(d, bright=1.0):
    n = int(d * SR)
    x = bp(noise(n), 1800, 7500 * bright)
    t = np.arange(n) / SR
    am = 0.55 + 0.45 * np.abs(np.sin(2 * np.pi * (9 + 6 * rng.random()) * t + rng.random() * 6))
    grain = 0.6 + 0.4 * lp(np.abs(noise(n)), 120) * 6
    return fade(x * am * grain, 0.02, 0.04)


def thud(f0=95, f1=42, d=0.45, click=0.5):
    t = tt(d)
    ph = 2 * np.pi * (f1 * t + (f0 - f1) * 0.07 * (1 - np.exp(-t / 0.07)))
    y = np.sin(ph) * np.exp(-t / 0.12)
    y += click * bp(noise(len(t)), 300, 2500) * np.exp(-t / 0.012)
    return y


def clink(size_mm, mat):
    """零件落位：大件闷而低，小件脆而高；皮革是闷的。"""
    s = max(0.6, min(size_mm, 150))
    base = 9000 / (s ** 0.62)                     # 150 mm → ~400 Hz；2 mm → ~5.8 kHz
    dull = "vulcanite" in mat.lower() or "leatherette" in mat.lower()
    k = [1.0, 2.32, 3.9, 5.43, 7.1]
    fr = [base * x * rng.uniform(0.97, 1.03) for x in k]
    fr = [f for f in fr if f < 15000]
    d = 0.035 + 0.012 * s ** 0.5
    taus = [(0.004 if dull else 0.012 + 0.0022 * s ** 0.75) / (1 + 0.5 * i) for i in range(len(fr))]
    amps = [1 / (1 + i) for i in range(len(fr))]
    y = modal(fr, taus, amps, d + 0.15)
    y += (1.4 if dull else 0.5) * bp(noise(len(y)), 400, 5000 if dull else 9000) * np.exp(-tt(d + 0.15) / 0.004)
    if s > 60:
        y += 1.5 * thud(120, 60, d + 0.15, 0.2)[: len(y)]
    return y


def tok(f=950, d=0.03):
    t = tt(d)
    return (np.sin(2 * np.pi * f * t) * 0.6 + bp(noise(len(t)), 1500, 6000) * 0.5) * np.exp(-t / 0.006)


def shutter():
    """布帘快门：轻的“嚓——嗒”。"""
    d = 0.16
    t = tt(d)
    y = np.zeros_like(t)
    b1 = bp(noise(len(t)), 1400, 7000) * np.exp(-t / 0.009)
    y += b1
    i2 = int(0.031 * SR)
    b2 = bp(noise(len(t)), 900, 4500) * np.exp(-t / 0.014) * 0.7
    y[i2:] += b2[: len(t) - i2]
    y += 0.8 * np.sin(2 * np.pi * 210 * t) * np.exp(-t / 0.018)
    y[i2:] += 0.5 * (np.sin(2 * np.pi * 150 * t) * np.exp(-t / 0.025))[: len(t) - i2]
    return y


def key_clack():
    t = tt(0.09)
    return bp(noise(len(t)), 700, 5000) * np.exp(-t / 0.006) + 0.7 * np.sin(2 * np.pi * rng.uniform(160, 200) * t) * np.exp(-t / 0.02)


def whoosh(d, f0, f1, q=3.0):
    n = int(d * SR)
    x = noise(n)
    out = np.zeros(n)
    hop = 256
    zi = None
    for i in range(0, n, hop):
        k = i / n
        f = f0 * (f1 / f0) ** k
        sos = signal.butter(2, [f / (1 + 0.5 / q), min(f * (1 + 0.5 / q), SR / 2 - 200)], btype="band", fs=SR, output="sos")
        if zi is None:
            zi = signal.sosfilt_zi(sos) * 0
        out[i:i + hop], zi = signal.sosfilt(sos, x[i:i + hop], zi=zi)
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    return out * env


def piano(f, d=4.0, vel=1.0, bright=1.0):
    t = tt(d)
    y = np.zeros_like(t)
    B = 0.0004
    for k in range(1, 14):
        fk = f * k * math.sqrt(1 + B * k * k)
        if fk > 12000:
            break
        a = vel / (k ** (1.25 / bright))
        tau = 2.6 / (1 + 0.35 * k) * (220 / max(f, 60)) ** 0.3
        y += a * (np.sin(2 * np.pi * fk * t) + np.sin(2 * np.pi * fk * 1.0012 * t + 1.1)) * 0.5 * np.exp(-t / tau)
    y *= 1 - np.exp(-t / 0.004)
    y += 0.08 * vel * bp(noise(len(t)), 800, 4000) * np.exp(-t / 0.01)
    return y


def pad(freqs, d, a=1.5, r=2.5, bright=3, trem=0.0):
    t = tt(d)
    y = np.zeros((len(t), 2))
    for f in freqs:
        for det, pan in ((-0.0025, -0.6), (0.0, 0.0), (0.0031, 0.6)):
            v = np.zeros_like(t)
            for k in range(1, bright + 1):
                v += np.sin(2 * np.pi * f * (1 + det) * k * t + rng.random() * 6.28) / k ** 1.7
            ang = (pan + 1) * math.pi / 4
            y[:, 0] += v * math.cos(ang)
            y[:, 1] += v * math.sin(ang)
    env = np.minimum(t / a, 1.0) ** 1.5 * np.minimum((d - t) / r, 1.0).clip(0) ** 1.5
    if trem:
        env *= 1 + 0.12 * np.sin(2 * np.pi * trem * t)
    return y * env[:, None] / (3 * len(freqs))


def add_st(bus, st, t, gain=1.0):
    i = int(TM(t) * SR)
    st = st[: N - i]
    bus[i:i + len(st)] += st * gain


def ping(f, d=0.5, tau=0.09):
    t = tt(d)
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t / tau) * (1 - np.exp(-t / 0.002))


D2, A2, D3, E3, FS3, A3, B3, D4, E4, FS4, A4, B4, D5 = 73.42, 110.0, 146.83, 164.81, 185.0, 220.0, 246.94, 293.66, 329.63, 369.99, 440.0, 493.88, 587.33
PENTA = [D4, E4, FS4, A4, B4, D5, 659.25, 739.99, 880.0, 987.77, 1174.66]

# ================================================================== ACT 1
# 房间底噪（很轻），从头铺到 24 s
room = lp(noise(N), 500) * 0.004
dry += np.stack([room, np.roll(room, 911)], 1)

# ================================================================== PROLOGUE（v2）：只有铅笔
TM = lambda t: t
for e in EP:
    k, t = e["kind"], e["t"]
    if k == "pencil":
        place(dry, pencil(e["dur"], 1.05 if not e.get("long") else 0.9), t, 0.075 if e.get("long") else 0.085, rng.uniform(-0.25, 0.25))
    elif k == "type":
        place(dry, tok(rng.uniform(820, 1050)), t, 0.035, rng.uniform(-0.2, 0.2))
TM = M
lands = [e for e in E1 if e["kind"] == "land"]
for e in E1:
    k, t = e["kind"], e["t"]
    if k == "pencil":
        place(dry, pencil(e["dur"], 1.0 if not e.get("long") else 0.9), t, 0.06 if e.get("long") else 0.04, rng.uniform(-0.5, 0.5))
    elif k == "pencil_flurry":
        n = e["n"]
        for i in range(0, n, 3):
            kk = (i / (n - 1)) ** 0.62
            place(dry, pencil(rng.uniform(0.06, 0.16), rng.uniform(0.8, 1.2)), t + e["dur"] * kk, 0.026, rng.uniform(-0.8, 0.8))
    elif k == "stamp":
        place(foley, thud(110, 48, 0.5, 0.8), t, 0.7)
        place(dry, bp(noise(int(0.05 * SR)), 500, 5000) * np.exp(-tt(0.05) / 0.008), t, 0.5)
    elif k == "land":
        g = 0.05 + 0.5 * min(e["size"], 150) / 150
        place(foley, clink(e["size"], e["mat"]), t, g * 0.62, max(-0.8, min(0.8, e["x"] * 9)))
    elif k == "type":
        place(dry, tok(rng.uniform(820, 1050)), t, 0.035, rng.uniform(-0.2, 0.2))
    elif k == "shutter":
        place(dry, shutter(), t, 0.6)
        place(foley, shutter(), t, 0.35)
    elif k == "sweep":
        place(music, whoosh(e["dur"], 2500, 7000, 5) * 0.5, t, 0.10, -0.3)
        add_st(music, pad([D5 * 2, A4 * 2, FS4 * 4], e["dur"] + 1.5, 1.6, 2.0, 2), t, 0.05)
    elif k == "push":
        place(foley, whoosh(e["dur"], 90, 420, 2) * np.linspace(0.2, 1, int(e["dur"] * SR)) ** 2, t, 0.5)
# 相机装完的那一刻起：一个很轻的 D 持续音
add_st(music, pad([D2, A2, D3, E3], 12.5, 4.0, 2.5, 4), 11.8, 0.20)
for t, f, v in ((14.05, D3, 0.5), (14.05, A3, 0.35), (16.9, E4, 0.22), (19.8, FS3, 0.4), (19.8, D4, 0.25)):
    place(music, piano(f, 5.0, v), t, 0.5, rng.uniform(-0.3, 0.3))
place(foley, thud(60, 30, 1.2, 0.0) * 1.2, 23.95, 0.9)          # 入黑

# ================================================================== ACT 2
for e in E2:
    k, t = e["kind"], e["t"]
    if k == "ink_drop":
        place(foley, ping(310, 0.5, 0.05) + 0.3 * ping(620, 0.5, 0.03), t, 0.35)
    elif k == "ink_grow":
        d = e["dur"]
        x = bp(noise(int(d * SR)), 500, 3800) * (0.3 + 0.7 * lp(np.abs(noise(int(d * SR))), 30) * 14)
        place(dry, fade(x * np.linspace(0.4, 1, len(x)), 0.4, 0.6), t, 0.035, -0.1)
        for i in range(46):                                    # 一路往外分叉：零星的拨弦泛音
            tk = t + d * (i / 46) ** 0.8
            place(music, ping(rng.choice(PENTA[:7]) * rng.choice([0.5, 1]), 0.9, 0.16), tk, 0.05, rng.uniform(-0.6, 0.6))
    elif k == "pop":
        place(foley, whoosh(0.32, 500, 2600, 1.2), t, 0.5)
        place(foley, thud(140, 70, 0.3, 0.3), t + 0.22, 0.25)
    elif k == "pop_wave":
        times = e["times"]
        d = e["dur"]
        n = e["n"]
        # 立起的数量按指数涨：先一下一下，后来连成一片翻书声
        for tk in times:
            place(foley, whoosh(0.16, 700, 3200, 1.2), tk, 0.16, rng.uniform(-0.8, 0.8))
        x = bp(noise(int(d * SR)), 900, 6000)
        env = np.exp(np.linspace(-5.5, 0, len(x))) * np.minimum(1.0, (len(x) - np.arange(len(x))) / (0.25 * SR))
        fl = 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * np.cumsum(np.linspace(6, 40, len(x))) / SR))
        place(foley, x * env * fl, t, 0.55)
    elif k == "type":
        place(dry, tok(rng.uniform(700, 900)), t, 0.03, rng.uniform(-0.2, 0.2))
    elif k == "rise":
        place(music, whoosh(e["dur"] + 0.3, 600, 6000, 1.5), t, 0.22)
SYNC = next(e["t"] for e in E2 if e["kind"] == "sync")
# 神经元各自乱闪：随机的五声音阶小点，越来越密；SYNC 之后对齐成拍
t = 31.2
while t < SYNC + 0.4:
    dens = 3 + 16 * min(1, (t - 31.2) / 5.0)
    t += rng.exponential(1 / dens)
    place(music, ping(rng.choice(PENTA) * rng.choice([1, 1, 2]), 0.35, rng.uniform(0.03, 0.08)), t, 0.05 * min(1, (t - 31.0) / 2.5), rng.uniform(-0.9, 0.9))
beat = 60 / 96.0
t = SYNC + 0.3
i = 0
while t < 43.7:
    acc = 1.0 if i % 4 == 0 else 0.55
    for f in ((D4, FS4, A4, D5) if i % 8 < 4 else (B3, D4, FS4, B4)):
        place(music, ping(f, 0.5, 0.11), t, 0.07 * acc * min(1, (t - SYNC) / 1.2), rng.uniform(-0.5, 0.5))
    place(music, ping(D2 * 2, 0.6, 0.12), t, 0.16 * acc * min(1, (t - SYNC) / 1.2))
    t += beat / 2
    i += 1
add_st(music, pad([B3 / 2, FS3, B3, D4], 13.0, 4.0, 3.0, 3), 24.3, 0.14)
add_st(music, pad([D2, A2, FS3, A3, D4], 6.5, 2.5, 1.0, 4, trem=96 / 60.0), SYNC - 1.0, 0.26)
place(music, piano(B3 / 2, 6, 0.5), 26.3, 0.5)
place(music, piano(FS3, 6, 0.35), 27.9, 0.5, 0.2)
place(music, piano(D3, 6, 0.5), 36.4, 0.5, -0.2)
place(music, piano(D2, 7, 0.7), SYNC + 0.3, 0.6)

# ================================================================== ACT 3 + 4
H = 55.0
rings = None
for e in E34:
    k, t = e["kind"], e["t"]
    if k == "stamp":
        place(foley, thud(110, 48, 0.5, 0.8), t, 0.8)
    elif k == "typeline":
        n = max(1, e["n"])
        for i in range(n):
            place(dry, tok(rng.uniform(1900, 2500), 0.018), t + e["dur"] * i / n, 0.035, rng.uniform(-0.3, 0.3))
    elif k == "type":
        place(dry, tok(rng.uniform(700, 900)), t, 0.028, rng.uniform(-0.2, 0.2))
    elif k == "train":
        tk = t
        while tk < t + e["dur"]:
            place(foley, ping(rng.uniform(900, 5200), 0.05, 0.008), tk, 0.05, rng.uniform(-0.9, 0.9))
            tk += rng.uniform(0.012, 0.05)
        place(music, ping(D5, 1.6, 0.5) + ping(A4 * 2, 1.6, 0.4), t + e["dur"], 0.12)
    elif k == "plate":
        i = e["i"]
        place(foley, ping(H * (8 + i), 0.5, 0.10), t, 0.11, rng.uniform(-0.3, 0.3))
        place(foley, tok(1800 + 60 * i, 0.02), t, 0.06)
    elif k == "plate_rush":
        d, n = e["dur"], e["n"]
        kexp = math.log(150) / 7.3
        for j in range(n):
            i = 24 + j
            tk = 49.3 + math.log(1 + i) / kexp
            place(foley, ping(H * (8 + i * 0.5), 0.25, 0.05), tk, 0.05, rng.uniform(-0.5, 0.5))
    elif k == "forward" and False:
        d = e["dur"]
        tv = tt(d + 2.0)
        f = 110 * (2 ** (np.minimum(tv / d, 1.0) * 4))
        y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(tv / 0.3, 1) * np.exp(-np.maximum(tv - d, 0) / 0.5)
        place(music, y, t, 0.10)
        place(music, piano(D4, 5, 0.5) + piano(A4, 5, 0.4) + piano(E4 * 2, 5, 0.3), t + d, 0.45)
    elif k == "print":
        tv = tt(e["dur"])
        y = signal.square(2 * np.pi * 118 * tv) * 0.25 * bp(noise(len(tv)), 1500, 8000) + 0.2 * bp(noise(len(tv)), 3000, 9000)
        place(foley, fade(y, 0.01, 0.02), t, 0.45, 0.3)
    elif k == "tower_fast":
        d = e["dur"]
        for j in range(170):
            tk = t + d * (j / 170) ** 0.6
            place(foley, ping(H * (8 + j * 0.5), 0.2, 0.04), tk, 0.045, 0.3)
    elif k == "rings":
        rings = e
# 第三幕的底：低的 D，随塔长高一点点亮起来
add_st(music, pad([D2 / 2, D2, A2], 19.0, 5.0, 1.5, 5), 44.5, 0.22)
add_st(music, pad([D3, A3, E4], 10.0, 6.0, 1.0, 3), 52.0, 0.12)
place(music, piano(D2, 7, 0.6), 47.5, 0.55)
place(music, piano(A2, 7, 0.5), 52.0, 0.5, -0.2)
place(music, piano(D2 / 2 * 2, 7, 0.7) + piano(FS3, 7, 0.3), 55.4, 0.55, 0.2)
place(music, piano(D2, 6, 0.7), 62.9, 0.55)

# ---- 尺度阶梯（v2）：每过一个十进刻度，上行一个音；参照物先是铅笔声，再“立起来”
TM = lambda t: t + OFF1
SCALE = [D4, E4, FS4, A4, B4, D5]
LMN = {1.7: D3, 30.0: FS3, 632.0: A3, 8849.0: D2}
ti = 0
for e in EL:
    k, t = e["kind"], e["t"]
    if k == "swoop":
        place(foley, whoosh(e["dur"], 200, 1800, 1.5), t, 0.32)
    elif k == "label0":
        place(dry, tok(1200, 0.03), t, 0.06)
        place(music, ping(D5, 1.2, 0.3), t, 0.07)
    elif k == "page":
        place(dry, whoosh(0.07, 1500, 5000, 1.0), t, 0.22, 0.25)
        place(foley, tok(600, 0.02), t + 0.05, 0.05, 0.25)
    elif k == "tick":
        place(music, ping(SCALE[ti % len(SCALE)], 1.4, 0.35), t, 0.17, -0.2)
        place(dry, tok(1500, 0.02), t, 0.05, -0.2)
        ti += 1
    elif k == "lm_draw":
        place(dry, pencil(e["dur"], 1.1), t, 0.07, 0.4)
    elif k == "lm_pop":
        place(foley, whoosh(0.3, 500, 2600, 1.2), t, 0.5, 0.3)
        place(foley, thud(140, 70, 0.3, 0.3), t + 0.2, 0.3, 0.3)
        nf = LMN.get(e["h"], D3)
        place(music, piano(nf, 5, 0.55), t + 0.2, 0.5, 0.3)
        if e["h"] > 5000:
            place(music, piano(nf * 2, 6, 0.4) + piano(A2, 6, 0.4), t + 0.2, 0.5, 0.3)
    elif k == "zoom":
        d = e["dur"]
        n = int(d * SR)
        x = bp(noise(n), 900, 6000)
        env = np.linspace(0.12, 1, n) ** 1.5
        fl = 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * np.cumsum(np.linspace(5, 60, n)) / SR))
        place(foley, fade(x * env * fl, 0.3, 0.25), t, 0.16)                       # 纸一张张叠上去：越来越密
        tv = tt(d)
        ph = 2 * np.pi * np.cumsum(55 * 2 ** (tv / d * 3.0)) / SR
        y = (np.sin(ph) + 0.4 * np.sin(2 * ph)) * np.linspace(0.2, 1, len(tv)) ** 1.3
        place(music, fade(y, 0.5, 0.35), t, 0.085)                                  # 对数匀速往上的一个音
        add_st(music, pad([D2, A2, D3, FS3], d + 2.5, 2.5, 2.0, 4), t - 0.3, 0.26)
        add_st(music, pad([A3, D4, FS4, A4], d - 1.5, d - 2.0, 0.6, 3), t + 1.5, 0.15)
    elif k == "top":
        place(foley, thud(70, 30, 1.6, 0.3), t, 0.32)
        for f_, v_, p_ in ((D2, 0.9, 0.0), (A2, 0.6, -0.2), (D3, 0.5, 0.2), (FS3, 0.4, -0.3), (A3, 0.3, 0.3)):
            place(music, piano(f_, 8, v_), t, 0.27, p_)
        add_st(music, pad([D3, A3, D4, FS4], 4.2, 0.4, 2.2, 3), t, 0.15)
    elif k == "verdict":
        place(music, piano(D4, 5, 0.4) + piano(A4, 5, 0.3), t, 0.4)
TM = M

# 第四幕：每一代响一下。间隔按 Q 的等比缩短 → 一下一下 → 连成拍 → 连成一个往上冲的音 → 在奇点冲出听觉。
if rings:
    Q, D1, SING, T0 = rings["q"], rings["d1"], rings["sing"], rings["t"]
    g = 0
    while True:
        tg = T0 + D1 * (1 - Q ** g) / (1 - Q)
        gap = D1 * Q ** g
        if gap < 1 / 16000:
            break
        loud = min(1.0, 0.25 + g / 22)
        d = max(min(gap * 1.6, 0.4), 0.004)
        tv = tt(d)
        tau = max(min(gap * 0.45, 0.09), 0.0006)
        y = (np.sin(2 * np.pi * 620 * tv) + 0.5 * np.sin(2 * np.pi * 1240 * tv) + 0.4 * bp(noise(len(tv)), 1500, 7000)) * np.exp(-tv / tau)
        place(foley, y, tg, 0.22 * loud, 0.75 * math.sin(g * 2.4))
        place(dry, y, tg, 0.12 * loud, 0.75 * math.sin(g * 2.4))
        if g % 2 == 0 and gap > 0.02:
            place(music, ping(D3 * 2 ** (g / 12.0), 0.6, 0.12), tg, 0.10)
        g += 1
    print("ring clicks", g, "last gap", gap)
    # 垫在下面的滑音：瞬时频率 = 1 / 当前间隔（和点击同一个律），一直冲到听不见
    t0, t1 = T0, SING - 0.004
    tv = np.arange(int((t1 - t0) * SR)) / SR
    gap_t = D1 * (1 - tv * (1 - Q) / D1)                 # 连续化的“当前间隔”
    f = 1.0 / np.maximum(gap_t, 1 / 20000)
    ph = 2 * np.pi * np.cumsum(f) / SR
    gl = np.zeros_like(tv)
    for mult, a in ((1, 1.0), (2, 0.6), (4, 0.4), (8, 0.25), (16, 0.2), (32, 0.15)):
        fm = f * mult
        w = np.clip((fm - 30) / 60, 0, 1) * np.clip((15000 - fm) / 4000, 0, 1)
        gl += a * w * np.sin(ph * mult)
    env = np.clip(tv / (t1 - t0), 0, 1) ** 2.2
    add_st(music, np.stack([gl * env, np.roll(gl, 37) * env], 1), t0, 0.12)
    # 一层往上的和声，越来越响
    add_st(music, pad([D2, A2, D3, FS3, A3, E4], SING - T0, SING - T0 - 0.3, 0.02, 6), T0, 0.42)
    rumble = lp(noise(int((SING - T0) * SR)), 70) * np.linspace(0, 1, int((SING - T0) * SR)) ** 3
    place(foley, rumble, T0, 0.22)
    CUT = SING
else:
    CUT = 72.3

# ================================================================== ACT 5
for e in E5:
    k, t = e["kind"], e["t"]
    if k == "key":
        place(dry, key_clack(), t, 0.11, rng.uniform(-0.15, 0.15))
        place(foley, key_clack(), t, 0.05)
    elif k == "title":
        place(foley, thud(80, 32, 1.4, 0.6), t, 0.8)
        place(music, piano(D2 / 2 * 2, 9, 1.0) + piano(D2, 9, 0.6), t, 0.56)
        place(music, piano(A2, 9, 0.4), t + 0.02, 0.5, 0.3)
for e in EC:
    k, t = e["kind"], e["t"]
    if k == "type":
        place(dry, tok(rng.uniform(820, 1050)), t, 0.04, rng.uniform(-0.2, 0.2))
    elif k == "sign":
        place(dry, pencil(0.5, 1.0), t, 0.07, 0.3)
    elif k == "shutter":
        place(dry, shutter(), t, 0.7)
    elif k == "cut":
        place(music, piano(D3, 6, 0.35) + piano(A3, 6, 0.2), t + 1.75, 0.42)      # “下一张，谁来画？”

# ================================================================== reverb + mix
def ir(rt, bright=6000, pre=0.012):
    n = int(rt * 1.3 * SR)
    t = np.arange(n) / SR
    out = []
    for ch in range(2):
        x = rng.standard_normal(n) * np.exp(-6.9 * t / rt)
        x = lp(x, bright)
        x[: int(pre * SR)] *= 0.05
        out.append(x / np.sqrt(np.sum(x ** 2)))
    return np.stack(out, 1)


def reverb(bus, rt, bright, wet):
    I = ir(rt, bright)
    out = np.zeros_like(bus)
    for ch in range(2):
        out[:, ch] = hp(signal.fftconvolve(bus[:, ch], I[:, ch])[:N], 180)
    return bus + wet * out


mix = dry * 1.25 + reverb(foley, 0.9, 5000, 0.4) * 1.15 + reverb(music, 2.8, 4500, 0.55) * 0.8
# 奇点：一刀切到静。之后只留一根极轻、慢慢散掉的高音（白）。
ic = int(M(CUT) * SR)
i5 = int(M(75.6) * SR)
tail = mix[ic:i5].copy()
mix[ic:i5] = 0
tv = np.arange(i5 - ic) / SR
white = 0.006 * np.sin(2 * np.pi * 5200 * tv) * np.exp(-tv / 0.9)
mix[ic:i5, 0] += white
mix[ic:i5, 1] += white
# 第五幕之前的残响别漏过去
# 结尾：快门之后 0.5 s 内收干净
SH = M(next((e["t"] for e in EC if e["kind"] == "shutter"), 90.55))
ie = int((SH + 0.25) * SR)
mix[ie:] *= np.exp(-np.arange(N - ie) / (0.12 * SR))[:, None]
# 奇点前的爬升：整体再推一把
ramp = np.ones(N)
a, b = int(M(64.4) * SR), ic
ramp[a:b] = np.linspace(1.0, 1.5, b - a) ** 1.5
mix *= ramp[:, None]
peak = np.abs(mix).max()
mix = np.tanh(mix / peak * 2.2) / np.tanh(2.2) * 0.89
wavfile.write(os.path.join(OUT, "score2.wav"), SR, (mix * 32767).astype(np.int16))
print("score2.wav", round(peak, 3), "cut at", round(M(CUT), 3), "shutter", round(SH, 2))
for a, b, nm in ((0, 7.3, "pro"), (7.3, 20.8, "draw+land"), (20.8, 30.8, "hero"), (30.8, 50.8, "neuron"), (50.8, 65.2, "code+tower"), (65.2, 74.6, "ladder"), (74.6, 78.0, "top"), (78, 84, "rings1"), (84, 88.3, "rings2"), (88.4, 91, "white"), (91, 98.5, "quote"), (98.5, 107.7, "coda")):
    seg = mix[int(a * SR):int(b * SR)]
    print(f"{nm:8s} rms {20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9):6.1f} dB  peak {20 * np.log10(np.abs(seg).max() + 1e-9):6.1f}")
