"""Georeference the Soviet General Staff 1:200,000 sheet E-43-VII (1954) from its printed km grid.
Grid: Pulkovo 1942 / Gauss-Kruger zone 13 (EPSG:28413; easting carries the zone prefix 13).
Each grid line is fitted as a straight line from local darkness peaks; intersections are the GCPs.
Step 1 (here, venv python): find grid intersections -> data/raw/historical/salsette_soviet_1954_gcps.csv"""
import numpy as np, pandas as pd
from PIL import Image
from scipy import ndimage as ndi
im = np.asarray(Image.open("data/raw/historical/salsette_soviet_1954.jpg").convert("RGB")).astype(float)
lum = im.mean(2); H, W = lum.shape
hp = ndi.uniform_filter(lum, (1, 11)) - lum      # pixel darker than its row-neighbours: vertical line
vp = ndi.uniform_filter(lum, (11, 1)) - lum      # darker than column-neighbours: horizontal line

def fit(profile_fn, approx, along, win=14):
    pts = []
    for a in along:
        lo = int(approx(a)) - win
        prof = profile_fn(a, lo, lo + 2 * win)
        if prof.max() > 0.5:
            pts.append((a, lo + np.argmax(prof)))
    pts = np.array(pts)
    k, c = np.polyfit(pts[:, 0], pts[:, 1], 1)
    res = pts[:, 1] - (k * pts[:, 0] + c)
    keep = np.abs(res) < 3                       # drop hits on map symbols
    k, c = np.polyfit(pts[keep, 0], pts[keep, 1], 1)
    return k, c, keep.sum()

V = {260: (375, 410), 270: (770, 805), 280: (1165, 1200)}            # easting km: x at top, x at bottom
Hl = {2130: (464, 449), 2120: (855, 841), 2110: (1240, 1234), 2100: (1634, 1617), 2090: (2026, 2010)}  # northing km: y at left, right
vlines, hlines = {}, {}
for e, (xt, xb) in V.items():
    approx = lambda y, xt=xt, xb=xb: xt + (xb - xt) * (y - 60) / (2150 - 60)
    prof = lambda y, lo, hi: (hp[y - 10:y + 10, lo:hi] > 20).mean(0)
    vlines[e] = fit(prof, approx, range(120, H - 30, 40))           # x = k*y + c
for n, (yl, yr) in Hl.items():
    approx = lambda x, yl=yl, yr=yr: yl + (yr - yl) * (x - 170) / (1350 - 170)
    prof = lambda x, lo, hi: (vp[lo:hi, x - 10:x + 10] > 20).mean(1)
    hlines[n] = fit(prof, approx, range(40, 1530, 40))              # y = k*x + c
rows = []
for e, (kv, cv, nv) in vlines.items():
    for n, (kh, ch, nh) in hlines.items():
        # x = kv*y + cv ; y = kh*x + ch
        x = (kv * ch + cv) / (1 - kv * kh); y = kh * x + ch
        rows.append({"px": round(x, 1), "py": round(y, 1), "E": 13_000_000 + e * 1000, "N": n * 1000,
                     "note": f"grid {e} km E x {n} km N ({nv}/{nh} line samples)"})
df = pd.DataFrame(rows); df.to_csv("data/raw/historical/salsette_soviet_1954_gcps.csv", index=False)
print(df.to_string(index=False))
