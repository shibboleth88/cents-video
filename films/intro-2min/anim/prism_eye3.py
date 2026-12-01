"""The living-system prism for the CENTS introduction film, preview v3 (shibboleth, 2026-12-01 20:57Z: "have the cents going into the eye. put the eye in the middle of the prism"; words reordered, minimalism became transformation). Earlier notes, 20:29Z on preview v1:
"put the eye inside the triangle and put the halo over the eye inside the triangle. make it a continuous triangle (not
separated at the top). please put the triangle roughly in the middle of the image. have the pennies coming into it in a
horizontal line ... make the rainbow spectrum parts light-like and shimmering. please have them separated from each other."
Words, one per band, red to violet (shibboleth, 19:00Z): history, currency, network, value, minimalism, systems, beauty.

Cents enter in a horizontal line, not touching; each is its own on-chain image (sovrn-onchain/cents/<n>.webp), cut out
as a disc. One triangle, with the eye and its rays inside it (after the pyramid and eye on the one-dollar bill, drawn
here, not copied), spreads them into seven separate bands of light.

    python3 -I prism_eye2.py <out.mp4> <onchain cents dir> [frames]

Run from a folder holding fraunces-latin-full-normal.ttf (public/fonts/*.woff2 saved as TTF with fontTools).
"""
import math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, CDIR = sys.argv[1], sys.argv[2]
NF = int(sys.argv[3]) if len(sys.argv) > 3 else 230
W, H, FPS, K = 1080, 850, 30, 2          # drawn at K x, then reduced
BG = np.array([11, 9, 8], np.float32); INK = (243, 236, 230); COPPER = (217, 146, 92); GOLD = (236, 190, 120)
WORDS = ["value", "network", "transformation", "history", "currency", "systems", "beauty"]   # red to violet (shibboleth, 20:57Z)
SPEC = [(255, 70, 58), (255, 146, 50), (255, 222, 80), (96, 214, 110), (70, 150, 255), (110, 100, 240), (186, 100, 240)]
DARK_TEXT = {1, 2, 3}                    # orange, yellow, green carry dark letters; the others light
def S(v): return v * K

# ---- geometry (output pixels) ----
APEX = (500.0, 205.0); BASE_Y = 655.0; HALF = 210.0           # one triangle, centred a little left of the middle
def half_at(y): return (y - APEX[1]) / (BASE_Y - APEX[1]) * HALF
def left_x(y): return APEX[0] - half_at(y)
def right_x(y): return APEX[0] + half_at(y)
EYE = (APEX[0], APEX[1] + (BASE_Y - APEX[1]) * 2 / 3)          # the eye at the triangle's centre (centroid)
LINE_Y = EYE[1]                                               # the Cents' horizontal line runs into the eye
ENTRY = (left_x(LINE_Y), LINE_Y)
EXIT_Y0, EXIT_Y1 = 430.0, 590.0                               # where the bands leave the right face
END_X, END_Y0, END_Y1 = 1110.0, 80.0, 920.0                  # the bands' far ends (past the right edge)
FILL = 0.78                                                   # share of each band's slot that is lit (the rest is gap)
WORD_RIGHT = 1052.0                                           # words end here (right-aligned along the band)
COIN, GAP = 64, 22
SPEED = 6.5

# ---- the Cents ----
rng = np.random.default_rng(1909)
picks = rng.choice(np.arange(1, 10001), size=60, replace=False)
def coin(n, s):
    im = Image.open(f"{CDIR}/{n}.webp").convert("RGB").crop((27, 27, 274, 274)).resize((s, s), Image.LANCZOS)
    m = Image.new("L", (s * 4, s * 4), 0); ImageDraw.Draw(m).ellipse((2, 2, s * 4 - 3, s * 4 - 3), fill=255)
    im.putalpha(m.resize((s, s), Image.LANCZOS)); return im
COINS = [coin(int(n), S(COIN)) for n in picks]
START_X = -COIN; PATH = ENTRY[0] - START_X; PATH_EYE = EYE[0] - START_X; PITCH = COIN + GAP

