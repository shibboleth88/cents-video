#!/usr/bin/env python3
"""Long raster.art scroll for the perilous Wall, values hidden in the page itself.

Shots were taken in the user's Chrome on 2026-12-15 (collector "perilous", sorted
OFFER descending), viewport 1291x785 css, screenshot scale 0.84 (1084x659 px):
  s00   scrollTop 0, page as it stands (nav, notice, name, tabs, artists bar).
  sNN   scrollTop 785*NN with the sticky nav and tabs bar hidden, so each shot is
        exactly the next 785 css of the page and the shots stack with no overlap.
List prices and offers were hidden in the page with a style rule on
.yBdLkq_bestListing and .yBdLkq_bidPrice before any shot (no masking boxes).

Geometry in shot px (0.8395 px per css): nav 0-47, tabs bar 119-153 in s00;
once scrolled the tabs bar sticks under the nav at 47-81. Scrollbar from x 1071.

Usage:
  python3 raster_long_scroll.py <shots_dir> <out.mp4> [--speed 525] [--fps 30]
"""
import argparse
import subprocess
import sys
from pathlib import Path

from PIL import Image

W = 1071                 # crop the scrollbar
SHOT_H = 659             # one shot = 785 css
NAV = (0, 47)
TABS = (119, 153)        # in s00; sticks at NAV[1] once scrolled past
CURSOR = (530, 320, 562, 360)  # pointer over the gutter in s00, patched from top_clean
OUT_W, OUT_H = 1080, 1920


def stitch(d: Path) -> Image.Image:
    shots = sorted(d.glob("s[0-9][0-9].jpg"))
    if len(shots) < 2:
        sys.exit("no shots")
    ims = [Image.open(p).convert("RGB") for p in shots]
    for p, im in zip(shots, ims):
        if im.size != (1084, SHOT_H):
            sys.exit(f"{p.name} is {im.size}")
    clean = d / "top_clean.jpg"
    if clean.exists():
        ims[0].paste(Image.open(clean).convert("RGB").crop(CURSOR), CURSOR[:2])
    c = Image.new("RGB", (W, SHOT_H * len(ims)))
    for k, im in enumerate(ims):
        c.paste(im.crop((0, 0, W, SHOT_H)), (0, SHOT_H * k))
    return c


def render(c: Image.Image, out: Path, speed: float, fps: int, hold: float = 1.0,
           ramp: float = 0.5) -> int:
    a = W / OUT_W
    s_max = c.size[1] - OUT_H * a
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
    ap.add_argument("--canvas", type=Path)
    args = ap.parse_args()
    c = stitch(args.shots_dir)
    if args.canvas:
        c.save(args.canvas)
    sys.exit(render(c, args.out, args.speed, args.fps))


if __name__ == "__main__":
    main()
