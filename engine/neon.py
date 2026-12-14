"""Energetic 'neon' scenes (owner reference, 2026-12-09): black background, spotlight, glowing white stick
figures, red neon accents, big kinetic words that pop in as they are spoken, a camera punch on every cut.

render(kind, t, dur, p, words) -> PIL.Image (1080x1920)
  t, dur  : seconds into the scene, scene length
  p       : spec params of the scene
  words   : [{"w": word, "t0": seconds relative to scene start}, ...] (spoken words with timings)

Sets (p["set"]):
  words  : only the spoken words, big, left-aligned, appearing one by one (the 'What actually hurts is...' look)
  spot   : spotlight + figure, optional prop: desk | door | couch | calendar | start | none; pose: stand | slump | walk
  ring   : glowing ring with a number/word in the middle ("center"), optional "count": [from, to]; figure next to it
  crowd  : grid of small figures; "lit" = share that turns red (0..1); optional "note"
  days   : two hourglasses + a calendar card counting "from" -> "to"; optional "label" (e.g. "TODAY")
  path   : segmented road, the figure walks to a glowing star; "goal" (under the star), "note" (under the road)
  tall   : (Core) hero between taller friends rises `cm` on glowing insoles, "+N CM"; `others` (default 2)
  burst  : figure surrounded by noise lines that fade, then one arrow out; "arrow" (label at the arrow)
  matrix : falling routine-words "code" wall, YOU + BRO; a glowing gap opens at "turn", "escape": true walks them out
  versus : split screen, left = hard way (red, slumps), right = better way (glow burst at "turn"); "left", "right", "tags" [l, r], "rise" (px)
Every set takes "lines" (1-2 big headline lines, ALL CAPS; words appear in time with the voice) and "red"
(words drawn in red neon). Without "lines", the spoken words are used.
"""
import math, re
import skia
from PIL import Image

W, H = 1080, 1920
FD = __file__.rsplit("/", 1)[0] + "/fonts/"
TF_BLACK = skia.Typeface.MakeFromFile(FD + "InterDisplay-Black.otf")
TF_BOLD = skia.Typeface.MakeFromFile(FD + "InterDisplay-ExtraBold.otf")
WHITE, RED, DIM = (255, 255, 255), (255, 46, 66), (120, 120, 128)
FLOOR = 1500


def C(r, g, b, a=255):
    return skia.ColorSetARGB(int(max(0, min(255, a))), int(r), int(g), int(b))


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(k):
    k = clamp(k)
    return 1 - (1 - k) ** 3


def paint(col, a=255, w=0, blur=0, cap=True):
    p = skia.Paint(Color=C(*col, a), AntiAlias=True)
    if w:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(w)
        if cap:
            p.setStrokeCap(skia.Paint.kRound_Cap)
            p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def glowdraw(fn, col, w=0, a=255, g=18):
    """Draw a shape twice: a blurred halo, then the crisp line."""
    fn(paint(col, a * 0.75, w * 2.2 if w else 0, blur=g))
    fn(paint(col, a, w))


def norm(s):
    return re.sub(r"[^a-z0-9']", "", s.lower())


# ------------------------------------------------------------------ text
def kinetic(c, t, lines, times, red, y0=330, size=104, align="c", maxw=940, x0=70):
    """Big headline. Each word appears at its time with a small pop; red words glow red."""
    f = skia.Font(TF_BLACK, size)
    y = y0
    k = 0
    for ln in lines:
        ws = ln.split()
        sz = size
        tw = f.measureText(ln)
        if tw > maxw:
            sz = size * maxw / tw
        ff = skia.Font(TF_BLACK, sz)
        space = ff.measureText(" ")
        widths = [ff.measureText(w) for w in ws]
        total = sum(widths) + space * (len(ws) - 1)
        x = (W - total) / 2 if align == "c" else x0
        for w, ww in zip(ws, widths):
            tk = times[k] if k < len(times) else 0
            k += 1
            if t < tk:
                x += ww + space
                continue
            a = clamp((t - tk) / 0.06)
            sc = 1 + 0.35 * (1 - ease((t - tk) / 0.16))
            col = RED if norm(w) in red else WHITE
            c.save()
            c.translate(x + ww / 2, y)
            c.scale(sc, sc)
            base = sz * 0.36
            if col == RED:
                c.drawString(w, -ww / 2, base, ff, paint(RED, 200 * a, blur=16))
            else:
                c.drawString(w, -ww / 2, base, ff, paint(WHITE, 70 * a, blur=10))
            c.drawString(w, -ww / 2, base, ff, paint(col, 255 * a))
            c.restore()
            x += ww + space
        y += sz * 1.12
    return y


