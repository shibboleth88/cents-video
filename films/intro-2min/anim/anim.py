"""Data animations of all 10,000 Cents for the CENTS introduction film (2026-12-01).
Each Cent is its own on-chain image (sovrn-onchain/cents/<n>.webp), cut out as a disc. Positions come from the data
named in each clip: number order, year (index.json), median color of the image (feats.json), the wallet holding it
(cents.vision wallet_index_cents.json, snapshot 15 Nov 2026), and the Cents whose wallet changed between the
25 Oct and 15 Nov 2026 snapshots. Text is set later in the film, not burned in.

    python3 -I anim.py <clip> <out.mp4> <onchain cents dir> <collectors snapshots dir>
"""
import json, math, subprocess, sys, colorsys, collections
import numpy as np
from PIL import Image, ImageDraw, ImageFont
MONO = ImageFont.truetype("ibm-plex-mono-latin-500-normal.ttf", 26)
MONO_L = ImageFont.truetype("ibm-plex-mono-latin-500-normal.ttf", 40)
TR = json.load(open("/mnt/project-files/knowledge/data/cents_traits_sep2026.json"))
PAT = ["verdigris", "obsidian", "red", "desert", "gold"]
def patina(n):
    """the strongest patina tier a Cent carries (full, then significant, then notable; ties in the Atlas order), else orange, else none"""
    r = TR[str(n)]
    for tier in ("full", "significant", "notable"):
        for p in PAT:
            if r.get(f"{tier}_{p}"): return p
    return "orange" if r.get("orange") else "none"
GROUPS = ["verdigris", "obsidian", "red", "desert", "orange", "gold", "none"]
W, H, FPS = 1080, 850, 30
BG = np.array([11, 9, 8], np.uint8)
CLIP, OUT, CDIR, SNAP = sys.argv[1:5]
IDX = {r["n"]: r for r in json.load(open(f"{CDIR}/index.json"))}
YEAR = {n: int(r["attrs"]["year"]) for n, r in IDX.items()}
FE = {int(k): v for k, v in json.load(open("feats.json")).items()}
N = np.arange(1, 10001)
T = {s: np.load(f"tiles_{s}.npy") for s in (8, 14, 16, 24, 32, 48)}
T[4] = np.stack([np.asarray(Image.fromarray(t).resize((4, 4), Image.LANCZOS)) for t in T[8]])
MASK = {}
for _s in (12, 20, 40):   # in-between sizes for the zooming clips, from the 48 px tiles
    T[_s] = np.stack([np.asarray(Image.fromarray(t).resize((_s, _s), Image.LANCZOS)) for t in T[48]])
for s in T:
    yy, xx = np.mgrid[0:s, 0:s]; MASK[s] = ((yy + .5 - s / 2) ** 2 + (xx + .5 - s / 2) ** 2) < (s / 2 * 0.97) ** 2

