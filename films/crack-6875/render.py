"""Cent #6875: zoom in, pan down the long crack, then the short crack.

Flat 2D camera moves over the 1050 px obverse (the largest copy we have;
the 3000 px original is only on the failing Lexar drive). No captions,
no narration, no audio track. Vertical 1080x1920 for Instagram.

    python3 films/crack-6875/render.py --still   # review sheet with the path
    python3 films/crack-6875/render.py           # the MP4

Crack coordinates are in source pixels, traced by eye on enlarged crops
(see PATH.md). The camera follows a smoothed copy of each trace.
"""
import argparse
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = "/mnt/project-files/collector-wall/highres/6875.webp"
W, H, FPS = 1080, 1920, 30

# Coin circle in the source, measured by thresholding the white surround.
COIN_C, COIN_R = (522.0, 524.0), 427.0

# Long crack: from under the S of TRUST, through the 1 of 1967, to the rim.
LONG = [(805, 235), (792, 270), (785, 295), (780, 320), (775, 345), (771, 370),
        (765, 400), (760, 432), (754, 462), (750, 500), (742, 540), (735, 565),
        (726, 592), (720, 618), (712, 648), (708, 680), (703, 712), (694, 735),
        (690, 762), (688, 788), (684, 810), (680, 835), (675, 858), (668, 885),
        (658, 910), (645, 932)]
# Short crack: down from the rim at the T of TRUST, bending right to the rim.
SHORT = [(851, 262), (850, 300), (849, 340), (848, 375), (862, 390),
         (884, 402), (894, 418)]

Z_FULL = 1000 / (2 * COIN_R)   # whole obverse ~1000 px wide in the 1080 frame
Z_LONG = 3.2                   # window 337 x 600 source px
Z_SHORT = 3.8                  # window 284 x 505 source px

# Camera window for each pan, as source-y limits of the window centre.
LONG_Y = (330, 790)
SHORT_Y = (300, 385)

# Timeline in seconds.
# shibboleth 2026-12-01: 0.3 s on the full obverse, 3 s on the long crack, 1.3 s on
# the short one (the end hold is folded into those 1.3 s). Was 1.2, 6.0, 3.0 + 0.6.
T_HOLD, T_ZOOM, T_LONG, T_HOP, T_SHORT, T_END, T_BLACK = 0.3, 2.2, 3.0, 2.0, 1.3, 0.0, 0.8


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t) if t < 1 else 1.0