def word_times(lines, words, start=0.0, end=None):
    """Time each headline word: matched to the spoken word when it appears in the voiceover, else spread out."""
    flat = [w for ln in lines for w in ln.split()]
    spoken = [(norm(w["w"]), w["t0"]) for w in words]
    out, j = [], 0
    for w in flat:
        hit = None
        for q in range(j, len(spoken)):
            if spoken[q][0] == norm(w):
                hit, j = spoken[q][1], q + 1
                break
        out.append(hit)
    end = end if end is not None else (words[-1]["t0"] if words else 1.0)
    last = start
    for i, v in enumerate(out):
        if v is None:
            nxt = next((x for x in out[i + 1:] if x is not None), end)
            out[i] = last + (nxt - last) * 0.5 if i else start
        last = out[i]
    return out


# ------------------------------------------------------------------ figure + props
def figure(c, x, y, s=1.0, pose="stand", phase=0.0, col=WHITE, a=255):
    """Glowing stick figure, feet at (x, y)."""
    hip = (x, y - 120 * s)
    neck = (x, y - 230 * s)
    head = (x, y - 268 * s)
    if pose == "slump":
        neck = (x + 18 * s, y - 218 * s)
        head = (x + 34 * s, y - 248 * s)
    sw = math.sin(phase) if pose == "walk" else 0.0
    legs = [(x - 34 * s + 40 * s * sw, y), (x + 34 * s - 40 * s * sw, y)] if pose == "walk" else [(x - 26 * s, y), (x + 26 * s, y)]
    hand_y = y - 140 * s if pose != "slump" else y - 120 * s
    arms = [(x - 40 * s - 30 * s * sw, hand_y), (x + 40 * s + 30 * s * sw, hand_y)]

    def draw(p):
        path = skia.Path()
        path.moveTo(*neck); path.lineTo(*hip)
        for L in legs:
            path.moveTo(*hip); path.lineTo(*L)
        sh = (neck[0], neck[1] + 16 * s)
        for A in arms:
            path.moveTo(*sh); path.lineTo(*A)
        c.drawPath(path, p)

    draw(paint(col, a * 0.7, 26 * s, blur=14))
    draw(paint(col, a, 20 * s))
    c.drawCircle(head[0], head[1], 34 * s, paint(col, a * 0.7, blur=16))
    c.drawCircle(head[0], head[1], 30 * s, paint(col, a))


def spotlight(c, cx, a=1.0):
    path = skia.Path()
    path.moveTo(cx - 70, -20); path.lineTo(cx + 70, -20); path.lineTo(cx + 360, FLOOR); path.lineTo(cx - 360, FLOOR); path.close()
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, FLOOR)], [C(255, 255, 255, 46 * a), C(255, 255, 255, 14 * a)]))
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 24))
    c.drawPath(path, p)
    c.drawOval(skia.Rect.MakeLTRB(cx - 330, FLOOR - 34, cx + 330, FLOOR + 34), paint(WHITE, 34 * a, blur=20))


def floor(c):
    c.drawLine(0, FLOOR, W, FLOOR, paint(WHITE, 90, 3))


