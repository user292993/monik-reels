"""Dark true-crime scenes for the YouTube channel (owner request 2026-12-15): many fast shots, constant motion.

A scene of type "horror" holds a list of `shots`; every shot is its own set + animation + transition, so the
picture changes every ~1-1.5 s. Nothing graphic is ever drawn: only silhouettes, light, objects and text.

Shot: {"set": ..., "at": "<spoken word that starts it>", "lines": [1-2 short ALL CAPS lines], "red": [words], "fx": [sounds], ...params}
Sets: tv (inner: man|static|text), stage (pick 0-2, reveal), wall, street (near 0-1), corridor (near), eyes, smile, door (man),
      words (text), board (n), photos (n), file (name, stamp), bars, clock, heart (flat), year (from, to), locker, figure (reveal),
      floppy (label), screen (rows: 1-3 short typed lines, the last one turns red)
"""
import math, random, re
import numpy as np
import skia
from PIL import Image
from neon import C, paint, clamp, ease, norm, kinetic, word_times, TF_BLACK, TF_BOLD, W, H

WHITE, RED, ICE, DIM = (255, 255, 255), (235, 22, 38), (150, 175, 205), (70, 82, 100)
R_ = skia.Rect.MakeLTRB
FLOOR = 1390


def rad(c, cx, cy, r, col, a):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(cx, cy), r, [C(*col, a), C(*col, 0)]))
    c.drawRect(R_(-200, -200, W + 200, H + 200), p)


def vgrad(c, top, bot, y0=0, y1=H):
    p = skia.Paint()
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [C(*top), C(*bot)]))
    c.drawRect(R_(-200, y0, W + 200, y1), p)


def txt(c, s, x, y, size, col=WHITE, a=255, tf=None, glow=0, align="c"):
    f = skia.Font(tf or TF_BLACK, size)
    x0 = x - f.measureText(s) / 2 if align == "c" else x
    if glow:
        c.drawString(s, x0, y, f, paint(col, a * 0.8, blur=glow))
    c.drawString(s, x0, y, f, paint(col, a))


def fog(c, t, y=FLOOR, a=34):
    for i in range(5):
        x = (i * 330 + t * (30 + 14 * i)) % (W + 700) - 350
        c.drawOval(R_(x - 380, y - 90 + 24 * (i % 3), x + 380, y + 110), paint(ICE, a, blur=60))


def person(c, x, y, s=1.0, col=(6, 8, 12), rim=ICE, rim_a=150, eyes=0, hair=False, a=255):
    """Full silhouette, feet at (x, y), about 560*s tall, with a cold rim light; `eyes` 0..1 = glowing eyes."""
    p = skia.Path()
    p.moveTo(x - 34 * s, y); p.lineTo(x - 62 * s, y - 250 * s); p.lineTo(x - 92 * s, y - 250 * s)
    p.cubicTo(x - 108 * s, y - 380 * s, x - 104 * s, y - 432 * s, x - 32 * s, y - 446 * s)
    p.lineTo(x + 32 * s, y - 446 * s)
    p.cubicTo(x + 104 * s, y - 432 * s, x + 108 * s, y - 380 * s, x + 92 * s, y - 250 * s)
    p.lineTo(x + 62 * s, y - 250 * s); p.lineTo(x + 34 * s, y); p.lineTo(x + 4 * s, y); p.lineTo(x, y - 200 * s)
    p.lineTo(x - 4 * s, y); p.close()
    head = skia.Path(); head.addOval(R_(x - 46 * s, y - 566 * s, x + 46 * s, y - 448 * s))
    neck = R_(x - 20 * s, y - 470 * s, x + 20 * s, y - 430 * s)
    if hair:
        h = skia.Path(); h.addRoundRect(R_(x - 60 * s, y - 578 * s, x + 60 * s, y - 400 * s), 56 * s, 60 * s)
        head.addPath(h)
    for q in (paint(rim, rim_a, 9 * s, blur=10), paint(rim, rim_a, 4 * s)):
        c.drawPath(p, q); c.drawPath(head, q)
    c.drawPath(p, paint(col, a)); c.drawRect(neck, paint(col, a)); c.drawPath(head, paint(col, a))
    if eyes > 0:
        for dx in (-17, 17):
            c.drawCircle(x + dx * s, y - 512 * s, 13 * s, paint(RED, 220 * eyes, blur=12))
            c.drawCircle(x + dx * s, y - 512 * s, 5.5 * s, paint((255, 225, 225), 255 * eyes))


