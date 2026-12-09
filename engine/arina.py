"""Arina Serzante painting-reveal videos.
Takes one of her clips (she holds a canvas back-to-camera, then turns it around), adds:
  - a TikTok-style hook caption (TikTok Sans, black text on white boxes, emoji) until the painting is turned,
  - an emoji burst at the reveal,
  - a small "link for prints and paintings in my bio" line during the last 5 seconds,
  - her chosen sound instead of the clip audio (no voiceover).
Usage:
  python3 arina.py make <clip.mp4> "<hook>" <out.mp4> [music_offset_s]
  python3 arina.py still <clip.mp4> "<hook>" <t> <out.png>
  python3 arina.py reveal <clip.mp4>          # prints detected reveal time
"""
import math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H, FPS = 1080, 1920, 30
F_TT = os.path.join(HERE, "fonts", "TikTokSans-Bold.woff")
F_TT_X = os.path.join(HERE, "fonts", "TikTokSans-ExtraBold.woff")
F_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
MUSIC = os.path.join(ROOT, "arina", "sound.mp3")
BIO_TEXT = "link for prints and paintings in my bio 🖼️👆"


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout
    return float(out.strip())


def frames(path, w, h, fps=FPS):
    """Yield RGB frames scaled/cropped to w x h."""
    vf = f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h}"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    p.wait()


def detect_reveal(path):
    """Time the painting faces the camera: the first big burst of motion (the canvas turning)
    after a calm stretch, plus ~0.7 s for the turn itself."""
    fr = [f.astype(np.float32) for f in frames(path, 120, 212, 10)]
    d = np.array([0.0] + [float(np.abs(fr[k][40:180] - fr[k - 1][40:180]).mean()) for k in range(1, len(fr))])
    for k in range(35, len(d)):
        calm = np.median(d[25:k]) if k > 27 else d[25]
        if d[k] > max(9.0, 2.6 * calm) and d[min(k + 2, len(d) - 1)] > 8:
            return k / 10.0 + 0.7
    return len(d) / 10.0 * 0.6


# ------------------------------------------------------------------ text with emoji
_fc = {}


def font(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]


def is_emoji(ch):
    o = ord(ch)
    return (o >= 0x1F000 or 0x2600 <= o <= 0x27BF or 0x2B00 <= o <= 0x2BFF or 0x2300 <= o <= 0x23FF
            or o in (0x200D, 0xFE0F, 0x2194, 0x2195, 0x2122))


def runs(s):
    out, cur, emo = [], "", None
    for ch in s:
        e = is_emoji(ch)
        if emo is None or e == emo:
            cur += ch
        else:
            out.append((cur, emo))
            cur = ch
        emo = e
    if cur:
        out.append((cur, emo))
    return out


_ec = {}


