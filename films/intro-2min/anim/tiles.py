"""Every Cent as a small disc cut out on the film's background (#0b0908), at the sizes given, saved as one npy per size."""
import numpy as np, sys
from PIL import Image
from multiprocessing import Pool
D = sys.argv[1]; SIZES = [int(x) for x in sys.argv[2:]]
BG = np.array([11, 9, 8], float)
def one(n):
    # the coin spans x, y 27..273 of the 300 px image (measured on #1, #500, #5000, #9344); crop to it so the disc
    # mask meets the coin's edge. v1 masked at 97% of the whole frame and left a white ring (visible from 32 px up)
    im = Image.open(f"{D}/{n}.webp").convert("RGB").crop((27, 27, 274, 274))
    out = []
    for s in SIZES:
        k = 4
        a = np.asarray(im.resize((s * k, s * k), Image.LANCZOS), float)
        yy, xx = np.mgrid[0:s * k, 0:s * k]; r = s * k / 2
        m = (((yy + .5 - r) ** 2 + (xx + .5 - r) ** 2) < (r * 0.97) ** 2).astype(float)[..., None]
        a = a * m + BG * (1 - m)
        out.append(np.asarray(Image.fromarray(a.astype(np.uint8)).resize((s, s), Image.LANCZOS)))
    return out
if __name__ == "__main__":
    with Pool(4) as p: res = p.map(one, range(1, 10001), chunksize=250)
    for i, s in enumerate(SIZES):
        np.save(f"tiles_{s}.npy", np.stack([r[i] for r in res]).astype(np.uint8))
    print("ok", SIZES)
