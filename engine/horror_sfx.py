"""Horror sound design, 100% synthesized (no samples, no music tracks). Used by scenes of type "horror"."""
import numpy as np
from sfx import SR, tt, lp, hp, bp, noise, saw, boom

def _fade(x, a=.01, b=.05):
    n = len(x); e = np.minimum(1, np.arange(n) / (a * SR)) * np.minimum(1, (n - np.arange(n)) / (b * SR)); return x * e

def _wob(f, d, depth, rate, ph=0.0):
    t = tt(d); return np.sin(2 * np.pi * np.cumsum(f * (1 + depth * np.sin(2 * np.pi * rate * t + ph))) / SR)

def verb(x, d=1.6, mix=.35):
    n = int(d * SR); ir = np.random.default_rng(5).standard_normal(n) * np.exp(-np.arange(n) / (d * .28 * SR)); ir = lp(ir, 3800)
    m = len(x) + n; y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m); y *= np.abs(x).max() / (np.abs(y).max() + 1e-9)
    return np.concatenate([x * (1 - mix), np.zeros(n)]) + y * mix

def drone(d):
    """Low, slowly beating bed of dissonant tones + cold air. Not a melody."""
    s = sum(a * _wob(f, d, .006, r, r * 9) for f, a, r in ((41.2, 1, .07), (43.7, .8, .11), (58.3, .5, .09), (87.3, .25, .13), (123.5, .12, .17)))
    air = bp(noise(d), 180, 900) * (.5 + .5 * np.sin(2 * np.pi * .11 * tt(d))) * .5
    whine = (_wob(1245, d, .01, .23) + _wob(1318, d, .012, .19)) * .035 * (tt(d) / d) ** 1.5
    return _fade(s * .4 + air + whine, 1.0, .6)

def heartbeat(): 
    b = lambda g: g * np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-tt(.3) / .03)) / SR) * np.exp(-tt(.3) / .07)
    o = np.zeros(int(.6 * SR)); o[: int(.3 * SR)] += b(1); i = int(.24 * SR); o[i: i + int(.3 * SR)] += b(.7); return o * .9

def stinger(d=1.5):
    """Screeching string cluster."""
    t = tt(d); s = sum(saw(f, d, .0) * (1 + .4 * np.sin(2 * np.pi * 13 * t + f)) for f in (622, 659, 698, 932, 988, 1397))
    s = bp(s, 500, 5200) * np.exp(-t / .45) / 5; return verb(_fade(s, .004, .2), 1.3, .4) * .9

def sub(): return boom(1.1, 1.8)

def reverse(d=1.1):
    x = verb(hp(noise(.25), 900) * np.exp(-tt(.25) / .05), d, .9)[::-1][-int(d * SR):]; return _fade(x, .02, .01) * .8

def creak(d=1.0):
    t = tt(d); f = 160 + 130 * np.sin(2 * np.pi * .9 * t) ** 2 + 60 * t; ph = np.cumsum(f * .22) / SR
    p = (np.diff(np.floor(ph), prepend=0) > 0).astype(float); s = np.convolve(p, np.exp(-tt(.02) / .003) * np.sin(2 * np.pi * 640 * tt(.02)), "same")
    return verb(_fade(bp(s, 250, 3200), .05, .2), 1.0, .4) * 1.1

def whisper(d=1.2):
    t = tt(d); e = np.clip(np.sin(2 * np.pi * 3.7 * t) * np.sin(2 * np.pi * 1.3 * t + 1), 0, 1); return verb(_fade(bp(noise(d), 1800, 6500) * e, .1, .3), 1.2, .55) * .8

def static(d=.6): return _fade(bp(noise(d), 700, 8000) * (.7 + .3 * np.sign(np.sin(2 * np.pi * 50 * tt(d)))), .003, .05) * .35

def thunder(d=2.4): return _fade(lp(noise(d), 160) * (np.exp(-tt(d) / .8) * (1 + .6 * np.sin(2 * np.pi * 5 * tt(d)))), .01, .5) * 3

def rain(d): return _fade(bp(noise(d), 1200, 7000), .2, .2) * .12

def slam(): 
    d = 1.0; t = tt(d); s = np.tanh(3 * (np.sin(2 * np.pi * 62 * t) * np.exp(-t / .1) + lp(noise(d), 900) * np.exp(-t / .04))); return verb(s, 1.3, .35)

def clank():
    d = 1.1; t = tt(d); s = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / q) for f, a, q in ((311, 1, .3), (587, .8, .22), (1109, .6, .16), (1873, .5, .1), (2917, .3, .06)))
    return verb(_fade(s * .4 + hp(noise(d), 2000) * np.exp(-t / .012) * .5, .001, .1), 1.4, .35)