def portrait(c, x, y, w, seed, rot=0.0, a=255, q=False, hair=None):
    """Polaroid with an anonymous silhouette."""
    r = random.Random(seed)
    c.save(); c.translate(x, y); c.rotate(rot)
    h = w * 1.2
    c.drawRect(R_(-w / 2 + 8, -h / 2 + 12, w / 2 + 8, h / 2 + 12), paint((0, 0, 0), 170 * a / 255, blur=14))
    c.drawRect(R_(-w / 2, -h / 2, w / 2, h / 2), paint((214, 208, 194), a))
    box = R_(-w / 2 + w * .07, -h / 2 + w * .07, w / 2 - w * .07, h / 2 - w * .24)
    g = r.randint(46, 84)
    c.drawRect(box, paint((g, g + 6, g + 14), a))
    c.save(); c.clipRect(box)
    cy = -h * 0.06
    if hair if hair is not None else r.random() < .8:
        c.drawRoundRect(R_(-w * .2, cy - w * .3, w * .2, cy + w * .2), w * .18, w * .18, paint((20, 20, 26), a))
    c.drawOval(R_(-w * .14, cy - w * .24, w * .14, cy + w * .1), paint((24, 25, 32), a))
    c.drawOval(R_(-w * .34, cy + w * .14, w * .34, cy + w * .8), paint((16, 17, 22), a))
    c.restore()
    if q:
        txt(c, "?", 0, cy + w * .16, w * .5, RED, a, glow=10)
    c.restore()


# ------------------------------------------------------------------ sets: f(c, t, d, k, p)
def s_tv(c, t, d, k, p):
    rad(c, W / 2, 930, 900, (60, 90, 130), 90)
    L, T, RR, B = 130, 610, 950, 1250
    c.drawRoundRect(R_(L - 50, T - 50, RR + 50, B + 110), 50, 50, paint((34, 27, 24)))
    c.drawRoundRect(R_(L - 50, T - 50, RR + 50, B + 110), 50, 50, paint((92, 74, 62), 255, 6))
    for i in range(2):
        c.drawCircle(RR - 40 - i * 80, B + 62, 22, paint((120, 100, 84)))
    for s in (-1, 1):
        c.drawLine(W / 2, T - 50, W / 2 + s * 170, T - 235, paint((130, 130, 140), 255, 7))
    scr = skia.RRect.MakeRectXY(R_(L, T, RR, B), 60, 60)
    c.save(); c.clipRRect(scr, True)
    inner = p.get("inner", "man")
    if inner == "static":
        rg = np.random.default_rng(int(t * 15))
        for yy in range(T, B, 32):
            for xx in range(L, RR, 41):
                v = int(rg.integers(20, 190)); c.drawRect(skia.Rect.MakeXYWH(xx, yy, 41, 32), paint((v, v, v + 12)))
    else:
        for i in range(9):
            c.drawRect(skia.Rect.MakeXYWH(L + i * 92, T, 92, B - T), paint([(168, 84, 38), (196, 138, 52), (120, 46, 52)][i % 3]))
        rad(c, W / 2, 960, 420, (255, 235, 190), 120)
        if inner == "man":
            person(c, W / 2, B + 190 + 8 * math.sin(t * 5), 1.22, rim=(255, 225, 180), eyes=clamp((k - .55) / .2) if p.get("reveal") else 0)
        else:
            txt(c, p.get("text", "WINNER"), W / 2, 970, 150 * (1 + .04 * math.sin(t * 9)), (255, 240, 190), glow=20)
    by = T + ((t * 420) % (B - T))
    c.drawRect(R_(L, by, RR, by + 60), paint(WHITE, 26, blur=10))
    for yy in range(T, B, 8):
        c.drawLine(L, yy, RR, yy, paint((0, 0, 0), 90, 3))
    c.restore()
    c.drawRRect(scr, paint((190, 215, 255), 60, 10, blur=14))


