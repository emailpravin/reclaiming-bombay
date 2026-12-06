"""Sample the c.1660s render for the typical colour of each feature, so the printed key matches the map."""
import json, numpy as np, rasterio
from scipy import ndimage as ndi
hab = rasterio.open("data/derived/habitat.tif"); H = hab.read(1)
nat = rasterio.open("data/derived/natural_c1660.tif")
rng = np.random.default_rng(1)
inner = {c: (ndi.binary_erosion(H == c, iterations=2) if c not in (5, 6) else (H == c)) for c in range(1, 11)}
out = {}
for c, m in inner.items():
    rr, cc = np.nonzero(m)
    if len(rr) == 0: continue
    k = rng.choice(len(rr), min(400, len(rr)), replace=False)
    xs, ys = rasterio.transform.xy(hab.transform, rr[k], cc[k])
    v = np.array([s for s in nat.sample(zip(xs, ys))])
    out[c] = "#%02x%02x%02x" % tuple(np.median(v, 0).astype(int))
json.dump(out, open("data/derived/render_swatches.json", "w"), indent=1)
print(out)
