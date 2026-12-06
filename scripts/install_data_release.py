#!/usr/bin/env python3
"""Install and checksum-verify downloaded v0.1 data-release assets."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release_directory", type=Path)
    args = parser.parse_args()
    release_directory = args.release_directory.expanduser().resolve()
    manifest = json.loads((release_directory / "manifest.json").read_text(encoding="utf-8"))

    for record in manifest["assets"]:
        source = release_directory / record["asset"]
        actual = sha256(source)
        if actual != record["sha256"]:
            raise SystemExit(f"Checksum mismatch for {source.name}: {actual}")
        target = ROOT / record["install"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        if sha256(target) != record["sha256"]:
            raise SystemExit(f"Installed checksum mismatch for {target}")
        print(target.relative_to(ROOT))


if __name__ == "__main__":
    main()