def s_stage(c, t, d, k, p):
    vgrad(c, (34, 10, 14), (6, 4, 8), 0, FLOOR)
    pick, rv = p.get("pick", -1), clamp((k - .35) / .25) if p.get("reveal") else 0
    for i in range(12):
        c.drawRect(R_(i * 92 - 10, 560, i * 92 + 40, FLOOR), paint((86, 16, 24), 120, blur=10))
    for i in range(3):
        x = 210 + i * 330
        on = pick == i and k > .12
        path = skia.Path(); path.moveTo(x - 30, 480); path.lineTo(x + 30, 480); path.lineTo(x + 170, FLOOR); path.lineTo(x - 170, FLOOR); path.close()
        c.drawPath(path, paint(RED if on and rv else (255, 236, 200), 95 if on else 26 if pick >= 0 else 50, blur=18))
        person(c, x, FLOOR + 4, .86, rim=RED if on and rv else (255, 230, 190), rim_a=230 if on else 90, eyes=rv if on else 0)
        c.drawCircle(x, FLOOR - 200, 46, paint((240, 235, 220), 255 if on or pick < 0 else 110))
        txt(c, str(i + 1), x, FLOOR - 176, 66, (150, 10, 20), 255 if on or pick < 0 else 110)
    c.drawRect(R_(-100, FLOOR, W + 100, H), paint((10, 7, 10)))


def s_wall(c, t, d, k, p):
    rad(c, 270, 950, 520, (255, 225, 170), 90); rad(c, 810, 950, 520, (150, 10, 24), 60 + 110 * k)
    c.drawRect(R_(-100, FLOOR, W + 100, H), paint((9, 9, 12)))
    person(c, 265, FLOOR, 1.12, rim=(255, 230, 190), hair=True)
    person(c, 815 - 50 * ease(k), FLOOR, 1.25, rim=RED, rim_a=200, eyes=clamp((k - .4) / .2))
    c.drawRect(R_(W / 2 - 26, 560, W / 2 + 26, FLOOR), paint((36, 38, 48)))
    c.drawRect(R_(W / 2 - 26, 560, W / 2 + 26, FLOOR), paint(ICE, 120, 4))


def s_street(c, t, d, k, p):
    vgrad(c, (8, 14, 26), (20, 28, 42), 0, FLOOR)
    for i in range(7):
        h = 260 + (i * 137) % 330
        c.drawRect(R_(i * 170 - 60, FLOOR - h - 200, i * 170 + 96, FLOOR), paint((5, 8, 14)))
        if i % 3 == 1:
            c.drawRect(skia.Rect.MakeXYWH(i * 170, FLOOR - h - 120, 30, 44), paint((220, 180, 90), 130))
    lx = 760
    fl = .45 if int(t * 5) % 7 == 3 else 1
    c.drawRect(R_(lx - 8, 640, lx + 8, FLOOR), paint((20, 24, 32)))
    path = skia.Path(); path.moveTo(lx - 110, 650); path.lineTo(lx - 20, 650); path.lineTo(lx + 120, FLOOR); path.lineTo(lx - 360, FLOOR); path.close()
    c.drawPath(path, paint((255, 214, 140), 70 * fl, blur=22)); rad(c, lx - 64, 650, 190, (255, 214, 140), 210 * fl)
    n0 = p.get("near", 0)
    step = n0 + int(k * 3) * .16
    s = .62 + step
    person(c, lx - 130 - 130 * step, FLOOR + 50 * step, s, rim=(255, 214, 140), eyes=clamp(step * 1.6 - .2))
    c.drawRect(R_(-100, FLOOR + 60, W + 100, H), paint((8, 11, 18)))
    r = random.Random(4)
    for i in range(90):
        x, y0, sp = r.uniform(-50, W + 150), r.uniform(0, H), r.uniform(1500, 2300)
        y = (y0 + t * sp) % (H + 100) - 50
        c.drawLine(x, y, x - 14, y + 64, paint(ICE, 80, 3))
    fog(c, t, FLOOR + 40)


def s_corridor(c, t, d, k, p):
    cx, cy = W / 2, 930
    mv = (t * 1.1) % 1.0
    flick = .3 if int(t * 6) % 5 == 2 else 1
    for i in range(9, -1, -1):
        z = (i + 1 - mv) * .52 + .16
        w, h = 330 / z, 500 / z
        b = clamp(1.1 - z / 4.2)
        c.drawRect(R_(cx - w, cy - h, cx + w, cy + h), paint((int(40 + 60 * b), int(52 + 70 * b), int(66 + 84 * b)), 230 * b * flick, 16 / z))
        if i % 2 == 0:
            c.drawOval(R_(cx - 46 / z, cy - h + 4, cx + 46 / z, cy - h + 26 / z), paint((215, 232, 255), 230 * flick * b, blur=8))
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.drawLine(cx + sx * 64, cy + sy * 96, cx + sx * 900, cy + sy * 1360, paint(DIM, 150 * flick, 4))
    rad(c, cx, cy, 420, (120, 150, 190), 70 * flick)
    c.drawRect(R_(cx - 64, cy - 96, cx + 64, cy + 96), paint((4, 5, 8)))
    s = (.16 + p.get("near", 0)) + (.5 * ease(k) ** 2 if p.get("man", True) else 0)
    if p.get("man", True):
        person(c, cx, cy + 96 + 520 * (s - .16), s * 1.5, rim=ICE, rim_a=170 * flick, eyes=1)


