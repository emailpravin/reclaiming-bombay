"""Quick-look PNG of the reconstruction (for checking; the real map is the QGIS project)."""
import sys, json, numpy as np, rasterio, geopandas as gpd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
out = sys.argv[1] if len(sys.argv) > 1 else "preview.png"
C = json.load(open("data/derived/habitat_classes.json"))
h = rasterio.open("data/derived/habitat.tif"); hab = h.read(1); b = h.bounds
hs = rasterio.open("data/derived/hillshade.tif").read(1) / 255.0
cmap = ListedColormap(["#ffffff"] + [C[str(i)][1] for i in range(1, 10)])
fig, ax = plt.subplots(figsize=(10, 13))
ext = [b.left, b.right, b.bottom, b.top]
ax.imshow(hab, cmap=cmap, vmin=0, vmax=9, extent=ext, interpolation="nearest")
ax.imshow(np.where(hab >= 7, hs, np.nan), cmap="gray", alpha=0.35, extent=ext)
gp = "data/derived/bombay_islands.gpkg"
isl = gpd.read_file(gp, layer="islands"); isl.boundary.plot(ax=ax, color="k", lw=0.8)
gpd.read_file(gp, layer="modern_coastline").plot(ax=ax, color="crimson", lw=0.5, ls="--")
lm = gpd.read_file(gp, layer="landmarks")
for r in lm.itertuples():
    ax.plot(r.geometry.x, r.geometry.y, "^" if r.kind != "neighbourhood" else "o", color="k", ms=3)
    ax.annotate(r.name, (r.geometry.x, r.geometry.y), fontsize=6, xytext=(3, 2), textcoords="offset points")
for r in isl.itertuples():
    p = r.geometry.representative_point()
    ax.annotate(r.island, (p.x, p.y), fontsize=8, weight="bold", color="navy", ha="center")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=C[str(i)][1], label=C[str(i)][0]) for i in range(1, 10)] +
          [plt.Line2D([], [], color="crimson", ls="--", label="Modern coastline (OSM)")], loc="lower right", fontsize=7)
ax.set_xlim(b.left, b.right); ax.set_ylim(b.bottom, b.top); ax.set_xticks([]); ax.set_yticks([])
plt.tight_layout(); plt.savefig(out, dpi=110)
