import json, numpy as np, colorsys, sys
from PIL import Image
from multiprocessing import Pool
D = sys.argv[1]
yy, xx = np.mgrid[0:300, 0:300]; M = ((yy-150)**2 + (xx-150)**2) < (150*0.80)**2
def f(n):
    a = np.asarray(Image.open(f"{D}/{n}.webp").convert("RGB"), float)
    px = a[M]; px = px[px.sum(1) < 720]          # drop any white background inside
    r, g, b = np.median(px, 0) / 255
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return n, [round(r,4), round(g,4), round(b,4), round(h,4), round(s,4), round(v,4)]
if __name__ == "__main__":
    with Pool(8) as p: out = dict(p.map(f, range(1, 10001), chunksize=200))
    json.dump(out, open("feats.json", "w"))
    print(len(out))
