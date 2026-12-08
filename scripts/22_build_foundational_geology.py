#!/usr/bin/env python3
"""Extract the Bombay-Salsette subset of the GSI/NGDR 1:50k lithology layer.

The national source is published by Bharatlas as a remote GeoParquet. This
script uses DuckDB range reads, so the approximately 468 MB national file does
not need to be downloaded or committed. The resulting GeoJSON preserves the
upstream attributes and clips geometry to the declared study box.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb


SOURCE_URL = (
    "https://data.bharatlas.com/environment/gsi-lithology-50k/"
    "NGDR_Lithology_50k.34be2296.parquet"
)
DEFAULT_BBOX = (72.68, 18.84, 73.10, 19.40)


def sql_path(path: Path) -> str:
    return str(path.resolve()).replace("'", "''")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "contributions/foundational-geology-soils/data/"
            "gsi_ngdr_lithology_50k_bombay_salsette.geojson"
        ),
    )
    parser.add_argument(
        "--bbox",
        nargs=4,
        type=float,
        metavar=("WEST", "SOUTH", "EAST", "NORTH"),
        default=DEFAULT_BBOX,
    )
    args = parser.parse_args()

    west, south, east, north = args.bbox
    if not (west < east and south < north):
        raise SystemExit("bbox must be WEST SOUTH EAST NORTH")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.unlink(missing_ok=True)

    connection = duckdb.connect()
    for extension in ("spatial", "httpfs"):
        try:
            connection.execute(f"LOAD {extension}")
        except duckdb.Error:
            connection.execute(f"INSTALL {extension}")
            connection.execute(f"LOAD {extension}")

    envelope = f"ST_MakeEnvelope({west}, {south}, {east}, {north})"
    query = f"""
        COPY (
            SELECT
                id, gid, objectid, input_cent, toposheet_, edition_nu,
                age, supergroup, group_name, formation, member, lithologic,
                sub_group, uid_notati, intrusive, notation, stratigrap,
                stratigraphy_new, sld_name, notation_lithology,
                ST_Intersection(geometry, {envelope}) AS geometry
            FROM read_parquet('{SOURCE_URL}')
            WHERE xmax >= {west} AND xmin <= {east}
              AND ymax >= {south} AND ymin <= {north}
              AND ST_Intersects(geometry, {envelope})
        ) TO '{sql_path(args.output)}'
          WITH (FORMAT GDAL, DRIVER 'GeoJSON', SRS 'EPSG:4326')
    """
    connection.execute(query)
    count = connection.execute(
        f"SELECT count(*) FROM ST_Read('{sql_path(args.output)}')"
    ).fetchone()[0]
    print(f"wrote {count} features to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
