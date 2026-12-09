"""Cartoon metaphor scenes (stick figures in suits, rat-race wheels, door, stairs, boulders, the top).
Drawn with skia (anti-aliased vectors). Each scene: draw(c, t, dur, p) where t = seconds into the scene,
dur = scene length, p = spec params. render(kind, t, dur, p) -> PIL.Image (1080x1920).
"""
import math, random
import numpy as np
import skia
from PIL import Image

W, H = 1080, 1920
FD = __file__.rsplit("/", 1)[0] + "/fonts/"
TF_BLACK = skia.Typeface.MakeFromFile(FD + "InterDisplay-Black.otf")
TF_BOLD = skia.Typeface.MakeFromFile(FD + "InterDisplay-ExtraBold.otf")
TF_MONO = skia.Typeface.MakeFromFile(FD + "DejaVuSansMono-Bold.ttf")


def C(r, g, b, a=255):
    return skia.ColorSetARGB(int(a), int(r), int(g), int(b))


def fill(col, a=255):
    return skia.Paint(Color=C(*col, a), AntiAlias=True)


def stroke(col, w, a=255, cap=True):
    p = skia.Paint(Color=C(*col, a), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w)
    if cap:
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(k):
    k = clamp(k)
    return k * k * (3 - 2 * k)


def lerp(a, b, k):
    return a + (b - a) * k


def vgrad(c, y0, y1, cols, x0=0, x1=W):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [C(*x) for x in cols]))
    c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), p)


def poly(c, pts, paint):
    path = skia.Path()
    path.moveTo(*pts[0])
    for q in pts[1:]:
        path.lineTo(*q)
    path.close()
    c.drawPath(path, paint)


def text(c, s, x, y, size, col=(255, 255, 255), tf=None, align="c", outline=0, ocol=(0, 0, 0), a=255):
    f = skia.Font(tf or TF_BLACK, size)
    w = f.measureText(s)
    dx = {"c": -w / 2, "l": 0, "r": -w}[align]
    base = y + size * 0.36
    if outline:
        c.drawString(s, x + dx, base, f, stroke(ocol, outline, a))
    c.drawString(s, x + dx, base, f, fill(col, a))
    return w


def fit_size(s, size, maxw, tf=None):
    w = skia.Font(tf or TF_BLACK, size).measureText(s)
    return size if w <= maxw else size * maxw / w


# ------------------------------------------------------------------ the character
SUIT, SUIT_D, SKIN, INK, TIE = (118, 118, 124), (88, 88, 94), (244, 244, 246), (22, 22, 26), (214, 34, 44)


def bubble(c, x, y, s, label, col=(255, 255, 255), tcol=(10, 10, 12)):
    size = 30 * s
    f = skia.Font(TF_BLACK, size)
    w = f.measureText(label) + 26 * s
    h = size * 1.45
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x - w / 2, y - h, x + w / 2, y), h / 2, h / 2), fill(col))
    poly(c, [(x - 8 * s, y - 1), (x + 8 * s, y - 1), (x, y + 10 * s)], fill(col))
    c.drawString(label, x - (w - 26 * s) / 2, y - h / 2 + size * 0.36, f, fill(tcol))


