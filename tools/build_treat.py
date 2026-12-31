"""Cut the raw treat drawings into the sprites the renderer puts in the cat's mouth.

There are two treats. The fish is what the feed menu item gives all year; the
dumpling replaces it over the 2027 Spring Festival (the dates are in src/treats.js).
Each drawing holds four pieces: stages of one treat being eaten, plus a spare. Three
of those are the stages the renderer walks through bite by bite, so this slices them
out and -- the part that matters -- writes all three on a *common canvas* at a
*common scale*, bottom-aligned. That is what lets the renderer swap the image between
bites and have the treat get smaller rather than jump around and change size.

Across the canvas the stages line up according to how the treat is eaten:

    fish      centred, so it shrinks in place.
    dumpling  on their left edge. The cat holds the dumpling by its left horn and eats
              it from that end, so the bitten edge has to stay where the mouth is.

Treats are found by dilating the alpha before labelling, so the pile of crumbs is
grouped as one treat instead of a dozen specks. Like the app icons, the output is
committed: running the app never needs Python.

    python tools/build_treat.py             # every treat
    python tools/build_treat.py dumpling    # only the ones named

Reads, and writes:
    rsrc/raw/new-10.13/fish_source.png      icons/fish.png, fish_bitten.png, fish_crumbs.png
    rsrc/raw/dumpling/dumpling_source.png   icons/dumpling.png, dumpling_bitten.png,
                                            dumpling_last.png
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

try:
    import numpy as np
    from PIL import Image
    from scipy import ndimage
except ImportError:  # pragma: no cover - dependency hint
    sys.exit("Pillow, numpy and scipy are required: pip install -r requirements.txt")

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "rsrc" / "raw"
OUT_DIR = ROOT / "icons"

# Longest side of the whole treat, in pixels. The cat stands 124px tall on screen
# (TARGET_SIT_HEIGHT in src/renderer.js) and the treat is drawn at about half that
# long, so 128 stays sharp on a 2x display without shipping a megabyte.
TARGET = 128
# Alpha above which a pixel is part of a treat.
SOLID = 8
# How far apart two bits of treat can be and still count as the same treat. Sized for
# the crumbs, which are a dozen specks scattered over a few tens of pixels.
GAP = 18
ALIGNMENTS = ("centre", "left")


@dataclass(frozen=True)
class Treat:
    source: Path
    # Which pieces on the sheet, in reading order, are the stages the renderer shows:
    # whole, after the first bite, after the second. Past the last one it is gone.
    pick: tuple[int, int, int]
    # The output files, in the same order.
    names: tuple[str, str, str]
    # How the stages line up across the canvas, one of ALIGNMENTS.
    align: str

    def __post_init__(self) -> None:
        if self.align not in ALIGNMENTS:
            raise ValueError(f"align must be one of {ALIGNMENTS}, not {self.align!r}")


TREATS = {
    # Two whole fish were drawn; the first is as good as the second. The eaten stages
    # are the bottom row.
    "fish": Treat(
        source=RAW / "new-10.13" / "fish_source.png",
        pick=(0, 2, 3),
        names=("fish.png", "fish_bitten.png", "fish_crumbs.png"),
        align="centre",
    ),
    # Drawn at 100%, 86%, 63% and 49% of the whole dumpling's width. The 63% one is
    # left out: going from it to the 49% one, a bite would barely show. The first
    # bite is small too, but it is the one that opens the dumpling up and shows the
    # fish filling.
    "dumpling": Treat(
        source=RAW / "dumpling" / "dumpling_source.png",
        pick=(0, 1, 3),
        names=("dumpling.png", "dumpling_bitten.png", "dumpling_last.png"),
        align="left",
    ),
}


def pieces(sheet: Image.Image, source: Path) -> list[tuple[int, int, int, int]]:
    """Bounding boxes of the separate pieces on a sheet, in reading order."""
    alpha = np.asarray(sheet)[..., 3] > SOLID
    merged = ndimage.binary_dilation(alpha, np.ones((3, 3), bool), iterations=GAP)
    labels, count = ndimage.label(merged)
    if count == 0:
        sys.exit(f"{source.relative_to(ROOT)} is fully transparent")

    found = []
    for box in ndimage.find_objects(labels):
        rows, cols = box
        # Measure the real pixels, not the dilated ones.
        if int(alpha[box].sum()) < 200:
            continue
        found.append((cols.start, rows.start, cols.stop, rows.stop))

    # Reading order: top row left to right, then the bottom row. Rows are banded by
    # half the sheet so a piece sitting slightly higher than its neighbour does not
    # sort ahead of it.
    band = sheet.height // 2
    found.sort(key=lambda b: (b[1] // band, b[0]))
    return found


def build(treat: Treat) -> None:
    source = treat.source.relative_to(ROOT)
    if not treat.source.is_file():
        sys.exit(f"missing {source}")

    sheet = Image.open(treat.source).convert("RGBA")
    boxes = pieces(sheet, treat.source)
    needed = max(treat.pick) + 1
    if len(boxes) < needed:
        sys.exit(f"{source}: expected {needed} pieces on the sheet, found {len(boxes)}")
    chosen = [boxes[i] for i in treat.pick]

    whole = sheet.crop(chosen[0])
    scale = TARGET / max(whole.width, whole.height)

    # One scale for all three, so a bite makes the treat smaller rather than
    # redrawing it at a new size.
    crops = []
    for box in chosen:
        crop = sheet.crop(box)
        size = (max(1, round(crop.width * scale)), max(1, round(crop.height * scale)))
        crops.append(crop.resize(size, Image.LANCZOS))

    canvas = (max(c.width for c in crops), max(c.height for c in crops))
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for name, crop in zip(treat.names, crops):
        frame = Image.new("RGBA", canvas, (0, 0, 0, 0))
        # Sitting on the bottom edge, so the underside of the treat stays put between
        # stages. Across, as the module docstring says.
        x = (canvas[0] - crop.width) // 2 if treat.align == "centre" else 0
        frame.paste(crop, (x, canvas[1] - crop.height), crop)
        target = OUT_DIR / name
        frame.save(target, format="PNG", optimize=True)
        print(
            f"wrote {target.relative_to(ROOT)} "
            f"({crop.width}x{crop.height} on a {canvas[0]}x{canvas[1]} canvas, "
            f"{target.stat().st_size / 1024:.0f} KB)"
        )


def main(names: list[str]) -> int:
    unknown = [name for name in names if name not in TREATS]
    if unknown:
        sys.exit(f"unknown treat: {', '.join(unknown)} (known: {', '.join(TREATS)})")
    for name in names or TREATS:
        build(TREATS[name])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