def prop(c, kind, x, t, k, p):
    y = FLOOR
    if kind == "desk":
        glowdraw(lambda q: c.drawLine(x - 110, y - 150, x + 110, y - 150, q), WHITE, 8)
        for dx in (-95, 95):
            glowdraw(lambda q, dx=dx: c.drawLine(x + dx, y - 150, x + dx, y, q), WHITE, 7)
        glowdraw(lambda q: c.drawRect(skia.Rect.MakeLTRB(x - 60, y - 190, x + 60, y - 156), q), WHITE, 5)
    elif kind == "door":
        r = skia.Rect.MakeLTRB(x - 85, y - 300, x + 85, y)
        op = ease((k - 0.3) / 0.4)
        if op > 0:
            c.drawRect(skia.Rect.MakeLTRB(x - 85, y - 300, x - 85 + 170 * op, y), paint(WHITE, 220 * op, blur=6))
        glowdraw(lambda q: c.drawRect(r, q), WHITE, 7)
    elif kind == "couch":
        glowdraw(lambda q: c.drawRoundRect(skia.Rect.MakeLTRB(x - 150, y - 110, x + 150, y - 40), 18, 18, q), WHITE, 7)
        glowdraw(lambda q: c.drawRoundRect(skia.Rect.MakeLTRB(x - 150, y - 190, x - 110, y - 40), 14, 14, q), WHITE, 7)
        glowdraw(lambda q: c.drawRoundRect(skia.Rect.MakeLTRB(x + 110, y - 190, x + 150, y - 40), 14, 14, q), WHITE, 7)
    elif kind == "calendar":
        cy = y - 420
        r = skia.Rect.MakeLTRB(x - 90, cy - 90, x + 90, cy + 90)
        c.drawRoundRect(r, 18, 18, paint(WHITE))
        c.drawRoundRect(skia.Rect.MakeLTRB(x - 90, cy - 90, x + 90, cy - 40), 18, 18, paint(RED))
        c.drawRect(skia.Rect.MakeLTRB(x - 90, cy - 60, x + 90, cy - 40), paint(RED))
        f = skia.Font(TF_BLACK, 64)
        s = p.get("cal", "MON")
        c.drawString(s, x - f.measureText(s) / 2, cy + 50, f, paint(RED))
    elif kind == "start":
        for i in range(12):
            for j in range(2):
                if (i + j) % 2 == 0:
                    c.drawRect(skia.Rect.MakeXYWH(x - 120 + i * 20, y + 10 + j * 20, 20, 20), paint(WHITE, 230))
        f = skia.Font(TF_BOLD, 34)
        c.drawString("START", x - f.measureText("START") / 2, y - 16, f, paint(WHITE, 230))


# ------------------------------------------------------------------ sets
def red_bg(c, cx, cy, a=1.0):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(cx, cy), 900, [C(120, 10, 20, 150 * a), C(0, 0, 0, 0)]))
    c.drawRect(skia.Rect.MakeWH(W, H), p)


def s_words(c, t, dur, p, words, red):
    """Spoken words only, big, left-aligned, appearing one by one."""
    ws = [w["w"] for w in words]
    f = skia.Font(TF_BLACK, p.get("size", 100))
    lines, cur = [], []
    for w in ws:
        test = " ".join(cur + [w])
        if f.measureText(test) > 920 and cur:
            lines.append(cur); cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    y = p.get("y", 560)
    k = 0
    for ln in lines:
        x = 80
        for w in ln:
            tk = words[k]["t0"]; k += 1
            ww = f.measureText(w)
            if t >= tk:
                a = clamp((t - tk) / 0.05)
                col = RED if norm(w) in red else WHITE
                if col == RED:
                    c.drawString(w, x, y, f, paint(RED, 200 * a, blur=16))
                c.drawString(w, x, y, f, paint(col, 255 * a))
            x += ww + f.measureText(" ")
        y += f.getSize() * 1.13


def s_spot(c, t, dur, p, k):
    cx = W / 2
    spotlight(c, cx, ease(t / 0.3))
    floor(c)
    pose = p.get("pose", "stand")
    pr = p.get("prop", "none")
    fx = cx - 150 if pr not in ("none", "start") else cx
    if pose == "walk":
        fx = cx - 260 + 380 * ease(k)
    if pr != "none":
        prop(c, pr, cx + 150 if pr not in ("start",) else cx + 230, t, k, p)
    figure(c, fx, FLOOR, 1.0, pose, t * 9)