def person(c, x, y, s=1.0, phase=0.0, amp=0.0, face="front", label=None, rot=0.0, arms_up=0.0, bruise=0.0,
           suit=SUIT, tie=True, look=0.0, worried=False, crawl=0.0, label_col=(255, 255, 255)):
    """Feet at (x, y). s=1 -> ~330 px tall. phase/amp: walk cycle. rot: degrees around the feet (fall)."""
    c.save()
    c.translate(x, y)
    if rot:
        c.rotate(rot)
    c.scale(s, s)
    # shadow
    if abs(rot) < 30:
        c.drawOval(skia.Rect.MakeLTRB(-70, -12, 70, 12), fill((0, 0, 0), 55))
    hip, sh = -118, -258
    lw, aw = 19, 16
    sw = amp * math.sin(phase)
    bob = -abs(math.sin(phase)) * 10 * amp * (1 - crawl)
    c.translate(0, bob)
    dark = tuple(int(v * 0.55) for v in suit)
    # legs
    for side, k in ((-1, 1), (1, -1)):
        a = k * sw * 0.9
        kx = side * 16 + math.sin(a) * 60
        fx = side * 16 + math.sin(a) * 118
        fy = hip + math.cos(a) * 118
        path = skia.Path()
        path.moveTo(side * 18, hip)
        path.lineTo(kx, hip + 60)
        path.lineTo(fx, min(-6, fy - 6))
        c.drawPath(path, stroke(INK, lw + 8))
        c.drawPath(path, stroke(dark, lw))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(fx - 26, fy - 18, fx + 26, fy + 2), 10, 10), fill(INK))
    # arms behind (back view draws arms first)
    def arm(side):
        up = arms_up
        a = side * (0.15 + 0.12 * abs(sw)) + (-side * sw * 0.8 if amp else 0)
        ang = lerp(a, side * 2.7, up)
        ex, ey = side * 50 + math.sin(ang) * 54, sh + 22 + math.cos(ang) * 54
        hx, hy = side * 50 + math.sin(ang) * 108, sh + 22 + math.cos(ang) * 108
        path = skia.Path()
        path.moveTo(side * 48, sh + 22)
        path.lineTo(ex, ey)
        path.lineTo(hx, hy)
        c.drawPath(path, stroke(INK, aw + 8))
        c.drawPath(path, stroke(suit, aw))
        c.drawCircle(hx, hy, 13, fill(INK))
        c.drawCircle(hx, hy, 9.5, fill(SKIN))
    if face == "back":
        arm(-1); arm(1)
    # body
    body = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-56, sh, 56, hip + 12), 22, 22)
    c.drawRRect(body, fill(INK))
    body2 = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-51, sh + 5, 51, hip + 7), 18, 18)
    c.drawRRect(body2, fill(suit))
    if face == "front":
        poly(c, [(-20, sh + 5), (20, sh + 5), (0, sh + 52)], fill((246, 246, 248)))
        if tie:
            poly(c, [(-7, sh + 10), (7, sh + 10), (11, sh + 80), (0, sh + 96), (-11, sh + 80)], fill(TIE))
        for by in (sh + 70, sh + 100):
            c.drawCircle(-30, by, 3.5, fill(INK))
    if bruise > 0:
        rnd = random.Random(4)
        for _ in range(int(6 * bruise)):
            bx, by = rnd.uniform(-40, 40), rnd.uniform(sh + 20, hip - 10)
            c.drawOval(skia.Rect.MakeLTRB(bx - 10, by - 6, bx + 10, by + 6), fill((205, 150, 150)))
            c.drawOval(skia.Rect.MakeLTRB(bx - 5, by - 3, bx + 5, by + 3), fill((190, 50, 60)))
    if face != "back":
        arm(-1); arm(1)
    # head
    hy = sh - 52
    c.drawCircle(0, hy, 52, fill(INK))
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(-16, hy - 18), 64, [C(255, 255, 255), C(206, 206, 212)]))
    c.drawCircle(0, hy, 48, p)
    if face == "front":
        ex = look * 8
        for side in (-1, 1):
            c.drawOval(skia.Rect.MakeLTRB(side * 17 + ex - 7, hy - 12, side * 17 + ex + 7, hy + 6), fill(INK))
            c.drawCircle(side * 17 + ex - 2, hy - 7, 2.2, fill((255, 255, 255)))
            if worried:
                c.drawLine(side * 10 + ex, hy - 22, side * 27 + ex, hy - 17 - 6, stroke(INK, 3.5))
        if bruise > 0:
            c.drawLine(-14, hy - 40, -6, hy - 4, stroke((200, 40, 50), 4, 220))
    c.restore()
    if label:
        # label stays upright above the head
        ang = math.radians(rot)
        hx = x + math.sin(ang) * (-(330 + bob) * s) * -1 if rot else x
        hy2 = y - 350 * s if not rot else y - math.cos(ang) * 350 * s
        if rot:
            hx = x - math.sin(-ang) * 350 * s
        bubble(c, hx, hy2 - 8 * s, max(s, 0.55), label, label_col)


