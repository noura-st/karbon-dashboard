"""PWA ikonlarını üretir: app/static/icons/icon-192.png ve icon-512.png"""

from __future__ import annotations

import pathlib

from PIL import Image, ImageDraw

OUT = pathlib.Path(__file__).resolve().parent.parent / "app" / "static" / "icons"
OUT.mkdir(parents=True, exist_ok=True)

GREEN = (47, 125, 91, 255)
LIGHT = (150, 200, 175, 255)
PALE = (210, 235, 220, 255)


def icon(size: int) -> None:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    d.ellipse([0, 0, size - 1, size - 1], fill=GREEN)

    inset = int(size * 0.29)
    ring_w = int(size * 0.115)
    box = [inset, inset, size - inset, size - inset]

    d.arc(box, start=-90, end=30, fill=(255, 255, 255, 255), width=ring_w)
    d.arc(box, start=45, end=165, fill=PALE, width=ring_w)
    d.arc(box, start=180, end=300, fill=LIGHT, width=ring_w)

    img.save(OUT / f"icon-{size}.png")
    print("yazildi:", OUT / f"icon-{size}.png")


for s in (192, 512):
    icon(s)