"""Handoff package, step 1: regional FABDEM v1-2 (bare earth, 1 arc-second) for a 60 km buffer around the
selectable area (72.76-73.00E, 18.88-19.32N), read by HTTP range from the Bristol archive, merged in its native
EPSG:4326 grid (data/raw/fabdem/fabdem_v1-2_N18-N19_E072-E073_wgs84.tif), then reprojected to EPSG:32643 at 30 m with bilinear
resampling -> Bombay_1640_handoff/fabdem_raw_regional.tif. No values are altered other than by that resampling."""
import numpy as np, rasterio
from rasterio.merge import merge
from rasterio.warp import calculate_default_transform, reproject, Resampling
ZIP = ("/vsizip//vsicurl/https://data.bris.ac.uk/datasets/s5hqmjcdj8yo2ibzi9b4ew3sn/"
       "N10E070-N20E080_FABDEM_V1-2.zip/{}_FABDEM_V1-2.tif")
SEL = (72.76, 18.88, 73.00, 19.32)
BUF_KM = 62   # at least 60 km everywhere (degree-to-km conversion varies with latitude)
BUF_DEG_LAT = BUF_KM / 110.6; BUF_DEG_LON = BUF_KM / (111.32 * np.cos(np.radians(19.32)))
B = (SEL[0] - BUF_DEG_LON, SEL[1] - BUF_DEG_LAT, SEL[2] + BUF_DEG_LON, SEL[3] + BUF_DEG_LAT)
print("regional bounds", [round(v, 3) for v in B])
srcs = []
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif"):
    for t in ("N18E072", "N18E073", "N19E072", "N19E073"):
        try:
            local = f"data/raw/fabdem/tiles/{t}_FABDEM_V1-2.tif"      # cached by scripts/30a_cache_fabdem_tiles.sh
            srcs.append(rasterio.open(local if __import__("os").path.exists(local) else ZIP.format(t))); print("tile", t, "ok")
        except Exception as e:
            print("tile", t, "missing (open sea?)", e)
    arr, tr = merge(srcs, bounds=B, nodata=-9999)
    prof = srcs[0].profile | dict(height=arr.shape[1], width=arr.shape[2], transform=tr, driver="GTiff",
                                  compress="deflate", tiled=True, blockxsize=512, blockysize=512, nodata=-9999)
with rasterio.open("data/raw/fabdem/fabdem_v1-2_N18-N19_E072-E073_wgs84.tif", "w", **prof) as d: d.write(arr)
src = rasterio.open("data/raw/fabdem/fabdem_v1-2_N18-N19_E072-E073_wgs84.tif")
dtr, w, h = calculate_default_transform(src.crs, "EPSG:32643", src.width, src.height, *src.bounds, resolution=30)
out = np.full((h, w), -9999, "float32")
reproject(rasterio.band(src, 1), out, dst_transform=dtr, dst_crs="EPSG:32643", resampling=Resampling.bilinear,
          src_nodata=-9999, dst_nodata=-9999)
p = dict(driver="GTiff", height=h, width=w, count=1, dtype="float32", crs="EPSG:32643", transform=dtr, nodata=-9999,
         compress="deflate", predictor=3, tiled=True, blockxsize=512, blockysize=512)
with rasterio.open("Bombay_1640_handoff/fabdem_raw_regional.tif", "w", **p) as d:
    d.write(out, 1); d.update_tags(1, UNITS="metre", VERTICAL_DATUM="EGM2008 geoid (FABDEM v1-2)",
                                   SOURCE="FABDEM v1-2, Hawker et al. 2022, University of Bristol",
                                   NATIVE_RESOLUTION="1 arc-second (~30 m)", RESAMPLING="bilinear to 30 m EPSG:32643")
v = out[out != -9999]
print("native", src.res, src.shape, "| out", (w, h), "| z", v.min(), v.max(), "| nodata frac", round((out == -9999).mean(), 3))