def s_eyes(c, t, d, k, p):
    rad(c, W / 2, 950, 620, (110, 8, 18), 80 + 60 * math.sin(t * 4) ** 2)
    op = ease(t / .22) * (0.05 if .52 < (k % 1) < .58 else 1)
    look = 34 * math.sin(t * 2.6)
    for sx in (-1, 1):
        x, y = W / 2 + sx * 210, 950
        e = skia.Path(); hh = 92 * op
        e.moveTo(x - 160, y + sx * 10); e.quadTo(x - sx * 30, y - hh * 1.5, x + 160, y - sx * 10); e.quadTo(x, y + hh * 1.5, x - 160, y + sx * 10); e.close()
        c.drawPath(e, paint((255, 60, 70), 150, blur=26)); c.drawPath(e, paint((232, 226, 220)))
        c.save(); c.clipPath(e, True)
        c.drawCircle(x + look, y, 66, paint((120, 12, 20))); c.drawCircle(x + look, y, 34 - 8 * k, paint((0, 0, 0)))
        c.drawCircle(x + look - 18, y - 20, 10, paint(WHITE)); c.restore()
        c.drawLine(x - sx * 170, y - 60 * op, x + sx * 170, y - 130 * op - 30, paint((2, 2, 4), 255, 52))


def s_smile(c, t, d, k, p):
    """Hooded face leaning out of the dark; the grin slowly grows too wide."""
    rad(c, W / 2, 900, 760, (150, 18, 30), 110)
    cx, cy = W / 2, 940 - 14 * k
    hood = skia.Path(); hood.moveTo(cx - 560, 2100); hood.cubicTo(cx - 470, 1280, cx - 400, 1240, cx - 350, 1010)
    hood.cubicTo(cx - 360, 640, cx - 190, 470, cx, 440); hood.cubicTo(cx + 190, 470, cx + 360, 640, cx + 350, 1010)
    hood.cubicTo(cx + 400, 1240, cx + 470, 1280, cx + 560, 2100); hood.close()
    c.drawPath(hood, paint((190, 60, 70), 190, 16, blur=16)); c.drawPath(hood, paint((15, 16, 22)))
    face = skia.Path(); face.addOval(R_(cx - 225, cy - 330, cx + 225, cy + 330))
    c.drawPath(face, paint((2, 2, 4)))
    c.save(); c.clipPath(face, True); c.drawOval(R_(cx - 190, cy - 120, cx + 190, cy + 420), paint((120, 130, 150), 70, blur=60)); c.restore()
    bl = .1 if .46 < k < .52 else 1
    for sx in (-1, 1):
        x, y = cx + sx * 92, cy - 60
        c.drawOval(R_(x - 34, y - 24 * bl, x + 34, y + 24 * bl), paint(RED, 230, blur=20)); c.drawOval(R_(x - 13, y - 13 * bl, x + 13, y + 13 * bl), paint((255, 235, 235)))
    g = ease(k / .75); w = 60 + 118 * g
    m = skia.Path(); m.moveTo(cx - w, cy + 120 - 70 * g); m.quadTo(cx, cy + 200 + 60 * g, cx + w, cy + 120 - 70 * g); m.quadTo(cx, cy + 150, cx - w, cy + 120 - 70 * g); m.close()
    c.drawPath(m, paint((236, 232, 222), 120, blur=16)); c.drawPath(m, paint((232, 228, 216)))
    c.save(); c.clipPath(m, True)
    for i in range(-8, 9):
        c.drawLine(cx + i * 23, cy, cx + i * 23, cy + 280, paint((20, 20, 26), 255, 5))
    c.restore()