def ease_soft(t):
    """Smootherstep: zero velocity and acceleration at both ends."""
    t = min(max(t, 0.0), 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


def smooth(poly, passes=3):
    """Chaikin corner cutting, keeping the endpoints."""
    p = np.asarray(poly, float)
    for _ in range(passes):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        q.append(p[-1])
        p = np.asarray(q)
    return p


def clip_by_y(p, y0, y1):
    """The part of a top-to-bottom path between y0 and y1 (interpolated ends)."""
    out = []
    for a, b in zip(p[:-1], p[1:]):
        for y in (y0, y1):
            if (a[1] - y) * (b[1] - y) < 0:
                f = (y - a[1]) / (b[1] - a[1])
                out.append(a + f * (b - a))
        if y0 <= b[1] <= y1:
            out.append(b)
    out = sorted(out, key=lambda v: v[1])
    return np.asarray(out)


def along(p, f):
    """Point at fraction f of the arc length of polyline p."""
    seg = np.hypot(*(p[1:] - p[:-1]).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    s = f * cum[-1]
    i = min(np.searchsorted(cum, s, side="right") - 1, len(seg) - 1)
    g = (s - cum[i]) / seg[i] if seg[i] else 0
    return p[i] + g * (p[i + 1] - p[i])


def zoom_path(c0, z0, c1, z1, rho=1.2):
    """van Wijk & Nuij smooth pan-and-zoom, in terms of window width."""
    w0, w1 = W / z0, W / z1
    dx, dy = c1[0] - c0[0], c1[1] - c0[1]
    d2 = dx * dx + dy * dy
    if d2 < 1e-6:
        S = math.log(w1 / w0) / rho
        return lambda t: ((c0[0] + t * dx, c0[1] + t * dy), W / (w0 * math.exp(rho * t * S)))
    d1 = math.sqrt(d2)
    b0 = (w1 * w1 - w0 * w0 + rho ** 4 * d2) / (2 * w0 * rho * rho * d1)
    b1 = (w1 * w1 - w0 * w0 - rho ** 4 * d2) / (2 * w1 * rho * rho * d1)
    r0 = math.log(math.sqrt(b0 * b0 + 1) - b0)
    r1 = math.log(math.sqrt(b1 * b1 + 1) - b1)
    S = (r1 - r0) / rho

    def f(t):
        s = t * S
        u = w0 / (rho * rho * d1) * (math.cosh(r0) * math.tanh(rho * s + r0) - math.sinh(r0))
        w = w0 * math.cosh(r0) / math.cosh(rho * s + r0)
        return (c0[0] + u * dx, c0[1] + u * dy), W / w
    return f


LONG_P = clip_by_y(smooth(LONG), *LONG_Y)
SHORT_P = clip_by_y(smooth(SHORT), *SHORT_Y)

ZOOM_IN = zoom_path(COIN_C, Z_FULL, tuple(LONG_P[0]), Z_LONG)
HOP = zoom_path(tuple(LONG_P[-1]), Z_LONG, tuple(SHORT_P[0]), Z_SHORT)

MARKS = np.cumsum([0, T_HOLD, T_ZOOM, T_LONG, T_HOP, T_SHORT, T_END, T_BLACK])
DURATION = MARKS[-1]


def camera(t):
    """(centre, zoom) at time t, or None for black."""
    m = MARKS
    if t < m[1]:
        return COIN_C, Z_FULL
    if t < m[2]:
        return ZOOM_IN(ease((t - m[1]) / T_ZOOM))
    if t < m[3]:
        return tuple(along(LONG_P, ease_soft((t - m[2]) / T_LONG))), Z_LONG
    if t < m[4]:
        return HOP(ease((t - m[3]) / T_HOP))
    if t < m[5]:
        return tuple(along(SHORT_P, ease_soft((t - m[4]) / T_SHORT))), Z_SHORT
    if t < m[6]:
        return tuple(SHORT_P[-1]), Z_SHORT
    return None


def load_coin():
    """The obverse cut out of its white square, on black."""
    im = Image.open(SRC).convert("RGB")
    s = 4  # supersampled mask for a clean edge
    mask = Image.new("L", (im.width * s, im.height * s), 0)
    cx, cy, r = COIN_C[0] * s, COIN_C[1] * s, COIN_R * s
    ImageDraw.Draw(mask).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    mask = mask.resize(im.size, Image.LANCZOS)
    black = Image.new("RGB", im.size, (0, 0, 0))
    return Image.composite(im, black, mask)


def frame(coin, cam):
    if cam is None:
        return Image.new("RGB", (W, H), (0, 0, 0))
    (cx, cy), z = cam
    data = (1 / z, 0, cx - (W / 2) / z, 0, 1 / z, cy - (H / 2) / z)
    out = coin.transform((W, H), Image.AFFINE, data, resample=Image.BICUBIC, fillcolor=(0, 0, 0))
    if z > 2:
        out = out.filter(ImageFilter.UnsharpMask(radius=2, percent=40, threshold=2))
    return out


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def review_sheet(coin, path):
    """Three panels: the planned path on the full obverse, and two zoomed frames.
    The marks are for review only; the film has none."""
    full = frame(coin, (COIN_C, Z_FULL))
    d = ImageDraw.Draw(full)

    def to_screen(p):
        return [((x - COIN_C[0]) * Z_FULL + W / 2, (y - COIN_C[1]) * Z_FULL + H / 2) for x, y in p]

    for poly, col, label in ((LONG, (0, 230, 255), "1"), (SHORT, (255, 60, 200), "2")):
        pts = to_screen(poly)
        d.line(pts, fill=col, width=5, joint="curve")
        (x0, y0), (xa, ya), (xb, yb) = pts[0], pts[-2], pts[-1]
        ang = math.atan2(yb - ya, xb - xa)
        for da in (2.6, -2.6):
            d.line([(xb, yb), (xb + 30 * math.cos(ang + da), yb + 30 * math.sin(ang + da))], fill=col, width=5)
        d.text((x0 + 14, y0 - 70), label, font=font(64), fill=col)

    panels = [full,
              frame(coin, (tuple(along(LONG_P, 0.35)), Z_LONG)),
              frame(coin, (tuple(along(SHORT_P, 0.5)), Z_SHORT))]
    pw, ph = W // 2, H // 2
    sheet = Image.new("RGB", (pw * 3 + 40, ph + 20), (40, 40, 40))
    for i, p in enumerate(panels):
        sheet.paste(p.resize((pw, ph), Image.LANCZOS), (10 + i * (pw + 10), 10))
    sheet.save(path, quality=92)
    print("wrote", path)


def render(coin, path):
    n = int(round(DURATION * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-movflags", "+faststart", path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        pr.stdin.write(frame(coin, camera(i / FPS)).tobytes())
    pr.stdin.close()
    if pr.wait():
        sys.exit("ffmpeg failed")
    print("wrote", path, n, "frames", f"{DURATION:.2f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    coin = load_coin()
    if a.still:
        review_sheet(coin, a.out or os.path.join(HERE, "review_path_v1.jpg"))
    else:
        render(coin, a.out or os.path.join(HERE, "crack-6875_v1.mp4"))
