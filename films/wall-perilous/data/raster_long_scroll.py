#!/usr/bin/env python3
"""Long raster.art scroll for the perilous Wall, values hidden in the page itself.

Shots were taken in the user's Chrome on 2026-12-15 (collector "perilous", sorted
OFFER descending), viewport 1291x785 css, screenshot scale 0.84 (1084x659 px):
  s00   scrollTop 0, page as it stands (nav, notice, name, tabs, artists bar).
  sNN   scrollTop 785*NN with the sticky nav and tabs bar hidden, so each shot is
        exactly the next 785 css of the page and the shots stack with no overlap.
List prices and offers were hidden in the page with a style rule on
.yBdLkq_bestListing and .yBdLkq_bidPrice before any shot (no masking boxes).

Geometry is given in css and scaled by px-per-css = shot width / viewport width:
nav 0-56, tabs bar 142-182 in s00 (sticks under the nav once scrolled past),
scrollbar from the content width on. First run: 1291x785 viewport, content 1276.

Runs:
  perilous, 2026-12-15:        defaults (--speed 525 canvas px/s = 529 output px/s)
  perilousvault.eth, same day: --viewport 1512x829 --content-w 1497 --speed 529.4 --seconds 20

Usage:
  python3 raster_long_scroll.py <shots_dir> <out.mp4> [--speed 525] [--seconds T]
"""
import argparse
import subprocess
import sys
from pathlib import Path

from PIL import Image

CURSOR = (530, 320, 562, 360)  # first run only: pointer in s00, patched from top_clean
OUT_W, OUT_H = 1080, 1920
W = SHOT_H = 0
NAV = TABS = (0, 0)


def geometry(shot_size, viewport, content_w):
    global W, SHOT_H, NAV, TABS
    ppc = shot_size[0] / viewport[0]
    if abs(shot_size[1] / viewport[1] - ppc) > 0.003:
        sys.exit(f"shot {shot_size} does not match viewport {viewport}")
    W, SHOT_H = round(content_w * ppc), shot_size[1]
    NAV = (0, round(56 * ppc))
    TABS = (round(142 * ppc), round(182 * ppc))


def stitch(d: Path, viewport, content_w) -> Image.Image:
    shots = sorted(d.glob("s[0-9][0-9].jpg"))
    if len(shots) < 2:
        sys.exit("no shots")
    ims = [Image.open(p).convert("RGB") for p in shots]
    geometry(ims[0].size, viewport, content_w)
    for p, im in zip(shots, ims):
        if im.size != ims[0].size:
            sys.exit(f"{p.name} is {im.size}")
    clean = d / "top_clean.jpg"
    if clean.exists():
        ims[0].paste(Image.open(clean).convert("RGB").crop(CURSOR), CURSOR[:2])
    c = Image.new("RGB", (W, SHOT_H * len(ims)))
    for k, im in enumerate(ims):
        c.paste(im.crop((0, 0, W, SHOT_H)), (0, SHOT_H * k))
    return c


def render(c: Image.Image, out: Path, speed: float, fps: int, hold: float = 1.0,
           ramp: float = 0.5, seconds: float = 0.0) -> int:
    a = W / OUT_W
    s_max = c.size[1] - OUT_H * a
    if seconds:
        want = speed * (seconds - 2 * hold - ramp)
        if want > s_max:
            sys.exit(f"canvas too short: need {want:.0f} px of scroll, have {s_max:.0f}")
        s_max = want
    # constant speed (canvas px/s) with a short ramp in and out
    cruise = (s_max - speed * ramp) / speed      # seconds at full speed
    t_scroll = cruise + 2 * ramp
    n = round((t_scroll + 2 * hold) * fps)

    def pos(t: float) -> float:
        t = t - hold
        if t <= 0:
            return 0.0
        if t < ramp:
            return speed * t * t / (2 * ramp)
        if t < ramp + cruise:
            return speed * ramp / 2 + speed * (t - ramp)
        if t < t_scroll:
            u = t_scroll - t
            return s_max - speed * u * u / (2 * ramp)
        return s_max

    nav = c.transform((OUT_W, round(NAV[1] / a)), Image.AFFINE, (a, 0, 0, 0, a, 0), Image.BICUBIC)
    tabs = c.transform((OUT_W, round((TABS[1] - TABS[0]) / a)), Image.AFFINE,
                       (a, 0, 0, 0, a, TABS[0]), Image.BICUBIC)
    p = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{OUT_W}x{OUT_H}", "-r", str(fps), "-i", "-",
         "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    for i in range(n):
        s = pos(i / fps)
        fr = c.transform((OUT_W, OUT_H), Image.AFFINE, (a, 0, 0, 0, a, s), Image.BICUBIC)
        fr.paste(nav, (0, 0))
        if s >= TABS[0] - NAV[1]:
            fr.paste(tabs, (0, round(NAV[1] / a)))
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    print(f"canvas {c.size}, scroll {s_max:.0f} px at {speed} px/s, {n} frames, {n / fps:.2f} s")
    return p.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shots_dir", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--speed", type=float, default=525.0, help="canvas px per second")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--seconds", type=float, default=0.0, help="total length; 0 = whole canvas")
    ap.add_argument("--viewport", default="1291x785", help="css viewport of the shots")
    ap.add_argument("--content-w", type=float, default=1276, help="css width left of the scrollbar")
    ap.add_argument("--canvas", type=Path)
    args = ap.parse_args()
    vp = tuple(int(v) for v in args.viewport.split("x"))
    c = stitch(args.shots_dir, vp, args.content_w)
    if args.canvas:
        c.save(args.canvas)
    sys.exit(render(c, args.out, args.speed, args.fps, seconds=args.seconds))


if __name__ == "__main__":
    main()
