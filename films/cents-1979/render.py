"""All the 1979 Cents: one Cent fills the frame, the camera pulls back while
the other 1979 Cents arrive around it, and all of them end as one wall.

Vertical 1080x1920, 30 fps, no narration, no sound, no captions (Instagram).
Fronts only, cut out on black, from the 1050 px cents.vision fronts.

    python3 films/cents-1979/render.py --fetch           # download the fronts
    python3 films/cents-1979/render.py --still           # review sheet
    python3 films/cents-1979/render.py                   # the MP4

The 1979 list comes from the Sep 2026 trait export (year == 1979, any mint
mark). Cents are placed in CENTS number order, the first-numbered at the
centre, the rest outward in the order the wall fills.
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
import urllib.request

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
EXPORT = "/mnt/project-files/knowledge/data/cents_traits_sep2026.json"
FRONTS = os.environ.get("FRONTS_1979", "/home/user/work/fronts1979")
FRONT_URL = "https://cents.vision/pics/frontswebp/{n}.webp"
YEAR = "1979"

W, H, FPS = 1080, 1920, 30

# The wall: 20 x 32 = 640 cells, exactly the number of 1979 Cents.
COLS, ROWS = 20, 32
CELL_END = 50.0               # cell size in px when the fade begins
DRIFT = 0.08                  # slow pull-back under the whole run, so the end never freezes
COIN_IN_CELL = 0.94           # coin diameter as a fraction of the cell
CELL_START = 1000.0           # first Cent: coin ~940 px wide in the 1080 frame
ANCHOR = (9, 15)              # cell of the first Cent (just off the centre)
ASPECT = COLS / ROWS          # fill grows as an ellipse with the wall's shape
JITTER = 0.35                 # soft, uneven frontier (cells)
POP = 0.25                    # seconds for a Cent to arrive (fade + grow)

# Coin cut-out in the 1050 px source: circle of radius 425 (40.5 %, as
# onecent.tsx CUTOUT) around each image's measured centre.
SRC_R = 425

# Timeline (s). The zoom ends at 7.2 s; the fill outruns it from 5.0 s and
# reaches the wall's corners at 7.8 s; the full wall holds to 9.0 s.
T_HOLD, T_ZOOM, T_WALL, T_FADE, T_BLACK = 0.4, 6.8, 1.8, 0.5, 0.5
T_EXTRA = (5.0, 7.8)
MARKS = np.cumsum([0, T_HOLD, T_ZOOM, T_WALL, T_FADE, T_BLACK])
DURATION = float(MARKS[-1])


def cents_1979():
    d = json.load(open(EXPORT))
    return sorted(int(k) for k, v in d.items() if str(v.get("year")) == YEAR)


def fetch(ns):
    os.makedirs(FRONTS, exist_ok=True)
    for n in ns:
        p = os.path.join(FRONTS, f"{n}.webp")
        if os.path.exists(p) and os.path.getsize(p) > 10000:
            continue
        req = urllib.request.Request(FRONT_URL.format(n=n), headers={"User-Agent": "cents-video"})
        with urllib.request.urlopen(req, timeout=60) as r, open(p, "wb") as f:
            f.write(r.read())


def coin_centre(gray):
    """Centre of the coin: midpoints of the columns/rows that are >15 % coin."""
    m = gray < 215
    xs = np.nonzero(m.mean(0) > 0.15)[0]
    ys = np.nonzero(m.mean(1) > 0.15)[0]
    return (xs[0] + xs[-1]) / 2.0, (ys[0] + ys[-1]) / 2.0


def circle_alpha(size, feather=1.5):
    """Anti-aliased disc filling a size x size square."""
    c = (size - 1) / 2.0
    r = size / 2.0 - 0.5
    y, x = np.mgrid[0:size, 0:size]
    d = np.hypot(x - c, y - c)
    return (np.clip((r - d) / feather + 0.5, 0, 1) * 255).astype(np.uint8)


def load_cutout(n):
    """RGBA square of the coin, 2*SRC_R px, outside the disc transparent."""
    im = Image.open(os.path.join(FRONTS, f"{n}.webp")).convert("RGB")
    cx, cy = coin_centre(np.asarray(im.convert("L")))
    box = (round(cx - SRC_R), round(cy - SRC_R), round(cx + SRC_R), round(cy + SRC_R))
    sq = im.crop(box)
    sq.putalpha(Image.fromarray(circle_alpha(sq.size[0])))
    return sq


def pyramid(sq, smallest=24):
    levels = [sq]
    while levels[-1].size[0] // 2 >= smallest:
        s = levels[-1].size[0] // 2
        levels.append(levels[-1].resize((s, s), Image.LANCZOS))
    return levels  # largest first


def ease_soft(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


def bezier(x1, y1, x2, y2):
    """CSS cubic-bezier(x1, y1, x2, y2) as a function of t in [0, 1]."""
    def f(t):
        t = min(max(t, 0.0), 1.0)
        lo, hi = 0.0, 1.0
        for _ in range(40):  # solve x(s) = t by bisection
            s = (lo + hi) / 2
            x = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3
            lo, hi = (s, hi) if x < t else (lo, s)
        s = (lo + hi) / 2
        return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3
    return f


# Zoom: a short ease-in from the opening hold, a long settle onto the wall.
ZOOM_EASE = bezier(0.35, 0.0, 0.2, 1.0)


def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


# Cells in fill order: elliptical distance from the anchor, plus jitter.
def fill_order(seed=1979):
    rnd = random.Random(seed)
    ax, ay = ANCHOR
    cells = []
    for r in range(ROWS):
        for c in range(COLS):
            d = math.hypot(c - ax, (r - ay) * ASPECT)
            # Jitter only delays, so no neighbour is in frame before the zoom.
            dj = d + (rnd.uniform(0, 2 * JITTER) if d > 0 else -1)
            cells.append((dj, d, c, r))
    cells.sort()
    return cells


def cell_size(t):
    """Camera: cell size in px, eased in log space from CELL_START, times a
    linear drift that lands on CELL_END as the fade begins."""
    u = ZOOM_EASE((t - MARKS[1]) / T_ZOOM)
    end = CELL_END / (1 - DRIFT)
    drift = 1 - DRIFT * min(max((t - MARKS[1]) / (MARKS[3] - MARKS[1]), 0.0), 1.0)
    return CELL_START * (end / CELL_START) ** u * drift, u


def camera(t):
    c, u = cell_size(t)
    ax, ay = ANCHOR
    # Centre of view in cell units: from the anchor cell's centre to the wall's.
    vx = (ax + 0.5) + ((COLS / 2) - (ax + 0.5)) * u
    vy = (ay + 0.5) + ((ROWS / 2) - (ay + 0.5)) * u
    return c, vx, vy


def reach(t, extra):
    """Fill radius (cells): the frame's half width at the current zoom, plus a
    late extra that carries the fill out to the wall's corners."""
    c, _ = cell_size(t)
    return (W / 2) / c + extra * ease_soft((t - T_EXTRA[0]) / (T_EXTRA[1] - T_EXTRA[0]))


