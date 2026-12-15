"""MONIK ACADEMY / Core Confidence short-video engine.

    python3 engine.py make specs/<name>.json        # voice -> render -> sound -> out/<name>.mp4

A spec is JSON: {"name", "brand": "monik"|"core", "voice", "speed", "scenes": [...], ...}
Scene types: title, chat, split, counter, list, orders, icon, height, cta.  See RUNBOOK.md.
"""
import json, math, os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
MODEL_DIR = os.environ.get("KOKORO_DIR", os.path.join(HERE, "models"))

# ------------------------------------------------------------------ voice
def _trim(x, sr, thr_db=-40, pad=0.02):
    win = int(sr * 0.01)
    e = np.convolve(np.abs(x), np.ones(win) / win, mode="same")
    thr = 10 ** (thr_db / 20) * max(e.max(), 1e-9)
    idx = np.where(e > thr)[0]
    return x[max(idx[0] - int(pad * sr), 0): min(idx[-1] + int(pad * sr), len(x))]


def _pauses(x, sr, min_len=0.04):
    hop = int(sr * 0.005)
    n = len(x) // hop
    e = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1))
    e = np.convolve(e, np.ones(4) / 4, mode="same")
    q = e < 0.06 * e.max()
    runs, s = [], None
    for i, v in enumerate(q):
        if v and s is None:
            s = i
        elif not v and s is not None:
            runs.append((s * hop / sr, i * hop / sr))
            s = None
    d = len(x) / sr
    return [(a, b) for a, b in runs if b - a >= min_len and a > 0.06 and b < d - 0.06]


def _word_times(show, say, x, sr):
    words = show.split()
    spoken = say.split() if len(say.split()) == len(words) else words
    dur = len(x) / sr
    wts = np.array([len(re.sub(r"[^A-Za-z0-9]", "", s)) + 1.5 for s in spoken], float)
    bounds = [i for i, s in enumerate(spoken[:-1]) if re.search(r"[.,?:!]$", s)]
    ps = _pauses(x, sr)
    cum = np.concatenate([[0], np.cumsum(wts)]) / wts.sum()
    used, matched, last = set(), [], 0.0
    for b in bounds:
        g = cum[b + 1] * dur
        c = [(abs((p[0] + p[1]) / 2 - g), k) for k, p in enumerate(ps) if k not in used and p[0] > last]
        if c:
            dist, k = min(c)
            if dist < 0.4:
                used.add(k)
                matched.append((b, ps[k]))
                last = ps[k][1]
    segs, a, t0 = [], 0, 0.0
    for b, (p0, p1) in matched:
        segs.append((a, b, t0, p0))
        a, t0 = b + 1, p1
    segs.append((a, len(words) - 1, t0, dur))
    out = []
    for a, b, s0, s1 in segs:
        w = wts[a: b + 1]
        e = s0 + np.concatenate([[0], np.cumsum(w)]) / w.sum() * (s1 - s0)
        for i, (e0, e1) in zip(range(a, b + 1), zip(e[:-1], e[1:])):
            out.append({"w": words[i], "t0": float(e0), "t1": float(e1)})
    return out


def _pitch(x, sr, f):
    """Lower (f<1) or raise the voice pitch without changing its speed (ffmpeg asetrate + atempo)."""
    if abs(f - 1.0) < 1e-3:
        return x
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-",
                        "-af", f"asetrate={sr * f:.0f},aresample={sr},atempo={1 / f:.5f}", "-f", "f32le", "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def _fluent_text(s):
    """Text the Kokoro voice reads naturally (MONIK, 2026-12-14): no symbols or internet shorthand it
    misreads ('POV' -> 'pahv', '#1' -> 'hash one'), no pronunciation commas, one spelling of ecommerce."""
    rep = [(r"\bPOV\b:?\s*", "Picture this: "), (r"#\s?(\d)", r"number \1"), (r"&", " and "), (r"%", " percent"),
           (r"(?i)\be-commerce\b", "ecommerce"), (r"\bMONIK\b", "Monik"), (r"Comment,\s*ecommerce,\s*for", "Comment ecommerce for"),
           (r"\b(\d{1,2})\s?am\b", r"\1 in the morning"), (r"\b(\d{1,2})\s?pm\b", r"\1 at night"), (r"\s{2,}", " ")]
    for a, b in rep:
        s = re.sub(a, b, s)
    return s.strip()