def s_ring(c, t, dur, p, k):
    cx, cy, R = W / 2 + 90, 1130, 290
    red_bg(c, cx, cy)
    floor(c)
    glowdraw(lambda q: c.drawCircle(cx, cy, R, q), WHITE, 12, g=22)
    rot = t * 140
    for i in range(3):
        a0 = rot + i * 120
        r = skia.Rect.MakeLTRB(cx - R, cy - R, cx + R, cy + R)
        glowdraw(lambda q, a0=a0: c.drawArc(r, a0, 22, False, q), RED, 14, g=20)
    cnt = p.get("count")
    s = str(p.get("center", ""))
    if cnt:
        s = str(int(round(cnt[0] + (cnt[1] - cnt[0]) * ease(k / 0.8))))
    if s:
        f = skia.Font(TF_BLACK, min(130, 130 * 380 / max(1, skia.Font(TF_BLACK, 130).measureText(s))))
        c.drawString(s, cx - f.measureText(s) / 2, cy + f.getSize() * 0.36, f, paint(WHITE, 120, blur=14))
        c.drawString(s, cx - f.measureText(s) / 2, cy + f.getSize() * 0.36, f, paint(WHITE))
    figure(c, 190, FLOOR, 0.95, p.get("pose", "stand"), t * 8)


def s_crowd(c, t, dur, p, k):
    rows, cols = p.get("rows", 4), p.get("cols", 5)
    lit = p.get("lit", 0.5)
    n = rows * cols
    order = sorted(range(n), key=lambda i: (i * 7919) % n)
    nlit = int(round(n * lit))
    for i in range(n):
        r, q = divmod(i, cols)
        x = W / 2 + (q - (cols - 1) / 2) * 170
        y = 900 + r * 190
        app = clamp((k * 3) - r * 0.25)
        if app <= 0:
            continue
        on = order.index(i) < nlit and k > 0.45
        figure(c, x, y, 0.42, "slump" if on else "stand", 0, RED if on else WHITE, 255 * app)
    if p.get("note"):
        f = skia.Font(TF_BOLD, 40)
        s = p["note"]
        c.drawString(s, W / 2 - f.measureText(s) / 2, 900 + rows * 190 + 30, f, paint(DIM))


def hourglass(c, x, y, rot):
    c.save(); c.translate(x, y); c.rotate(rot)
    path = skia.Path()
    path.moveTo(-60, -90); path.lineTo(60, -90); path.lineTo(-60, 90); path.lineTo(60, 90); path.close()
    glowdraw(lambda q: c.drawPath(path, q), WHITE, 7)
    c.restore()


def s_days(c, t, dur, p, k):
    cy = 1100
    flip = 180 * ease((t % 1.0) / 0.4)
    hourglass(c, 220, cy, flip)
    hourglass(c, W - 220, cy, -flip)
    a, b = p.get("from", 1), p.get("to", 30)
    d = int(round(a + (b - a) * ease(k / 0.85)))
    r = skia.Rect.MakeLTRB(W / 2 - 140, cy - 150, W / 2 + 140, cy + 150)
    c.drawRoundRect(r, 26, 26, paint(WHITE, 120, blur=18))
    c.drawRoundRect(r, 26, 26, paint(WHITE))
    c.drawRoundRect(skia.Rect.MakeLTRB(W / 2 - 140, cy - 150, W / 2 + 140, cy - 70), 26, 26, paint((20, 20, 24)))
    c.drawRect(skia.Rect.MakeLTRB(W / 2 - 140, cy - 100, W / 2 + 140, cy - 70), paint((20, 20, 24)))
    f = skia.Font(TF_BOLD, 40)
    lab = p.get("label", "TODAY")
    c.drawString(lab, W / 2 - f.measureText(lab) / 2, cy - 96, f, paint(WHITE))
    f2 = skia.Font(TF_BLACK, 150)
    s = str(d)
    c.drawString(s, W / 2 - f2.measureText(s) / 2, cy + 105, f2, paint((16, 16, 20)))