def emoji_img(seq, size):
    k = (seq, size)
    if k not in _ec:
        f = font(F_EMOJI, 109)
        im = Image.new("RGBA", (180 * max(1, len(seq)), 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((10, 10), seq, font=f, embedded_color=True)
        bb = im.getbbox()
        im = im.crop(bb) if bb else im
        s = size / 109 * 1.05
        _ec[k] = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    return _ec[k]


def split_emoji_seq(s):
    """Split an emoji run into single emoji (keeping ZWJ/FE0F joins)."""
    out = []
    for ch in s:
        if out and (ch in "‍️" or out[-1].endswith("‍")):
            out[-1] += ch
        else:
            out.append(ch)
    return out


def line_img(s, size, fg, path=F_TT, stroke=0, stroke_fill=(0, 0, 0)):
    f = font(path, size)
    parts = []
    for txt, emo in runs(s):
        if emo:
            for e in split_emoji_seq(txt):
                parts.append(emoji_img(e, size))
        else:
            w = int(f.getlength(txt)) + 2 * stroke + 2
            im = Image.new("RGBA", (w, int(size * 1.35) + 2 * stroke), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((stroke, stroke + int(size * 1.05)), txt, font=f, fill=fg, anchor="ls",
                                    stroke_width=stroke, stroke_fill=stroke_fill)
            parts.append(im)
    gap = int(size * 0.06)
    w = sum(p.width for p in parts) + gap * (len(parts) - 1)
    h = int(size * 1.35) + 2 * stroke
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x = 0
    for p in parts:
        out.alpha_composite(p, (x, (h - p.height) // 2 if p.height < h else 0))
        x += p.width + gap
    return out


def wrap(s, size, maxw, path=F_TT):
    words, lines, cur = s.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if line_img(t, size, (0, 0, 0), path).width <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def tiktok_box_text(s, size=58, maxw=860):
    """TikTok 'background' text style: black text on white rounded boxes, one box per line, centred."""
    lines = wrap(s, size, maxw)
    imgs = [line_img(l, size, (12, 12, 12)) for l in lines]
    padx, pady, r = int(size * 0.42), int(size * 0.16), int(size * 0.32)
    lh = imgs[0].height + 2 * pady
    w = max(i.width for i in imgs) + 2 * padx
    out = Image.new("RGBA", (w + 4, lh * len(imgs) + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    for k, im in enumerate(imgs):
        bw = im.width + 2 * padx
        x0 = (w - bw) // 2
        d.rounded_rectangle([x0, k * lh, x0 + bw, (k + 1) * lh + (2 if k < len(imgs) - 1 else 0)], r, fill=(255, 255, 255))
    for k, im in enumerate(imgs):
        out.alpha_composite(im, ((w - im.width) // 2, k * lh + pady))
    return out


def paste_scaled(base, im, cx, cy, scale=1.0, alpha=1.0):
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if alpha < 1.0:
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im = im.copy()
        im.putalpha(a)
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def ease_out(k):
    k = max(0.0, min(1.0, k))
    return 1 - (1 - k) ** 3


def back_out(k):
    k = max(0.0, min(1.0, k))
    s = 2.0
    return 1 + (s + 1) * (k - 1) ** 3 + s * (k - 1) ** 2


# ------------------------------------------------------------------ overlay
BURST = ["😍", "✨", "🎨", "🔥", "💛", "✨", "😮", "🖼️"]


def overlay(base, t, hook_im, bio_im, t_rev, dur, seed):
    # hook: pops in, stays until just after the turn, then slides up and fades
    k_in = back_out(t / 0.35)
    out_k = ease_out((t - (t_rev + 0.25)) / 0.35)
    if out_k < 1:
        paste_scaled(base, hook_im, W / 2, 330 - 60 * out_k, 0.85 + 0.15 * k_in, (1 - out_k) * min(1, t / 0.12 + 0.01))
    # small "wait for it" nudge with a bouncing eyes emoji until the reveal
    if 0.8 < t < t_rev:
        a = min(1, (t - 0.8) / 0.25) * (1 - max(0, (t - t_rev + 0.2) / 0.2))
        nudge = line_img("wait for it 👀", 44, (255, 255, 255), F_TT, 5)
        paste_scaled(base, nudge, W / 2, 330 + hook_im.height / 2 + 70 + 6 * math.sin(t * 7), 1.0, max(0, a))
    # emoji burst at the reveal
    rnd = random.Random(seed)
    for i, e in enumerate(BURST):
        t0 = t_rev + 0.05 + i * 0.06
        d = t - t0
        if 0 < d < 1.6:
            x0 = rnd.choice([rnd.uniform(90, 260), rnd.uniform(W - 260, W - 90)])
            y0 = rnd.uniform(600, 1300)
            sc = back_out(d / 0.3) * (1 - max(0, (d - 1.2) / 0.4))
            im = emoji_img(e, 110)
            paste_scaled(base, im, x0 + 30 * math.sin(d * 4 + i), y0 - d * 160, max(0.01, sc), min(1, sc))
    # bio line in the last 5 seconds
    tb = dur - 5.0
    if t >= tb:
        a = ease_out((t - tb) / 0.3)
        paste_scaled(base, bio_im, W / 2, 1430 + 20 * (1 - a), 1.0, a)


def build(clip, hook, out, music_offset=0.0, still_t=None, still_out=None, seed=1):
    dur = probe(clip)
    t_rev = detect_reveal(clip)
    hook_im = tiktok_box_text(hook)
    bio_im = line_img(BIO_TEXT, 40, (255, 255, 255), F_TT, 5)
    if still_t is not None:
        for n, f in enumerate(frames(clip, W, H)):
            if n / FPS >= still_t:
                img = Image.fromarray(f).convert("RGBA")
                overlay(img, n / FPS, hook_im, bio_im, t_rev, dur, seed)
                img.convert("RGB").save(still_out)
                return t_rev
        return t_rev
    tmp = out + ".v.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp],
                           stdin=subprocess.PIPE)
    for n, f in enumerate(frames(clip, W, H)):
        img = Image.fromarray(f).convert("RGBA")
        overlay(img, n / FPS, hook_im, bio_im, t_rev, dur, seed)
        enc.stdin.write(np.asarray(img.convert("RGB")).tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit("encode failed")
    af = f"atrim=start={music_offset}:duration={dur},asetpts=PTS-STARTPTS,afade=t=in:d=0.15,afade=t=out:st={max(0, dur - 0.6)}:d=0.6,loudnorm=I=-14:TP=-1.5"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", MUSIC, "-filter_complex", f"[1:a]{af}[a]", "-map", "0:v",
                    "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-shortest", "-movflags", "+faststart", out],
                   check=True)
    os.remove(tmp)
    print(f"done {out} {dur:.1f}s reveal at {t_rev:.2f}s")
    return t_rev


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "make":
        build(sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5]) if len(sys.argv) > 5 else 0.0)
    elif cmd == "still":
        build(sys.argv[2], sys.argv[3], None, still_t=float(sys.argv[4]), still_out=sys.argv[5])
    elif cmd == "pick":
        # choose the next clip (shuffle bag: every clip once before repeats, never the last one twice),
        # a hook not used in the last 4 posts, and a random start in the sound
        import glob, json
        hist = [h for h in json.load(open(os.path.join(HERE, "history.json"))) if h.get("brand") == "arina"]
        clips = sorted(glob.glob(os.path.join(ROOT, "arina", "clips", "*.mp4")))
        names = [os.path.basename(c) for c in clips]
        used = [h["clip"] for h in hist]
        cycle = used[-(len(used) % len(names)):] if used and len(used) % len(names) else []
        pool = [n for n in names if n not in cycle] or names
        if used and len(pool) > 1 and used[-1] in pool:
            pool.remove(used[-1])
        hooks = json.load(open(os.path.join(ROOT, "arina", "hooks.json")))
        recent = [h["hook"] for h in hist[-4:]]
        hpool = [x for x in hooks if x not in recent] or hooks
        music_len = probe(MUSIC)
        n = 1 + max([int(h["name"].split("-")[1]) for h in hist] or [0])
        print(json.dumps({"name": f"arina-{n:03d}", "clip": random.choice(pool), "hook": random.choice(hpool),
                          "music_offset": round(random.uniform(0, max(0, music_len - 12)), 1)}, ensure_ascii=False))
    elif cmd == "reveal":
        print(round(detect_reveal(sys.argv[2]), 2))