def prep(spec, outdir):
    import soundfile as sf
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(MODEL_DIR, "kokoro-v1.0.onnx"), os.path.join(MODEL_DIR, "voices-v1.0.bin"))
    voice, speed = "am_michael", 1.25  # owner request 2026-12-10: normal voice, a bit faster
    # MONIK (owner request 2026-12-14, "weird and unclear stuff sometimes"): fluent, natural delivery.
    # The whole scene is voiced in ONE pass so the sentences flow with natural intonation and stress
    # (sentence-by-sentence synthesis made every fragment sound like a separate announcement), at a
    # calmer 1.15 speed, and the text is cleaned of things the voice misreads (POV, #, &, commas hacks).
    fluent = spec.get("brand") == "monik" or spec.get("tts") == "scene"
    if fluent:
        speed = spec.get("tts_speed", 1.15)
    pitch = 1.0
    if spec.get("brand") == "horror":  # YouTube true-crime channel (owner request 2026-12-15): slower, darker narrator
        speed, pitch = spec.get("tts_speed", 1.08), spec.get("tts_pitch", 0.93)
    sr, t, track, scenes = 24000, 0.0, [], []
    split = lambda txt: [p for p in re.split(r"(?<=[.!?])\s+", txt.strip()) if p]
    for i, sc in enumerate(spec["scenes"]):
        show = sc.get("show", sc["say"])
        say = sc.get("say_tts", sc["say"])
        if fluent:
            say = _fluent_text(say)
            s_say, s_show = [say], [show]
        else:
            # each sentence is voiced on its own, with a short breath between, so sentences never run together
            s_say, s_show = split(say), split(show)
        if len(s_say) != len(s_show):
            s_say, s_show = [say], [show]
        pieces, ws, off = [], [], 0.0
        for j, (ps, pw) in enumerate(zip(s_say, s_show)):
            x, sr = k.create(ps, voice=voice, speed=speed, lang="en-us")
            x = _trim(np.asarray(x, np.float32), sr)
            x = _pitch(x, sr, pitch)  # 1.0 = normal pitch (owner request 2026-12-10); lower only for horror
            for w in _word_times(pw, ps, x, sr):
                w["t0"] += off
                w["t1"] += off
                ws.append(w)
            pieces.append(x)
            off += len(x) / sr
            if j < len(s_say) - 1:
                gap = 0.3 if ps.endswith("?") else 0.22
                pieces.append(np.zeros(int(gap * sr), np.float32))
                off += gap
        x = np.concatenate(pieces)
        d = len(x) / sr
        for w in ws:
            w["t0"] = round(w["t0"] + t, 3)
            w["t1"] = round(w["t1"] + t, 3)
        pause = sc.get("pause", 0.14)
        scenes.append({"i": i + 1, "t0": round(t, 3), "t1": round(t + d, 3), "words": ws})
        track += [x, np.zeros(int(pause * sr), np.float32)]
        t += d + pause
    tail = spec.get("tail", 0.5)
    track.append(np.zeros(int(tail * sr), np.float32))
    t += tail
    vo = np.concatenate(track)
    sf.write(os.path.join(outdir, "vo.wav"), vo, sr)
    json.dump({"total": len(vo) / sr, "lines": scenes}, open(os.path.join(outdir, "timeline.json"), "w"), indent=1)
    print(f"voice: {len(vo) / sr:.2f}s, {len(scenes)} scenes")