def s_door(c, t, d, k, p):
    x0, x1, y0, y1 = 340, 740, 620, FLOOR
    op = ease(k / .75)
    c.drawRect(R_(-100, FLOOR, W + 100, H), paint((9, 10, 14)))
    lw = (x1 - x0) * op
    c.drawRect(R_(x0, y0, x1, y1), paint((2, 2, 3)))
    if lw > 2:
        c.drawRect(R_(x1 - lw, y0, x1, y1), paint((255, 226, 180), 235)); c.drawRect(R_(x1 - lw, y0, x1, y1), paint((255, 210, 150), 150, blur=50))
        fl = skia.Path(); fl.moveTo(x1 - lw, y1); fl.lineTo(x1, y1); fl.lineTo(x1 + 190, H); fl.lineTo(x1 - lw * 2.3, H); fl.close()
        c.drawPath(fl, paint((255, 220, 170), 80, blur=14))
        if p.get("man", True):
            c.save(); c.clipRect(R_(x1 - lw, y0, x1, H)); person(c, (x0 + x1) / 2 + 20, y1 + 6, 1.08, rim=(255, 220, 170), eyes=clamp((k - .6) / .2)); c.restore()
    dr = skia.Path(); dr.moveTo(x0, y0); dr.lineTo(x1 - lw, y0 + 46 * op); dr.lineTo(x1 - lw, y1 - 46 * op + 60 * op); dr.lineTo(x0, y1); dr.close()
    c.drawPath(dr, paint((44, 32, 28))); c.drawPath(dr, paint((90, 70, 60), 255, 5))
    c.drawCircle(x1 - lw - 34, (y0 + y1) / 2 + 30, 13, paint((200, 170, 90)))
    c.drawRect(R_(x0 - 22, y0 - 22, x1 + 22, y1), paint((70, 56, 50), 255, 22, cap=False))


def s_words(c, t, d, k, p):
    rad(c, W / 2, 900, 900, (150, 6, 18) if p.get("bg", "red") == "red" else (60, 80, 110), 120 + 60 * math.exp(-t * 5))
    ls = p.get("text", [""]); ls = ls if isinstance(ls, list) else [ls]
    red = {norm(w) for w in p.get("red", [])}
    sc = 1 + .9 * math.exp(-t * 14) + .05 * k
    sh = 16 * math.exp(-t * 7)
    for i, s in enumerate(ls):
        f = skia.Font(TF_BLACK, 200); sz = min(210, 200 * 900 / f.measureText(s))
        y = 930 + (i - (len(ls) - 1) / 2) * 210 + sz * .35
        c.save(); c.translate(W / 2 + sh * math.sin(t * 71 + i), y); c.scale(sc, sc)
        txt(c, s, 0, 0, sz, RED if norm(s.replace(" ", "")) in red or any(norm(w) in red for w in s.split()) else WHITE, glow=26); c.restore()


def s_board(c, t, d, k, p):
    c.drawRect(R_(-200, -200, W + 200, H + 200), paint((52, 37, 27)))
    rad(c, W / 2, 900, 760, (255, 210, 150), 70)
    pts = [(230, 700), (560, 640), (880, 740), (330, 1060), (680, 1030), (900, 1230), (210, 1330), (560, 1350)][: p.get("n", 7)]
    for i, (x, y) in enumerate(pts):
        if k > i * .055:
            portrait(c, x, y, 200, i + 3, (i * 37) % 17 - 8)
    for i in range(len(pts) - 1):
        q = clamp((k - .2 - i * .085) / .085)
        if q > 0:
            (a, b), (e, f) = pts[i], pts[i + 1]
            c.drawLine(a, b - 110, a + (e - a) * q, b - 110 + (f - b) * q, paint(RED, 255, 7))
            c.drawCircle(a, b - 110, 13, paint(RED))


def s_photos(c, t, d, k, p):
    vgrad(c, (16, 18, 24), (5, 6, 9)); rad(c, W / 2, 950, 700, (200, 215, 240), 60)
    n = p.get("n", 14); r = random.Random(p.get("seed", 8))
    for i in range(n):
        x, y, rot = r.uniform(170, 910), r.uniform(640, 1330), r.uniform(-24, 24)
        q = clamp((k - i * .8 / n) / .1)
        if q > 0:
            portrait(c, x, y - 500 * (1 - ease(q)), 250, i + 20, rot + 40 * (1 - q), q=p.get("unknown", False) and k > .15 + i * .8 / n)


