"""Synthesized instruments and sound effects (original, royalty-free)."""
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
rng = np.random.default_rng(11)


def tt(d):
    return np.arange(int(d * SR)) / SR


def env_exp(d, tau):
    return np.exp(-tt(d) / tau)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def bp(x, f1, f2, order=2):
    return sosfilt(butter(order, [f1, f2], "band", fs=SR, output="sos"), x)


def noise(d):
    return rng.standard_normal(int(d * SR))


def add(buf, sig, t, gain=1.0):
    i = int(t * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    if i < 0:
        sig = sig[-i:]
        i = 0
        j = min(len(buf), len(sig))
    buf[i:j] += sig[: j - i] * gain


def saw(f, d, detune=0.0):
    ph = np.cumsum(np.full(int(d * SR), f * (1 + detune) / SR))
    return 2 * (ph % 1.0) - 1


# ---------------------------------------------------------------- instruments
def kick(level=1.0):
    t = tt(0.45)
    f = 45 + 110 * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / 0.16) * level + 0.3 * noise(0.45) * np.exp(-t / 0.004) * level


def boom(level=1.0, d=1.4):
    t = tt(d)
    f = 38 + 70 * np.exp(-t / 0.08)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t / 0.45)
    s += 0.25 * lp(noise(d), 300) * np.exp(-t / 0.08)
    return np.tanh(s * 1.6) * level


def clap():
    d = 0.2
    t = tt(d)
    n = bp(noise(d), 900, 4000)
    e = np.exp(-t / 0.05)
    for off in (0.0, 0.011, 0.022):
        e += 0.6 * np.exp(-np.clip(t - off, 0, None) / 0.006) * (t >= off)
    return n * e * 0.35


def hat(open_=False):
    d = 0.18 if open_ else 0.05
    return hp(noise(d), 7000) * env_exp(d, 0.05 if open_ else 0.012) * 0.25


def bass_note(f, d):
    s = saw(f, d) + 0.6 * saw(f, d, 0.004)
    s = lp(s, 380)
    t = tt(d)
    e = np.minimum(1, t / 0.005) * np.exp(-t / 0.22)
    return s * e * 0.5


def pluck(f, d=0.25):
    t = tt(d)
    s = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2 * f * t) + 0.15 * np.sin(2 * np.pi * 3 * f * t)
    return s * np.exp(-t / 0.09) * 0.18


def pad(freqs, d):
    s = np.zeros(int(d * SR))
    for f in freqs:
        for dt in (-0.006, 0.0, 0.007):
            s += saw(f, d, dt)
    s = lp(s, 900, 2) / (len(freqs) * 3)
    t = tt(d)
    e = np.minimum(1, t / 0.4) * np.minimum(1, (d - t) / 0.4)
    return s * e


# ---------------------------------------------------------------- sfx
def whoosh(d=0.45, f0=300, f1=4000, level=0.5, rev=False):
    n = noise(d)
    t = tt(d)
    out = np.zeros_like(n)
    seg = 512
    for i in range(0, len(n), seg):
        k = i / len(n)
        fc = f0 * (f1 / f0) ** k
        out[i : i + seg] = bp(n[max(0, i - 2048) : i + seg], fc * 0.6, min(fc * 1.6, SR / 2 - 100))[-len(n[i:i + seg]):]
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    if rev:
        e = (t / d) ** 2.5
    return out * e * level


def beep(f, d, level=0.25, square=False):
    t = tt(d)
    s = np.sign(np.sin(2 * np.pi * f * t)) if square else np.sin(2 * np.pi * f * t)
    e = np.minimum(1, t / 0.003) * np.minimum(1, (d - t) / 0.01)
    return lp(s, 6000) * e * level


def tick(level=0.35):
    return bp(noise(0.03), 2000, 7000) * env_exp(0.03, 0.004) * level


def clack(level=0.6):
    d = 0.12
    t = tt(d)
    s = bp(noise(d), 1500, 6000) * np.exp(-t / 0.012)
    s += 0.6 * np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.03)
    return s * level


def thunk(level=0.8):
    d = 0.35
    t = tt(d)
    f = 60 + 90 * np.exp(-t / 0.03)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.09)
    s += 0.5 * lp(noise(d), 1200) * np.exp(-t / 0.02)
    return np.tanh(s * 1.5) * level


def tape_rewind(d=1.35, level=0.32):
    t = tt(d)
    wob = 1 + 0.25 * np.sin(2 * np.pi * 7 * t)
    f = (900 + 1600 * (t / d)) * wob
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 + bp(noise(d), 1500, 6000) * 0.6
    e = np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.05)
    return s * e * level


def tape_stop(d=0.35, level=0.4):
    t = tt(d)
    f = 400 * (1 - t / d) ** 2 + 30
    s = saw(1, d) * 0
    s = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return lp(s, 1200) * (1 - t / d) * level


def ping(level=0.22):
    d = 0.5
    t = tt(d)
    s = np.sin(2 * np.pi * 1318.5 * t) * np.exp(-t / 0.12)
    s2 = np.sin(2 * np.pi * 1760 * t) * np.exp(-np.clip(t - 0.08, 0, None) / 0.15) * (t > 0.08)
    return (s + s2) * level


def ding(level=0.35):
    d = 1.2
    t = tt(d)
    s = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / tau) for f, a, tau in
            [(1567.98, 1.0, 0.5), (3135.96, 0.35, 0.25), (4703.9, 0.15, 0.12)])
    return s * level


def cash(level=0.4):
    d = 0.9
    t = tt(d)
    s = 0.5 * bp(noise(0.08), 2000, 8000) * np.exp(-tt(0.08) / 0.02)
    s = np.concatenate([s, np.zeros(len(t) - len(s))])
    bell = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / tau) for f, a, tau in
               [(2093, 1.0, 0.35), (2637, 0.7, 0.3), (4186, 0.3, 0.15)])
    bell = np.roll(bell, int(0.05 * SR)) * (t > 0.05)
    return (s + bell * 0.6) * level


def key_click(level=0.3):
    s = bp(noise(0.04), 2500, 9000) * env_exp(0.04, 0.006) * level
    s[: int(0.02 * SR)] += beep(220, 0.02, 0.05)
    return s


def pop(level=0.5):
    d = 0.12
    t = tt(d)
    f = 900 * np.exp(-t / 0.03) + 200
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.04) * level


def riser(d, level=0.35):
    t = tt(d)
    f = 200 * (8 ** (t / d))
    s = 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) + hp(noise(d), 2000) * 0.5
    return s * (t / d) ** 2 * level


def flatline(d=0.5, level=0.22):
    return beep(1000, d, level)



CHORDS = [(55.0, [220.0, 261.63, 329.63]), (43.65, [174.61, 220.0, 261.63]),
          (65.41, [196.0, 261.63, 329.63]), (49.0, [196.0, 246.94, 293.66])]