def ease(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def grid(order, s=8, pitch=8.4, cols=125):
    """centres for Cents in `order` (list of numbers), row-major, centred in the frame"""
    rows = math.ceil(len(order) / cols); x0 = (W - cols * pitch) / 2 + pitch / 2; y0 = (H - rows * pitch) / 2 + pitch / 2
    P = np.zeros((10001, 2))
    for i, n in enumerate(order): P[n] = (x0 + (i % cols) * pitch, y0 + (i // cols) * pitch)
    return P
def hue_key(n):
    r, g, b, h, s, v = FE[n]
    # copper reds/browns sit near h 0-0.1; greens (verdigris) 0.15-0.5; rotate so the dark/low-saturation ones go last
    return (h + 0.92) % 1.0
def color_order():
    # bands of hue, each band dark to light, so the sorted field reads as a spectrum (a reading, not a measurement of value)
    ns = sorted(N, key=lambda n: hue_key(n))
    bands = np.array_split(np.array(ns), 25)
    out = []
    for b in bands: out += sorted(b.tolist(), key=lambda n: FE[n][5])
    return out
def draw(P, s=8, dim=None, big=None, scale=None, rot=None, extra=None):
    c = np.empty((H, W, 3), np.uint8); c[:] = BG
    t, m = T[s], MASK[s]
    for n in range(1, 10001):
        x, y = P[n]
        if rot is not None:
            cx, cy, a = rot; dx, dy = x - cx, y - cy; x, y = cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a)
        xi, yi = int(round(x - s / 2)), int(round(y - s / 2))
        if xi < 0 or yi < 0 or xi + s > W or yi + s > H: continue
        tile = t[n - 1]
        if dim is not None and dim[n] < 1: tile = (tile.astype(np.float32) * dim[n] + BG * (1 - dim[n])).astype(np.uint8)
        reg = c[yi:yi + s, xi:xi + s]; reg[m] = tile[m]
    if big:
        for n, k in big:   # (number, size in px) drawn on top, from the 24 px tiles scaled
            x, y = P[n]; sz = int(k)
            if sz < 4: continue
            im = Image.fromarray(T[24][n - 1]).resize((sz, sz), Image.LANCZOS); a = np.asarray(im)
            yy, xx = np.mgrid[0:sz, 0:sz]; mm = ((yy + .5 - sz / 2) ** 2 + (xx + .5 - sz / 2) ** 2) < (sz / 2 * 0.97) ** 2
            xi, yi = int(round(x - sz / 2)), int(round(y - sz / 2))
            x0, y0, x1, y1 = max(0, xi), max(0, yi), min(W, xi + sz), min(H, yi + sz)
            if x1 <= x0 or y1 <= y0: continue
            reg = c[y0:y1, x0:x1]; sub = a[y0 - yi:y1 - yi, x0 - xi:x1 - xi]; sm = mm[y0 - yi:y1 - yi, x0 - xi:x1 - xi]
            reg[sm] = sub[sm]
    if extra: c = extra(c)
    return c

SIZES = sorted(T)
def draw_view(P, z, focus, tile_px, only=None):
    """P in base coordinates; screen = (P - focus) * z + centre; each Cent drawn at the nearest tile size to tile_px"""
    c = np.empty((H, W, 3), np.uint8); c[:] = BG
    s = min(SIZES, key=lambda v: abs(v - tile_px)); t, m = T[s], MASK[s]
    X = (P[:, 0] - focus[0]) * z + W / 2; Y = (P[:, 1] - focus[1]) * z + H / 2
    for n in (only if only is not None else range(1, 10001)):
        xi, yi = int(round(X[n] - s / 2)), int(round(Y[n] - s / 2))
        if xi < 0 or yi < 0 or xi + s > W or yi + s > H: continue
        reg = c[yi:yi + s, xi:xi + s]; reg[m] = t[n - 1][m]
    return c

def lerp(A, B, t, stagger=None):
    if stagger is None: return A + (B - A) * ease(t)
    tt = ease(np.clip((t - stagger * 0.4) / 0.6, 0, 1))[:, None]
    return A + (B - A) * tt
def writer(path):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "medium", path], stdin=subprocess.PIPE)
def run(frames):
    w = writer(OUT)
    for f in frames: w.stdin.write(np.ascontiguousarray(f).tobytes())
    w.stdin.close(); w.wait(); print(OUT, "written")