# ------------------------------------------------------------------ visuals (imported lazily: heavy)
def build_video(spec, outdir):
    from lib import (Image, ImageDraw, W, H, FPS, BG, WHITE, GREEN, RED, GRAY, DARK, F_BLACK, F_BOLD, F_MED, F_MONO,
                     text, text_img, paste, glow, rrect, slam_scale, prog, ease_out, ease_in, ease_io, lerp, mix,
                     label_band, check_mark, tag, illus_tag, finish, Captions, clamp, draw_phone, phone_dims)
    GOLD = (255, 196, 60)
    COL = {"white": WHITE, "green": GREEN, "red": RED, "gold": GOLD, "gray": GRAY}
    tl = json.load(open(os.path.join(outdir, "timeline.json")))
    TOTAL = math.ceil(tl["total"] * FPS) / FPS
    brand = spec.get("brand", "monik")
    ACC = GREEN if brand == "monik" else GOLD
    NEON = any(sc["type"] in ("neon", "horror") for sc in spec["scenes"])
    if NEON and brand == "monik":
        ACC = (255, 46, 66)

    class TL:
        lines = tl["lines"]

    hl = {}
    for i, sc in enumerate(spec["scenes"], 1):
        m = {w: ACC for w in sc.get("hl", [])}
        m.update({w: RED for w in sc.get("hl_red", [])})
        hl[i] = m
    hide = [(tl["lines"][i]["t0"] - 0.03, tl["lines"][i]["t1"] + 0.2) for i, sc in enumerate(spec["scenes"])
            if sc.get("no_captions") or sc["type"] == "cta"]
    cap = Captions(TL, hl, hide)
    if NEON:
        cap.box, cap.y = True, 1440
    SC = []
    for i, sc in enumerate(spec["scenes"]):
        L = tl["lines"][i]
        nxt = tl["lines"][i + 1]["t0"] if i + 1 < len(tl["lines"]) else TOTAL
        SC.append(dict(sc, t0=L["t0"], t1=nxt, vt1=L["t1"], words=L["words"], idx=i))

    def reveal_times(s, n, frac=0.7):
        if s["idx"] == 0:
            return [0.0] * n if s["type"] in ("title", "icon") else \
                [0.0] + [s["t0"] + (k / max(1, n - 1)) * (s["vt1"] - s["t0"]) * frac for k in range(1, n)]
        return [s["t0"] + 0.05 + (k / max(1, n)) * (s["vt1"] - s["t0"]) * frac for k in range(n)]

    def fit(s, size, maxw=880, path=F_BLACK):
        w = text_img(s, path, size).width
        return size if w <= maxw else int(size * maxw / w)

    def label(img, s, t):
        if s.get("label"):
            label_band(img)
            col = COL.get(s.get("label_color", "white"), WHITE)
            sz = fit(s["label"], 96)
            text(img, s["label"], W / 2 - 30, 330, sz, F_BLACK, col, 8,
                 scale=1.0 if s["idx"] == 0 else slam_scale(t, s["t0"], 0.2))

    # ---------- icons
    def icon(img, kind, cx, cy, s, col):
        d = ImageDraw.Draw(img)
        if kind == "car":
            body = [(cx - s, cy + s * .25), (cx - s * .95, cy - s * .05), (cx - s * .35, cy - s * .2), (cx - s * .05, cy - s * .42),
                    (cx + s * .45, cy - s * .38), (cx + s * .95, cy - s * .08), (cx + s, cy + s * .25)]
            d.polygon(body, fill=col)
            d.polygon([(cx - s * .02, cy - s * .36), (cx + s * .38, cy - s * .33), (cx + s * .7, cy - s * .12), (cx - s * .25, cy - s * .16)],
                      fill=(30, 30, 40))
            for wx in (cx - s * .58, cx + s * .6):
                d.ellipse([wx - s * .22, cy + s * .05, wx + s * .22, cy + s * .49], fill=(20, 20, 24))
                d.ellipse([wx - s * .1, cy + s * .17, wx + s * .1, cy + s * .37], fill=(170, 170, 180))
        elif kind == "yacht":
            d.polygon([(cx - s, cy), (cx + s, cy), (cx + s * .75, cy + s * .35), (cx - s * .8, cy + s * .35)], fill=WHITE)
            d.polygon([(cx - s * .55, cy), (cx - s * .4, cy - s * .3), (cx + s * .45, cy - s * .3), (cx + s * .6, cy)], fill=(225, 230, 240))
            d.polygon([(cx - s * .2, cy - s * .3), (cx - s * .05, cy - s * .52), (cx + s * .3, cy - s * .52), (cx + s * .35, cy - s * .3)], fill=(205, 212, 228))
            for k in range(5):
                d.rectangle([cx - s * .35 + k * s * .16, cy - s * .2, cx - s * .27 + k * s * .16, cy - s * .12], fill=(40, 60, 90))
            for k in range(3):
                yy = cy + s * (.45 + k * .14)
                d.arc([cx - s * 1.2, yy - s * .1, cx + s * 1.2, yy + s * .1], 0, 180, fill=(60, 140, 220), width=max(3, int(s * .04)))
        elif kind == "burger":
            rrect(d, (cx - s * .8, cy - s * .7, cx + s * .8, cy - s * .15), s * .4, fill=(230, 160, 70))
            rrect(d, (cx - s * .9, cy - s * .2, cx + s * .9, cy + s * .02), s * .1, fill=(90, 190, 80))
            rrect(d, (cx - s * .85, cy - s * .02, cx + s * .85, cy + s * .28), s * .12, fill=(110, 60, 40))
            rrect(d, (cx - s * .8, cy + s * .28, cx + s * .8, cy + s * .6), s * .15, fill=(230, 160, 70))
        elif kind == "laptop":
            rrect(d, (cx - s * .8, cy - s * .65, cx + s * .8, cy + s * .35), s * .06, fill=(40, 40, 50), outline=(90, 90, 104), width=4)
            pts = [(cx - s * .6 + k * s * .2, cy + s * .15 - (k ** 1.5) * s * .1) for k in range(7)]
            d.line(pts, fill=col, width=max(4, int(s * .05)), joint="curve")
            d.polygon([(cx - s, cy + s * .42), (cx + s, cy + s * .42), (cx + s * .85, cy + s * .35), (cx - s * .85, cy + s * .35)], fill=(150, 150, 165))
        elif kind == "alarm":
            d.ellipse([cx - s * .6, cy - s * .6, cx + s * .6, cy + s * .6], outline=WHITE, width=max(5, int(s * .07)))
            d.line([(cx, cy), (cx, cy - s * .38)], fill=WHITE, width=max(5, int(s * .07)))
            d.line([(cx, cy), (cx + s * .28, cy + s * .1)], fill=col, width=max(5, int(s * .07)))
            for sx in (-1, 1):
                d.chord([cx + sx * s * .55 - s * .25, cy - s * .85, cx + sx * s * .55 + s * .25, cy - s * .45], 180, 360, fill=WHITE)
        elif kind == "trophy":
            d.chord([cx - s * .55, cy - s * .9, cx + s * .55, cy + s * .2], 0, 180, fill=col)
            d.rectangle([cx - s * .55, cy - s * .75, cx + s * .55, cy - s * .35], fill=col)
            d.rectangle([cx - s * .08, cy + s * .2, cx + s * .08, cy + s * .5], fill=col)
            rrect(d, (cx - s * .4, cy + s * .5, cx + s * .4, cy + s * .7), s * .05, fill=col)
        elif kind == "insole":
            def sole(scale, dy):
                pts = []
                for a in range(0, 360, 4):
                    r = math.radians(a)
                    y = math.sin(r)
                    yy = cy + dy + s * scale * .95 * y
                    w = s * scale * (.5 - .17 * (y + 1) / 2)
                    if math.cos(r) < 0:
                        w *= 1 - 0.18 * math.exp(-((y - 0.15) / 0.3) ** 2)
                    pts.append((cx + w * math.cos(r), yy))
                return pts
            d.polygon(sole(1.0, 0), fill=(70, 74, 90))
            d.polygon(sole(0.86, s * .03), fill=col)
            for k in range(3):
                yy = cy + s * (.45 + k * .13)
                d.line([(cx - s * .13, yy), (cx + s * .13, yy)], fill=mix(col, (0, 0, 0), .35), width=max(2, int(s * .025)))
        elif kind == "bubble":
            rrect(d, (cx - s * .8, cy - s * .55, cx + s * .8, cy + s * .35), s * .3, fill=col)
            d.polygon([(cx - s * .45, cy + s * .3), (cx - s * .6, cy + s * .7), (cx - s * .1, cy + s * .3)], fill=col)
            for k in (-1, 0, 1):
                d.ellipse([cx + k * s * .4 - s * .1, cy - s * .2, cx + k * s * .4 + s * .1, cy], fill=(20, 20, 24))
        elif kind == "phone":
            draw_phone(img, d, cx, cy, s * 1.6, screen=(30, 30, 40), rim=(90, 90, 104), rim_w=4)
        elif kind == "person":
            d.ellipse([cx - s * .22, cy - s * .95, cx + s * .22, cy - s * .51], fill=col)
            rrect(d, (cx - s * .3, cy - s * .45, cx + s * .3, cy + s * .35), s * .15, fill=col)
            d.rectangle([cx - s * .25, cy + s * .3, cx - s * .05, cy + s * .95], fill=col)
            d.rectangle([cx + s * .05, cy + s * .3, cx + s * .25, cy + s * .95], fill=col)

    # ---------- scene renderers
    def sc_title(img, t, s):
        label(img, s, t)
        lines = s.get("lines", [])
        cols = s.get("colors", ["white"] * len(lines))
        rt = reveal_times(s, len(lines))
        y0 = s.get("y", 900) - (len(lines) - 1) * 90
        if s.get("icon"):
            ik = ease_out(prog(t, s["t0"], 0.3)) if s["idx"] else 1.0
            icon(img, s["icon"], W / 2 - 30, 640 + (1 - ik) * 80, s.get("icon_size", 290), ACC)
            y0 = 1000 - (len(lines) - 1) * 70
        for k, (ln, c) in enumerate(zip(lines, cols)):
            if t < rt[k]:
                continue
            sz = fit(ln, s.get("size", 150))
            sc = 1.0 if s["idx"] == 0 else slam_scale(t, rt[k], 0.3)
            im = text_img(ln, F_BLACK, int(sz * sc), COL.get(c, WHITE), 9)
            if c in ("green", "gold") and t - rt[k] < 0.5:
                glow(img, im, W / 2 - 30, y0 + k * (sz * 1.15 if not s.get("icon") else sz * 1.1), 24, 0.8)
            paste(img, im, W / 2 - 30, y0 + k * (sz * 1.15 if not s.get("icon") else sz * 1.1))
        return img

    def sc_chat(img, t, s):
        label(img, s, t)
        d = ImageDraw.Draw(img)
        x0, x1, y0, y1 = 110, 900, 470, 1290
        rrect(d, (x0, y0, x1, y1), 40, fill=(20, 20, 26), outline=(56, 56, 68), width=3)
        text(img, s.get("chat_title", "Group chat"), x0 + 50, y0 + 60, 40, F_BLACK, WHITE, anchor="lm")
        d = ImageDraw.Draw(img)
        d.line([(x0, y0 + 110), (x1, y0 + 110)], fill=(46, 46, 58), width=2)
        msgs = s.get("messages", [])
        rt = reveal_times(s, len(msgs), 0.85)
        shown = [m for m, r in zip(msgs, rt) if t >= r]
        y = y0 + 150
        hs = []
        for who, msg in shown:
            im = text_img(msg, F_BOLD, 50, WHITE if who != "me" else (0, 0, 0))
            hs.append((who, msg, im))
        total_h = sum(im.height + 56 for _, _, im in hs)
        y = y0 + 150 - max(0, total_h - (y1 - y0 - 190))
        for j, (who, msg, im) in enumerate(hs):
            bw, bh = min(im.width + 60, 700), im.height + 44
            a = ease_out(prog(t, rt[j], 0.15))
            if who == "me":
                bx = x1 - 40 - bw
                fill = ACC
            else:
                bx = x0 + 40
                fill = (48, 48, 58)
            if y > y0 + 120:
                rrect(d, (bx, y, bx + bw, y + bh), 26, fill=mix((20, 20, 26), fill, a))
                paste(img, im, bx + 28, y + 18, alpha=a, anchor="lt")
                if who not in ("me", ""):
                    text(img, who, bx + 6, y - 18, 26, F_MED, GRAY, anchor="lm", alpha=a)
                d = ImageDraw.Draw(img)
            y += bh + 56
        return img

    def sc_split(img, t, s):
        label(img, s, t)
        d = ImageDraw.Draw(img)
        half = s["t0"] + (s["vt1"] - s["t0"]) * 0.45
        for k, (side, top) in enumerate([(s["left"], 470), (s["right"], 900)]):
            ts = s["t0"] if k == 0 else half
            if s["idx"] == 0 and k == 0:
                ts = -1
            if t < ts:
                continue
            a = ease_out(prog(t, ts, 0.2))
            col = RED if k == 0 else ACC
            rrect(d, (110, top + (1 - a) * 40, 900, top + 380), 40, fill=(26, 18, 20) if k == 0 else (18, 34, 26) if brand == "monik" else (36, 30, 16),
                  outline=col, width=4)
            text(img, side[0], 160, top + 80, 50, F_MONO, col, anchor="lm", alpha=a)
            text(img, side[1], 156, top + 190, fit(side[1], 84, 700), F_BLACK, WHITE, anchor="lm", alpha=a)
            if len(side) > 2:
                text(img, side[2], 160, top + 290, 40, F_MED, (200, 200, 210), anchor="lm", alpha=a)
            if len(side) > 3:
                icon(img, side[3], 760, top + 220, 110, col)
            d = ImageDraw.Draw(img)
        return img

    def sc_counter(img, t, s):
        label(img, s, t)
        k = ease_out(prog(t, s["t0"] + 0.1, (s["vt1"] - s["t0"]) * 0.6))
        v = lerp(s.get("from", 0), s.get("to", 100), k)
        val = f"{s.get('prefix', '')}{int(round(v)):,}{s.get('suffix', '')}"
        text(img, s.get("top", ""), W / 2 - 30, 640, 70, F_BLACK, GRAY)
        im = text_img(val, F_BLACK, fit(val, 300), COL.get(s.get("color", "green"), ACC))
        glow(img, im, W / 2 - 30, 880, 30, 0.7)
        paste(img, im, W / 2 - 30, 880)
        if s.get("bottom"):
            text(img, s["bottom"], W / 2 - 30, 1110, fit(s["bottom"], 70), F_BLACK, WHITE, alpha=ease_out(prog(t, s["t0"] + 0.4, 0.2)))
        return img

    def sc_list(img, t, s):
        label(img, s, t)
        d = ImageDraw.Draw(img)
        items = s.get("items", [])
        rt = reveal_times(s, len(items), 0.8)
        for k, it in enumerate(items):
            if t < rt[k]:
                continue
            bad = it.startswith("x ")
            txt = it[2:] if bad else it
            a = ease_out(prog(t, rt[k], 0.18))
            y = 560 + k * 175 + (1 - a) * 30
            col = RED if bad else ACC
            rrect(d, (100, y, 900, y + 145), 32, fill=(28, 20, 22) if bad else (22, 30, 26), outline=col, width=4)
            ck = Image.new("RGBA", (110, 110), (0, 0, 0, 0))
            cd = ImageDraw.Draw(ck)
            if bad:
                cd.line([(30, 30), (80, 80)], fill=RED + (255,), width=12)
                cd.line([(80, 30), (30, 80)], fill=RED + (255,), width=12)
            else:
                check_mark(cd, 55, 55, 64 * slam_scale(t, rt[k], 0.5), col + (255,), 11)
            paste(img, ck, 165, y + 72)
            text(img, txt, 225, y + 72, fit(txt, 52, 640), F_BLACK, WHITE, anchor="lm")
            d = ImageDraw.Draw(img)
        return img

    def notif(prod):
        w, h = 760, 118
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        rrect(d, (0, 0, w - 1, h - 1), 30, fill=(246, 246, 248, 250))
        d.ellipse([22, 22, 96, 96], fill=ACC + (255,))
        rrect(d, (42, 48, 76, 80), 6, fill=(255, 255, 255, 255))
        d.arc([48, 36, 70, 58], 180, 360, fill=(255, 255, 255, 255), width=4)
        t1 = text_img("New order", F_BLACK, 40, (20, 20, 24))
        t2 = text_img(f"{prod} · just now", F_MED, 30, (110, 110, 120))
        im.paste(t1, (122, 20), t1)
        im.paste(t2, (122, 70), t2)
        return im

    NOTIF_CACHE = {}

    def sc_orders(img, t, s):
        label(img, s, t)
        prod = s.get("product", "Your product")
        card = NOTIF_CACHE.setdefault(prod, notif(prod))
        n = s.get("count", 5)
        rt = reveal_times(s, n, 0.85)
        shown = [r for r in rt if t >= r]
        for j, r in enumerate(reversed(shown[-4:])):
            a = ease_out(prog(t, shown[-1], 0.16))
            y = 600 + (j - 1 + a) * 140 if j > 0 else 600 - (1 - a) * 50
            al = a if j == 0 else (1.0 if j < 3 else 1 - a)
            paste(img, card, W / 2 - 30, y + 59, alpha=al)
        illus_tag(img, 140, 470)
        return img

    def sc_height(img, t, s):
        label(img, s, t)
        d = ImageDraw.Draw(img)
        k = ease_io(prog(t, s["t0"] + 0.3, 0.8))
        base, size = 1250, 270
        cm = s.get("cm", 5)
        px = cm * 16 * k
        top = base - size - 0.95 * size
        icon(img, "person", 320, base - size, size, (120, 120, 132))
        icon(img, "person", 620, base - size - px, size, ACC)
        d = ImageDraw.Draw(img)
        rrect(d, (535, base - px + 6, 705, base + 6), 8, fill=mix(ACC, (0, 0, 0), .35))
        d.line([(150, top), (880, top)], fill=(90, 90, 104), width=3)
        d.line([(500, top - px), (880, top - px)], fill=ACC, width=4)
        text(img, "before", 320, base + 60, 40, F_MED, GRAY)
        text(img, "with insoles", 620, base + 60, 40, F_MED, ACC)
        if k > 0.5:
            text(img, f"+{cm} cm", 620, top - px - 70, 76, F_BLACK, ACC, 6, alpha=ease_out((k - 0.5) * 2))
        return img

    def sc_cta(img, t, s):
        d = ImageDraw.Draw(img)
        if s.get("mode") == "bio":
            sc = 1.0 if s["idx"] == 0 else slam_scale(t, s["t0"], 0.3)
            if s.get("icon"):
                icon(img, s["icon"], W / 2 - 30, 560, 200, ACC)
            for k, (ln, c) in enumerate(zip(s.get("lines", ["LINK IN BIO"]), s.get("colors", ["gold"]))):
                im = text_img(ln, F_BLACK, int(fit(ln, 150) * sc), COL.get(c, ACC), 9)
                if k == len(s.get("lines", [1])) - 1:
                    glow(img, im, W / 2 - 30, 900 + k * 170, 30, 0.9)
                paste(img, im, W / 2 - 30, 900 + k * 170)
            ay = 1240 + 18 * math.sin(t * 7)
            d = ImageDraw.Draw(img)
            d.polygon([(W / 2 - 30, ay - 90), (W / 2 - 100, ay - 10), (W / 2 + 40, ay - 10)], fill=ACC)
            d.rectangle([W / 2 - 55, ay - 10, W / 2 - 5, ay + 60], fill=ACC)
            return img
        kw = s.get("keyword", "E-COMMERCE")
        type_t = [s["t0"] + 0.45 + 0.09 * k for k in range(len(kw))]
        t_send = type_t[-1] + 0.2
        sc = slam_scale(t, s["t0"], 0.2)
        text(img, "COMMENT", W / 2 - 30, 400, 120, F_BLACK, WHITE, 8, scale=sc)
        bx0, bx1, by = 110, 930, 640
        rrect(d, (bx0, by - 64, bx1, by + 64), 64, fill=(30, 30, 37), outline=(78, 78, 92), width=3)
        n = sum(1 for ts in type_t if t >= ts)
        sent = t >= t_send
        if 0 < n and not sent:
            text(img, kw[:n], bx0 + 50, by, 60, F_BLACK, WHITE, anchor="lm")
        else:
            text(img, "Add a comment…", bx0 + 50, by, 48, F_MED, (120, 120, 132), anchor="lm")
        d = ImageDraw.Draw(img)
        on = n > 0 and not sent
        d.ellipse([bx1 - 110, by - 46, bx1 - 18, by + 46], fill=ACC if on else (70, 70, 82))
        d.polygon([(bx1 - 84, by - 22), (bx1 - 84, by + 22), (bx1 - 40, by)], fill=(0, 0, 0) if on else (150, 150, 160))
        if sent:
            im = text_img(kw, F_BLACK, int(fit(kw, 230, 900) * slam_scale(t, t_send, 0.35, 0.18)), ACC)
            glow(img, im, W / 2 - 30, 930, 34, 1.0)
            paste(img, im, W / 2 - 30, 930)
            text(img, s.get("sub", "for more information"), W / 2 - 30, 1130, 58, F_BOLD, WHITE,
                 alpha=ease_out(prog(t, t_send + 0.2, 0.2)))
        return img

    def sc_ask(img, t, s):
        s = dict(s)
        s.setdefault("label", "COMMENT BELOW")
        s.setdefault("label_color", "gold" if brand == "core" else "green")
        s.setdefault("icon", "bubble")
        s.setdefault("icon_size", 200)
        s.setdefault("size", 120)
        return sc_title(img, t, s)

    def sc_cartoon(img, t, s):
        import cartoon
        if "cue_t" not in s:
            import re as _re
            norm = lambda x: _re.sub(r"[^a-z0-9']", "", x.lower())
            def at(cue):
                for w in s["words"]:
                    if norm(w["w"]) == norm(cue):
                        return w["t0"] - s["t0"]
                return None
            s["cue_t"] = True
            hits = [at(c) for c in s.get("cues", [])]
            if hits and all(h is not None for h in hits):
                s["hit_times"] = hits
            if s.get("quit_cue") and at(s["quit_cue"]) is not None:
                s["quit_time"] = at(s["quit_cue"])
        out = cartoon.render(s["set"], t - s["t0"], s["t1"] - s["t0"], s)
        if s.get("lines"):
            for k, ln in enumerate(s["lines"]):
                col = COL.get((s.get("colors") or ["white", "gold"])[min(k, 1)], WHITE)
                sz = fit(ln, 92, 900)
                text(out, ln, W / 2, 250 + k * 110, sz, F_BLACK, col, 9,
                     scale=1.0 if s["idx"] == 0 else slam_scale(t, s["t0"], 0.2))
        return out

    def sc_neon(img, t, s):
        import neon
        p = dict(s)
        if s["idx"] == 0:
            p["instant"] = True
        ws = [{"w": w["w"], "t0": w["t0"] - s["t0"]} for w in s["words"]]
        return neon.render(s["set"], t - s["t0"], s["t1"] - s["t0"], p, ws)

    def sc_horror(img, t, s):
        import horror
        ws = [{"w": w["w"], "t0": w["t0"] - s["t0"]} for w in s["words"]]
        return horror.render(s, t - s["t0"], s["t1"] - s["t0"], ws, first=s["idx"] == 0)

    R = {"horror": sc_horror, "neon": sc_neon, "cartoon": sc_cartoon, "ask": sc_ask, "title": sc_title, "chat": sc_chat, "split": sc_split, "counter": sc_counter, "list": sc_list,
         "orders": sc_orders, "height": sc_height, "cta": sc_cta, "icon": sc_title}

    def frame(t):
        img = Image.new("RGB", (W, H), (0, 0, 0) if NEON else BG)
        s = SC[0]
        for c in SC:
            if t >= c["t0"]:
                s = c
        out = R[s["type"]](img, t, s) or img
        cap.draw(out, t)
        return finish(out, t)

    return frame, TOTAL, SC