# ------------------------------------------------------------------ props
def rain(c, t, n=160, a=120, slant=0.18):
    rnd = random.Random(11)
    p = stroke((220, 225, 235), 2.2, a)
    for _ in range(n):
        x0, y0, sp, ln = rnd.uniform(-200, W), rnd.uniform(0, H), rnd.uniform(1800, 2600), rnd.uniform(40, 80)
        y = (y0 + t * sp) % (H + 200) - 100
        x = x0 + y * slant
        c.drawLine(x, y, x + ln * slant, y + ln, p)


def clouds(c, y, t, a=150):
    rnd = random.Random(5)
    p = fill((120, 122, 130), a)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 28))
    for i in range(9):
        cx = (rnd.uniform(-100, W + 100) + t * rnd.uniform(8, 20)) % (W + 300) - 150
        c.drawOval(skia.Rect.MakeXYWH(cx - 170, y + rnd.uniform(-60, 60), 340, 120), p)


def screen(c, x, y, w, txt, sub, s=1.0):
    h = 96 * s
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x - w / 2, y - h / 2, x + w / 2, y + h / 2), 8 * s, 8 * s), fill((14, 18, 16)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x - w / 2, y - h / 2, x + w / 2, y + h / 2), 8 * s, 8 * s),
                stroke((60, 64, 66), 3 * s))
    text(c, txt, x, y - 10 * s, 46 * s, (70, 235, 130), TF_MONO)
    text(c, sub, x, y + 30 * s, 18 * s, (120, 150, 130), TF_BOLD)


def wheel(c, cx, cy, R, rot, run_phase, label=None, s=1.0, dim=0, clock="09:00", sub="SAME DAY", show_screen=True):
    dx = R * 0.30
    col = (190, 192, 198)
    # legs of the stand
    for side in (-1, 1):
        c.drawLine(cx + side * R * 0.25, cy + R * 0.85, cx + side * R * 0.55, cy + R * 1.08, stroke((40, 40, 46), 10 * s))
    c.drawCircle(cx + dx, cy, R, stroke(col, 5 * s, 160))
    n = 16
    for i in range(n):
        a = rot + i * 2 * math.pi / n
        x1, y1 = cx + R * math.cos(a), cy + R * math.sin(a)
        c.drawLine(x1, y1, x1 + dx, y1, stroke(col, 5 * s, 190))
    ps = s * R / 330 * 1.55 if s == 1.0 else R / 330 * 1.55
    person(c, cx + dx * 0.5, cy + R * 0.97, ps, run_phase, 0.75, "front", None, worried=True)
    c.drawCircle(cx, cy, R, stroke(col, 9 * s))
    c.drawCircle(cx, cy, R * 0.93, stroke(col, 3 * s, 200))
    if show_screen:
        screen(c, cx + dx * 0.5, cy - R - 85 * s, R * 1.35, clock, sub, s)
    if label:
        bubble(c, cx + dx * 0.5, cy + R * 0.97 - 372 * ps, 1.25, label)
    if dim:
        pass


def steps_persp(c, xb0, xb1, yb, xt0, xt1, yt, cols, n=26):
    """A staircase going away from the viewer: bottom edge (xb0..xb1 at yb) to top (xt0..xt1 at yt)."""
    for i in range(n):
        k0 = 1 - (1 - i / n) ** 0.55
        k1 = 1 - (1 - (i + 1) / n) ** 0.55
        y0, y1 = lerp(yb, yt, k0), lerp(yb, yt, k1)
        poly(c, [(lerp(xb0, xt0, k0), y0), (lerp(xb1, xt1, k0), y0), (lerp(xb1, xt1, k1), y1), (lerp(xb0, xt0, k1), y1)],
             fill(cols[i % 2]))
    c.drawLine(xb0, yb, xt0, yt, stroke((60, 50, 40), 5))
    c.drawLine(xb1, yb, xt1, yt, stroke((60, 50, 40), 5))


