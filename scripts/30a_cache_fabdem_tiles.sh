#!/bin/sh
# Copy the four FABDEM v1-2 tiles out of the Bristol zip to data/raw/fabdem/tiles/ (one-time; ~35 MB each).
cd "$(dirname "$0")/.." || exit 1
Q=/Applications/QGIS-LTR.app/Contents/MacOS
export GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR CPL_VSIL_CURL_ALLOWED_EXTENSIONS=.zip,.tif GDAL_HTTP_MAX_RETRY=8 GDAL_HTTP_RETRY_DELAY=5 CPL_VSIL_CURL_CHUNK_SIZE=4194304
for t in N18E072 N18E073 N19E072 N19E073; do
  out=data/raw/fabdem/tiles/${t}_FABDEM_V1-2.tif
  [ -s "$out" ] && { echo "have $t"; continue; }
  .venv/bin/python -c "
import rasterio, shutil
src='/vsizip//vsicurl/https://data.bris.ac.uk/datasets/s5hqmjcdj8yo2ibzi9b4ew3sn/N10E070-N20E080_FABDEM_V1-2.zip/${t}_FABDEM_V1-2.tif'
with rasterio.open(src) as s:
    p=s.profile|dict(compress='deflate',tiled=True,blockxsize=512,blockysize=512)
    with rasterio.open('$out.part','w',**p) as d: d.write(s.read())
shutil.move('$out.part','$out'); print('saved $t')"
done
