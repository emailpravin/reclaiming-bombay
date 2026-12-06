#!/usr/bin/env python3
"""Prepare deterministic, unlabelled Mount Mary comparison assets."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
CALIBRATION = ROOT / "data/evidence/view_calibrations/mount-mary-balmoral-2010.json"
SOURCE_STACK = ROOT / "data/evidence/source_photographs/mount-mary-balmoral-c2010-stacked.png"
IMAGE_1640 = ROOT / "examples/mount-mary-mahim-1640/reference-reconstruction.png"
IMAGE_1850 = ROOT / "examples/mount-mary-mahim-1850/reference-reconstruction.png"
OUTPUT = ROOT / "docs/assets/reclaiming-bombay"


def cover_crop(image: Image.Image, target_ratio: float, vertical_bias: float = 0.5) -> Image.Image:
    width, height = image.size
    current = width / height
    if current > target_ratio:
        new_width = round(height * target_ratio)
        left = round((width - new_width) / 2)
        return image.crop((left, 0, left + new_width, height))
    new_height = round(width / target_ratio)
    available = height - new_height
    top = round(max(0, min(available, available * vertical_bias)))
    return image.crop((0, top, width, top + new_height))


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    calibration = json.loads(CALIBRATION.read_text(encoding="utf-8"))
    x, y, width, height = calibration["image"]["calibration_crop_xywh_px"]

    with Image.open(SOURCE_STACK) as source:
        modern_full = source.convert("RGB").crop((x, y, x + width, y + height))
    modern_full.save(OUTPUT / "mount-mary-modern-c2010-full.jpg", quality=94, subsampling=0)

    with Image.open(IMAGE_1640) as source:
        historical_1640 = source.convert("RGB")
    with Image.open(IMAGE_1850) as source:
        historical_1850 = source.convert("RGB")

    target_size = historical_1640.size
    if historical_1850.size != target_size:
        historical_1850 = historical_1850.resize(target_size, Image.Resampling.LANCZOS)
    modern_aligned = cover_crop(modern_full, target_size[0] / target_size[1], vertical_bias=0.52)
    modern_aligned = modern_aligned.resize(target_size, Image.Resampling.LANCZOS)
    modern_aligned.save(OUTPUT / "mount-mary-modern-c2010-aligned.jpg", quality=94, subsampling=0)

    historical_1640.save(OUTPUT / "mount-mary-1640-calibrated.png")
    historical_1850.save(OUTPUT / "mount-mary-1850-calibrated.png")

    width, height = target_size
    stacked = Image.new("RGB", (width, height * 3), "white")
    stacked.paste(historical_1640, (0, 0))
    stacked.paste(historical_1850, (0, height))
    stacked.paste(modern_aligned, (0, height * 2))
    stacked.save(OUTPUT / "mount-mary-1640-1850-modern-stacked.jpg", quality=94, subsampling=0)

    side = Image.new("RGB", (width * 2, height), "white")
    side.paste(historical_1640, (0, 0))
    side.paste(historical_1850, (width, 0))
    side.save(OUTPUT / "mount-mary-1640-1850-side-by-side.jpg", quality=94, subsampling=0)

    record = {
        "order": ["1640 reconstruction", "1850 reconstruction", "circa 2010 photograph"],
        "labels_embedded": False,
        "divider_lines": False,
        "historical_camera": "ground-level Mount Mary summit; 102° true; 62° horizontal FOV",
        "modern_camera": "Balmoral Hall eleventh floor; crop and field registered provisionally from the user-owned photograph",
        "alignment_note": "The modern photograph is a camera-calibration comparison, not an identical camera position.",
        "modern_rights": "Copyright retained by project creator and photographer; publication permission granted for this project.",
    }
    (OUTPUT / "mount-mary-comparison-record.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
