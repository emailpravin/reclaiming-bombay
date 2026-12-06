#!/usr/bin/env python3
"""Create restrained labelled copies of the three Mount Mary blog views."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs/assets/reclaiming-bombay"
FONT_REGULAR = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
FONT_BOLD = Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")


LABELS = {
    "mount-mary-1640-calibrated.png": [
        ("East Bandra villages & rice land", (0.18, 0.73), (0.045, 0.65)),
        ("Mahim tidal water", (0.49, 0.60), (0.375, 0.55)),
        ("Mahim: St Michael’s, early fort & Makhdoom shrine", (0.60, 0.515), (0.625, 0.445)),
        ("Neat’s Tongue / Trombay ridge", (0.49, 0.47), (0.365, 0.36)),
    ],
    "mount-mary-1850-calibrated.png": [
        ("East & central Bandra villages", (0.24, 0.75), (0.045, 0.68)),
        ("Mahim Causeway · opened 1845", (0.24, 0.56), (0.055, 0.50)),
        ("Mahim settlement", (0.63, 0.515), (0.675, 0.455)),
        ("St Michael’s · Mahim Fort · Makhdoom shrine", (0.59, 0.505), (0.62, 0.39)),
        ("Neat’s Tongue / Trombay ridge", (0.49, 0.47), (0.365, 0.36)),
        ("Mount Mary church · 1761 building", (0.955, 0.73), (0.76, 0.66)),
    ],
    "mount-mary-modern-c2010-aligned.jpg": [
        ("Bandra foreground", (0.24, 0.78), (0.055, 0.71)),
        ("Mahim Bay", (0.58, 0.64), (0.46, 0.59)),
        ("Mahim", (0.56, 0.54), (0.62, 0.48)),
        ("Neat’s Tongue / Trombay ridge", (0.49, 0.53), (0.365, 0.34)),
    ],
}


def annotate(source: Path, destination: Path, labels: list[tuple[str, tuple[float, float], tuple[float, float]]]) -> None:
    with Image.open(source) as opened:
        image = opened.convert("RGBA")
    width, height = image.size
    draw = ImageDraw.Draw(image, "RGBA")
    font = ImageFont.truetype(str(FONT_BOLD if FONT_BOLD.exists() else FONT_REGULAR), max(16, round(width / 90)))
    pad_x = round(width * 0.008)
    pad_y = round(height * 0.007)
    line_width = max(2, round(width / 900))
    for label, target_norm, box_norm in labels:
        target = (round(target_norm[0] * width), round(target_norm[1] * height))
        box_x, box_y = round(box_norm[0] * width), round(box_norm[1] * height)
        bounds = draw.textbbox((0, 0), label, font=font)
        text_w, text_h = bounds[2] - bounds[0], bounds[3] - bounds[1]
        rect = (box_x, box_y, box_x + text_w + 2 * pad_x, box_y + text_h + 2 * pad_y)
        join = (
            rect[2] if target[0] > rect[2] else rect[0] if target[0] < rect[0] else target[0],
            rect[3] if target[1] > rect[3] else rect[1],
        )
        draw.line([target, join], fill=(49, 42, 32, 185), width=line_width)
        radius = max(4, round(width / 300))
        draw.ellipse((target[0]-radius, target[1]-radius, target[0]+radius, target[1]+radius), fill=(245, 236, 211, 235), outline=(49, 42, 32, 230), width=line_width)
        draw.rounded_rectangle(rect, radius=round(height * 0.009), fill=(246, 239, 219, 220), outline=(49, 42, 32, 150), width=1)
        draw.text((box_x + pad_x, box_y + pad_y), label, font=font, fill=(42, 36, 28, 245))
    image.convert("RGB").save(destination, quality=95, subsampling=0)


def main() -> None:
    labelled_paths = []
    for filename, labels in LABELS.items():
        source = ASSETS / filename
        destination = ASSETS / f"{Path(filename).stem}-labelled.jpg"
        annotate(source, destination, labels)
        labelled_paths.append(destination)

    titles = ["c. 1640", "c. 1850", "c. 2010"]
    images = [Image.open(path).convert("RGB") for path in labelled_paths]
    width = images[0].width
    title_height = max(54, round(width * 0.038))
    font = ImageFont.truetype(
        str(FONT_BOLD if FONT_BOLD.exists() else FONT_REGULAR),
        max(24, round(width / 58)),
    )
    canvas = Image.new(
        "RGB",
        (width, sum(image.height + title_height for image in images)),
        (242, 235, 216),
    )
    y = 0
    for title, image in zip(titles, images):
        draw = ImageDraw.Draw(canvas)
        draw.text((round(width * 0.025), y + round(title_height * 0.2)), title, font=font, fill=(42, 36, 28))
        y += title_height
        canvas.paste(image, (0, y))
        y += image.height
    canvas.save(ASSETS / "mount-mary-1640-1850-modern-labelled-stacked.jpg", quality=95, subsampling=0)


if __name__ == "__main__":
    main()
