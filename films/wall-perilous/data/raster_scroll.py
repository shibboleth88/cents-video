#!/usr/bin/env python3
"""Stitch the raster.art profile frames into one page and render a scroll clip.

Frames were captured in the user's Chrome on 2026-12-15 (collector "perilous",
sorted OFFER descending), one per card row: f0 at scrollTop 0 (header + row 0),
fk at the scrollTop that puts row k just under the sticky tabs bar.

Frame geometry, measured from the row divider lines (1383x868 screenshots):
  f0: nav 0-51, notice 51-83, name 83-129, tabs 129-165, artists 165-202,
      row 0 from 202; row 1 divider at 635.
  fk (k>=1): nav 0-51, sticky tabs 51-87, row k 87-520 (433 px), next divider 520.

Usage:
  python3 raster_scroll.py <frames_dir> <out.mp4> [--mask-values] [--seconds 12]
"""
import argparse
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

W = 1368          # crop off the scrollbar (x >= 1369)
ROW = 433         # row pitch in screenshot px
ROW0 = 202        # row 0 top in f0
NAV = 51          # fixed nav height
TABS = (129, 165) # tabs bar in f0; sticks at NAV..NAV+36 once scrolled past
OUT_W, OUT_H, FPS = 1080, 1920, 30


def stitch(frames_dir: Path, n_rows: int) -> Image.Image:
    f = [Image.open(frames_dir / f"f{k}.jpg").convert("RGB") for k in range(n_rows)]
    for k, im in enumerate(f):
        if im.size != (1383, 868):
            sys.exit(f"f{k}.jpg is {im.size}, expected (1383, 868)")
    c = Image.new("RGB", (W, ROW0 + ROW * n_rows))
    c.paste(f[0].crop((0, 0, W, ROW0 + ROW)), (0, 0))
    for k in range(1, n_rows):
        c.paste(f[k].crop((0, 87, W, 87 + ROW)), (0, ROW0 + ROW * k))
    return c


def mask_values(c: Image.Image, n_rows: int) -> int:
    """Cover the list price and offer lines (right end of each card's text)."""
    d = ImageDraw.Draw(c)
    n = 0
    for k in range(n_rows):
        top = ROW0 + ROW * k
        for col in range(4):
            right = 342 * (col + 1)
            box = (right - 120, top + 378, right - 8, top + 420)
            bg = c.getpixel((right - 125, top + 425))
            d.rectangle(box, fill=bg)
            n += 1
    return n


def ease(t: float) -> float:
    return t * t * (3 - 2 * t)  # smoothstep


def render(c: Image.Image, out: Path, seconds: float, hold: float = 1.0) -> int:
    a = W / OUT_W                       # input px per output px
    win = OUT_H * a                     # canvas px visible
    s_max = c.size[1] - win
    if s_max <= 0:
        sys.exit("canvas shorter than the window")
    n = round(seconds * FPS)
    nav_rows = round(NAV / a)
    tab_lo, tab_hi = round(NAV / a), round((NAV + TABS[1] - TABS[0]) / a)
    nav_img = c.transform((OUT_W, nav_rows), Image.AFFINE, (a, 0, 0, 0, a, 0), Image.BICUBIC)
    tabs_img = c.transform((OUT_W, tab_hi - tab_lo), Image.AFFINE,
                           (a, 0, 0, 0, a, TABS[0]), Image.BICUBIC)
    p = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(out)],
        stdin=subprocess.PIPE)
    scroll_frames = n - 2 * round(hold * FPS)
    for i in range(n):
        j = min(max(i - round(hold * FPS), 0), scroll_frames)
        s = s_max * ease(j / scroll_frames)
        fr = c.transform((OUT_W, OUT_H), Image.AFFINE, (a, 0, 0, 0, a, s), Image.BICUBIC)
        fr.paste(nav_img, (0, 0))
        if s >= TABS[0] - NAV:
            fr.paste(tabs_img, (0, tab_lo))
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    return p.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frames_dir", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--rows", type=int, default=9)
    ap.add_argument("--seconds", type=float, default=12.0)
    ap.add_argument("--mask-values", action="store_true")
    ap.add_argument("--canvas", type=Path, help="also save the stitched page")
    args = ap.parse_args()
    c = stitch(args.frames_dir, args.rows)
    if args.mask_values:
        print("masked", mask_values(c, args.rows), "price/offer blocks")
    if args.canvas:
        c.save(args.canvas)
    sys.exit(render(c, args.out, args.seconds))


if __name__ == "__main__":
    main()
