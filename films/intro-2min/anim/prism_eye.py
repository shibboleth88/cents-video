"""The living-system prism for the CENTS introduction film, v3 design (shibboleth, 2026-12-01 19:00Z):
"make the prism like the prism on the dollar with the eye in it ... cents going in and a rainbow spectrum coming out ...
the cents going in less overlapped ... inside each of the colors of the spectrum put a word": history, currency, network,
value, minimalism, systems, beauty. No patina names.

Cents enter single file, not touching, from the lower left; each is its own on-chain image (sovrn-onchain/cents/<n>.webp),
cut out as a disc. A pyramid with a floating capstone, an eye and rays (after the reverse of the Great Seal on the
one-dollar bill, drawn here, not copied) turns them into seven bands, one word in each.

    python3 -I prism_eye.py <out.mp4> <onchain cents dir> [frames]

Run from a folder holding fraunces-latin-full-normal.ttf (public/fonts/*.woff2 saved as TTF with fontTools).
"""
import math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, CDIR = sys.argv[1], sys.argv[2]
NF = int(sys.argv[3]) if len(sys.argv) > 3 else 230
W, H, FPS, K = 1080, 850, 30, 2          # drawn at K x, then reduced
BG = (11, 9, 8); INK = (243, 236, 230); DIM = (147, 135, 127); COPPER = (217, 146, 92)
WORDS = ["history", "currency", "network", "value", "minimalism", "systems", "beauty"]
SPEC = [(214, 64, 52), (236, 132, 48), (240, 200, 64), (88, 170, 92), (58, 128, 206), (78, 80, 176), (140, 82, 186)]
DARK_TEXT = {1, 2, 3}                    # orange, yellow, green carry dark letters; the others light
def S(v): return v * K

# ---- geometry (in output pixels) ----
APEX = (360.0, 270.0); BASE_Y = 640.0; HALF = 165.0          # pyramid: apex, base line, half-width at the base
def half_at(y): return (y - APEX[1]) / (BASE_Y - APEX[1]) * HALF
CAP_Y = 392.0; TOP_Y = 406.0                                  # capstone base, top of the truncated body (the gap between)
def left_x(y): return APEX[0] - half_at(y)
def right_x(y): return APEX[0] + half_at(y)
ENTRY = (left_x(545.0), 545.0); EXIT_Y0, EXIT_Y1 = 478.0, 532.0
EXIT = (right_x((EXIT_Y0 + EXIT_Y1) / 2), (EXIT_Y0 + EXIT_Y1) / 2)
START = (-60.0, 905.0)                                        # where the line of Cents comes from (off frame, lower left)
COIN, GAP = 64, 20                                            # Cent diameter and the space between two Cents
SPEED = 6.5                                                   # px per frame along the path
END_X, END_Y0, END_Y1 = 1130.0, 30.0, 830.0                   # the bands' far ends (just past the right edge)
WORD_AT = 0.64                                                # where a word sits along its band

# ---- the Cents ----
rng = np.random.default_rng(1909)
picks = rng.choice(np.arange(1, 10001), size=60, replace=False)
def coin(n, s):
    im = Image.open(f"{CDIR}/{n}.webp").convert("RGB").crop((27, 27, 274, 274)).resize((s, s), Image.LANCZOS)
    m = Image.new("L", (s * 4, s * 4), 0); ImageDraw.Draw(m).ellipse((2, 2, s * 4 - 3, s * 4 - 3), fill=255)
    im.putalpha(m.resize((s, s), Image.LANCZOS)); return im
COINS = [coin(int(n), S(COIN)) for n in picks]
dx, dy = ENTRY[0] - START[0], ENTRY[1] - START[1]; PATH = math.hypot(dx, dy); ux, uy = dx / PATH, dy / PATH
PITCH = COIN + GAP

# ---- fonts ----
def font(path, size, wght=None, opsz=None):
    f = ImageFont.truetype(path, size)
    try:
        axes = {a["name"]: a for a in f.get_variation_axes()}
        vals = []
        for a in f.get_variation_axes():
            nm = a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
            vals.append(wght if (nm.lower().startswith("weight") and wght) else opsz if (nm.lower().startswith("optical") and opsz) else a["default"])
        f.set_variation_by_axes(vals)
    except Exception:
        pass
    return f
WORD_FONT = font("fraunces-latin-full-normal.ttf", S(44), wght=480, opsz=36)