def boulder(c, x, y, r, word, rot):
    c.save()
    c.translate(x, y)
    c.drawCircle(4, 8, r, fill((0, 0, 0), 70))
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(-r * .3, -r * .35), r * 1.3, [C(130, 128, 124), C(70, 68, 66)]))
    c.rotate(rot)
    pts = [(math.cos(a) * r * (0.92 + 0.08 * math.sin(a * 5)), math.sin(a) * r * (0.92 + 0.08 * math.cos(a * 3)))
           for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
    poly(c, pts, p)
    poly(c, pts, stroke((30, 30, 30), 5))
    c.drawLine(-r * .5, -r * .2, -r * .1, r * .1, stroke((45, 45, 45), 3))
    c.drawLine(r * .2, r * .4, r * .5, r * .1, stroke((45, 45, 45), 3))
    c.restore()
    sz = fit_size(word, r * 0.55, r * 1.6)
    text(c, word, x, y, sz, (255, 255, 255), outline=sz * 0.18)


def skyline(c, t, ground):
    rnd = random.Random(3)
    for layer, (shade, top0, top1) in enumerate((((176, 160, 150), 380, 700), ((214, 200, 182), 520, 820))):
        x = -40
        while x < W + 40:
            bw = rnd.uniform(140, 260)
            top = rnd.uniform(top0, top1)
            c.drawRect(skia.Rect.MakeLTRB(x, top, x + bw - 14, ground), fill(shade))
            for wy in np.arange(top + 30, ground - 30, 46):
                for wx in np.arange(x + 22, x + bw - 40, 40):
                    lit = rnd.random() < 0.35
                    c.drawRect(skia.Rect.MakeXYWH(wx, wy, 16, 22), fill((250, 214, 120) if lit else (120, 110, 120), 230))
            x += bw
    for px in (150, 930):
        palm(c, px, ground + 20, 1.0, t)


def palm(c, x, y, s, t):
    path = skia.Path()
    path.moveTo(x, y)
    path.quadTo(x + 30 * s, y - 180 * s, x + 10 * s, y - 330 * s)
    c.drawPath(path, stroke((110, 80, 50), 16 * s))
    for k in range(7):
        a = -math.pi / 2 + (k - 3) * 0.55 + 0.05 * math.sin(t * 2 + k)
        ex, ey = x + 10 * s + math.cos(a) * 130 * s, y - 330 * s + math.sin(a) * 60 * s + 50 * s
        p2 = skia.Path()
        p2.moveTo(x + 10 * s, y - 330 * s)
        p2.quadTo((x + 10 * s + ex) / 2, y - 380 * s, ex, ey)
        c.drawPath(p2, stroke((50, 140, 70), 14 * s))


# ------------------------------------------------------------------ scenes
def sc_wheels(c, t, dur, p):
    vgrad(c, 0, H, [(70, 72, 78), (46, 47, 52), (58, 58, 62)])
    # ceiling strips
    for i in range(7):
        y = 70 + i * 52
        c.drawLine(80 + i * 30, y, 380 + i * 50, y - 22, stroke((245, 245, 250), 9, 200))
        c.drawLine(640 - i * 10, y - 10, 960 + i * 25, y - 30, stroke((245, 245, 250), 9, 200))
    c.drawRect(skia.Rect.MakeLTRB(0, 1290, W, H), fill((62, 62, 66)))
    k = t / max(dur, 0.1)
    zoom = 1 + 0.07 * ease(k)
    c.save()
    c.translate(W / 2, 960)
    c.scale(zoom, zoom)
    c.translate(-W / 2, -960)
    h, m = divmod(int((t * 120) % (8 * 60)) + 9 * 60, 60)
    clock = f"{h % 24:02d}:{m:02d}"
    sub = p.get("screen", "SAME DAY")
    for row, (s, cy, xs) in enumerate(((0.42, 720, [120, 330, 540, 750, 960]), (0.62, 820, [60, 360, 660, 960]))):
        for i, x in enumerate(xs):
            wheel(c, x, cy, 330 * s, t * 3.2 + i, t * 15 + i * 1.3, s=s, clock=clock, sub=sub)
        c.drawRect(skia.Rect.MakeLTRB(-50, 0, W + 50, H), fill((40, 41, 46), 95))
    labels = [p.get("hero", "YOU"), p.get("friend", "BRO")] if p.get("friend", "BRO") else [p.get("hero", "YOU")]
    xs = [300, 760] if len(labels) == 2 else [520]
    for i, x in enumerate(xs):
        wheel(c, x, 990, 245, t * 3.8 + i * 0.7, t * 15.5 + i * 1.7, label=labels[i], clock=clock, sub=sub)
    c.restore()


def sc_door(c, t, dur, p):
    k = t / max(dur, 0.1)
    vgrad(c, 0, 1250, [(58, 60, 66), (48, 49, 54)])
    c.drawRect(skia.Rect.MakeLTRB(0, 1250, W, H), fill((66, 66, 70)))
    for i in range(5):
        c.drawLine(140 + i * 210, 1250, -200 + i * 330, H, stroke((150, 130, 60), 2, 160))
    # dim wheels on the left
    for i, x in enumerate((-60, 150)):
        wheel(c, x, 1010, 180, t * 3 + i, t * 14 + i, s=0.75, show_screen=False)
    c.drawRect(skia.Rect.MakeLTRB(-50, 0, 360, H), fill((40, 41, 46), 110))
    dx, dw, dtop = 640, 240, 820
    op = ease((k - 0.55) / 0.35)
    # light behind door
    glow = fill((255, 236, 190), int(255 * op))
    glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 40))
    c.drawRect(skia.Rect.MakeLTRB(dx - 40, dtop - 40, dx + dw + 40, 1290), glow)
    c.drawRect(skia.Rect.MakeLTRB(dx, dtop, dx + dw, 1250), fill((255, 244, 214)))
    door_w = dw * (1 - 0.85 * op)
    c.drawRect(skia.Rect.MakeLTRB(dx, dtop, dx + door_w, 1250), fill((214, 196, 150)))
    c.drawRect(skia.Rect.MakeLTRB(dx, dtop, dx + door_w, 1250), stroke((120, 100, 70), 6, cap=False))
    c.drawCircle(dx + door_w - 26, 1050, 8, fill((120, 100, 70)))
    # sign
    sign = p.get("sign", "ENTRY AT OWN RISK")
    sz = fit_size(sign, 44, 440)
    pulse = 0.6 + 0.4 * math.sin(t * 6)
    gp = fill((255, 40, 50), int(90 * pulse))
    gp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 24))
    c.drawRect(skia.Rect.MakeLTRB(dx + dw / 2 - 250, 700, dx + dw / 2 + 250, 790), gp)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(dx + dw / 2 - 240, 705, dx + dw / 2 + 240, 785), 8, 8), fill((200, 30, 38)))
    text(c, sign, dx + dw / 2, 745, sz, (255, 255, 255))
    # walkers (back view): from bottom-left toward the door
    w = ease(k / 0.85)
    labels = [p.get("hero", "YOU"), p.get("friend", "BRO")] if p.get("friend", "BRO") else [p.get("hero", "YOU")]
    for i, lab in enumerate(labels[::-1]):
        off = (len(labels) - 1 - i) * 190
        x = lerp(330 + off, dx + 60 + off * 0.55, w)
        y = lerp(1700, 1262, w)
        s = lerp(1.35, 0.92, w)
        person(c, x, y, s, t * 9 + i, 0.4 if w < 1 else 0, "back", lab)
    if k > 0.88:
        c.drawRect(skia.Rect.MakeLTRB(0, 0, W, H), fill((255, 248, 230), int(255 * ease((k - 0.88) / 0.12))))