def font(path, size, wght=None, opsz=None):
    f = ImageFont.truetype(path, size)
    try:
        vals = []
        for a in f.get_variation_axes():
            nm = a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
            vals.append(wght if (nm.lower().startswith("weight") and wght) else opsz if (nm.lower().startswith("optical") and opsz) else a["default"])
        f.set_variation_by_axes(vals)
    except Exception:
        pass
    return f
WORD_FONT = font("fraunces-latin-full-normal.ttf", S(40), wght=520, opsz=36)

def blank(): return Image.new("RGBA", (S(W), S(H)), (0, 0, 0, 0))
def P(pts): return [(S(x), S(y)) for x, y in pts]
def ease(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
TRI = [APEX, (right_x(BASE_Y), BASE_Y), (left_x(BASE_Y), BASE_Y)]
XS = np.arange(S(W), dtype=np.float32) / K
YS = np.arange(S(H), dtype=np.float32) / K

def band_geom(i):
    sa, sb = (EXIT_Y1 - EXIT_Y0) / 7, (END_Y1 - END_Y0) / 7
    pad = (1 - FILL) / 2
    a0, a1 = EXIT_Y0 + sa * (i + pad), EXIT_Y0 + sa * (i + 1 - pad)
    b0, b1 = END_Y0 + sb * (i + pad), END_Y0 + sb * (i + 1 - pad)
    return [(right_x(a0), a0), (END_X, b0), (END_X, b1), (right_x(a1), a1)]

def band_masks():
    """per band: a soft core and a wide bloom, as float masks; plus the band's along-axis coordinate (0 at the face)"""
    out = []
    for i in range(7):
        g = band_geom(i)
        m = Image.new("L", (S(W), S(H)), 0); ImageDraw.Draw(m).polygon(P(g), fill=255)
        core = np.asarray(m.filter(ImageFilter.GaussianBlur(S(2.5))), np.float32) / 255
        bloom = np.asarray(m.filter(ImageFilter.GaussianBlur(S(14))), np.float32) / 255
        # brighter along the band's middle line than at its edges, like a beam
        mid0 = ((g[0][1] + g[3][1]) / 2); mid1 = ((g[1][1] + g[2][1]) / 2); x0 = (g[0][0] + g[3][0]) / 2
        u = np.clip((XS - x0) / (END_X - x0), 0, 1)
        midy = mid0 + (mid1 - mid0) * u; half = ((g[3][1] - g[0][1]) + ((g[2][1] - g[1][1]) - (g[3][1] - g[0][1])) * u) / 2
        dy = np.abs(YS[:, None] - midy[None, :]) / np.maximum(half[None, :], 1)
        profile = 0.72 + 0.28 * np.clip(1 - dy ** 2, 0, 1)
        out.append((core * profile, bloom, u, x0))
    return out

def word_layers():
    out = []
    for i, w in enumerate(WORDS):
        g = band_geom(i); x0 = (g[0][0] + g[3][0]) / 2; y0 = (g[0][1] + g[3][1]) / 2; y1 = (g[1][1] + g[2][1]) / 2
        ang = math.atan2(y1 - y0, END_X - x0)
        col = (24, 18, 15) if i in DARK_TEXT else (255, 252, 246)
        bb = WORD_FONT.getbbox(w); tw = (bb[2] - bb[0]) / K
        # right-align: the word's right end on the band's middle line at x = WORD_RIGHT
        L = (WORD_RIGHT - x0) / math.cos(ang) - tw / 2 - 6
        cx, cy = x0 + L * math.cos(ang), y0 + L * math.sin(ang)
        im = Image.new("RGBA", (int(S(tw + 24)), S(80)), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((im.width / 2, im.height / 2), w, font=WORD_FONT, fill=col + (255,), anchor="mm")
        im = im.rotate(-math.degrees(ang), resample=Image.BICUBIC, expand=True)
        out.append((im, (int(S(cx) - im.width / 2), int(S(cy) - im.height / 2))))
    return out

def tri_mask(inset=0):
    m = Image.new("L", (S(W), S(H)), 0)
    pts = TRI if not inset else [(APEX[0], APEX[1] + inset * 2.2), (right_x(BASE_Y) - inset * 2, BASE_Y - inset), (left_x(BASE_Y) + inset * 2, BASE_Y - inset)]
    ImageDraw.Draw(m).polygon(P(pts), fill=255); return m

def body_layer():
    """glassy dark fill with faint courses of stone, over the Cents so they pass into it"""
    im = blank(); d = ImageDraw.Draw(im)
    d.polygon(P(TRI), fill=(20, 16, 14, 240))
    course = (BASE_Y - APEX[1]) / 13; y = APEX[1] + course * 6; row = 0      # courses below the eye's rays only
    while y + course <= BASE_Y + .1:
        y2 = y + course
        d.line(P([(left_x(y2), y2), (right_x(y2), y2)]), fill=(147, 135, 127, 46), width=S(1))
        bw = 46; x = left_x(y2) + (row % 2) * bw / 2 + bw
        while x < right_x(y):
            if x > left_x(y) + 4: d.line(P([(x, y), (x, y2)]), fill=(147, 135, 127, 34), width=S(1))
            x += bw
        y = y2; row += 1
    return im

def inner_light():
    """the light entering, spreading inside the triangle and starting to split before it leaves"""
    im = blank(); d = ImageDraw.Draw(im)
    for i in range(7):                           # a faint fan per band, from the entry point to its start on the face
        g = band_geom(i)
        d.polygon(P([EYE, g[0], g[3]]), fill=SPEC[i] + (95,))
    im = im.filter(ImageFilter.GaussianBlur(S(5)))
    a = np.asarray(im.getchannel("A"), np.float32)
    ramp = np.clip((XS - EYE[0]) / (right_x(EXIT_Y1) - EYE[0]), 0, 1)[None, :]    # white near the entry, colour near the face
    rgb = np.asarray(im, np.float32)[..., :3]
    rgb = rgb * ramp[..., None] + np.array([255, 250, 240], np.float32) * (1 - ramp[..., None])
    a = a * (0.55 + 0.45 * ramp)
    a = a * (np.asarray(tri_mask(), np.float32) / 255)
    return Image.fromarray(np.dstack([rgb, a]).clip(0, 255).astype(np.uint8), "RGBA")

def halo_layer(glow, turn):
    """rays from the eye, inside the triangle only"""
    im = blank(); d = ImageDraw.Draw(im)
    for j in range(40):
        a = turn + 2 * math.pi * j / 40
        r0, r1 = 46, 46 + (70 if j % 2 else 120)
        al = int((120 if j % 2 else 190) * glow)
        d.line(P([(EYE[0] + r0 * math.cos(a), EYE[1] + r0 * math.sin(a)), (EYE[0] + r1 * math.cos(a), EYE[1] + r1 * math.sin(a))]),
               fill=GOLD + (al,), width=S(2))
    g = Image.new("L", (S(W), S(H)), 0); ImageDraw.Draw(g).ellipse(P([(EYE[0] - 70, EYE[1] - 70), (EYE[0] + 70, EYE[1] + 70)]), fill=int(110 * glow))
    g = g.filter(ImageFilter.GaussianBlur(S(26)))
    glowim = Image.new("RGBA", (S(W), S(H)), GOLD + (0,)); glowim.putalpha(g)
    glowim.alpha_composite(im); im = glowim
    clip = np.asarray(tri_mask(6), np.float32) / 255
    a = np.asarray(im.getchannel("A"), np.float32) * clip; im.putalpha(Image.fromarray(a.astype(np.uint8)))
    return im

def eye_layer():
    im = blank(); d = ImageDraw.Draw(im)
    ex, ey, ew, eh = EYE[0], EYE[1], 40, 16
    up = [(ex + ew * math.cos(t), ey - eh * math.sin(t)) for t in np.linspace(0, math.pi, 28)]
    lo = [(ex + ew * math.cos(t), ey - eh * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, 28)]
    d.polygon(P(up + lo), fill=(238, 230, 222, 255))
    d.ellipse(P([(ex - 12, ey - 12), (ex + 12, ey + 12)]), fill=COPPER + (255,))
    d.ellipse(P([(ex - 5, ey - 5), (ex + 5, ey + 5)]), fill=(11, 9, 8, 255))
    d.line(P(up), fill=INK + (255,), width=S(2)); d.line(P(lo), fill=INK + (255,), width=S(2))
    d.line(P(TRI + [TRI[0]]), fill=INK + (255,), width=S(3), joint="curve")
    return im

BANDS = band_masks(); WORDL = word_layers(); BODY = body_layer(); INNER = inner_light(); EYEL = eye_layer()
PHASE = np.random.default_rng(7).uniform(0, 2 * math.pi, (7, 3))

def frame(f):
    t = f / FPS
    rgb = np.broadcast_to(BG, (S(H), S(W), 3)).copy()
    for i, (core, bloom, u, x0) in enumerate(BANDS):
        rev = ease((f - 4 - 2 * i) / 40)
        reveal = np.clip((x0 + (END_X - x0) * rev - XS) / 26, 0, 1)
        ph = PHASE[i]
        # shimmer: two ripples running outward at different speeds plus a slow breathing, per band
        sh = (0.80 + 0.12 * np.sin(XS / 31 - t * 7.0 + ph[0]) + 0.08 * np.sin(XS / 11 - t * 13.0 + ph[1])) \
             * (0.93 + 0.07 * math.sin(t * 2.3 + ph[2]))
        fade_in = 0.45 + 0.55 * np.clip(u / 0.22, 0, 1)                      # softer where it leaves the face
        k = (reveal * sh * fade_in)[None, :]
        col = np.array(SPEC[i], np.float32)
        rgb += (core * k)[..., None] * col * 0.92 + (bloom * k)[..., None] * col * 0.28
    rgb = np.clip(rgb, 0, 255)
    can = Image.fromarray(rgb.astype(np.uint8), "RGB").convert("RGBA")
    for i, (im, pos) in enumerate(WORDL):
        a = ease((f - (44 + 9 * i)) / 14)
        if a <= 0: continue
        w = im.copy(); w.putalpha(w.getchannel("A").point(lambda v, q=a: int(v * q)))
        can.alpha_composite(w, pos)
    can.alpha_composite(BODY); can.alpha_composite(INNER)
    base = f * SPEED + PATH_EYE                  # Cent m sits at distance base - m * PITCH from the left
    for m in range(int((base - PATH_EYE - PITCH) // PITCH), int((base + PITCH) // PITCH) + 1):
        s = base - m * PITCH
        if s < -PITCH or s > PATH_EYE: continue
        x = START_X + s
        q = min(max((x - ENTRY[0]) / (EYE[0] - ENTRY[0]), 0.0), 1.0)       # 0 at the face, 1 at the eye
        sc = 1 - 0.82 * q ** 1.3; fade = 1 - max(0.0, (q - 0.55) / 0.45)
        if fade <= 0: continue
        im = COINS[m % len(COINS)]
        if sc < 1:
            px = max(2, int(S(COIN) * sc)); im = im.resize((px, px), Image.LANCZOS)
        if fade < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v, q=fade: int(v * q)))
        can.alpha_composite(im, (int(S(x) - im.width / 2), int(S(LINE_Y) - im.height / 2)))
    can.alpha_composite(halo_layer(0.6 + 0.4 * (0.5 + 0.5 * math.sin(t * 1.7)), t * 0.12))
    can.alpha_composite(EYEL)
    return can.convert("RGB").resize((W, H), Image.LANCZOS)

if __name__ == "__main__":
    if len(sys.argv) > 4:                        # still mode: <out.png> <cdir> <nf> <frame>
        frame(int(sys.argv[4])).save(OUT); print(OUT); sys.exit()
    w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "medium", OUT], stdin=subprocess.PIPE)
    for f in range(NF): w.stdin.write(np.asarray(frame(f)).tobytes())
    w.stdin.close(); w.wait(); print(OUT, "written", NF, "frames")