# ---- static layers (K x) ----
def blank(): return Image.new("RGBA", (S(W), S(H)), (0, 0, 0, 0))
def P(pts): return [(S(x), S(y)) for x, y in pts]

def bands_layer():
    """seven bands from the right face to past the right edge; alpha ramps up away from the face"""
    lay = np.zeros((S(H), S(W), 4), np.float32)
    for i, col in enumerate(SPEC):
        a0 = EXIT_Y0 + (EXIT_Y1 - EXIT_Y0) * i / 7; a1 = EXIT_Y0 + (EXIT_Y1 - EXIT_Y0) * (i + 1) / 7
        b0 = END_Y0 + (END_Y1 - END_Y0) * i / 7; b1 = END_Y0 + (END_Y1 - END_Y0) * (i + 1) / 7
        m = Image.new("L", (S(W), S(H)), 0)
        ImageDraw.Draw(m).polygon(P([(right_x(a0), a0), (END_X, b0), (END_X, b1), (right_x(a1), a1)]), fill=255)
        m = np.asarray(m.filter(ImageFilter.GaussianBlur(S(1.2))), np.float32) / 255
        for c in range(3): lay[..., c] += m * col[c]
        lay[..., 3] = np.maximum(lay[..., 3], m)
    xs = np.arange(S(W), dtype=np.float32) / K
    ramp = np.clip((xs - EXIT[0]) / 170, 0, 1) * 0.62 + 0.30          # glow from the face outward
    lay[..., 3] *= ramp[None, :]
    return lay

def word_layers():
    out = []
    for i, w in enumerate(WORDS):
        a = EXIT_Y0 + (EXIT_Y1 - EXIT_Y0) * (i + .5) / 7; b = END_Y0 + (END_Y1 - END_Y0) * (i + .5) / 7
        x0, y0 = right_x(a), a; ang = math.degrees(math.atan2(b - y0, END_X - x0))
        cx = x0 + (END_X - x0) * WORD_AT; cy = y0 + (b - y0) * WORD_AT
        col = (24, 18, 15) if i in DARK_TEXT else (252, 248, 242)
        bb = WORD_FONT.getbbox(w); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        im = Image.new("RGBA", (tw + S(20), S(90)), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((im.width / 2, im.height / 2), w, font=WORD_FONT, fill=col + (255,), anchor="mm")
        im = im.rotate(-ang, resample=Image.BICUBIC, expand=True)
        out.append((im, (int(S(cx) - im.width / 2), int(S(cy) - im.height / 2)), ang, tw / K))
    return out

def pyramid_layer():
    """the body (truncated, with courses of masonry), drawn over the Cents so they pass into it"""
    im = blank(); d = ImageDraw.Draw(im)
    body = [(left_x(TOP_Y), TOP_Y), (right_x(TOP_Y), TOP_Y), (right_x(BASE_Y), BASE_Y), (left_x(BASE_Y), BASE_Y)]
    d.polygon(P(body), fill=(20, 16, 14, 246))
    y = TOP_Y; row = 0; course = (BASE_Y - TOP_Y) / 9
    while y + course <= BASE_Y + .1:            # courses, with staggered joints, faint
        y2 = y + course
        d.line(P([(left_x(y2), y2), (right_x(y2), y2)]), fill=(147, 135, 127, 70), width=S(1))
        bw = 46; off = (row % 2) * bw / 2
        x = left_x(y2) + off + bw
        while x < right_x(y):
            if x > left_x(y) + 4: d.line(P([(x, y), (x, y2)]), fill=(147, 135, 127, 52), width=S(1))
            x += bw
        y = y2; row += 1
    d.line(P(body + [body[0]]), fill=INK + (255,), width=S(3), joint="curve")
    return im

def capstone_layer(glow):
    """capstone with the eye, and rays behind it; glow 0..1 sets the rays' strength"""
    im = blank(); d = ImageDraw.Draw(im)
    cx, cy = APEX[0], (APEX[1] + CAP_Y * 2) / 3 - 4
    for j in range(36):                          # rays, upper half only
        a = math.pi + math.pi * (j + .5) / 36
        r0, r1 = 74, 74 + (60 if j % 2 else 104)
        al = int((120 if j % 2 else 170) * glow)
        d.line(P([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))]),
               fill=COPPER + (al,), width=S(2))
    cap = [(APEX[0], APEX[1]), (right_x(CAP_Y), CAP_Y), (left_x(CAP_Y), CAP_Y)]
    d.polygon(P(cap), fill=(26, 20, 17, 255)); d.line(P(cap + [cap[0]]), fill=INK + (255,), width=S(3), joint="curve")
    ex, ey, ew, eh = cx, cy + 10, 30, 12          # the eye: two arcs, iris, pupil
    pts_u = [(ex + ew * math.cos(t), ey - eh * math.sin(t)) for t in np.linspace(0, math.pi, 24)]
    pts_l = [(ex + ew * math.cos(t), ey + eh * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, 24)]
    d.polygon(P(pts_u + pts_l), fill=(236, 228, 220, 255))
    d.ellipse(P([(ex - 9, ey - 9), (ex + 9, ey + 9)]), fill=COPPER + (255,))
    d.ellipse(P([(ex - 4, ey - 4), (ex + 4, ey + 4)]), fill=(11, 9, 8, 255))
    d.line(P(pts_u), fill=INK + (255,), width=S(2)); d.line(P(pts_l), fill=INK + (255,), width=S(2))
    return im