def render_part(spec, outdir, f0, f1, path):
    frame, total, _ = build_video(spec, outdir)
    from lib import W, H, FPS, venc_args
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-"] + venc_args(17) + [path + ".part.mp4"]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(f0, f1):
        p.stdin.write(frame(n / FPS).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        sys.exit("ffmpeg failed")
    os.replace(path + ".part.mp4", path)


# ------------------------------------------------------------------ sound
def build_audio(spec, outdir, total):
    import soundfile as sf
    from scipy.signal import resample_poly
    import sfx as A
    SR = A.SR
    tl = json.load(open(os.path.join(outdir, "timeline.json")))
    n = int(round(total * SR))

    def add(buf, sig, t, g=1.0):
        i = int(t * SR)
        if 0 <= i < len(buf):
            j = min(len(buf), i + len(sig))
            buf[i:j] += sig[: j - i] * g

    if spec.get("brand") == "horror":
        # no music at all: synthesized horror bed + an effect on every shot
        import horror_sfx as HS
        bed, hfx = HS.build(spec, tl, n)
        x, sr = sf.read(os.path.join(outdir, "vo.wav"), dtype="float32")
        x = HS.verb(resample_poly(x, SR, sr).astype(np.float64), 0.9, 0.10)
        vo = np.zeros(n); vo[: min(n, len(x))] = x[:n]; vo *= 0.85 / (np.abs(vo).max() + 1e-9)
        bed *= 0.30 / (np.abs(bed).max() + 1e-9)
        hfx = np.tanh(hfx * 0.9); hfx *= 0.55 / (np.abs(hfx).max() + 1e-9)
        e = np.convolve(np.abs(vo), np.ones(int(0.06 * SR)) / int(0.06 * SR), mode="same")
        duck = 1 - 0.45 * np.clip(np.convolve((e > 0.02).astype(float), np.ones(int(0.12 * SR)) / int(0.12 * SR), mode="same"), 0, 1)
        mx = np.tanh((vo + bed + hfx * duck) * 1.1) / np.tanh(1.1)
        mx[-int(0.12 * SR):] *= np.linspace(1, 0, int(0.12 * SR))
        sf.write(os.path.join(outdir, "mix.wav"), np.stack([mx, mx], 1).astype(np.float32), SR)
        return

    scenes = spec["scenes"]
    drop = next((tl["lines"][i]["t0"] for i, s in enumerate(scenes) if s.get("drop")), tl["lines"][len(scenes) // 2]["t0"])
    beat = 60 / 116
    m = np.zeros(n)
    bar = 4 * beat
    t0, k = drop - bar * int(drop / bar + 1), 0
    while t0 < total:
        add(m, A.pad(A.CHORDS[k % 4][1], bar + 0.4), t0, 0.22)
        t0 += bar
        k += 1
    b = drop - beat * int(drop / beat + 1)
    while b < total:
        idx = int(round((b - drop) / beat))
        bi = (idx // 4) % 4
        root = A.CHORDS[bi][0]
        if b >= 0:
            add(m, A.hat(), b, 0.9)
            add(m, A.hat(), b + beat / 2, 0.6)
            if b < drop:
                if idx % 2 == 0:
                    add(m, A.kick(0.4), b)
                add(m, A.bass_note(root, beat * 0.9), b, 0.45)
            else:
                add(m, A.kick(0.9), b)
                if idx % 2:
                    add(m, A.clap(), b, 0.9)
                add(m, A.bass_note(root, beat * 0.45), b, 0.8)
                add(m, A.bass_note(root * 2, beat * 0.4), b + beat / 2, 0.5)
                for q in range(4):
                    add(m, A.pluck(A.CHORDS[bi][1][q % 3] * 2), b + q * beat / 4, 0.7)
        b += beat
    bg = os.path.join(HERE, "music", spec.get("music", "background") + ".mp3")
    if os.path.exists(bg):
        # the owner's own background track: looped, replaces the synthesized music
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", bg, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        tr = np.frombuffer(raw, np.float32).astype(np.float64)
        if len(tr):
            m = np.tile(tr, n // len(tr) + 1)[:n]
            m[: int(0.08 * SR)] *= np.linspace(0, 1, int(0.08 * SR))
    m[-int(0.3 * SR):] *= np.linspace(1, 0.2, int(0.3 * SR))
    fx = np.zeros(n)
    add(fx, A.boom(0.9), 0.0)
    for i, s in enumerate(scenes):
        ts = tl["lines"][i]["t0"]
        if i:
            add(fx, A.whoosh(0.3, 300, 4000, 0.3), ts - 0.1)
        if s.get("drop"):
            add(fx, A.boom(1.0), ts)
        if s["type"] == "chat":
            nmsg = len(s.get("messages", []))
            for k2 in range(nmsg):
                add(fx, A.pop(0.4), ts + 0.05 + k2 / max(1, nmsg) * (tl["lines"][i]["t1"] - ts) * 0.85)
        elif s["type"] == "orders":
            c = s.get("count", 5)
            for k2 in range(c):
                add(fx, A.ping(0.2), ts + 0.05 + k2 / c * (tl["lines"][i]["t1"] - ts) * 0.85)
        elif s["type"] == "cta" and s.get("mode") != "bio":
            kw = s.get("keyword", "E-COMMERCE")
            for k2 in range(len(kw)):
                add(fx, A.key_click(0.3), ts + 0.45 + 0.09 * k2)
            add(fx, A.pop(0.6), ts + 0.45 + 0.09 * len(kw) + 0.11)
            add(fx, A.boom(0.6, 0.9), ts + 0.45 + 0.09 * len(kw) + 0.11)
        elif s["type"] in ("title", "icon", "list", "neon") and i:
            add(fx, A.thunk(0.45), ts + 0.05)
    x, sr = sf.read(os.path.join(outdir, "vo.wav"), dtype="float32")
    x = resample_poly(x, SR, sr)
    vo = np.zeros(n)
    vo[: min(n, len(x))] = x[:n]
    vo = vo / (np.abs(vo).max() + 1e-9) * 0.85
    m = m / (np.abs(m).max() + 1e-9) * ((0.36 if spec.get("music") == "energetic" else 0.28) if os.path.exists(bg) else 0.42)
    fx = fx / (np.abs(fx).max() + 1e-9) * 0.5
    e = np.convolve(np.abs(vo), np.ones(int(0.05 * SR)) / int(0.05 * SR), mode="same")
    act = np.convolve((e > 0.01).astype(float), np.ones(int(0.12 * SR)) / int(0.12 * SR), mode="same")
    duck = 1 - 0.6 * np.clip(act, 0, 1)
    mix_ = np.tanh((vo + m * duck + fx * (1 - 0.3 * (1 - duck))) * 1.1) / np.tanh(1.1)
    sf.write(os.path.join(outdir, "mix.wav"), np.stack([mix_, mix_], 1).astype(np.float32), SR)


def loudnorm(src, dst):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-af",
                        "loudnorm=I=-14:TP=-1.0:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    js = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-1.0:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", af, "-ar", "48000", dst], check=True)


def make(spec_path, workers=2):
    spec = json.load(open(spec_path))
    name = spec["name"]
    outdir = os.path.join(HERE, "out", name)
    os.makedirs(outdir, exist_ok=True)
    prep(spec, outdir)
    tl = json.load(open(os.path.join(outdir, "timeline.json")))
    from lib import FPS
    total = math.ceil(tl["total"] * FPS) / FPS
    nf = int(round(total * FPS))
    cuts = [round(nf * k / workers) for k in range(workers + 1)]
    procs, parts = [], []
    for k in range(workers):
        p = os.path.join(outdir, f"part{k}.mp4")
        parts.append(p)
        procs.append(subprocess.Popen([sys.executable, __file__, "part", spec_path, str(cuts[k]), str(cuts[k + 1]), p]))
    build_audio(spec, outdir, total)
    loudnorm(os.path.join(outdir, "mix.wav"), os.path.join(outdir, "mix_n.wav"))
    for p in procs:
        if p.wait() != 0:
            sys.exit("render failed")
    lst = os.path.join(outdir, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    vid = os.path.join(outdir, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid], check=True)
    final = os.path.join(HERE, "out", name + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", os.path.join(outdir, "mix_n.wav"), "-map", "0:v",
                    "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final],
                   check=True)
    print("done", final, f"{total:.1f}s", os.path.getsize(final) // 1024 // 1024, "MB")


if __name__ == "__main__":
    if sys.argv[1] == "make":
        make(sys.argv[2])
    elif sys.argv[1] == "part":
        spec = json.load(open(sys.argv[2]))
        render_part(spec, os.path.join(HERE, "out", spec["name"]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
    elif sys.argv[1] == "still":
        spec = json.load(open(sys.argv[2]))
        frame, total, _ = build_video(spec, os.path.join(HERE, "out", spec["name"]))
        frame(float(sys.argv[3])).save(sys.argv[4])
