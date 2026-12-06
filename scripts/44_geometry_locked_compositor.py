#!/usr/bin/env python3
"""Lock a generated historical view to deterministic camera-space geometry.

The image model supplies texture and atmosphere.  This compositor owns the
pixel boundaries.  At minimum it removes generated terrain above the compiled
skyline and fills the immediate below-skyline band from the render's own
surface texture.  For fully locked class boundaries, callers may supply
separate full-frame texture plates for sky, water, intertidal ground and dry
land; the dated GIS masks clip those plates exactly.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--render", type=Path, required=True, help="AI render used as the default texture source")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sky-texture", type=Path)
    parser.add_argument("--water-texture", type=Path)
    parser.add_argument("--intertidal-texture", type=Path)
    parser.add_argument("--dry-land-texture", type=Path)
    parser.add_argument(
        "--skyline-correction-fraction",
        type=float,
        default=0.08,
        help="height fraction sampled above/below the exact skyline when dedicated texture plates are absent",
    )
    parser.add_argument("--report", type=Path)
    return parser.parse_args()


def resolved(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_rgb(path: Path, size: tuple[int, int]) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB").resize(size, Image.Resampling.LANCZOS))


def load_mask(path: Path, size: tuple[int, int]) -> np.ndarray:
    image = Image.open(path).convert("L").resize(size, Image.Resampling.NEAREST)
    return np.asarray(image) >= 128


def paste_texture(output: np.ndarray, texture: np.ndarray, mask: np.ndarray) -> None:
    output[mask] = texture[mask]


def skyline_lock(source: np.ndarray, sky_mask: np.ndarray, correction_fraction: float) -> tuple[np.ndarray, dict]:
    """Remove generated relief above the exact GIS skyline without inventing a new silhouette."""
    output = source.copy()
    height, width = sky_mask.shape
    margin = max(12, int(round(height * correction_fraction)))
    feather = max(4, int(round(margin * 0.22)))
    columns = 0
    sky_pixels_replaced = 0
    surface_pixels_replaced = 0

    for x in range(width):
        sky_rows = np.flatnonzero(sky_mask[:, x])
        if not len(sky_rows):
            continue
        boundary = int(sky_rows.max() + 1)
        if boundary <= 0 or boundary >= height:
            continue
        columns += 1

        sky_start = max(0, boundary - margin)
        for y in range(sky_start, boundary):
            sample_y = max(0, y - margin)
            alpha = min(1.0, max(0.0, (y - sky_start) / feather))
            output[y, x] = np.round(
                (1.0 - alpha) * source[y, x] + alpha * source[sample_y, x]
            ).astype(np.uint8)
            sky_pixels_replaced += 1

        # Guarantee that the first pixels below the locked skyline contain
        # surface texture rather than any sky gap the model may have invented.
        surface_depth = max(3, int(round(margin * 0.18)))
        surface_end = min(height, boundary + surface_depth)
        for y in range(boundary, surface_end):
            sample_y = min(height - 1, y + surface_depth)
            alpha = 1.0 - min(1.0, max(0.0, (y - boundary) / max(surface_depth - 1, 1)))
            output[y, x] = np.round(
                alpha * source[sample_y, x] + (1.0 - alpha) * source[y, x]
            ).astype(np.uint8)
            surface_pixels_replaced += 1

    return output, {
        "correction_margin_px": margin,
        "feather_px": feather,
        "skyline_columns_locked": columns,
        "sky_pixels_replaced": sky_pixels_replaced,
        "surface_pixels_replaced": surface_pixels_replaced,
    }


def main() -> int:
    args = parse_args()
    if not (0.01 <= args.skyline_correction_fraction <= 0.25):
        raise SystemExit("--skyline-correction-fraction must be between 0.01 and 0.25")

    manifest_path = resolved(args.manifest)
    render_path = resolved(args.render)
    output_path = resolved(args.output)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    geometry = manifest.get("geometry_control", {})
    masks = geometry.get("masks", {})
    required_masks = {"sky", "permanent_water", "river_or_creek", "intertidal", "dry_land"}
    missing = sorted(required_masks - set(masks))
    if missing:
        raise SystemExit(f"Manifest lacks required geometry masks: {', '.join(missing)}")

    source_image = Image.open(render_path).convert("RGB")
    width, height = source_image.size
    control_width = int(geometry.get("width_px", 0))
    control_height = int(geometry.get("height_px", 0))
    if not control_width or not control_height:
        raise SystemExit("Manifest lacks geometry-control dimensions")
    source_aspect = width / height
    control_aspect = control_width / control_height
    if abs(source_aspect - control_aspect) / control_aspect > 0.002:
        raise SystemExit(
            f"Render aspect ratio {source_aspect:.6f} does not match geometry control {control_aspect:.6f}"
        )
    source = np.asarray(source_image)
    size = (width, height)
    sky_mask = load_mask(resolved(Path(masks["sky"])), size)

    dedicated = {
        "sky": args.sky_texture,
        "water": args.water_texture,
        "intertidal": args.intertidal_texture,
        "dry_land": args.dry_land_texture,
    }
    dedicated_used = {name: path is not None for name, path in dedicated.items()}

    output, lock_stats = skyline_lock(source, sky_mask, args.skyline_correction_fraction)

    if args.sky_texture:
        paste_texture(output, load_rgb(resolved(args.sky_texture), size), sky_mask)
    if args.water_texture:
        water_mask = load_mask(resolved(Path(masks["permanent_water"])), size)
        water_mask |= load_mask(resolved(Path(masks["river_or_creek"])), size)
        paste_texture(output, load_rgb(resolved(args.water_texture), size), water_mask)
    if args.intertidal_texture:
        intertidal_mask = load_mask(resolved(Path(masks["intertidal"])), size)
        paste_texture(output, load_rgb(resolved(args.intertidal_texture), size), intertidal_mask)
    if args.dry_land_texture:
        dry_land_mask = load_mask(resolved(Path(masks["dry_land"])), size)
        paste_texture(output, load_rgb(resolved(args.dry_land_texture), size), dry_land_mask)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(output).save(output_path)
    qa_path = output_path.with_name(output_path.stem + "-skyline-qa.png")
    qa_image = Image.fromarray(output.copy())
    qa_draw = ImageDraw.Draw(qa_image)
    skyline_points = []
    for x in range(width):
        sky_rows = np.flatnonzero(sky_mask[:, x])
        if len(sky_rows):
            skyline_points.append((x, int(sky_rows.max() + 1)))
    if len(skyline_points) > 1:
        qa_draw.line(skyline_points, fill="#00b33c", width=max(1, round(width / 900)))
    qa_image.save(qa_path)
    report_path = resolved(args.report) if args.report else output_path.with_name(output_path.stem + "-geometry-lock-report.json")
    report = {
        "status": "completed_unreviewed",
        "manifest": str(manifest_path),
        "source_render": str(render_path),
        "output": str(output_path),
        "qa_overlay": str(qa_path),
        "width_px": width,
        "height_px": height,
        "geometry_mask_source": masks,
        "dedicated_texture_plates_used": dedicated_used,
        "skyline_lock": lock_stats,
        "output_sha256": sha256(output_path),
        "review_rule": "geographic boundary locking is deterministic; historical and visual quality still require human review",
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output_path), "report": str(report_path), **lock_stats}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
