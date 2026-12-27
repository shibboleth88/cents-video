"""All the 1979 Cents, one after another: each Cent flashes on for one frame,
in CENTS number order, the same size and place, so the design holds still
and only the surface changes.

Vertical 1080x1920, no narration, no sound, no captions. Fronts only, cut
out on black (shared with render.py).

    python3 films/cents-1979/flipbook.py --fps 60   # ~11.6 s, one Cent a frame
    python3 films/cents-1979/flipbook.py --fps 30   # ~22.3 s, Instagram-safe rate
    python3 films/cents-1979/flipbook.py --fps 60 --still   # strip of the opening

Opening: the first Cent (#14) alone for 0.4 s, then a short ramp (the next
Cents for a few frames each) into one Cent a frame. Cut to black at the end.
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render  # noqa: E402  (cents_1979, load_cutout, FRONTS)

W, H = 1080, 1920
COIN_D = 960          # coin diameter on screen, px
HOLD_S = 0.4          # first Cent alone
RAMP_S = [0.2, 0.13, 0.1, 0.08, 0.067, 0.05, 0.05, 0.033, 0.033]  # next Cents, s each
BLACK_S = 0.5


def schedule(n_cents, fps):
    """Frames per Cent: hold, ramp, then one frame each."""
    frames = [round(HOLD_S * fps)]
    frames += [max(1, round(s * fps)) for s in RAMP_S]
    frames += [1] * (n_cents - len(frames))
    return frames


def coin_frame(sq):
    """The cut-out coin, scaled to COIN_D, centred on a black 1080x1920 frame."""
    coin = sq.resize((COIN_D, COIN_D), Image.LANCZOS)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    img.alpha_composite(coin, ((W - COIN_D) // 2, (H - COIN_D) // 2))
    return img.convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--still", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()

    ns = render.cents_1979()
    assert len(ns) == 640, len(ns)
    frames = schedule(len(ns), a.fps)
    total = sum(frames) + round(BLACK_S * a.fps)
    print(f"{len(ns)} Cents, {a.fps} fps, {total} frames, {total / a.fps:.2f} s", file=sys.stderr)

    if a.still:
        strip = Image.new("RGB", (8 * 270, 480))
        for i, n in enumerate(ns[:8]):
            strip.paste(coin_frame(render.load_cutout(n)).resize((270, 480), Image.LANCZOS), (i * 270, 0))
        p = a.out or os.path.join(HERE, "flipbook_strip.jpg")
        strip.save(p, quality=88)
        print(p)
        return

    out = a.out or os.path.join(HERE, f"cents-1979_flash_v1_{a.fps}fps.mp4")
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-", "-an",
         "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
         "-profile:v", "high", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE)
    log = []  # (first frame, cent) for the checks
    f = 0
    for n, k in zip(ns, frames):
        buf = coin_frame(render.load_cutout(n)).tobytes()
        log.append((f, n))
        for _ in range(k):
            ff.stdin.write(buf)
        f += k
    black = bytes(W * H * 3)
    for _ in range(round(BLACK_S * a.fps)):
        ff.stdin.write(black)
    ff.stdin.close()
    ff.wait()
    with open(os.path.splitext(out)[0] + "_frames.tsv", "w") as fh:
        fh.write("first_frame\tcent\n")
        fh.writelines(f"{i}\t{n}\n" for i, n in log)
    print(out)


if __name__ == "__main__":
    main()