def sc_choice(c, t, dur, p):
    k = t / max(dur, 0.1)
    vgrad(c, 0, H, [(80, 82, 88), (98, 90, 82), (104, 86, 66)])
    clouds(c, 380, t, 170)
    signs = p.get("signs", ["OPTION 1", "OPTION 2", "OPTION 3"])
    pick = p.get("pick", len(signs) // 2)
    n = len(signs)
    gap = W / n
    for i, s in enumerate(signs):
        cx = gap * (i + 0.5)
        steps_persp(c, cx - gap * 0.42, cx + gap * 0.42, 1500, W / 2 + (cx - W / 2) * 0.12 - 18, W / 2 + (cx - W / 2) * 0.12 + 18, 420,
                    [(150, 114, 80), (120, 90, 64)] if i == pick else [(140, 140, 146), (112, 112, 118)])
    clouds(c, 360, t * 1.3, 200)
    for i, s in enumerate(signs):
        cx = gap * (i + 0.5)
        bw = gap * 0.86
        hi = i == pick and k > 0.35
        y0 = 1080
        for side in (-1, 1):
            c.drawRect(skia.Rect.MakeLTRB(cx + side * bw * 0.45 - 7, y0, cx + side * bw * 0.45 + 7, 1440), fill((30, 28, 26)))
            c.drawCircle(cx + side * bw * 0.45, y0 - 14, 14, fill((255, 226, 150)))
        if hi:
            g = fill((255, 200, 80), 160)
            g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30))
            c.drawRect(skia.Rect.MakeLTRB(cx - bw / 2, y0, cx + bw / 2, y0 + 150), g)
        c.drawRect(skia.Rect.MakeLTRB(cx - bw / 2, y0, cx + bw / 2, y0 + 150), fill((196, 140, 70) if hi else (40, 44, 56)))
        c.drawRect(skia.Rect.MakeLTRB(cx - bw / 2 + 6, y0 + 6, cx + bw / 2 - 6, y0 + 144), stroke((222, 180, 90), 4, cap=False))
        words = s.split("\n")
        for j, line in enumerate(words):
            sz = fit_size(line, 46, bw - 36)
            text(c, line, cx, y0 + 75 + (j - (len(words) - 1) / 2) * 52, sz, (255, 255, 255))
    rain(c, t, 140, 90)
    # walkers
    labels = [p.get("hero", "YOU"), p.get("friend", "BRO")] if p.get("friend") else [p.get("hero", "YOU")]
    w = ease((k - 0.45) / 0.55)
    target = gap * (pick + 0.5)
    for i, lab in enumerate(labels):
        x0 = W / 2 + (i - (len(labels) - 1) / 2) * 150
        x = lerp(x0, target + (i - (len(labels) - 1) / 2) * 90, w)
        person(c, x, lerp(1790, 1560, w), lerp(1.2, 0.9, w), t * 9 + i, 0.4 if 0 < w < 1 else 0, "back", lab)


