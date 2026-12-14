#!/usr/bin/env python3
"""Make web-sized copies of the report figures.

Full-size exports go in report_images/originals/ (kept out of git). This writes
a copy of each, at most 2000 px on its long side, to report_images/, as
whichever is smaller: a 256-colour PNG (charts, maps with flat colour) or a
JPEG (photos, micrographs, illustrations). Transparent areas become white, so
charts stay readable on the dark image viewer.

    pip install pillow
    python3 scripts/shrink_report_images.py

The file extension can change (figure.png -> figure.jpg): the script lists any
link in report.md that no longer points to a file.
"""
import io
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report_images"
SRC = OUT / "originals"
MAX_SIDE = 2000
JPEG_QUALITY = 86


def encode(img):
    """Return (extension, bytes) for the smaller of palette PNG and JPEG."""
    png, jpg = io.BytesIO(), io.BytesIO()
    img.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(png, "PNG", optimize=True)
    img.save(jpg, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
    return min((".png", png.getvalue()), (".jpg", jpg.getvalue()), key=lambda c: len(c[1]))


def main():
    sources = sorted(p for p in SRC.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
    if not sources:
        raise SystemExit(f"No images in {SRC.relative_to(ROOT)}/")
    for src in sources:
        img = Image.open(src).convert("RGBA")
        flat = Image.new("RGBA", img.size, (255, 255, 255, 255))
        flat.alpha_composite(img)
        flat = flat.convert("RGB")
        flat.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        ext, data = encode(flat)
        for old in (".png", ".jpg"):  # drop the copy in the other format from an earlier run
            (OUT / (src.stem + old)).unlink(missing_ok=True)
        dest = OUT / (src.stem + ext)
        dest.write_bytes(data)
        print(f"{src.name}: {src.stat().st_size / 1e6:.1f} MB -> {dest.name}: {len(data) / 1e3:.0f} KB {flat.size}")

    report = (ROOT / "report.md").read_text(encoding="utf-8")
    missing = [p for p in re.findall(r"\]\((report_images/[^)\s]+)\)", report) if not (ROOT / p).exists()]
    for p in missing:
        print(f"report.md links to {p}, which does not exist: update the link")


if __name__ == "__main__":
    main()