def build_schedule(cells):
    """Time each cell's Cent arrives: when the fill radius first reaches it."""
    extra = max(dj for dj, *_ in cells) + 0.01 - (W / 2) / cell_size(T_EXTRA[1])[0]
    ts = np.arange(0, T_EXTRA[1] + 1e-9, 1 / (FPS * 4))
    rs = np.array([reach(t, extra) for t in ts])
    out = []
    for dj, d, c, r in cells:
        if dj < 0:
            out.append(0.0)  # the anchor is there from the first frame
            continue
        i = np.searchsorted(rs, dj)
        out.append(float(ts[min(i, len(ts) - 1)]))
    return out



def render(still=False, out=None):
    ns = cents_1979()
    assert len(ns) == COLS * ROWS, f"{len(ns)} Cents dated {YEAR}, wall holds {COLS * ROWS}"
    cells = fill_order()
    arrive = build_schedule(cells)
    print(f"{len(ns)} Cents; loading fronts", file=sys.stderr)
    cut = {n: load_cutout(n) for n in ns}
    pyr = {n: pyramid(cut[n]) for n in ns}
    placed = [(ns[i], cells[i][2], cells[i][3], arrive[i]) for i in range(len(ns))]

    def frame(t):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        if t >= MARKS[4]:
            return img.convert("RGB")
        c, vx, vy = camera(min(t, MARKS[3]))
        for n, col, row, ta in placed:
            if t < ta:
                continue
            p = ease_out((t - ta) / POP) if ta > 0 else 1.0
            x = W / 2 + (col + 0.5 - vx) * c
            y = H / 2 + (row + 0.5 - vy) * c
            D = c * COIN_IN_CELL * (0.7 + 0.3 * p)
            if x + D / 2 < 0 or x - D / 2 > W or y + D / 2 < 0 or y - D / 2 > H:
                continue
            lv = pyr[n]
            k = 0
            while k + 1 < len(lv) and lv[k + 1].size[0] >= D:
                k += 1
            src = lv[k]
            S = src.size[0]
            X0, Y0 = math.floor(x - D / 2), math.floor(y - D / 2)
            X1, Y1 = math.ceil(x + D / 2), math.ceil(y + D / 2)
            sc = S / D
            ox, oy = (X0 - (x - D / 2)) * sc, (Y0 - (y - D / 2)) * sc
            tile = src.transform((X1 - X0, Y1 - Y0), Image.AFFINE,
                                 (sc, 0, ox, 0, sc, oy), resample=Image.BILINEAR)
            if p < 1:
                a = tile.getchannel("A").point(lambda v, p=p: int(v * p))
                tile.putalpha(a)
            # Clip to the frame before compositing.
            cx0, cy0 = max(X0, 0), max(Y0, 0)
            cx1, cy1 = min(X1, W), min(Y1, H)
            if cx1 <= cx0 or cy1 <= cy0:
                continue
            tile = tile.crop((cx0 - X0, cy0 - Y0, cx1 - X0, cy1 - Y0))
            img.alpha_composite(tile, (cx0, cy0))
        rgb = img.convert("RGB")
        if t >= MARKS[3]:
            f = 1 - (t - MARKS[3]) / T_FADE
            rgb = Image.fromarray((np.asarray(rgb).astype(np.uint16) * max(f, 0)).astype(np.uint8))
        return rgb

    if still:
        times = [0.0, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 8.5]
        th = [frame(t).resize((270, 480), Image.LANCZOS) for t in times]
        sheet = Image.new("RGB", (270 * 4 + 50, 480 * 2 + 30), (40, 40, 40))
        d = ImageDraw.Draw(sheet)
        for i, (t, im) in enumerate(zip(times, th)):
            x, y = 10 + (i % 4) * 280, 10 + (i // 4) * 490
            sheet.paste(im, (x, y))
            d.text((x + 6, y + 6), f"{t:.1f} s", fill=(255, 255, 255))
        p = out or os.path.join(HERE, "review_sheet.jpg")
        sheet.save(p, quality=88)
        frame(8.5).save(os.path.join(os.path.dirname(p), "wall.png"))
        print(p)
        return

    out = out or os.path.join(HERE, "cents-1979_v1.mp4")
    nframes = round(DURATION * FPS)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
         "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
         "-profile:v", "high", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE)
    for i in range(nframes):
        ff.stdin.write(frame(i / FPS).tobytes())
        if i % 30 == 0:
            print(f"frame {i}/{nframes}", file=sys.stderr)
    ff.stdin.close()
    ff.wait()
    print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--still", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.fetch:
        fetch(cents_1979())
    else:
        render(a.still, a.out)