def scrape(d=1.0):
    t = tt(d); s = bp(noise(d), 1500, 5200) * (.5 + .5 * np.sin(2 * np.pi * (24 + 30 * t) * t)); return verb(_fade(s + .3 * _wob(2100, d, .05, 9), .1, .2), 1, .3) * .45

def ticks(d=1.0):
    o = np.zeros(int(d * SR))
    for i in range(int(d * 6)):
        j = int(i / 6 * SR); x = bp(noise(.03), 2200, 6000) * np.exp(-tt(.03) / .004); e = min(len(o), j + len(x)); o[j:e] += x[: e - j]
    return o * .8

def typing(d=.8):
    r = np.random.default_rng(2); o = np.zeros(int(d * SR) + SR // 10); t = 0.0
    while t < d:
        x = bp(noise(.04), 1400, 7000) * np.exp(-tt(.04) / .006); j = int(t * SR); o[j: j + len(x)] += x; t += r.uniform(.05, .1)
    return o * .6

def shutter():
    x = np.zeros(int(.2 * SR))
    for j, g in ((0, 1), (int(.06 * SR), .7)):
        y = hp(noise(.05), 1800) * np.exp(-tt(.05) / .007) * g; x[j: j + len(y)] += y
    return x * .7

def whip(): 
    d = .28; t = tt(d); return bp(noise(d), 500, 4500) * np.sin(np.pi * t / d) ** 3 * .5

def crowd(d=1.4):
    """Distant studio applause through an old TV."""
    s = np.zeros(int(d * SR)); r = np.random.default_rng(3)
    for _ in range(int(90 * d)):
        j = int(r.uniform(0, d - .04) * SR); s[j: j + int(.03 * SR)] += bp(noise(.03), 900, 2600) * np.exp(-tt(.03) / .006) * r.uniform(.3, 1)
    return _fade(bp(s, 500, 2600), .2, .4) * .5

def flat(d=1.2): return _fade(np.sin(2 * np.pi * 940 * tt(d)), .01, .2) * .22

def breath(d=1.1): return verb(bp(noise(d), 350, 1900) * np.sin(np.pi * tt(d) / d) ** 2, .8, .3) * .6

DEFAULT = {"tv": ["static"], "stage": ["whip"], "wall": ["heartbeat"], "street": ["thunder"], "corridor": ["whisper"], "eyes": ["stinger"], "smile": ["scrape"], "door": ["creak"],
           "words": ["sub"], "board": ["shutter"], "photos": ["shutter"], "file": ["typing"], "bars": ["clank"], "clock": ["ticks"], "heart": ["heartbeat"], "year": ["reverse"], "locker": ["scrape"], "figure": ["breath"]}

def build(spec, tl, n):
    """Returns (bed, fx): a drone that tightens towards the `drop` scene + a sound on every single shot."""
    import horror
    bed, fx = np.zeros(n), np.zeros(n)
    def add(b, s, t, g=1.0):
        i = int(t * SR)
        if i < 0: s, i = s[-i:], 0
        j = min(n, i + len(s))
        if j > i: b[i:j] += s[: j - i] * g
    T = n / SR; sc = spec["scenes"]; L = tl["lines"]
    drop = next((L[i]["t0"] for i, s in enumerate(sc) if s.get("drop")), T * .6)
    add(bed, drone(T), 0)
    t = .4
    while t < T - .6:  # the heart speeds up until the reveal, then slows
        near = np.clip(1 - abs(drop - t) / 14, 0, 1); add(bed, heartbeat(), t, .25 + .6 * near); t += 1.5 - .75 * near
    for i, s in enumerate(sc):
        t0 = L[i]["t0"]; t1 = L[i + 1]["t0"] if i + 1 < len(sc) else T
        if s.get("drop"):
            a, b = int(max(0, t0 - .5) * SR), int(t0 * SR); bed[a:b] *= np.linspace(1, 0, b - a); add(fx, reverse(), t0 - 1.1, .9); add(fx, stinger(), t0, 1); add(fx, sub(), t0, 1)
        if s["type"] != "horror": continue
        ws = [{"w": w["w"], "t0": w["t0"] - t0} for w in L[i]["words"]]; ts = horror.shot_times(s, ws, t1 - t0)
        for q, p in enumerate(s["shots"]):
            if i or q: add(fx, whip(), t0 + ts[q] - .1, .55)
            for name in p.get("fx", DEFAULT.get(p["set"], [])): add(fx, globals()[name](), t0 + ts[q], .7)
            if p["set"] == "street": add(fx, rain(ts[q + 1] - ts[q] + .2), t0 + ts[q], 1)
    return bed, fx
