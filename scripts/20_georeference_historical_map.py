"""Georeference one historical raster from a reviewed CSV of control points.

The output is a local derived artefact and is normally ignored by Git.  The CSV,
map registry, source record and human-readable fit report are the durable parts.

Run with QGIS's bundled Python, for example:
    scripts/qgis_python.sh scripts/20_georeference_historical_map.py \
      --source data/raw/historical/chart.jpg \
      --gcps contributions/historical-map-spine/control_points/chart.csv \
      --output data/derived/chart_georef.tif --resolution 10
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from osgeo import gdal, osr
from pyproj import Transformer

gdal.UseExceptions()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", required=True)
    p.add_argument("--gcps", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--resolution", type=float, required=True)
    p.add_argument("--fit-json")
    args = p.parse_args()

    source = Path(args.source)
    gcp_path = Path(args.gcps)
    output = Path(args.output)
    if not source.exists():
        raise FileNotFoundError(source)

    rows = [r for r in csv.DictReader(l for l in gcp_path.open() if not l.startswith("#"))]
    if len(rows) < 4:
        raise ValueError("An affine fit requires at least four well-distributed points")

    transformer = Transformer.from_crs(4326, 32643, always_xy=True)
    gcps = []
    for r in rows:
        x, y = transformer.transform(float(r["lon"]), float(r["lat"]))
        gcps.append(gdal.GCP(x, y, 0, float(r["px"]), float(r["py"]), r["name"]))

    srs = osr.SpatialReference()
    srs.ImportFromEPSG(32643)
    output.parent.mkdir(parents=True, exist_ok=True)
    tagged = gdal.Translate(
        "/vsimem/historical-map-gcps.tif",
        str(source),
        GCPs=gcps,
        outputSRS=srs.ExportToWkt(),
    )
    gdal.Warp(
        str(output), tagged, dstSRS="EPSG:32643", polynomialOrder=1,
        resampleAlg="bilinear", dstAlpha=True,
        xRes=args.resolution, yRes=args.resolution,
        creationOptions=["COMPRESS=DEFLATE", "TILED=YES", "BIGTIFF=IF_SAFER"],
    )
    out_ds = gdal.Open(str(output), gdal.GA_Update)
    out_ds.BuildOverviews("AVERAGE", [2, 4, 8, 16])

    pixels = np.array([[float(r["px"]), float(r["py"]), 1.0] for r in rows])
    world = np.array([[g.GCPX, g.GCPY] for g in gcps])
    cx, *_ = np.linalg.lstsq(pixels, world[:, 0], rcond=None)
    cy, *_ = np.linalg.lstsq(pixels, world[:, 1], rcond=None)
    residuals = np.hypot(pixels @ cx - world[:, 0], pixels @ cy - world[:, 1])
    report = {
        "source": str(source), "gcps": str(gcp_path), "output": str(output),
        "target_crs": "EPSG:32643", "transform": "affine",
        "point_count": len(rows),
        "rms_internal_residual_m": round(float(np.sqrt(np.mean(residuals ** 2))), 1),
        "max_internal_residual_m": round(float(residuals.max()), 1),
        "points": [
            {"name": r["name"], "residual_m": round(float(e), 1), "note": r.get("note", "")}
            for r, e in zip(rows, residuals)
        ],
        "warning": "Internal fit residuals are not independent positional accuracy.",
    }
    print(json.dumps(report, indent=2))
    if args.fit_json:
        Path(args.fit_json).write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
