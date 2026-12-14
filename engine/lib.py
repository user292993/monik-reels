"""Shared drawing library for the MONIK ACADEMY TikTok ads.
Usage:
  python3 video.py still <t> <out.png>
  python3 video.py render <f0> <f1> <out.mp4>     (frames f0..f1-1, 30 fps)
"""
import json, math, os, random, subprocess, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
TOTAL = 30.0

BG = (8, 8, 11)
WHITE = (255, 255, 255)
GREEN = (43, 255, 136)
RED = (255, 59, 78)
GRAY = (150, 150, 162)
DARK = (24, 24, 30)
NAVY = (10, 36, 68)

FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts") + "/"
F_BLACK = FD + "InterDisplay-Black.otf"
F_XB = FD + "InterDisplay-ExtraBold.otf"
F_BOLD = FD + "InterDisplay-Bold.otf"
F_MED = FD + "InterDisplay-Medium.otf"
F_MONO = FD + "DejaVuSansMono-Bold.ttf"

def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, k):
    return a + (b - a) * k


def ease_out(k):
    k = clamp(k)
    return 1 - (1 - k) ** 3


def ease_in(k):
    k = clamp(k)
    return k ** 3


def ease_io(k):
    k = clamp(k)
    return 3 * k * k - 2 * k * k * k


def back_out(k, s=2.2):
    k = clamp(k) - 1
    return 1 + k * k * ((s + 1) * k + s)


def mix(c1, c2, k):
    return tuple(int(lerp(a, b, k)) for a, b in zip(c1, c2))


def prog(t, t0, dur):
    return clamp((t - t0) / dur)


# ---------------------------------------------------------------- text
@lru_cache(maxsize=256)
def font(path, size):
    return ImageFont.truetype(path, max(4, int(size)))


@lru_cache(maxsize=3000)
def text_img(text, path, size, fill=WHITE, stroke=0, stroke_fill=(0, 0, 0), spacing=0):
    f = font(path, size)
    if spacing:
        # letter-spaced text
        widths = [f.getbbox(ch)[2] - f.getbbox(ch)[0] if ch != " " else size * 0.3 for ch in text]
        tw = int(sum(widths) + spacing * (len(text) - 1) + 2 * stroke + 10)
        th = int(size * 1.4 + 2 * stroke)
        im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x = stroke + 5
        for ch, wdt in zip(text, widths):
            d.text((x, stroke + size * 0.1), ch, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
            x += wdt + spacing
        return im.crop(im.getbbox()) if im.getbbox() else im
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 4, b - t + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((-l + 2, -t + 2), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return im


def paste(base, im, cx, cy, alpha=1.0, anchor="mm"):
    if im is None or alpha <= 0.01:
        return
    w, h = im.size
    if anchor == "mm":
        x, y = int(cx - w / 2), int(cy - h / 2)
    elif anchor == "lm":
        x, y = int(cx), int(cy - h / 2)
    elif anchor == "rm":
        x, y = int(cx - w), int(cy - h / 2)
    else:
        x, y = int(cx), int(cy)
    if alpha < 0.999:
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im = im.copy()
        im.putalpha(a)
    base.paste(im, (x, y), im)


def text(base, s, cx, cy, size, path=F_BLACK, fill=WHITE, stroke=0, scale=1.0, alpha=1.0, anchor="mm", spacing=0):
    im = text_img(s, path, int(round(size * scale)), fill, int(round(stroke * scale)), (0, 0, 0), spacing)
    paste(base, im, cx, cy, alpha, anchor)
    return im.size


def slam_scale(t, t0, amp=0.35, dur=0.16):
    """1+amp -> 1 with a little overshoot."""
    k = prog(t, t0, dur)
    return 1 + amp * (1 - back_out(k, 1.4))


def glow(base, im, cx, cy, radius=18, strength=1.0, anchor="mm"):
    """Additive blurred glow of an RGBA element (call before pasting the element)."""
    pad = radius * 3
    w, h = im.size
    layer = Image.new("RGB", (w + 2 * pad, h + 2 * pad), (0, 0, 0))
    rgb = Image.new("RGB", im.size, (0, 0, 0))
    rgb.paste(im.convert("RGB"), (0, 0), im)
    layer.paste(rgb, (pad, pad))
    layer = layer.filter(ImageFilter.GaussianBlur(radius))
    if strength != 1.0:
        layer = layer.point(lambda v: int(min(255, v * strength)))
    if anchor == "mm":
        x, y = int(cx - w / 2 - pad), int(cy - h / 2 - pad)
    else:
        x, y = int(cx - pad), int(cy - pad)
    box = (max(0, x), max(0, y), min(W, x + layer.width), min(H, y + layer.height))
    if box[2] <= box[0] or box[3] <= box[1]:
        return
    region = base.crop(box)
    lay = layer.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y))
    base.paste(ImageChops.add(region, lay), box)


def rrect(d, box, r, fill=None, outline=None, width=1):
    x0, y0, x1, y1 = box
    if x1 - x0 < 1 or y1 - y0 < 1:
        return
    r = max(0, min(r, (x1 - x0) / 2 - 0.5, (y1 - y0) / 2 - 0.5))
    d.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=fill, outline=outline, width=max(1, int(width)))