def s_file(c, t, d, k, p):
    vgrad(c, (20, 18, 20), (8, 8, 10)); rad(c, W / 2, 900, 800, (255, 220, 160), 70)
    c.save(); c.translate(W / 2, 960); c.rotate(-4 + 2 * k)
    c.drawRect(R_(-400, -370, 400, 400), paint((0, 0, 0), 180, blur=24)); c.drawRect(R_(-410, -390, 390, 380), paint((188, 158, 104)))
    c.drawRect(R_(-370, -340, 370, 350), paint((232, 226, 210)))
    portrait(c, -220, -150, 210, 99, -3, hair=False)
    nm = p.get("name", "UNKNOWN"); sh = nm[: int(clamp(k / .55) * len(nm)) + 1]
    for i, w in enumerate(sh.split(" ")):
        txt(c, w, -70, -200 + i * 92, 74, (24, 22, 24), align="l")
    for i in range(5):
        w = [640, 560, 610, 430, 590][i]; c.drawRect(R_(-320, 60 + i * 50, -320 + w * clamp((k - .1 * i) * 2), 80 + i * 50), paint((26, 24, 26) if i in (1, 3) else (150, 144, 134)))
    if p.get("stamp") and k > .55:
        q = ease((k - .55) / .12); c.rotate(-12); sc = 2.2 - 1.2 * q; c.scale(sc, sc)
        f = skia.Font(TF_BLACK, 84); w = f.measureText(p["stamp"])
        c.drawRect(R_(-w / 2 - 26, 130, w / 2 + 26, 250), paint(RED, 235 * q, 9)); txt(c, p["stamp"], 0, 220, 84, RED, 235 * q)
    c.restore()


def s_bars(c, t, d, k, p):
    rad(c, W / 2, 850, 620, (170, 190, 220), 80)
    c.drawRect(R_(-100, FLOOR, W + 100, H), paint((10, 11, 15)))
    person(c, W / 2, FLOOR, 1.25, rim=ICE, eyes=.7)
    dy = -1500 * (1 - ease(t / .28))
    for i in range(8):
        x = 90 + i * 130; c.drawRect(R_(x - 17, 420 + dy, x + 17, FLOOR + 60 + dy), paint((42, 47, 56))); c.drawRect(R_(x - 15, 420 + dy, x - 8, FLOOR + 60 + dy), paint((140, 152, 172)))
    for y in (560, 1300):
        c.drawRect(R_(-50, y + dy, W + 50, y + 36 + dy), paint((52, 58, 68)))


def s_clock(c, t, d, k, p):
    rad(c, W / 2, 930, 700, (150, 20, 30), 90)
    cx, cy, r = W / 2, 930, 300
    c.drawCircle(cx, cy, r, paint((226, 220, 204))); c.drawCircle(cx, cy, r, paint((30, 24, 22), 255, 26))
    for i in range(12):
        a = i * math.pi / 6; c.drawLine(cx + 236 * math.sin(a), cy - 236 * math.cos(a), cx + 264 * math.sin(a), cy - 264 * math.cos(a), paint((20, 20, 22), 255, 10))
    for L, w, sp, col in ((150, 16, .7, (20, 20, 22)), (215, 10, 5.5, (20, 20, 22)), (235, 5, 0, RED)):
        a = sp * t + 5.2 if sp else int(t * 6) * .52
        c.drawLine(cx, cy, cx + L * math.sin(a), cy - L * math.cos(a), paint(col, 255, w))


def s_heart(c, t, d, k, p):
    rad(c, W / 2, 930, 700, (110, 8, 18), 80)
    path = skia.Path(); flat = p.get("flat", False)
    for x in range(0, int(W * ease(k * 1.15)) + 1, 6):
        u = (x % 270) / 270; y = 930
        if not (flat and x > W * .55):
            y -= 250 * math.exp(-((u - .5) / .022) ** 2) - 130 * math.exp(-((u - .57) / .02) ** 2) + 30 * math.exp(-((u - .3) / .05) ** 2)
        (path.lineTo if x else path.moveTo)(x, y)
    c.drawPath(path, paint(RED, 190, 22, blur=18)); c.drawPath(path, paint((255, 120, 125), 255, 9))


def s_year(c, t, d, k, p):
    rad(c, W / 2, 930, 760, (70, 95, 130), 90)
    a, b = p.get("from", 2026), p.get("to", 1978); u = ease(k / .6); v = a + (b - a) * u
    for j in (-1, 0, 1):
        txt(c, str(int(round(v)) + j), W / 2, 1010 + j * 330 + ((v * 330) % 60 if u < .98 else 0), 330 if j == 0 else 210, WHITE if j == 0 else DIM, 255 if j == 0 else 90, glow=24 if j == 0 else 0)


