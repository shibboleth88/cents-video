"""The cent sign as a cycle, for "and carrying on the gesture ..." in the CENTS introduction film (shibboleth, 2026-12-01 20:31Z):
"make an animation of the cent symbol with arrow marks on the ends of the top and bottom of the 'c' and have it circling.
adapt the cent symbol as necessary to make it look good."

The c is drawn as an open ring whose stroke swells on the left like a serif cent sign and thins toward its two ends; each
end carries an arrowhead pointing on along the circle, into the gap. The c turns; the vertical stroke stays. Colour is the
red of the film's opening cent sign (brightened), so the close answers the open.

    python3 -I cent_cycle.py <out.mp4> [frames] [still_frame]
"""
import math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1]; NF = int(sys.argv[2]) if len(sys.argv) > 2 else 120
W, H, FPS, K = 1080, 850, 30, 2
BG = (11, 9, 8); RED = (176, 52, 32); GLOW = (200, 70, 40)
C = (540.0, 425.0); R = 205.0
GAP = 92.0                         # degrees of opening on the right
TURN = 360.0 / NF                  # one full turn over the clip, so it loops
def S(v): return v * K

def width(u):                      # u: 0 at one end, 0.5 at the left (thickest), 1 at the other end
    return 13 + 25 * math.sin(math.pi * u) ** 1.6

def c_shape(rot):
    a0 = GAP / 2; a1 = 360 - GAP / 2          # math angles (y up), measured from +x
    n = 140; outer, inner = [], []
    for k in range(n + 1):
        u = k / n; a = math.radians(a0 + (a1 - a0) * u + rot); w = width(u) / 2
        outer.append((C[0] + (R + w) * math.cos(a), C[1] - (R + w) * math.sin(a)))
        inner.append((C[0] + (R - w) * math.cos(a), C[1] - (R - w) * math.sin(a)))
    heads = []
    for end, sgn in ((a0, -1), (a1, +1)):     # arrowhead at each end, pointing on along the circle (into the gap)
        a = math.radians(end + rot)
        p = (C[0] + R * math.cos(a), C[1] - R * math.sin(a))
        tx, ty = -math.sin(a) * sgn, -math.cos(a) * sgn          # tangent toward the gap (screen coordinates)
        nx, ny = math.cos(a), -math.sin(a)                         # radial
        L, Wd = 50, 30
        tip = (p[0] + tx * L * 0.62, p[1] + ty * L * 0.62)
        back = (p[0] - tx * L * 0.38, p[1] - ty * L * 0.38)
        heads.append([tip, (back[0] + nx * Wd, back[1] + ny * Wd), (back[0] - nx * Wd, back[1] - ny * Wd)])
    return outer + inner[::-1], heads

def frame(f):
    rot = f * TURN
    body, heads = c_shape(rot)
    lay = Image.new("L", (S(W), S(H)), 0); d = ImageDraw.Draw(lay)
    d.polygon([(S(x), S(y)) for x, y in body], fill=255)
    for h in heads: d.polygon([(S(x), S(y)) for x, y in h], fill=255)
    d.rectangle([S(C[0] - 7), S(C[1] - R - 92), S(C[0] + 7), S(C[1] + R + 92)], fill=255)   # the stroke, fixed
    glow = lay.filter(ImageFilter.GaussianBlur(S(18)))
    can = Image.new("RGB", (S(W), S(H)), BG)
    g = Image.new("RGB", (S(W), S(H)), GLOW); can = Image.composite(g, can, glow.point(lambda v: int(v * 0.45)))
    can = Image.composite(Image.new("RGB", (S(W), S(H)), RED), can, lay)
    return can.resize((W, H), Image.LANCZOS)

if __name__ == "__main__":
    if len(sys.argv) > 3:
        frame(int(sys.argv[3])).save(OUT); print(OUT); sys.exit()
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "medium", OUT], stdin=subprocess.PIPE)
    for f in range(NF): w.stdin.write(np.asarray(frame(f)).tobytes())
    w.stdin.close(); w.wait(); print(OUT, "written", NF, "frames")
