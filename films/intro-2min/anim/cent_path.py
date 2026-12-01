"""One Cent's path on Bitcoin (shibboleth 2026-12-01 21:34Z, option 2 for "continual transformation of value").

Cent #3530's inscribed satoshi, followed on mempool.space from its reveal (block 836,281, March 25, 2024) through every
transaction that moved it, to the wallet cents.vision lists for it on November 15, 2026 (checked: the path ends there).
Ordinal theory: sats leave a transaction first in, first out; the batch reveal put inscription i<n> on output n.
Drawn as a chain of transactions (after the diagram in Nakamoto's paper, section 2): one box per transaction, with its
date and block height; the Cent hops from box to box. No addresses are shown.

    python3 -I cent_path.py <path.json> <cent.webp> <out.mp4>
"""
import json, math, subprocess, sys, datetime
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
PATH, CENT, OUT = sys.argv[1:4]
W, H, FPS, K = 1080, 850, 30, 2
BG = (11, 9, 8); INK = (243, 236, 230); DIM = (147, 135, 127); COP = (217, 146, 92); LINE = (90, 80, 74)
rows = json.load(open(PATH)); n = len(rows)
def S(v): return int(round(v * K))
MONO = ImageFont.truetype("ibm-plex-mono-latin-500-normal.ttf", S(26))
MONO_S = ImageFont.truetype("ibm-plex-mono-latin-500-normal.ttf", S(24))
# serpentine: 4, 4, 3 boxes
BW, BH, GX = 234, 104, 24
cols = 4; x0 = (W - (cols * BW + (cols - 1) * GX)) / 2
ys = [200, 450, 700]
pos = []
for i in range(n):
    r, c = divmod(i, cols)
    if r % 2: c = cols - 1 - c
    pos.append((x0 + c * (BW + GX) + BW / 2, ys[r]))
def date_s(d):
    t = datetime.date.fromisoformat(d); return t.strftime("%b ") + str(t.day) + t.strftime(", %Y")
cent = Image.open(CENT).convert("RGB").crop((27, 27, 274, 274))
def coin(sz):
    im = cent.resize((S(sz), S(sz)), Image.LANCZOS); m = Image.new("L", (S(sz) * 4, S(sz) * 4), 0)
    ImageDraw.Draw(m).ellipse((2, 2, S(sz) * 4 - 3, S(sz) * 4 - 3), fill=255); im.putalpha(m.resize(im.size, Image.LANCZOS)); return im
COIN = coin(78)
HOP, T0 = 15, 24                              # frames per hop, frame of the first hop
arrive = [0] + [T0 + HOP * i for i in range(1, n)]
NF = arrive[-1] + 40
def ease(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
def box_rect(i):
    x, y = pos[i]; return (x - BW / 2, y - BH / 2, x + BW / 2, y + BH / 2)
def edge_pts(i):
    """from box i to box i+1: side to side in a row, bottom to top between rows"""
    a, b = box_rect(i), box_rect(i + 1)
    if abs(pos[i][1] - pos[i + 1][1]) < 1:
        if pos[i + 1][0] > pos[i][0]: return (a[2], pos[i][1]), (b[0], pos[i][1])
        return (a[0], pos[i][1]), (b[2], pos[i][1])
    return (pos[i][0], a[3]), (pos[i + 1][0], b[1])
def frame(f):
    im = Image.new("RGBA", (S(W), S(H)), BG + (255,)); d = ImageDraw.Draw(im)
    cur = max(i for i in range(n) if arrive[i] <= f) if f >= 0 else 0
    for i in range(n - 1):                    # the chain's links
        p, q = edge_pts(i); lit = f >= arrive[i + 1]
        d.line([(S(p[0]), S(p[1])), (S(q[0]), S(q[1]))], fill=(COP if lit else LINE) + (255,), width=S(3))
        ang = math.atan2(q[1] - p[1], q[0] - p[0]); L = 14
        tip = q; l1 = (q[0] - L * math.cos(ang - 0.45), q[1] - L * math.sin(ang - 0.45)); l2 = (q[0] - L * math.cos(ang + 0.45), q[1] - L * math.sin(ang + 0.45))
        d.polygon([(S(tip[0]), S(tip[1])), (S(l1[0]), S(l1[1])), (S(l2[0]), S(l2[1]))], fill=(COP if lit else LINE) + (255,))
    for i, r in enumerate(rows):              # the transactions
        x0b, y0b, x1b, y1b = box_rect(i); lit = f >= arrive[i]
        glow = ease((f - arrive[i]) / 8) if lit else 0
        fill = tuple(int(BG[k] + (COP[k] - BG[k]) * 0.10 * glow) for k in range(3))
        d.rounded_rectangle([S(x0b), S(y0b), S(x1b), S(y1b)], radius=S(10), fill=fill + (255,), outline=(COP if lit else DIM) + (255,), width=S(3 if lit else 2))
        d.text((S(pos[i][0]), S(pos[i][1] - 16)), date_s(r["date"]), font=MONO, fill=(INK if lit else DIM) + (255,), anchor="mm")
        d.text((S(pos[i][0]), S(pos[i][1] + 22)), "block " + f"{r['height']:,}", font=MONO_S, fill=(DIM if lit else LINE) + (255,), anchor="mm")
    # the Cent: sits on top of the current box; hops along an arc to the next
    def top(i): return (pos[i][0], pos[i][1] - BH / 2 - 30)
    if cur < n - 1 and f >= arrive[cur + 1] - HOP:
        u = ease((f - (arrive[cur + 1] - HOP)) / HOP); a, b = top(cur), top(cur + 1)
        x = a[0] + (b[0] - a[0]) * u; y = a[1] + (b[1] - a[1]) * u - math.sin(math.pi * u) * 60
    else:
        x, y = top(cur)
    im.alpha_composite(COIN, (S(x) - COIN.width // 2, S(y) - COIN.height // 2))
    return im.convert("RGB").resize((W, H), Image.LANCZOS)
if __name__ == "__main__":
    if len(sys.argv) > 4:
        frame(int(sys.argv[4])).save(OUT); print(OUT); sys.exit()
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "medium", OUT], stdin=subprocess.PIPE)
    for f in range(NF): w.stdin.write(np.asarray(frame(f)).tobytes())
    w.stdin.close(); w.wait(); print(OUT, "written", NF, "frames")
