"""Fetch FABDEM (Hawker et al. 2022; buildings & forest removed, 30 m) tiles N18E072 + N19E072
by HTTP range reads from the University of Bristol archive and clip to the seven-islands area."""
import rasterio
from rasterio.merge import merge
ZIP = ("/vsizip//vsicurl/https://data.bris.ac.uk/datasets/s5hqmjcdj8yo2ibzi9b4ew3sn/"
       "N10E070-N20E080_FABDEM_V1-2.zip/{}_FABDEM_V1-2.tif")
BOUNDS = (72.76, 18.88, 73.00, 19.32)  # Colaba point north to Vasai creek: the seven islands, Trombay and Salsette
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif"):
    srcs = [rasterio.open(ZIP.format(t)) for t in ("N18E072", "N19E072")]
    arr, tr = merge(srcs, bounds=BOUNDS)
    prof = srcs[0].profile | dict(height=arr.shape[1], width=arr.shape[2], transform=tr,
                                  driver="GTiff", compress="deflate")
with rasterio.open("data/raw/fabdem_bombay.tif", "w", **prof) as dst:
    dst.write(arr)
with rasterio.open("data/raw/fabdem_bombay.tif") as s:
    print(s.bounds, s.shape, arr.min(), arr.max())