def star(c, x, y, r, a=255):
    path = skia.Path()
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        (path.moveTo if i == 0 else path.lineTo)(x + rr * math.cos(ang), y + rr * math.sin(ang))
    path.close()
    c.drawPath(path, paint(WHITE, a * 0.8, blur=22))
    c.drawPath(path, paint(WHITE, a))


def s_path(c, t, dur, p, k):
    n, x0, x1, y = 6, 110, 800, FLOOR
    seg = (x1 - x0) / n
    prog = ease(k / 0.9)
    for i in range(n):
        on = prog * n > i + 0.5
        r = skia.Rect.MakeLTRB(x0 + i * seg + 8, y + 14, x0 + (i + 1) * seg - 8, y + 44)
        c.drawRoundRect(r, 6, 6, paint(WHITE, 255 if on else 60) if on else paint(WHITE, 140, 4))
        if on:
            c.drawRoundRect(r, 6, 6, paint(WHITE, 120, blur=14))
    star(c, 930, y - 160, 70, 255)
    f = skia.Font(TF_BOLD, 34)
    if p.get("goal"):
        s = p["goal"]; c.drawString(s, min(W - 30 - f.measureText(s) / 2, 930) - f.measureText(s) / 2, y - 270, f, paint(WHITE, 220))
    if p.get("note"):
        s = p["note"]; c.drawString(s, W / 2 - f.measureText(s) / 2, y + 110, f, paint(DIM))
    figure(c, x0 + 30 + (x1 - x0 - 30) * prog, y, 0.8, "walk" if 0.02 < prog < 0.98 else "stand", t * 10)


def s_burst(c, t, dur, p, k):
    cx, cy = W / 2 - 120, 1250
    fade = 1 - ease((k - 0.35) / 0.25)
    for i in range(16):
        ang = i * math.pi / 8 + 0.2
        r0, r1 = 190, 190 + 120 + 40 * math.sin(t * 7 + i)
        if fade > 0:
            c.drawLine(cx + r0 * math.cos(ang), cy - 130 + r0 * math.sin(ang), cx + r1 * math.cos(ang), cy - 130 + r1 * math.sin(ang),
                       paint(DIM, 200 * fade, 5))
    figure(c, cx, cy, 0.9)
    ar = ease((k - 0.5) / 0.3)
    if ar > 0:
        x2 = cx + 60 + 420 * ar
        glowdraw(lambda q: c.drawLine(cx + 60, cy - 130, x2, cy - 130, q), WHITE, 9)
        glowdraw(lambda q: (c.drawLine(x2, cy - 130, x2 - 34, cy - 160, q), c.drawLine(x2, cy - 130, x2 - 34, cy - 100, q)), WHITE, 9)
        if p.get("arrow"):
            f = skia.Font(TF_BOLD, 40)
            s = p["arrow"]
            c.drawString(s, cx + 480 - f.measureText(s), cy - 66, f, paint(WHITE, 255 * clamp((ar - 0.6) / 0.4)))


def s_tall(c, t, dur, p, k):
    """Core Confidence: the hero next to taller friends; he rises by `cm` on glowing insoles (`label` above)."""
    spotlight(c, W / 2, 0.8)
    floor(c)
    others = p.get("others", 2)
    xs = [W / 2 + (i - others / 2) * 250 for i in range(others + 1)]
    hero = others // 2
    cm = p.get("cm", 5)
    up = ease((k - 0.35) / 0.3) * cm * 9
    for i, x in enumerate(xs):
        if i == hero:
            if up > 0:
                c.drawRoundRect(skia.Rect.MakeLTRB(x - 50, FLOOR - up, x + 50, FLOOR), 8, 8, paint((255, 196, 60), 200, blur=14))
                c.drawRoundRect(skia.Rect.MakeLTRB(x - 50, FLOOR - up, x + 50, FLOOR), 8, 8, paint((255, 196, 60)))
            figure(c, x, FLOOR - up, 1.0, "stand" if up > 0 else p.get("pose", "slump"))
        else:
            figure(c, x, FLOOR, 1.18, "stand", 0, DIM, 255)
    if up > 0:
        f = skia.Font(TF_BLACK, 70)
        s = f"+{cm} CM"
        x = xs[hero]
        c.drawString(s, x - f.measureText(s) / 2, FLOOR - up - 330, f, paint((255, 196, 60), 180, blur=14))
        c.drawString(s, x - f.measureText(s) / 2, FLOOR - up - 330, f, paint((255, 196, 60)))