def sc_climb(c, t, dur, p):
    """Side view: stairs go up to the right. Word-boulders roll down; the hero falls and gets back up."""
    rocks = p.get("rocks", ["DOUBT", "SETBACK", "GIVE UP"])
    slope = 0.62
    # hero progress along x (world). falls happen at evenly spaced times.
    n = len(rocks)
    hits = p.get("hit_times") or [dur * (0.22 + 0.62 * (i / max(1, n - 1) if n > 1 else 0.5)) for i in range(n)]
    def hero_x(tt):
        x = tt * 230
        for h in hits:
            if tt > h:
                x -= 120 * ease((tt - h) / 0.35) + 230 * min(tt - h, 0.8)  # knocked back, then pauses
        return x
    hx = hero_x(t)
    cam_x = hx - 420
    def sy(x):  # stair line y at world x (screen)
        return 1500 - (x) * slope
    cam_y = sy(hx) - 1240
    vgrad(c, 0, H, [(86, 82, 84), (110, 94, 80), (120, 98, 76)])
    clouds(c, 260, t, 150)
    c.save()
    c.translate(-cam_x, -cam_y)
    # stairs (zigzag)
    step = 70
    x0 = int((cam_x - 300) // step) * step
    path = skia.Path()
    path.moveTo(x0, sy(x0) + 2000)
    x = x0
    while x < cam_x + W + 400:
        path.lineTo(x, sy(x))
        path.lineTo(x + step, sy(x))
        x += step
    path.lineTo(x, sy(x) + 2000)
    path.close()
    c.drawPath(path, fill((128, 96, 66)))
    x = x0
    while x < cam_x + W + 400:
        c.drawLine(x, sy(x), x + step, sy(x), stroke((170, 130, 90), 8, cap=False))
        x += step
    # rail
    c.drawLine(x0, sy(x0) - 200, x, sy(x) - 200, stroke((220, 180, 60), 7))
    for rx in range(x0, int(x), step * 3):
        c.drawLine(rx, sy(rx), rx, sy(rx) - 200, stroke((60, 50, 40), 5))
    # friend
    friend = p.get("friend")
    if friend:
        quit_t = p.get("quit_time", hits[0] + 0.6)
        if t < quit_t:
            fx = hero_x(min(t, hits[0])) - 150
            fr = -75 * ease((t - hits[0]) / 0.25) * (1 - ease((t - quit_t + 0.5) / 0.4)) if t > hits[0] else 0
            person(c, fx, sy(fx) + 4, 0.9, t * 9 + 1, 0.45 if t < hits[0] else 0, "front", friend, rot=fr, worried=True)
        else:
            ft = t - quit_t
            fx = hero_x(hits[0]) - 150 - ft * 260
            a = clamp(1 - ft / 1.5)
            if a > 0:
                c.saveLayerAlpha(None, int(255 * a))
                person(c, fx, sy(fx) + 4, 0.9, t * 9, 0.4, "back", friend + " QUIT", worried=True)
                c.restore()
    # hero pose
    rot, amp, bruise = 0, 0.5, 0
    for i, h in enumerate(hits):
        if t > h:
            bruise = min(1, (i + 1) / n)
        if h < t < h + 0.8:
            d = t - h
            rot = -80 * ease(d / 0.15) * (1 - ease((d - 0.5) / 0.3))
            amp = 0
    person(c, hx, sy(hx) + 4, 1.0, t * 10, amp, "front", p.get("hero", "YOU"), rot=rot, bruise=bruise, worried=rot != 0)
    # boulders: each starts above, rolls down to hit at its time
    for i, (word, h) in enumerate(zip(rocks, hits)):
        start = h - 1.1
        if start < t < h + 1.2:
            d = t - h
            bx = hero_x(h) + 40 + (-d * 900 if d < 0 else -d * 700)
            r = 115
            by = sy(bx) - r - 6 + (0 if d < 0 else -abs(math.sin(d * 7)) * 60 * (1 - clamp(d)))
            if d > 0:
                bx = hero_x(h) + 40 - d * 700
                by = sy(bx) - r - 6 - abs(math.sin(d * 6)) * 90 * (1 - clamp(d / 1.2))
            boulder(c, bx, by, r, word, -d * 400)
            if 0 < d < 0.3:
                burst = fill((255, 255, 255), int(200 * (1 - d / 0.3)))
                c.drawCircle(hero_x(h) + 10, sy(hero_x(h)) - 170, 90 * (1 + d * 3), stroke((255, 255, 255), 10, int(200 * (1 - d / 0.3))))
    c.restore()
    rain(c, t, 170, 110)


def sc_top(c, t, dur, p):
    k = t / max(dur, 0.1)
    ground = 1180
    vgrad(c, 0, ground, [(112, 96, 140), (236, 150, 110), (252, 206, 150)])
    sun = fill((255, 236, 180), 220)
    sun.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30))
    c.drawCircle(W / 2, ground - 120, 160, sun)
    skyline(c, t, ground)
    vgrad(c, ground, H, [(240, 222, 190), (226, 200, 160)])
    # crowd cheering
    rnd = random.Random(9)
    for i in range(16):
        x = 30 + i * 68 + rnd.uniform(-10, 10)
        if 330 < x < 750:
            continue
        ph = t * 9 + i
        person(c, x, ground + 70 + (i % 2) * 20, 0.42, 0, 0, "front", None, arms_up=0.55 + 0.45 * abs(math.sin(ph)),
               suit=(34, 34, 40))
    banner = p.get("banner")
    if banner:
        sz = fit_size(banner, 64, 640)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(W / 2 - 360, 250, W / 2 + 360, 370), 14, 14), fill((24, 26, 34)))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(W / 2 - 350, 260, W / 2 + 350, 360), 10, 10), stroke((230, 186, 80), 5))
        text(c, banner, W / 2, 310, sz, (255, 220, 120))
    # hero walks up from below
    w = ease(k / 0.5)
    labels = [p.get("hero", "YOU")] + ([p["friend"]] if p.get("with_friend") and p.get("friend") else [])
    for i, lab in enumerate(labels):
        x = W / 2 + (i - (len(labels) - 1) / 2) * 200
        y = lerp(2050, 1330, w)
        person(c, x, y, 1.25, t * 8, 0.4 if w < 1 else 0, "front", lab, bruise=1.0, arms_up=ease((k - 0.6) / 0.2) if i == 0 else 0)
    # confetti
    if k > 0.4:
        rnd = random.Random(2)
        for _ in range(70):
            cx, sp, col = rnd.uniform(0, W), rnd.uniform(250, 500), rnd.choice([(255, 210, 80), (255, 255, 255), (80, 220, 140)])
            y = (rnd.uniform(-H, 0) + (t - dur * 0.4) * sp)
            if 0 < y < H:
                c.save()
                c.translate(cx + 20 * math.sin(t * 3 + cx), y)
                c.rotate(t * 200 + cx)
                c.drawRect(skia.Rect.MakeXYWH(-8, -4, 16, 8), fill(col))
                c.restore()