def s_locker(c, t, d, k, p):
    x0, x1, y0, y1 = 170, 910, 600, FLOOR
    c.drawRect(R_(-100, FLOOR, W + 100, H), paint((10, 11, 15))); c.drawRect(R_(x0, y0, x1, y1), paint((3, 3, 5)))
    rad(c, W / 2, 1150, 460, (200, 30, 40), 90 * k); up = ease(k / .7) * 700
    c.save(); c.clipRect(R_(x0, y0, x1, y1))
    for i in range(11):
        portrait(c, 250 + (i * 173) % 600, 1280 - (i // 4) * 170, 170, i + 50, (i * 53) % 30 - 15)
    for yy in range(y0, y1, 56):
        c.drawRect(R_(x0, yy - up, x1, yy + 50 - up), paint((62, 70, 82))); c.drawRect(R_(x0, yy - up, x1, yy + 8 - up), paint((104, 114, 130)))
    c.restore(); c.drawRect(R_(x0, y0, x1, y1), paint((84, 92, 106), 255, 18, cap=False))


def s_figure(c, t, d, k, p):
    rad(c, W / 2, 850, 640, RED if p.get("reveal") else (150, 175, 205), 60 + 70 * k)
    c.drawRect(R_(-100, FLOOR, W + 100, H), paint((9, 10, 14)))
    person(c, W / 2, FLOOR, p.get("size", 1.3) * (1 + .06 * k), rim=RED if p.get("reveal") else ICE, rim_a=210, eyes=clamp((k - .3) / .15) if p.get("reveal") else 0, hair=p.get("hair", False))
    fog(c, t, FLOOR)


def s_floppy(c, t, d, k, p):
    """A floppy disk turning in the dark; `label` is handwritten on it."""
    rad(c, W / 2, 930, 760, (150, 20, 32), 70 + 70 * k)
    c.save(); c.translate(W / 2, 950); c.rotate(-13 + 15 * ease(k)); z = .92 + .12 * k; c.scale(z, z)
    c.drawRoundRect(R_(-322, -312, 350, 356), 26, 26, paint((0, 0, 0), 200, blur=26))
    b = skia.Path(); b.moveTo(-335, -335); b.lineTo(275, -335); b.lineTo(335, -275); b.lineTo(335, 335); b.lineTo(-335, 335); b.close()
    c.drawPath(b, paint((30, 36, 50))); c.drawPath(b, paint(ICE, 170, 6))
    c.drawRect(R_(-170, -335, 170, -120), paint((150, 160, 176))); c.drawRect(R_(50, -310, 120, -145), paint((24, 28, 38)))
    c.drawRect(R_(-255, -50, 255, 335), paint((226, 220, 204))); c.drawRect(R_(-255, -50, 255, 4), paint(RED))
    for i in range(4):
        c.drawLine(-225, 85 + i * 66, 225, 85 + i * 66, paint((150, 150, 160), 160, 3))
    s = p.get("label", "?"); f = skia.Font(TF_BLACK, 110); txt(c, s, 0, 196, min(150, 110 * 420 / f.measureText(s)), (24, 24, 30))
    c.restore()


def s_screen(c, t, d, k, p):
    """Old computer monitor in a dark room; `rows` are typed out, the last one lights up red."""
    rad(c, W / 2, 900, 860, (40, 130, 90), 80)
    c.drawRect(R_(-100, FLOOR, W + 100, H), paint((9, 10, 13)))
    c.drawRect(R_(430, 1240, 650, 1350), paint((58, 56, 50))); c.drawRoundRect(R_(300, 1340, 780, 1400), 18, 18, paint((72, 70, 62)))
    c.drawRoundRect(R_(90, 560, 990, 1270), 40, 40, paint((104, 100, 88))); c.drawRoundRect(R_(90, 560, 990, 1270), 40, 40, paint((150, 145, 128), 255, 6))
    c.save(); c.clipRRect(skia.RRect.MakeRectXY(R_(150, 620, 930, 1200), 34, 34), True)
    c.drawRect(R_(150, 620, 930, 1200), paint((4, 18, 13))); rad(c, W / 2, 900, 520, (40, 160, 105), 60)
    rows = p.get("rows", ["FILE"]); n = len(rows); tot = sum(len(r) for r in rows); left = int(clamp(k / .6) * tot) + 1
    for i, r in enumerate(rows):
        s = r[:max(0, left)]; left -= len(r)
        if not s:
            break
        f = skia.Font(TF_BLACK, 100); sz = min(116, 100 * 690 / f.measureText(r)); y = 910 + (i - (n - 1) / 2) * 160 + sz * .35
        last = i == n - 1 and n > 1
        txt(c, s, 195, y, sz, (255, 70, 80) if last else (130, 245, 185), glow=16, align="l")
        if left <= 0 and int(t * 5) % 2 == 0:
            c.drawRect(R_(205 + skia.Font(TF_BLACK, sz).measureText(s), y - sz * .7, 235 + skia.Font(TF_BLACK, sz).measureText(s), y), paint((130, 245, 185)))
    for yy in range(620, 1200, 8):
        c.drawLine(150, yy, 930, yy, paint((0, 0, 0), 80, 3))
    c.restore()


SETS = {n[2:]: f for n, f in list(globals().items()) if n.startswith("s_")}


def shot_times(scene, words, dur):
    """Start of every shot (s, relative to the scene): on its `at` word, the others spread evenly between."""
    sh = scene["shots"]; ts = [None] * len(sh); ts[0] = 0.0; j = 0
    for i, s in enumerate(sh):
        if s.get("at") and i:
            for q in range(j, len(words)):
                if norm(words[q]["w"]) == norm(s["at"]):
                    ts[i] = max(0.0, words[q]["t0"] - .04); j = q + 1; break
            else:
                raise SystemExit(f"shot word not spoken in scene: {s['at']!r}")
    ts.append(dur); i = 0
    while i < len(sh):
        n = next(q for q in range(i + 1, len(ts)) if ts[q] is not None)
        for q in range(i + 1, n):
            ts[q] = ts[i] + (ts[n] - ts[i]) * (q - i) / (n - i)
        i = n
    return ts


def render(scene, t, dur, words, first=False):
    ts = scene.setdefault("_ts", shot_times(scene, words, dur))
    i = max(q for q in range(len(ts) - 1) if t >= ts[q] or q == 0)
    p = scene["shots"][i]; st = t - ts[i]; d = max(.1, ts[i + 1] - ts[i]); k = clamp(st / d)
    g = scene.get("idx", 0) * 7 + i
    surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(C(0, 0, 0)); c.save()
    tr = g % 4; e = math.exp(-st * 13) if (i or not first) else 0.0
    z = 1.02 + .09 * k + (.28 * e if tr == 0 else 0)  # constant push-in, punch on the cut
    dx = (W * .7 * e if tr == 1 else -W * .7 * e if tr == 3 else 0) + 7 * math.sin(t * 2.3)
    c.translate(W / 2 + dx, H / 2 + 6 * math.sin(t * 1.7)); c.rotate(.6 * math.sin(t * 1.1 + g)); c.scale(z, z); c.translate(-W / 2, -H / 2)
    SETS[p["set"]](c, st, d, k, p)
    c.restore()
    if p.get("lines"):
        vg = skia.Paint(); vg.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 180), skia.Point(0, 620)], [C(0, 0, 0, 170), C(0, 0, 0, 0)])); c.drawRect(R_(0, 0, W, 620), vg)
        rel = [{"w": w["w"], "t0": w["t0"] - ts[i]} for w in words if w["t0"] >= ts[i] - .05]
        tm = [0.0] * 9 if (first and i == 0) or not rel else [min(x, d * .5) for x in word_times(p["lines"], rel, 0.0)]
        kinetic(c, st, p["lines"], tm, {norm(w) for w in p.get("red", [])}, y0=360, size=118)
    a = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3].copy()
    if tr == 2 and st < .14 and (i or not first):
        a = glitch(a, int(st * 30) + g * 9)  # glitch cut: torn bands + red/blue split
    return Image.fromarray(a)


def glitch(a, seed):
    r = np.random.default_rng(seed)
    for _ in range(9):
        y, h, s = int(r.integers(0, H - 170)), int(r.integers(40, 160)), int(r.integers(-120, 120))
        a[y: y + h] = np.roll(a[y: y + h], s, 1)
    a[..., 0] = np.roll(a[..., 0], 16, 1); a[..., 2] = np.roll(a[..., 2], -16, 1)
    return a