GREEN = (60, 230, 120)


def _tag(c, x, y, text, col, a=255):
    """Rounded stat card (e.g. 5'4 in red, 5'8 in green) centred at x, bottom at y."""
    f = skia.Font(TF_BLACK, 64)
    w = f.measureText(text) + 56
    r = skia.Rect.MakeLTRB(x - w / 2, y - 92, x + w / 2, y)
    c.drawRoundRect(r, 18, 18, paint(col, 0.55 * a, blur=16))
    c.drawRoundRect(r, 18, 18, paint(col, a))
    c.drawString(text, x - f.measureText(text) / 2, y - 24, f, paint((0, 0, 0), a))


def s_versus(c, t, dur, p, k):
    """Split-screen comparison (owner request 2026-12-14, after the vidIQ outlier analysis):
    left = the hard / wrong way (red, figure slumps), right = the better way (white/green, figure rises
    with a glow burst at `turn` share of the scene). Params: left, right (column labels), tags [l, r]
    (stat cards over the figures, e.g. ["5'4", "5'8"]), turn (0..1, default 0.45), rise (px, default 0)."""
    L, R = W * 0.27, W * 0.73
    c.drawLine(W / 2, 760, W / 2, FLOOR, paint(WHITE, 60, 3))
    floor(c)
    f = skia.Font(TF_BLACK, 58)
    for x, lab, col in ((L, p.get("left", ""), RED), (R, p.get("right", ""), WHITE)):
        if lab:
            c.drawString(lab, x - f.measureText(lab) / 2, 840, f, paint(col, 150, blur=12))
            c.drawString(lab, x - f.measureText(lab) / 2, 840, f, paint(col))
    turn = p.get("turn", 0.45)
    kk = ease((k - turn) / 0.18)
    # left: struggles, then slumps
    figure(c, L, FLOOR, 1.15, "slump" if k > turn * 0.5 else "stand", 0, (200, 200, 210))
    # right: dim until the turn, then a burst + glow and an optional rise
    rise = p.get("rise", 0) * kk
    if kk > 0:
        p2 = skia.Paint(AntiAlias=True)
        p2.setShader(skia.GradientShader.MakeRadial(skia.Point(R, FLOOR - 150 - rise), 380, [C(255, 255, 255, 70 * kk), C(0, 0, 0, 0)]))
        c.drawRect(skia.Rect.MakeWH(W, H), p2)
        if kk < 1:
            for i in range(10):
                a = i * 36 + 8
                r0, r1 = 160 + 260 * kk, 230 + 330 * kk
                cx, cy = R, FLOOR - 150 - rise
                c.drawLine(cx + r0 * math.cos(math.radians(a)), cy + r0 * math.sin(math.radians(a)),
                           cx + r1 * math.cos(math.radians(a)), cy + r1 * math.sin(math.radians(a)), paint(WHITE, 220 * (1 - kk), 6))
    if rise > 0:
        c.drawRoundRect(skia.Rect.MakeLTRB(R - 50, FLOOR - rise, R + 50, FLOOR), 8, 8, paint((255, 196, 60), 200, blur=14))
        c.drawRoundRect(skia.Rect.MakeLTRB(R - 50, FLOOR - rise, R + 50, FLOOR), 8, 8, paint((255, 196, 60)))
    figure(c, R, FLOOR - rise, 1.15, "stand", 0, WHITE, 110 + 145 * kk)
    tags = p.get("tags")
    if tags:
        _tag(c, L, FLOOR - 390, tags[0], RED)
        _tag(c, R, FLOOR - 390 - rise, tags[1], GREEN if kk > 0 or not p.get("rise") else DIM)