def sc_outside(c, t, dur, p):
    """Two figures step out into the rain, look at each other (pause beat)."""
    k = t / max(dur, 0.1)
    vgrad(c, 0, H, [(92, 92, 98), (84, 82, 84), (70, 64, 58)])
    clouds(c, 300, t, 160)
    c.drawRect(skia.Rect.MakeLTRB(0, 1240, W, H), fill((76, 70, 64)))
    labels = [p.get("hero", "YOU"), p.get("friend", "BRO")] if p.get("friend", "BRO") else [p.get("hero", "YOU")]
    s = lerp(0.9, 1.35, ease(k))
    for i, lab in enumerate(labels):
        x = W / 2 + (i - (len(labels) - 1) / 2) * 260 * s
        person(c, x, 1240 + 140 * ease(k), s, t * 8 + i, 0.35 if k < 0.6 else 0, "front", lab, worried=True,
               look=(1 if i == 0 else -1) * ease((k - 0.6) / 0.2), tie=False)
    rain(c, t, 200, 120)


SCENES = {"wheels": sc_wheels, "door": sc_door, "choice": sc_choice, "climb": sc_climb, "top": sc_top, "outside": sc_outside}


def render(kind, t, dur, p):
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    c.clear(C(0, 0, 0))
    SCENES[kind](c, t, dur, p)
    arr = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
    return Image.fromarray(arr[..., :3].copy())


if __name__ == "__main__":
    import sys
    kind, t, dur = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    render(kind, t, dur, {}).save(sys.argv[4])