def check_mark(d, cx, cy, s, color=GREEN, width=None):
    w = int(width or max(3, s * 0.16))
    pts = [(cx - s * 0.42, cy + s * 0.02), (cx - s * 0.12, cy + s * 0.32), (cx + s * 0.45, cy - s * 0.32)]
    d.line(pts, fill=color, width=w, joint="curve")
    for p in (pts[0], pts[2]):
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=color)


# ---------------------------------------------------------------- global overlays
def _vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W / 2) / (W * 0.75)
    dy = (yy - H / 2) / (H * 0.70)
    v = 1 - 0.55 * np.clip(dx * dx + dy * dy, 0, 1) ** 1.3
    return v[..., None]


VIG = _vignette()
_rng = np.random.default_rng(7)
# 2026-12-14: the old animated film grain (sigma 4, new pattern every frame) was removed.
# Moving noise eats most of the bitrate when TikTok/Instagram/YouTube re-encode at a few Mbps,
# so text edges and neon glows came out blocky and smeared. Only a very light, STATIC dither
# is kept against banding in the dark gradients (static = costs almost nothing after re-encode).
DITHER = _rng.uniform(-0.75, 0.75, (H, W, 1)).astype(np.float32)


def finish(img, t):
    a = np.asarray(img, dtype=np.float32)
    a = a * VIG + DITHER
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def bloom(img, thresh=110, gain=1.6, radius=10):
    small = img.resize((W // 4, H // 4), Image.BILINEAR)
    small = small.point(lambda v: int(clamp((v - thresh) * gain, 0, 255)))
    small = small.filter(ImageFilter.GaussianBlur(radius / 4 * 2))
    return ImageChops.add(img, small.resize((W, H), Image.BILINEAR))


def _top_band():
    a = np.zeros((H, W), np.uint8)
    for y in range(0, 760):
        k = 1 - clamp((y - 180) / 580)
        a[y, :] = int(190 * (k ** 1.2))
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    band.putalpha(Image.fromarray(a))
    return band


TOP_BAND = _top_band()


def _bottom_band():
    a = np.zeros((H, W), np.uint8)
    for y in range(1180, 1640):
        k = clamp((y - 1180) / 140) * (1 - clamp((y - 1560) / 80))
        a[y, :] = int(235 * k)
    band = Image.new("RGBA", (W, H), (8, 8, 11, 0))
    band.putalpha(Image.fromarray(a))
    return band


BOTTOM_BAND = _bottom_band()


def label_band(img):
    img.paste(TOP_BAND, (0, 0), TOP_BAND)


def badge(img, t):
    d = ImageDraw.Draw(img)
    rrect(d, (60, 205, 330, 275), 35, fill=(0, 0, 0))
    on = (int(t * 2.5) % 2) == 0
    d.ellipse([84, 226, 112, 254], fill=RED if on else (110, 30, 36))
    text(img, "TESTING", 125, 240, 38, F_MONO, WHITE, anchor="lm")


def tag(img, s, cx, cy, size=40, fill=(0, 0, 0), bg=GREEN, alpha=1.0):
    im = text_img(s, F_BLACK, size, fill)
    w, h = im.size
    pill = Image.new("RGBA", (w + size, h + int(size * 0.6)), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill)
    rrect(pd, (0, 0, pill.width - 1, pill.height - 1), pill.height / 2, fill=bg + (255,))
    pill.paste(im, ((pill.width - w) // 2, (pill.height - h) // 2), im)
    paste(img, pill, cx, cy, alpha)


def illus_tag(img, x, y):
    im = text_img("Illustration", F_MED, 28, (220, 220, 225))
    w, h = im.size
    pill = Image.new("RGBA", (w + 28, h + 16), (0, 0, 0, 0))
    rrect(ImageDraw.Draw(pill), (0, 0, pill.width - 1, pill.height - 1), (h + 16) / 2, fill=(0, 0, 0, 170))
    pill.paste(im, (14, 8), im)
    paste(img, pill, x, y, anchor="lt")


# ---------------------------------------------------------------- phones
PAL = [(92, 60, 170), (40, 96, 180), (190, 86, 52), (40, 150, 118), (170, 56, 112), (150, 130, 40), (60, 70, 96),
       (120, 70, 200), (30, 130, 160)]


def phone_dims(sh):
    sw = sh * 9 / 16
    bez = sh * 0.028
    return sw, bez


def draw_phone(img, d, cx, cy, sh, screen=None, screen_img=None, rim=None, rim_w=None, details=True, body=DARK):
    sw, bez = phone_dims(sh)
    bw, bh = sw + 2 * bez, sh + 2 * bez
    x0, y0 = cx - bw / 2, cy - bh / 2
    if x0 > W or y0 > H or x0 + bw < 0 or y0 + bh < 0:
        return
    rrect(d, (x0, y0, x0 + bw, y0 + bh), sw * 0.16, fill=body,
          outline=rim or (62, 62, 76), width=rim_w or max(1, sh * 0.006))
    sx0, sy0 = cx - sw / 2, cy - sh / 2
    if screen_img is not None:
        iw, ih = int(round(sw)), int(round(sh))
        if iw > 2 and ih > 2:
            im = screen_img.resize((iw, ih), Image.BILINEAR)
            mask = Image.new("L", (iw, ih), 0)
            rrect(ImageDraw.Draw(mask), (0, 0, iw - 1, ih - 1), sw * 0.12, fill=255)
            img.paste(im, (int(round(sx0)), int(round(sy0))), mask)
    else:
        rrect(d, (sx0, sy0, sx0 + sw, sy0 + sh), sw * 0.12, fill=screen or (14, 14, 18))
        if details and sh > 70 and screen is not None:
            light = mix(screen, WHITE, 0.55)
            d.ellipse([sx0 + sw * 0.08, sy0 + sh * 0.07, sx0 + sw * 0.22, sy0 + sh * 0.07 + sw * 0.14], fill=light)
            rrect(d, (sx0 + sw * 0.08, sy0 + sh * 0.80, sx0 + sw * 0.70, sy0 + sh * 0.835), sh * 0.02, fill=light)
            rrect(d, (sx0 + sw * 0.08, sy0 + sh * 0.86, sx0 + sw * 0.50, sy0 + sh * 0.895), sh * 0.02, fill=mix(screen, WHITE, 0.35))
            for k in range(3):
                yy = sy0 + sh * (0.52 + k * 0.08)
                d.ellipse([sx0 + sw * 0.82, yy, sx0 + sw * 0.94, yy + sw * 0.12], fill=mix(screen, WHITE, 0.3))
    # dynamic island
    if sh > 40:
        rrect(d, (cx - sw * 0.14, sy0 + sh * 0.018, cx + sw * 0.14, sy0 + sh * 0.018 + sh * 0.022), sh * 0.011, fill=(0, 0, 0))


# ---- tunnel (infinite zoom of phones inside phones)
SH0 = 1480
R_T = 0.70 / (1 + 2 * 0.028)


def draw_tunnel(img, u):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=BG)
    k0 = math.floor(u) - 4
    for k in range(k0, k0 + 40):
        sh = SH0 * R_T ** (k - u)
        if sh > 3.2 * H:
            continue
        if sh < 7:
            break
        depth = clamp((math.log(SH0 / sh) / math.log(1 / R_T) + 1) / 10)
        rim = mix(GREEN, (30, 90, 60), depth)
        scr = mix((12, 22, 18), (6, 8, 8), depth)
        draw_phone(img, d, W / 2, H / 2 - 10, sh, screen=scr, rim=rim, rim_w=max(2, sh * 0.006), details=False)
        # a faint "video" glow in each screen
    return img


def tunnel_u(t):
    u = 1.6 * ease_out(t / 0.42)
    if t > 0.42:
        u += 0.42 * (min(t, 1.76) - 0.42)
    if t > 1.76:
        u += 0.75 * ease_out((t - 1.76) / 0.2) + 0.42 * (t - 1.76)
    return u


# ---- grids of phones
CW, CHh = 150, 262
G_SH = 210


def grid_pt(i, j):
    return ((i + 0.5) * CW, (j + 0.5) * CHh)


def draw_grid(img, cam, z, cols, rows, lit=lambda i, j: 1.0, special=None, rim_fn=None):
    d = ImageDraw.Draw(img)
    special = special or {}
    sh = G_SH * z
    sw, bez = phone_dims(sh)
    hw, hh = (sw / 2 + bez) * 1.05, (sh / 2 + bez) * 1.05
    for j in range(rows):
        for i in range(cols):
            gx, gy = grid_pt(i, j)
            cx, cy = (gx - cam[0]) * z + W / 2, (gy - cam[1]) * z + H / 2
            if cx + hw < 0 or cx - hw > W or cy + hh < 0 or cy - hh > H:
                continue
            sp = special.get((i, j), {})
            b = sp.get("lit", lit(i, j))
            col = PAL[(i * 7 + j * 3 + (i * j) % 5) % len(PAL)]
            scr = mix((20, 20, 26), col, b)
            rim = sp.get("rim") or (rim_fn(i, j) if rim_fn else None)
            draw_phone(img, d, cx, cy, sh, screen=scr, screen_img=sp.get("img"), rim=rim,
                       rim_w=sp.get("rim_w", max(1, sh * 0.006)), details=sh > 60)
    return d


def grid_screen_pos(cam, z, i, j):
    gx, gy = grid_pt(i, j)
    return (gx - cam[0]) * z + W / 2, (gy - cam[1]) * z + H / 2


def phone_glow(img, cx, cy, sh, color=GREEN, radius=30, strength=1.2, width=None):
    sw, bez = phone_dims(sh)
    bw, bh = sw + 2 * bez, sh + 2 * bez
    pad = 4
    im = Image.new("RGBA", (int(bw + 2 * pad), int(bh + 2 * pad)), (0, 0, 0, 0))
    rrect(ImageDraw.Draw(im), (pad, pad, pad + bw, pad + bh), sw * 0.16, outline=color + (255,),
          width=width or max(3, sh * 0.02))
    glow(img, im, cx, cy, radius, strength)
    paste(img, im, cx, cy)


# ---------------------------------------------------------------- product illustration
_r = random.Random(3)
SPECKS = [(_r.random(), _r.random(), _r.random() * 6.28, 0.7 + _r.random() * 0.8) for _ in range(110)]


def couch_scene(w, h, phase):
    im = Image.new("RGB", (w, h), (30, 26, 38))
    d = ImageDraw.Draw(im)
    # floor + wall split
    d.rectangle([0, h * 0.86, w, h], fill=(22, 20, 28))
    # backrest, seat, arms (dark grey-blue couch)
    rrect(d, (w * 0.08, h * 0.24, w * 0.92, h * 0.60), w * 0.07, fill=(58, 66, 92))
    rrect(d, (w * 0.04, h * 0.56, w * 0.96, h * 0.84), w * 0.06, fill=(72, 82, 112))
    rrect(d, (w * 0.0, h * 0.46, w * 0.14, h * 0.86), w * 0.06, fill=(52, 60, 84))
    rrect(d, (w * 0.86, h * 0.46, w * 1.0, h * 0.86), w * 0.06, fill=(52, 60, 84))
    d.line([(w * 0.5, h * 0.58), (w * 0.5, h * 0.83)], fill=(60, 68, 96), width=max(2, int(w / 120)))
    roll_x = w * (-0.2 + 1.4 * (phase % 1.0))
    band = (h * 0.57, h * 0.84)
    lw = max(2, int(w / 110))
    for (sx, sy, ang, ln) in SPECKS:
        x = w * (0.10 + 0.80 * sx)
        y = h * (0.27 + 0.55 * sy)
        if band[0] <= y <= band[1] and x < roll_x:
            continue
        L = w * 0.034 * ln
        d.line([(x, y), (x + math.cos(ang) * L, y + math.sin(ang) * L * 0.6)], fill=(236, 226, 205), width=lw)
    # lint roller: wide white drum + handle
    ry = (band[0] + band[1]) / 2
    rw, rh = w * 0.11, h * 0.21
    d.line([(roll_x, ry - rh * 0.5), (roll_x + w * 0.10, ry - h * 0.34)], fill=(200, 200, 210), width=max(3, int(w / 45)))
    rrect(d, (roll_x + w * 0.07, ry - h * 0.40, roll_x + w * 0.13, ry - h * 0.30), w * 0.02, fill=(255, 120, 60))
    rrect(d, (roll_x - rw / 2, ry - rh / 2, roll_x + rw / 2, ry + rh / 2), rw * 0.35, fill=(245, 245, 250))
    for k in range(5):
        yy = ry - rh / 2 + rh * (0.15 + 0.175 * k)
        d.line([(roll_x - rw * 0.4, yy), (roll_x + rw * 0.4, yy)], fill=(215, 215, 225), width=max(1, int(w / 220)))
    return im


# ---------------------------------------------------------------- pre-rendered UIs
def _notif_card():
    w, h = 760, 118
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rrect(d, (0, 0, w - 1, h - 1), 30, fill=(246, 246, 248, 250))
    d.ellipse([22, 22, 96, 96], fill=GREEN + (255,))
    rrect(d, (42, 48, 76, 80), 6, fill=(255, 255, 255, 255))
    d.arc([48, 36, 70, 58], 180, 360, fill=(255, 255, 255, 255), width=4)
    t1 = text_img("New order", F_XB, 40, (20, 20, 24))
    t2 = text_img("Pet hair roller · just now", F_MED, 30, (110, 110, 120))
    im.paste(t1, (122, 20), t1)
    im.paste(t2, (122, 70), t2)
    return im


NOTIF = _notif_card()


def _star(d, cx, cy, r, fill):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


PP_SH = 900
PP_SW = int(PP_SH * 9 / 16)


def _product_page():
    w, h = PP_SW, 1150
    im = Image.new("RGB", (w, h), (250, 250, 252))
    d = ImageDraw.Draw(im)
    im.paste(couch_scene(w, int(w * 0.95), 0.62), (0, 0))
    y = int(w * 0.95) + 26
    for line in ["Hair-free couch", "in one swipe"]:
        t_ = text_img(line, F_BLACK, 40, (18, 18, 22))
        im.paste(t_, (26, y), t_)
        y += 50
    y += 10
    for k in range(5):
        _star(d, 42 + k * 38, y + 16, 16, (255, 184, 0))
    y += 50
    t_ = text_img("€19.90", F_BLACK, 44, (18, 18, 22))
    im.paste(t_, (26, y), t_)
    y += 70
    for s in ["Reusable, no refills", "Works on couches and car seats"]:
        check_mark(d, 44, y + 14, 26, (20, 170, 90), 5)
        t_ = text_img(s, F_MED, 28, (60, 60, 70))
        im.paste(t_, (72, y), t_)
        y += 46
    return im


PRODUCT_PAGE = _product_page()


def _confirm_page():
    w, h = PP_SW, PP_SH
    im = Image.new("RGB", (w, h), (250, 250, 252))
    d = ImageDraw.Draw(im)
    d.ellipse([w / 2 - 90, 250, w / 2 + 90, 430], fill=(24, 200, 110))
    check_mark(d, w / 2, 340, 110, (255, 255, 255), 16)
    for s, y, sz, f, c in [("Order confirmed", 500, 46, F_BLACK, (18, 18, 22)),
                           ("Thank you for your order!", 562, 30, F_MED, (100, 100, 110))]:
        t_ = text_img(s, f, sz, c)
        im.paste(t_, (int(w / 2 - t_.width / 2), y), t_)
    return im


CONFIRM_PAGE = _confirm_page()

WEEKS = [("WEEK 1", "Build your store", 7), ("WEEK 2", "Psychology of selling", 7), ("WEEK 3", "Viral content", 8),
         ("WEEK 4", "Ads and scaling", 8), ("WEEK 5", "Grow your brand", 8)]


def _lock(d, x, y, s, col):
    d.arc([x - s * 0.3, y - s * 0.55, x + s * 0.3, y + s * 0.05], 180, 360, fill=col, width=max(3, int(s * 0.1)))
    rrect(d, (x - s * 0.42, y - s * 0.2, x + s * 0.42, y + s * 0.45), s * 0.1, fill=col)


def _course_ui():
    w, h = W, 2300
    im = Image.new("RGB", (w, h), (12, 12, 16))
    d = ImageDraw.Draw(im)
    t_ = text_img("MONIK ACADEMY", F_BLACK, 40, GREEN, spacing=6)
    im.paste(t_, (80, 300), t_)
    t_ = text_img("My course", F_BLACK, 96, WHITE)
    im.paste(t_, (76, 370), t_)
    t_ = text_img("5 weeks · 38 lessons · lifetime access", F_MED, 38, GRAY)
    im.paste(t_, (80, 495), t_)
    y = 600
    for k, (wk, title, n) in enumerate(WEEKS):
        rrect(d, (70, y, 930, y + 240), 34, fill=(26, 26, 33), outline=(52, 52, 64), width=2)
        t_ = text_img(wk, F_MONO, 32, GREEN)
        im.paste(t_, (110, y + 38), t_)
        t_ = text_img(title, F_BLACK, 58, WHITE)
        im.paste(t_, (106, y + 86), t_)
        meta = f"{n} lessons · homework + checklists"
        t_ = text_img(meta, F_MED, 32, GRAY)
        im.paste(t_, (110, y + 172), t_)
        if k == 0:
            rrect(d, (720, y + 36, 892, y + 96), 30, fill=GREEN)
            t_ = text_img("Open", F_BLACK, 32, (0, 0, 0))
            im.paste(t_, (806 - t_.width // 2, y + 66 - t_.height // 2), t_)
        else:
            _lock(d, 860, y + 66, 44, (120, 120, 132))
            t_ = text_img(f"after {7 * k} days", F_MED, 28, (120, 120, 132))
            im.paste(t_, (826 - t_.width, y + 50), t_)
        y += 270
    return im


COURSE_UI = _course_ui()
COURSE_BLUR = None


def course_blur():
    global COURSE_BLUR
    if COURSE_BLUR is None:
        COURSE_BLUR = COURSE_UI.crop((0, 260, W, 260 + H)).filter(ImageFilter.GaussianBlur(16))
        COURSE_BLUR = COURSE_BLUR.point(lambda v: int(v * 0.45))
    return COURSE_BLUR


LESSONS = [("WEEK 1 · LESSON 2", ["Finding a winning", "product and niche"]),
           ("WEEK 3 · LESSON 3", ["Hooks: the first", "3 seconds"]),
           ("WEEK 4 · LESSON 3", ["Meta ads", "step by step"])]


@lru_cache(maxsize=4)
def lesson_card(k):
    eyebrow, lines = LESSONS[k]
    w, h = 820, 400
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rrect(d, (0, 0, w - 1, h - 1), 40, fill=(26, 26, 33, 255), outline=(60, 60, 74, 255), width=3)
    t_ = text_img(eyebrow, F_MONO, 34, GREEN)
    im.paste(t_, (50, 54), t_)
    y = 120
    for ln in lines:
        t_ = text_img(ln, F_BLACK, 72, WHITE)
        im.paste(t_, (48, y), t_)
        y += 92
    # play / lesson icon
    d.ellipse([w - 130, 40, w - 50, 120], outline=GREEN + (255,), width=5)
    d.polygon([(w - 100, 62), (w - 100, 98), (w - 70, 80)], fill=GREEN + (255,))
    return im


# ---------------------------------------------------------------- checklist
ROWS = ["HOOK", "RE-HOOK", "VALUE", "PAYOFF", "LOOP"]
ROW_Y0, ROW_DY = 600, 150


def checklist(img, t, checked_at, visible=None, blink_row=None, panel_alpha=1.0):
    """checked_at: list of times (or None) per row; visible: list of times rows appear."""
    d = ImageDraw.Draw(img)
    visible = visible or [-1] * 5
    if panel_alpha > 0:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rrect(ImageDraw.Draw(ov), (150, ROW_Y0 - 95, 930, ROW_Y0 + 4 * ROW_DY + 95), 46,
              fill=(10, 10, 14, int(225 * panel_alpha)), outline=(60, 60, 72, int(255 * panel_alpha)), width=3)
        img.paste(ov, (0, 0), ov)
        d = ImageDraw.Draw(img)
    for r, name in enumerate(ROWS):
        if t < visible[r]:
            continue
        ka = ease_out(prog(t, visible[r], 0.15))
        y = ROW_Y0 + r * ROW_DY
        x = 210 - 40 * (1 - ka)
        ck = checked_at[r]
        done = ck is not None and t >= ck
        box_col = GREEN if done else (190, 190, 200)
        if blink_row == r and not done and (int(t * 4) % 2 == 1):
            box_col = (90, 90, 100)
        rrect(d, (x, y - 46, x + 92, y + 46), 18, outline=box_col, width=7, fill=(18, 40, 28) if done else None)
        col = GREEN if done else WHITE
        sc = slam_scale(t, ck, 0.25, 0.14) if done else 1.0
        text(img, name, x + 130, y, 84, F_BLACK, col, scale=sc if done and t - ck < 0.2 else 1.0, anchor="lm",
             alpha=ka)
        if done:
            s = 92 * slam_scale(t, ck, 0.8, 0.14)
            ck_im = Image.new("RGBA", (int(s * 1.6), int(s * 1.6)), (0, 0, 0, 0))
            check_mark(ImageDraw.Draw(ck_im), ck_im.width / 2, ck_im.height / 2, s, GREEN + (255,), int(s * 0.17))
            if t - ck < 0.4:
                glow(img, ck_im, x + 46, y, 14, 1.3)
            paste(img, ck_im, x + 46, y)
        d = ImageDraw.Draw(img)




# ---------------------------------------------------------------- timelines + captions
class Timeline:
    def __init__(self, name):
        self.d = json.load(open(os.path.join(HERE, "vo", name + ".json")))
        self.lines = self.d["lines"]
        self.total = math.ceil(self.d["total"] * FPS + 1) / FPS

    def wt(self, word, line, nth=0):
        k = 0
        for w in self.lines[line - 1]["words"]:
            if w["w"] == word:
                if k == nth:
                    return w["t0"]
                k += 1
        raise KeyError((word, line, nth))

    def lt(self, line, end=False):
        L = self.lines[line - 1]
        return L["t1"] if end else L["t0"]

    def seg(self, line, idx, end=False):
        s = self.lines[line - 1]["segs"][idx]
        return s["t1"] if end else s["t0"]


CAP_Y = 1395
CAP_MAXW = 760


class Captions:
    def __init__(self, tl, hilite=None, hide=None):
        self.tl, self.hl, self.hide = tl, hilite or {}, hide or []
        out = []
        for L in tl.lines:
            ws, cur = L["words"], []
            for i, w in enumerate(ws):
                cur.append(w)
                nxt = ws[i + 1]["w"] if i + 1 < len(ws) else ""
                n_chars = sum(len(x["w"]) for x in cur)
                if w["w"][-1] in ".,?:!" or len(cur) == 3 or (n_chars + len(nxt) > 14 and len(cur) >= 2) or i == len(ws) - 1:
                    out.append({"line": L["i"], "words": cur, "t0": cur[0]["t0"]})
                    cur = []
        for j, c in enumerate(out):
            L = tl.lines[c["line"] - 1]
            nxt = out[j + 1] if j + 1 < len(out) else None
            c["t1"] = nxt["t0"] if (nxt and nxt["line"] == c["line"]) else L["t1"] + 0.05
        self.chunks = out
        self._cache = {}

    def img(self, idx, size):
        key = (idx, size)
        if key not in self._cache:
            c = self.chunks[idx]
            hl = self.hl.get(c["line"], {})
            f = font(F_BLACK, size)
            stroke = int(size * 0.12)
            gap = int(size * 0.26)
            ws = [w["w"] for w in c["words"]]
            widths = [f.getlength(w) for w in ws]
            w = int(sum(widths) + gap * (len(ws) - 1) + 2 * stroke + 8)
            h = int(size * 1.6 + 2 * stroke)
            im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            x, base = stroke + 4, int(size * 1.15 + stroke)
            for word, wd in zip(ws, widths):
                d.text((x, base), word, font=f, fill=hl.get(word, WHITE), stroke_width=stroke,
                       stroke_fill=(0, 0, 0), anchor="ls")
                x += wd + gap
            im = im.crop(im.getbbox()) if im.getbbox() else im
            self._cache[key] = im
        return self._cache[key]

    def draw(self, img, t):
        for a, b in self.hide:
            if a <= t < b:
                return
        for i, c in enumerate(self.chunks):
            if c["t0"] <= t < c["t1"]:
                k = prog(t, c["t0"], 0.09)
                size = int(78 * (0.86 + 0.14 * ease_out(k)))
                im = self.img(i, size)
                if im.width > CAP_MAXW:
                    im = self.img(i, int(size * CAP_MAXW / im.width))
                y = getattr(self, "y", CAP_Y)
                if getattr(self, "box", False):
                    pad_x, pad_y = 30, 16
                    bg = Image.new("RGBA", (im.width + 2 * pad_x, im.height + 2 * pad_y), (0, 0, 0, 0))
                    rrect(ImageDraw.Draw(bg), (0, 0, bg.width - 1, bg.height - 1), 26, fill=(0, 0, 0, 175))
                    paste(img, bg, W / 2 - 30, y)
                paste(img, im, W / 2 - 30, y)
                return


# ---------------------------------------------------------------- generic cards
@lru_cache(maxsize=32)
def card(eyebrow, lines, w=820, h=None, icon=True, title_size=72):
    h = h or (150 + 92 * len(lines) + 20)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rrect(d, (0, 0, w - 1, h - 1), 40, fill=(26, 26, 33, 255), outline=(60, 60, 74, 255), width=3)
    t_ = text_img(eyebrow, F_MONO, 34, GREEN)
    im.paste(t_, (50, 54), t_)
    y = 120
    for ln in lines:
        t_ = text_img(ln, F_BLACK, title_size, WHITE)
        im.paste(t_, (48, y), t_)
        y += int(title_size * 1.28)
    if icon:
        d.ellipse([w - 130, 40, w - 50, 120], outline=GREEN + (255,), width=5)
        d.polygon([(w - 100, 62), (w - 100, 98), (w - 70, 80)], fill=GREEN + (255,))
    return im


def chip(img, s, cx, cy, size=46, fg=WHITE, bg=(34, 34, 42), outline=(70, 70, 84), alpha=1.0):
    im = text_img(s, F_BLACK, size, fg)
    w, h = im.size
    pill = Image.new("RGBA", (w + int(size * 1.2), h + int(size * 0.8)), (0, 0, 0, 0))
    rrect(ImageDraw.Draw(pill), (0, 0, pill.width - 1, pill.height - 1), pill.height / 2, fill=bg + (255,),
          outline=outline + (255,), width=3)
    pill.paste(im, ((pill.width - w) // 2, (pill.height - h) // 2), im)
    paste(img, pill, cx, cy, alpha)
    return pill.size


# ---------------------------------------------------------------- DM call to action (TikTok)
def scene_dm(img, t, t0, t_viral, t_details, t_end):
    """Chat screen: 'DM me' label, VIRAL typed into a message box and sent, then big VIRAL."""
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=BG)
    type_t = [max(t0 + 0.35, t_viral - 0.62) + 0.12 * k for k in range(5)]
    t_send = type_t[-1] + 0.16
    sc = slam_scale(t, t0, 0.2)
    w1 = text_img("DM ME", F_BLACK, 112, WHITE, 8).width
    w2 = text_img("the word", F_BOLD, 64, GRAY).width
    x0 = (W - 60) / 2 - (w1 + 36 + w2) / 2
    text(img, "DM ME", x0, 330, 112, F_BLACK, WHITE, 8, scale=sc, anchor="lm")
    text(img, "the word", x0 + w1 + 36, 345, 64, F_BOLD, GRAY, scale=sc, anchor="lm")
    # chat card
    cx0, cx1, cy0, cy1 = 120, 920, 450, 980
    rrect(d, (cx0, cy0, cx1, cy1), 44, fill=(20, 20, 26), outline=(56, 56, 68), width=3)
    d.ellipse([cx0 + 34, cy0 + 30, cx0 + 114, cy0 + 110], fill=GREEN)
    text(img, "M", cx0 + 74, cy0 + 70, 46, F_BLACK, (0, 0, 0))
    text(img, "MONIK ACADEMY", cx0 + 140, cy0 + 56, 40, F_BLACK, WHITE, anchor="lm")
    text(img, "Usually replies instantly", cx0 + 140, cy0 + 98, 28, F_MED, GRAY, anchor="lm")
    d = ImageDraw.Draw(img)
    d.line([(cx0, cy0 + 140), (cx1, cy0 + 140)], fill=(46, 46, 58), width=2)
    # input bar
    by = cy1 - 80
    rrect(d, (cx0 + 26, by - 50, cx1 - 26, by + 50), 50, fill=(34, 34, 42), outline=(70, 70, 84), width=2)
    n = sum(1 for ts in type_t if t >= ts)
    typed = "VIRAL"[:n]
    sent = t >= t_send
    if typed and not sent:
        text(img, typed, cx0 + 66, by, 54, F_BLACK, WHITE, anchor="lm")
        tw = text_img(typed, F_BLACK, 54).width
    else:
        text(img, "Message…", cx0 + 66, by, 42, F_MED, (120, 120, 132), anchor="lm")
        tw = -12
    d = ImageDraw.Draw(img)
    if not sent and int(t * 3) % 2 == 0:
        d.rectangle([cx0 + 72 + tw, by - 28, cx0 + 77 + tw, by + 28], fill=GREEN)
    on = typed and not sent
    d.ellipse([cx1 - 116, by - 40, cx1 - 36, by + 40], fill=GREEN if on else (70, 70, 82))
    d.polygon([(cx1 - 92, by - 20), (cx1 - 92, by + 20), (cx1 - 52, by)], fill=(0, 0, 0) if on else (150, 150, 160))
    if sent:
        k = ease_out(prog(t, t_send, 0.18))
        bw, bh = 300, 110
        bx1 = cx1 - 50
        byy = lerp(by - 60, cy0 + 260, k)
        rrect(d, (bx1 - bw, byy - bh / 2, bx1, byy + bh / 2), 40, fill=GREEN)
        text(img, "VIRAL", bx1 - bw / 2, byy, 64, F_BLACK, (0, 0, 0))
        im = text_img("VIRAL", F_BLACK, int(290 * slam_scale(t, t_send, 0.35, 0.18)), GREEN)
        glow(img, im, W / 2 - 20, 1150, 34, 1.0 + 0.6 * (1 - prog(t, t_send, 0.3)))
        paste(img, im, W / 2 - 20, 1150)
        dk = ease_out(prog(t, t_details, 0.2))
        text(img, "for the details", W / 2 - 20, 1345, 58, F_BOLD, WHITE, alpha=dk)
        text(img, "(or comment it)", W / 2 - 20, 1420, 40, F_MED, GRAY, alpha=dk)
    return img


# ---------------------------------------------------------------- course mini-UI (any week highlighted)
def course_cards(img, t, t0, highlight, y0=530, title="My course"):
    text(img, "MONIK ACADEMY", 80, 330, 40, F_BLACK, GREEN, anchor="lm", spacing=6)
    text(img, title, 76, 420, 92, F_BLACK, WHITE, anchor="lm")
    d = ImageDraw.Draw(img)
    for k, (wk, name, n) in enumerate(WEEKS):
        a = ease_out(prog(t, t0 + 0.06 * k, 0.25))
        y = y0 + k * 156 + (1 - a) * 60
        hi = k == highlight
        rrect(d, (70, y, 900, y + 138), 30, fill=(30, 52, 40) if hi else (26, 26, 33),
              outline=GREEN if hi else (52, 52, 64), width=5 if hi else 2)
        text(img, wk, 110, y + 40, 30, F_MONO, GREEN, anchor="lm", alpha=a)
        text(img, name, 106, y + 92, 50, F_BLACK, WHITE, anchor="lm", alpha=a)
        text(img, f"{n} lessons", 870, y + 40, 28, F_MED, GRAY, anchor="rm", alpha=a)
        d = ImageDraw.Draw(img)


# ---------------------------------------------------------------- render
def render(frame_fn, total, f0, f1, out):
    tmp = out[:-4] + ".part.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-"] + venc_args(17) + ["-r", str(FPS), tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(f0, f1):
        p.stdin.write(frame_fn(n / FPS).tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, out)
    else:
        sys.exit("ffmpeg failed")


def make_frame(scenes, cap, overlay=None):
    def core(t):
        fn = scenes[0][1]
        for t0, f in scenes:
            if t >= t0:
                fn = f
        img = Image.new("RGB", (W, H), BG)
        out = fn(img, t)
        return out if out is not None else img

    def frame_pre(t):
        img = core(t)
        if overlay:
            overlay(img, t)
        cap.draw(img, t)
        return img

    def frame(t):
        return finish(frame_pre(t), t)

    return core, frame_pre, frame


def cli(frame, total, scenes):
    if sys.argv[1] == "still":
        frame(float(sys.argv[2])).save(sys.argv[3])
    elif sys.argv[1] == "render":
        render(frame, total, int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif sys.argv[1] == "info":
        print(total, int(round(total * FPS)), [round(s[0], 2) for s in scenes])


def mini_roller(d, cx, cy, s, tilt=0):
    """Small lint roller icon centred at (cx, cy), size s."""
    rw, rh = s * 0.42, s * 0.62
    d.line([(cx, cy - rh * 0.5), (cx + s * 0.32, cy - s * 0.95)], fill=(190, 190, 200), width=max(3, int(s * 0.08)))
    rrect(d, (cx + s * 0.24, cy - s * 1.08, cx + s * 0.42, cy - s * 0.86), s * 0.05, fill=(255, 120, 60))
    rrect(d, (cx - rw / 2, cy - rh / 2, cx + rw / 2, cy + rh / 2), rw * 0.35, fill=(245, 245, 250))
    for k in range(4):
        yy = cy - rh / 2 + rh * (0.2 + 0.2 * k)
        d.line([(cx - rw * 0.38, yy), (cx + rw * 0.38, yy)], fill=(210, 210, 220), width=max(1, int(s * 0.02)))


# ---------------------------------------------------------------- encoder (owner request 2026-12-11: upload quality)
# One place for every video encode. Rules:
# - RGB -> YUV with the BT.709 matrix and tagged BT.709 / TV range, so TikTok/Instagram/Metricool/Buffer don't guess
#   colours (untagged files can come out washed out or with blotchy dark gradients after their re-encode).
# - Accurate rounding + full chroma interpolation in the RGB->YUV step, and aq-mode 3, against banding in dark neon glows.
# - ~10 Mbps cap (TikTok/Instagram recommend roughly 5-10 Mbps for 1080x1920): higher bitrates don't survive their
#   re-encode anyway and only make the upload tools transcode or reject large files.
# - Fixed 2 s GOP, closed, H.264 High@4.1, yuv420p, 30 fps.
def venc_args(crf=17, maxrate="10M", tune=None):
    a = ["-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p",
         "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-maxrate", maxrate, "-bufsize", "20M",
         "-profile:v", "high", "-level:v", "4.1", "-pix_fmt", "yuv420p",
         "-g", "60", "-keyint_min", "60", "-sc_threshold", "0", "-x264-params", "aq-mode=3",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
    if tune:
        a[a.index("-profile:v"):a.index("-profile:v")] = ["-tune", tune]
    return a