_MX_WORDS = ["9-5", "ALARM", "BOSS", "BILLS", "SCROLL", "REPEAT", "TRAFFIC", "SAME DAY", "OVERTIME", "WAIT"]


def s_matrix(c, t, dur, p, k):
    """'Me and bro escaping the matrix' (owner theme 2026-12-14): falling columns of daily-routine words
    and digits; two figures (labels `hero`, `friend`, default YOU / BRO). At `turn` (0..1, default 0.5) a
    glowing gap opens in the code wall and, if `escape` is true, they walk out through it.
    `wall_words` overrides the falling words."""
    words = p.get("wall_words", _MX_WORDS)
    f = skia.Font(TF_BOLD, 34)
    cols = 11
    for i in range(cols):
        x = 40 + i * 96
        speed = 260 + (i * 73) % 180
        off = (t * speed + i * 211) % 260
        for j in range(-1, 9):
            y = 600 + j * 130 + off
            if y > FLOOR - 20 or y < 560:
                continue
            w = words[(i * 7 + j * 3) % len(words)] if (i + j) % 3 == 0 else "01"[(i + j) % 2]
            a = 70 + 90 * ((j + i) % 3 == 0)
            col = RED if (i + j) % 5 == 0 else DIM
            c.save(); c.translate(x, y); c.rotate(90)
            c.drawString(w, 0, 0, f, paint(col, a))
            c.restore()
    floor(c)
    turn = p.get("turn", 0.5)
    kk = ease((k - turn) / 0.25)
    gx = W / 2
    if kk > 0:
        gw = 60 + 200 * kk
        r = skia.Rect.MakeLTRB(gx - gw / 2, 760, gx + gw / 2, FLOOR)
        c.drawRect(r, paint((0, 0, 0)))
        c.drawRect(r, paint(WHITE, 160 * kk, blur=40))
        c.drawRect(skia.Rect.MakeLTRB(gx - gw / 2 + 14, 774, gx + gw / 2 - 14, FLOOR), paint(WHITE, 230 * kk))
    walk = p.get("escape", False) and kk > 0
    m = ease((k - turn - 0.15) / 0.5) if walk else 0
    lf = skia.Font(TF_BLACK, 46)
    for i, (lab, x0) in enumerate(((p.get("hero", "YOU"), gx - 260), (p.get("friend", "BRO"), gx + 260))):
        if not lab and i == 1:
            continue
        x = x0 + (gx - x0) * m
        a = 255 * (1 - clamp((m - 0.85) / 0.15))
        figure(c, x, FLOOR, 1.0, "walk" if walk else p.get("pose", "stand"), t * 9, WHITE, a)
        if lab and a > 30:
            c.drawString(lab, x - lf.measureText(lab) / 2, FLOOR - 330, lf, paint(RED if i == 0 else WHITE, a))


SETS = {"matrix": s_matrix, "versus": s_versus, "tall": s_tall, "spot": s_spot, "ring": s_ring, "crowd": s_crowd, "days": s_days, "path": s_path, "burst": s_burst}


def render(kind, t, dur, p, words):
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    c.clear(C(0, 0, 0))
    # camera punch on the cut + small shake
    z = 1 + 0.07 * (1 - ease(t / 0.28))
    sh = 10 * (1 - clamp(t / 0.18)) * math.sin(t * 90)
    c.save()
    c.translate(W / 2 + sh, H / 2)
    c.scale(z, z)
    c.translate(-W / 2, -H / 2)
    red = {norm(w) for w in p.get("red", [])}
    k = t / max(dur, 0.1)
    if kind == "words":
        s_words(c, t, dur, p, words, red)
    else:
        SETS[kind](c, t, dur, p, k)
        lines = p.get("lines")
        if lines:
            times = word_times(lines, words, 0.0)
            if p.get("instant"):
                times = [0.0] * len(times)
            kinetic(c, t, lines, times, red, y0=p.get("y", 360), size=p.get("size", 104))
    c.restore()
    arr = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
    return Image.fromarray(arr[..., :3].copy())
