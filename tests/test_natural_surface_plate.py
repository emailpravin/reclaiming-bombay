"""Plan step 4: natural-surface plate (MAKING_IMAGES.md section 8.2).

Needs the built 1850 snapshot.

Expected behaviour, written before the code:
- land cover is painted on dry and tidal ground, so mangrove, salt marsh and
  mudflat appear; water and sky are pixel-identical to the geometry plate's
  masks;
- every colour in the plate is in the legend, each class has a fixed colour
  from config/natural_surface_palette.csv, and no palette colour repeats or
  equals a water or sky colour;
- every land-cover class in view has a mask; the masks do not overlap and
  together cover exactly the plate's land-cover pixels;
- the legend's frame shares add up to the share of land-cover pixels, and each
  class carries its vegetation attributes.
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path
import unittest

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_1850 = ROOT / "data" / "build" / "snapshots" / "bombay_1850.gpkg"
PALETTE = ROOT / "config" / "natural_surface_palette.csv"
RUN_ROOT = ROOT / "outputs" / "test-runs" / "natural-surface"
VIEW_ID = "test-natural-mount-mary-1850"
VIEW_DIR = RUN_ROOT / VIEW_ID
WATER_AND_SKY = {"#dce6e8", "#588c9b", "#76a5ae"}


def hex_of(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*[int(v) for v in rgb])


def mask(name: str) -> np.ndarray:
    return np.asarray(Image.open(VIEW_DIR / f"{VIEW_ID}_geometry_masks" / f"{name}.png")) > 0


class NaturalSurfacePlateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        subprocess.run(
            [
                sys.executable, str(ROOT / "scripts" / "42_camera_space_guardrails.py"),
                "--latitude", "19.0469307", "--longitude", "72.8225061", "--bearing", "102", "--fov", "62",
                "--year", "1850", "--snapshot", str(SNAPSHOT_1850),
                "--output-root", str(RUN_ROOT.relative_to(ROOT)), "--id", VIEW_ID, "--name", VIEW_ID,
            ],
            check=True, cwd=ROOT, capture_output=True,
        )
        cls.plate = np.asarray(Image.open(VIEW_DIR / f"{VIEW_ID}_natural_surface_control.png").convert("RGB"))
        cls.legend = json.loads((VIEW_DIR / f"{VIEW_ID}_natural_surface_legend.json").read_text())
        cls.palette = {r["class"]: r["colour"].lower() for r in csv.DictReader(PALETTE.open())}

    def colour_mask(self, colour: str) -> np.ndarray:
        rgb = tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
        return np.all(self.plate == rgb, axis=2)

    def test_palette_is_distinct(self) -> None:
        colours = list(self.palette.values())
        self.assertEqual(len(colours), len(set(colours)))
        self.assertFalse(set(colours) & WATER_AND_SKY)

    def test_water_and_sky_match_geometry_plate(self) -> None:
        self.assertTrue(np.array_equal(self.colour_mask("#dce6e8"), mask("sky")))
        self.assertTrue(np.array_equal(self.colour_mask("#588c9b"), mask("permanent_water")))
        self.assertTrue(np.array_equal(self.colour_mask("#76a5ae"), mask("river_or_creek")))

    def test_every_colour_is_in_legend_with_fixed_palette_colour(self) -> None:
        legend_colours = {entry["colour"] for entry in self.legend["entries"]}
        plate_colours = {hex_of(c) for c in np.unique(self.plate.reshape(-1, 3), axis=0)}
        self.assertTrue(plate_colours <= legend_colours, plate_colours - legend_colours)
        for entry in self.legend["entries"]:
            if entry["kind"] == "land_cover":
                with self.subTest(cover=entry["class"]):
                    self.assertEqual(entry["colour"], self.palette[entry["class"]])
                    for key in ("canopy_mean_m", "canopy_max_m", "vegetation_density", "meaning", "frame_share"):
                        self.assertIn(key, entry)

    def test_cover_masks_partition_cover_pixels(self) -> None:
        covers = [e for e in self.legend["entries"] if e["kind"] == "land_cover"]
        self.assertTrue(covers)
        union = np.zeros(self.plate.shape[:2], dtype=bool)
        for entry in covers:
            m = mask(f"cover_{entry['class']}")
            self.assertFalse((union & m).any(), entry["class"])
            self.assertTrue(np.array_equal(m, self.colour_mask(entry["colour"])), entry["class"])
            union |= m
        ground = ~(mask("sky") | mask("permanent_water") | mask("river_or_creek"))
        uncovered = ground & ~union
        # Ground without a land-cover record keeps its surface colour and is reported.
        self.assertAlmostEqual(self.legend["ground_without_cover_share"], uncovered.mean(), places=6)
        self.assertAlmostEqual(sum(e["frame_share"] for e in covers), union.mean(), places=6)

    def test_tidal_cover_is_shown(self) -> None:
        tidal = mask("intertidal")
        if tidal.any():
            covers_on_tidal = {
                e["class"] for e in self.legend["entries"]
                if e["kind"] == "land_cover" and (mask(f"cover_{e['class']}") & tidal).any()
            }
            self.assertTrue(covers_on_tidal, "tidal ground in view but no land cover painted on it")


if __name__ == "__main__":
    unittest.main()