def year_bars(s=4, pitch=2.85, per=5):
    """a column per year, 1910 to 1982, Cents stacked up from a baseline in number order: the counts by year"""
    years = list(range(1910, 1983)); colw = per * pitch; x0 = (W - len(years) * colw) / 2; base = H - 70
    P = np.zeros((10001, 2)); k = collections.Counter()
    for n in N:
        y = YEAR[n]; i = k[y]; k[y] += 1; c = years.index(y)
        P[n] = (x0 + c * colw + (i % per) * pitch + pitch / 2, base - (i // per) * pitch - pitch / 2)
    return P, x0, colw, base
def label(c, text, x, y, anchor="mm", fill=(147, 135, 127)):
    im = Image.fromarray(c); ImageDraw.Draw(im).text((x, y), text, font=MONO, fill=fill, anchor=anchor); return np.asarray(im).copy()
def patina_layout():
    groups = [[n for n in N if patina(n) == g] for g in GROUPS]
    P, k = wallet_layout_rows(groups)
    return P, groups
def wallet_layout_rows(groups, pitch=8.4, gap=60):
    """groups side by side as columns of equal height, widths by count, with room for a label under each"""
    tot = sum(len(g) for g in groups); avail = W - 60 - gap * (len(groups) - 1) / 3
    rows = 80; x = 30; P = np.zeros((10001, 2)); boxes = []
    for g in groups:
        cols = max(1, math.ceil(len(g) / rows)); pw = pitch * 0.8
        for i, n in enumerate(sorted(g)): P[n] = (x + (i // rows) * pw + pw / 2, 120 + (i % rows) * pw * 1.2 / 1.2 * 1.0 + pw / 2)
        boxes.append((x, cols * pw)); x += cols * pw + 14
    # centre the row of columns
    span = x - 14 - 30; dx = (W - span) / 2 - 30
    P[:, 0] += dx; return P, [(bx + dx, bw) for bx, bw in boxes]

def wallets():
    w = json.load(open(f"{SNAP}/2026-11-15/raw/wallet_index_cents.json"))
    groups = sorted((sorted(int(c) for c in v) for v in w.values()), key=lambda g: -len(g))
    assert sum(map(len, groups)) == 10000, "every Cent in one wallet"
    return groups
def wallet_layout(groups, pitch=8.4, gap=4.2):
    """shelf packing of one near-square block per wallet, largest first, scaled to fit the frame"""
    blocks = []
    for g in groups:
        bw = math.ceil(math.sqrt(len(g))); bh = math.ceil(len(g) / bw); blocks.append((g, bw, bh))
    for maxw in range(900, 2400, 20):
        x = y = rowh = 0; pos = []
        for g, bw, bh in blocks:
            wpx = bw * pitch
            if x + wpx > maxw: x = 0; y += rowh + gap; rowh = 0
            pos.append((x, y)); x += wpx + gap; rowh = max(rowh, bh * pitch)
        tot_h = y + rowh
        if tot_h / maxw <= (H - 40) / (W - 40): break
    k = min((W - 40) / maxw, (H - 40) / tot_h)
    P = np.zeros((10001, 2)); ox = (W - maxw * k) / 2; oy = (H - tot_h * k) / 2
    for (g, bw, bh), (x, y) in zip(blocks, pos):
        for i, n in enumerate(g): P[n] = (ox + (x + (i % bw) * pitch + pitch / 2) * k, oy + (y + (i // bw) * pitch + pitch / 2) * k)
    return P, k

if CLIP == "keep":            # number order, then grouped by wallet (2.6 s)
    groups = wallets(); A = grid(list(N)); B, k = wallet_layout(groups)
    rank = np.zeros(10001)
    for i, g in enumerate(groups):
        for n in g: rank[n] = i / len(groups)
    s = 8 if k > 0.9 else 8
    run(draw(lerp(A, B, (f - 10) / 40, rank), s) for f in range(80))
elif CLIP == "resort":        # number order, by year, by color, into the wheel (8.5 s)
    A = grid(list(N)); Y = grid(sorted(N, key=lambda n: (YEAR[n], n))); C = grid(color_order())
    ranks = {n: i for i, n in enumerate(color_order())}
    cx, cy = W / 2, H / 2; Rmax = H / 2 - 16; Wh = np.zeros((10001, 2))
    for n in N:
        a = ranks[n] / 10000 * 2 * math.pi - math.pi / 2; r = 40 + (YEAR[n] - 1909) / (1982 - 1909) * (Rmax - 40)
        Wh[n] = (cx + r * math.cos(a), cy + r * math.sin(a))
    def fr(f):
        if f < 24: return draw(A)
        if f < 54: return draw(lerp(A, Y, (f - 24) / 30))
        if f < 84: return draw(Y)
        if f < 114: return draw(lerp(Y, C, (f - 84) / 30))
        if f < 150: return draw(C)
        if f < 190: return draw(lerp(C, Wh, (f - 150) / 40))
        return draw(Wh, rot=(cx, cy, (f - 190) / FPS * 0.12))
    run(fr(f) for f in range(255))
elif CLIP == "wheel":         # straight into the wheel and turning (8 s), for the options board
    ranks = {n: i for i, n in enumerate(color_order())}
    cx, cy = W / 2, H / 2; Rmax = H / 2 - 16; Wh = np.zeros((10001, 2)); A = grid(list(N))
    for n in N:
        a = ranks[n] / 10000 * 2 * math.pi - math.pi / 2; r = 40 + (YEAR[n] - 1909) / (1982 - 1909) * (Rmax - 40)
        Wh[n] = (cx + r * math.cos(a), cy + r * math.sin(a))
    st = np.array([0] + [YEAR[n] for n in N]); st = (st - 1909) / 73
    def fr(f):
        if f < 10: return draw(A)
        if f < 60: return draw(lerp(A, Wh, (f - 10) / 50, st))
        return draw(Wh, rot=(cx, cy, (f - 60) / FPS * 0.15))
    run(fr(f) for f in range(240))
elif CLIP == "moved":         # the Cents whose wallet changed, 25 Oct to 15 Nov 2026, lighting up (4.6 s)
    def inv(d):
        m = {}
        for wal, v in json.load(open(f"{SNAP}/{d}/raw/wallet_index_cents.json")).items():
            for c in v: m[int(c)] = wal
        return m
    a, b = inv("2026-10-25"), inv("2026-11-15"); moved = sorted(c for c in a if a[c] != b.get(c))
    print("moved:", len(moved))
    A = grid(list(N)); order = moved[:]; np.random.default_rng(7).shuffle(order)
    def fr(f):
        dim = np.ones(10001) * (1 - 0.62 * ease(f / 20))
        big = []
        for i, n in enumerate(order):
            t0 = 20 + i * 1.6
            if f >= t0:
                p = ease((f - t0) / 8); dim[n] = 1.0
                big.append((n, 8 + 22 * p - 8 * ease((f - t0 - 10) / 12)))
        return draw(A, dim=dim, big=big)
    run(fr(f) for f in range(140))
elif CLIP == "keep2":         # v2 (shibboleth 2026-12-01: "the cents are very small ... Perhaps it can use larger cents?"):
                              # the camera starts close, Cents about 40 px, and pulls back to about 16 px as they regroup by wallet
    groups = wallets(); A = grid(list(N)); B, k = wallet_layout(groups)
    rank = np.zeros(10001)
    for i, g in enumerate(groups):
        for n in g: rank[n] = i / len(groups)
    # the focus: the first blocks of the wallet layout (the largest wallets), top left of the packed field
    bx = [B[n] for g in groups[:12] for n in g]; fB = np.array(bx).mean(0); fA = A[groups[0][0]] * 0 + np.array([W * 0.34, H * 0.30])
    def fr(f):
        t = ease((f - 8) / 56)
        P = lerp(A, B, (f - 8) / 56, rank * 0.5)
        z = 4.6 + (2.1 - 4.6) * t; foc = fA + (fB - fA) * t
        pitch = 8.4 + (8.4 * k - 8.4) * t
        return draw_view(P, z, foc, 0.93 * pitch * z)
    run(fr(f) for f in range(84))
elif CLIP == "prism3":        # v2 (shibboleth: "Can I see a version with larger cents there as well?"): Cents at 32 px, labels at 40 px
    groups = {g: [n for n in N if patina(n) == g] for g in GROUPS}
    px, py = 170, H / 2; rng = np.random.default_rng(3)
    ang = {g: -0.62 + 1.24 * i / (len(GROUPS) - 1) for i, g in enumerate(GROUPS)}
    spread = {g: 0.012 + 0.05 * math.sqrt(len(v) / 10000) for g, v in groups.items()}
    birth = {n: rng.uniform(-1.4, 6.6) for n in N}; jit = {n: rng.uniform(-1, 1) for n in N}
    def extra(c):
        im = Image.fromarray(c); d = ImageDraw.Draw(im)
        tri = [(px - 95, py + 115), (px + 75, py + 115), (px - 10, py - 125)]
        d.polygon(tri, outline=(243, 236, 230), width=5)
        for g in GROUPS:
            a = ang[g]; r = 560
            d.text((px + 40 + r * math.cos(a), py + r * math.sin(a)), g, font=MONO_L, fill=(200, 188, 178), anchor="lm")
        return np.asarray(im).copy()
    def fr(f):
        t = f / FPS; P = np.full((10001, 2), -500.0); live = []
        for g, ns in groups.items():
            for n in ns:
                age = t - birth[n]
                if age < 0 or age > 2.4: continue
                if age < 0.7:
                    u = age / 0.7; P[n] = (-20 + u * (px - 10), py + 20 * (1 - u) + jit[n] * 10)
                else:
                    u = (age - 0.7) / 1.7; r = 20 + u * 520; a = ang[g] + jit[n] * spread[g]
                    P[n] = (px + 30 + r * math.cos(a), py + r * math.sin(a))
                live.append(n)
        live.sort(key=lambda n: birth[n])
        c = draw_view(P, 1.0, (W / 2, H / 2), 32, only=live)
        return extra(c)
    run(fr(f) for f in range(240))
elif CLIP == "resort2":       # number order, by year, by patina, by wallet (8 s); the film's label names each step
    A = grid(list(N)); Y, yx0, colw, base = year_bars()
    groups = [[n for n in N if patina(n) == g] for g in GROUPS]; Pp, boxes = wallet_layout_rows(groups)
    Wl, k = wallet_layout(wallets())
    print("patina groups:", [(g, len(x)) for g, x in zip(GROUPS, groups)])
    def years_lab(c):
        for yr in (1910, 1930, 1950, 1970, 1982):
            c = label(c, str(yr), yx0 + (yr - 1910) * colw + colw / 2, base + 30)
        return c
    ly = 120 + 80 * 8.4 * 0.8 + 34
    def pat_lab(c):
        B = dict(zip(GROUPS, boxes))
        for g in ("verdigris", "obsidian", "none"): c = label(c, g, B[g][0] + B[g][1] / 2, ly)
        x0 = B["red"][0]; x1 = B["gold"][0] + B["gold"][1]   # the four small groups share one label
        c = label(c, "red", (x0 + x1) / 2, ly); c = label(c, "desert orange gold", (x0 + x1) / 2, ly + 30)
        return c
    def fr(f):
        if f < 15: return draw(A)
        if f < 42: t = (f - 15) / 27; return draw(lerp(A, Y, t), s=8 if t < 0.5 else 4)
        if f < 82: return draw(Y, s=4, extra=years_lab)
        if f < 110: t = (f - 82) / 28; return draw(lerp(Y, Pp, t), s=4 if t < 0.5 else 8)
        if f < 152: return draw(Pp, s=8, extra=pat_lab)
        if f < 180: return draw(lerp(Pp, Wl, (f - 152) / 28))
        return draw(Wl)
    run(fr(f) for f in range(250))
elif CLIP == "prism2":        # one stream of Cents into a prism, out in rays by patina (8 s)
    groups = {g: [n for n in N if patina(n) == g] for g in GROUPS}
    px, py = 250, H / 2; rng = np.random.default_rng(3)
    ang = {g: -0.5 + 1.0 * i / (len(GROUPS) - 1) for i, g in enumerate(GROUPS)}
    birth = {}; 
    for g, ns in groups.items():
        for n in ns: birth[n] = rng.uniform(0, 6.0)
    def extra(c):
        im = Image.fromarray(c); d = ImageDraw.Draw(im)
        tri = [(px - 80, py + 95), (px + 60, py + 95), (px - 10, py - 105)]
        d.polygon(tri, outline=(243, 236, 230), width=4)
        for g in GROUPS:
            a = ang[g]; r = 545
            d.text((px + 40 + r * math.cos(a), py + r * math.sin(a)), g, font=MONO, fill=(147, 135, 127), anchor="lm")
        return np.asarray(im).copy()
    def fr(f):
        t = f / FPS; P = np.full((10001, 2), -100.0)
        for g, ns in groups.items():
            for n in ns:
                age = t - birth[n]
                if age < 0: continue
                if age < 0.6:   # the beam: along a line into the prism
                    u = age / 0.6; P[n] = (-10 + u * (px - 20), py + 40 * (1 - u) + (n % 7 - 3))
                elif age < 2.2:
                    u = (age - 0.6) / 1.6; r = u * 520; a = ang[g] + ((n * 7919) % 100 - 50) / 100 * 0.05
                    P[n] = (px + 30 + r * math.cos(a), py + r * math.sin(a))
        return draw(P, s=8, extra=extra)
    run(fr(f) for f in range(240))
elif CLIP == "prism":         # a beam into a prism, the Cents fanning out by color (8 s)
    order = color_order(); px, py = 470, H / 2
    rng = np.random.default_rng(3); t0 = rng.uniform(0, 7.2, 10000); spd = rng.uniform(0.9, 1.1, 10000)
    def extra(c):
        im = Image.fromarray(c); d = ImageDraw.Draw(im)
        d.line([(0, py + 30), (px - 40, py + 6)], fill=(243, 236, 230), width=5)
        tri = [(px - 70, py + 80), (px + 50, py + 80), (px - 10, py - 90)]
        d.polygon(tri, outline=(243, 236, 230), width=4)
        return np.asarray(im).copy()
    def fr(f):
        t = f / FPS; P = np.full((10001, 2), -100.0)
        for i, n in enumerate(order):
            age = (t - t0[i] * 0.55) * spd[i]
            if age < 0 or age > 1.6: continue
            a = -0.42 + 0.84 * (i / 10000)          # the fan, red at the top through to green and dark below
            r = 30 + age * 520
            P[n] = (px + 20 + r * math.cos(a), py + r * math.sin(a))
        return draw(P, s=14, extra=extra)
    run(fr(f) for f in range(240))
elif CLIP == "handoff":       # shibboleth 2026-12-01 21:34Z, option 1 for "continual transformation of value": every Cent in its
                              # wallet (cents.vision snapshot 25 Oct 2026); the 58 whose wallet changed by 15 Nov fly from the old
                              # holder to the new one. One layout holds both snapshots: each wallet's block has room for its Cents
                              # on either date, so the Cents that stay never move. Wallets new by 15 Nov start empty. (6.8 s)
    def inv(d):
        m = {}
        for wal, v in json.load(open(f"{SNAP}/{d}/raw/wallet_index_cents.json")).items():
            for c in v: m[int(c)] = wal
        return m
    a, b = inv("2026-10-25"), inv("2026-11-15")
    moved = sorted(c for c in a if a[c] != b.get(c)); assert len(a) == len(b) == 10000
    wl = sorted(set(a.values()) | set(b.values()))
    old = {w: [] for w in wl}; new = {w: [] for w in wl}
    for c in N: old[a[c]].append(int(c)); new[b[c]].append(int(c))
    cap = {w: max(len(old[w]), len(new[w])) for w in wl}
    order_w = sorted(wl, key=lambda w: (-cap[w], w))
    blocks = []
    for w in order_w:
        bw = math.ceil(math.sqrt(cap[w])); bh = math.ceil(cap[w] / bw); blocks.append((w, bw, bh))
    # skyline packing in half-slot units, largest block first, each at the lowest place it fits: v1 of this clip used shelf
    # packing, which left a dark void beside the 1,000-Cent block (Chang's artist wallet)
    pitch = 8.4
    def pack(maxu):
        sky = np.zeros(maxu, int); pos = []
        for w, bw, bh in blocks:
            wu, hu = 2 * bw + 1, 2 * bh + 1
            best = None
            for x in range(0, maxu - wu + 1):
                y = sky[x:x + wu].max()
                if best is None or y < best[1]: best = (x, y)
            x, y = best; sky[x:x + wu] = y + hu; pos.append((x, y))
        return pos, sky.max()
    for maxu in range(160, 700, 8):
        pos, hu = pack(maxu)
        if hu / maxu <= (H - 40) / (W - 40): break
    k = min((W - 40) / (maxu * pitch / 2), (H - 40) / (hu * pitch / 2)); ox = (W - maxu * pitch / 2 * k) / 2; oy = (H - hu * pitch / 2 * k) / 2
    slot = {}
    for (w, bw, bh), (x, y) in zip(blocks, pos):
        slot[w] = [(ox + (x * pitch / 2 + (i % bw) * pitch + pitch / 2) * k, oy + (y * pitch / 2 + (i // bw) * pitch + pitch / 2) * k) for i in range(bw * bh)]
    S0 = np.zeros((10001, 2)); S1 = np.zeros((10001, 2))
    for w in wl:
        stay = sorted(c for c in old[w] if b[c] == w); out_ = sorted(c for c in old[w] if b[c] != w); in_ = sorted(c for c in new[w] if a[c] != w)
        for i, c in enumerate(stay): S0[c] = S1[c] = slot[w][i]
        for i, c in enumerate(out_): S0[c] = slot[w][len(stay) + i]
        for i, c in enumerate(in_): S1[c] = slot[w][len(stay) + i]
    print("moved:", len(moved), "wallets:", len(wl), "tile scale k:", round(k, 3))
    rng = np.random.default_rng(11); seq = moved[:]; rng.shuffle(seq)
    START = {c: 30 + i * 1.9 for i, c in enumerate(seq)}
    trails = {c: [] for c in seq}
    def arc(p0, p1, u):
        d = np.subtract(p1, p0); L = float(np.hypot(*d)) + 1e-6
        nrm = np.array([-d[1], d[0]]) / L; ctrl = (np.add(p0, p1) / 2) + nrm * min(160, 0.35 * L) * (1 if d[0] >= 0 else -1)
        return (1 - u) ** 2 * np.array(p0) + 2 * (1 - u) * u * ctrl + u ** 2 * np.array(p1)
    def fr(f):
        P = S0.copy(); dim = np.ones(10001) * (1 - 0.6 * ease((f - 12) / 16)); big = []; lines = []
        for c in seq:
            t0 = START[c]; g = f - t0
            if g < 0: continue
            dim[c] = 1.0
            fly = ease((g - 8) / 24)
            p = arc(S0[c], S1[c], fly); P[c] = p
            size = 8 + 22 * ease(g / 8) - 22 * ease((g - 32) / 10)
            big.append((c, size))
            if 8 <= g <= 46:
                pts = [tuple(arc(S0[c], S1[c], ease((gg - 8) / 24))) for gg in np.linspace(max(8, g - 14), g, 10)]
                lines.append((pts, 1 - ease((g - 32) / 14)))
        def extra(cv):
            if not lines: return cv
            im = Image.fromarray(cv); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
            for pts, al in lines:
                if al > 0: d.line(pts, fill=(217, 146, 92, int(150 * al)), width=2)
            im = im.convert("RGBA"); im.alpha_composite(ov); return np.asarray(im.convert("RGB")).copy()
        # trails under the travelling Cents: draw the field and trails, then the big Cents on top
        base = draw(P, dim=dim, extra=extra)
        if not big: return base
        P2 = P.copy()
        return draw_over(base, P2, big)
    def draw_over(c, P, big):
        c = c.copy()
        for n, kk in big:
            x, y = P[n]; sz = int(kk)
            if sz < 4: continue
            im = Image.fromarray(T[48][n - 1]).resize((sz, sz), Image.LANCZOS); aa = np.asarray(im)
            yy, xx = np.mgrid[0:sz, 0:sz]; mm = ((yy + .5 - sz / 2) ** 2 + (xx + .5 - sz / 2) ** 2) < (sz / 2 * 0.97) ** 2
            xi, yi = int(round(x - sz / 2)), int(round(y - sz / 2))
            x0, y0, x1, y1 = max(0, xi), max(0, yi), min(W, xi + sz), min(H, yi + sz)
            if x1 <= x0 or y1 <= y0: continue
            reg = c[y0:y1, x0:x1]; sub = aa[y0 - yi:y1 - yi, x0 - xi:x1 - xi]; sm = mm[y0 - yi:y1 - yi, x0 - xi:x1 - xi]
            reg[sm] = sub[sm]
        return c
    run(fr(f) for f in range(205))
