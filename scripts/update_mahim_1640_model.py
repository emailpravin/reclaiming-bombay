#!/usr/bin/env python3
"""Apply the reviewed 1640 visual decision for the earlier Mahim fortified site.

The active pilot contribution remains the model input. This script updates only
the descriptive attributes of BM_LM05 in that contribution; canonical and dated
GeoPackages must then be rebuilt with ``build_canonical_model.py``.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GPKG = ROOT / "contributions/initial-bombay-1640-pilot/data/detailed_pilot.gpkg"


def main() -> None:
    values = {
        "height_low_m": 1.5,
        "height_best_m": 3.0,
        "height_high_m": 5.0,
        "wall_material": "fragmentary low earth-and-dark-stone walls/rampart",
        "roof_form": "low open enclosure with minimal fragmentary rampart",
        "condition_in_1640": (
            "older fortified site represented by minimal low wall/rampart fragments; "
            "exact plan unknown"
        ),
        "evidence_ids": "BM025;BM031",
        "visual_description": (
            "A minimal low earth-and-dark-stone fortified enclosure at the creek mouth, "
            "expressed by short fragmentary walls/rampart and no monumental mass."
        ),
        "negative_constraints": (
            "No later British-period ramparts, hexagonal battery, bastions, monumental "
            "gate, keep, high curtain walls, or complete castle silhouette."
        ),
    }
    assignments = ", ".join(f'"{column}" = ?' for column in values)
    with sqlite3.connect(GPKG) as database:
        # The package's GDAL-generated RTree triggers invoke spatial SQL
        # functions unavailable in Python's standard sqlite3. Preserve their
        # exact definitions, suspend them for this attribute-only update, and
        # restore them in the same transaction. Geometry and the RTree are not
        # changed.
        triggers = database.execute(
            "SELECT name, sql FROM sqlite_master WHERE type = 'trigger' "
            "AND tbl_name = 'landmarks_stage2' ORDER BY name"
        ).fetchall()
        try:
            for name, _ in triggers:
                database.execute(f'DROP TRIGGER "{name}"')
            cursor = database.execute(
                f'UPDATE "landmarks_stage2" SET {assignments} WHERE landmark_id = ?',
                [*values.values(), "BM_LM05"],
            )
            if cursor.rowcount != 1:
                raise RuntimeError(f"Expected one BM_LM05 row, updated {cursor.rowcount}")
            for _, sql in triggers:
                database.execute(sql)
            database.commit()
        except Exception:
            database.rollback()
            raise

        row = database.execute(
            'SELECT height_low_m, height_best_m, height_high_m, evidence_ids, '
            'visual_description, negative_constraints FROM "landmarks_stage2" '
            'WHERE landmark_id = ?',
            ("BM_LM05",),
        ).fetchone()
    print(f"Updated BM_LM05 in {GPKG}")
    print(row)


if __name__ == "__main__":
    main()