def beam_layer():
    """the light inside the prism, entry to exit"""
    im = blank(); d = ImageDraw.Draw(im)
    d.line(P([ENTRY, EXIT]), fill=(255, 250, 240, 200), width=S(10))
    im = im.filter(ImageFilter.GaussianBlur(S(5)))
    d = ImageDraw.Draw(im); d.line(P([ENTRY, EXIT]), fill=(255, 252, 246, 230), width=S(3))
    return im

def ease(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)

BANDS = bands_layer(); WORDL = word_layers(); PYR = pyramid_layer(); BEAM = beam_layer()
XS = np.arange(S(W), dtype=np.float32) / K
print("word widths (px) and band angles:", [(w, round(tw), round(a)) for w, (_, _, a, tw) in zip(WORDS, WORDL)])

def frame(f):
    can = Image.new("RGBA", (S(W), S(H)), BG + (255,))
    # bands: reveal outward from the face, then a slow brightening wave running outward
    rev = EXIT[0] + (END_X - EXIT[0]) * ease((f - 4) / 44)
    reveal = np.clip((rev - XS) / 30, 0, 1)
    wave = 1 + 0.07 * np.sin((XS - f * 5.5) / 38)
    lay = BANDS.copy(); lay[..., 3] *= (reveal * np.clip(wave, 0, 1.07))[None, :]
    lay[..., 3] = np.clip(lay[..., 3], 0, 1)
    rgb = np.asarray(can, np.float32)[..., :3]; a = lay[..., 3:4]
    rgb = rgb * (1 - a) + lay[..., :3] * a
    can = Image.fromarray(np.dstack([rgb, np.full(rgb.shape[:2], 255, np.float32)]).astype(np.uint8), "RGBA")
    # words, one after another
    for i, (im, pos, ang, _) in enumerate(WORDL):
        t = ease((f - (44 + 9 * i)) / 14)
        if t <= 0: continue
        w = im.copy(); w.putalpha(w.getchannel("A").point(lambda v: int(v * t)))
        can.alpha_composite(w, pos)
    # the line of Cents, spaced, moving into the left face
    base = f * SPEED + PATH                      # Cent m sits at distance base - m * PITCH from START
    for m in range(int((base - PATH - PITCH) // PITCH), int((base + PITCH) // PITCH) + 1):
        s = base - m * PITCH
        if s < -PITCH or s > PATH + PITCH: continue
        x, y = START[0] + ux * s, START[1] + uy * s
        im = COINS[m % len(COINS)]
        fade = min(max((PATH + COIN * 0.35 - s) / (COIN * 0.9), 0.0), 1.0)   # dissolves as it meets the face
        if fade <= 0: continue
        if fade < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v, q=fade: int(v * q)))
        can.alpha_composite(im, (int(S(x) - S(COIN) / 2), int(S(y) - S(COIN) / 2)))
    can.alpha_composite(PYR)
    can.alpha_composite(BEAM)
    can.alpha_composite(capstone_layer(0.55 + 0.45 * (0.5 + 0.5 * math.sin(f / 18))))
    return can.convert("RGB").resize((W, H), Image.LANCZOS)

w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "medium", OUT], stdin=subprocess.PIPE)
for f in range(NF): w.stdin.write(np.asarray(frame(f)).tobytes())
w.stdin.close(); w.wait(); print(OUT, "written", NF, "frames")
