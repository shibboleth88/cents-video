"""Every Cent as a small disc cut out on the film's background (#0b0908), at the sizes given, saved as one npy per size."""
import numpy as np, sys
from PIL import Image
from multiprocessing import Pool
D = sys.argv[1]; SIZES = [int(x) for x in sys.argv[2:]]
BG = np.array([11, 9, 8], float)
def one(n):
    im = Image.open(f"{D}/{n}.webp").convert("RGB")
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
