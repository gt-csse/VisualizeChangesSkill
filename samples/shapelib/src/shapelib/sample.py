"""The sample drawing from ``shape-sample``."""

from __future__ import annotations

import cmath
import html
import math
import tempfile
import webbrowser
from collections.abc import Iterable
from pathlib import Path
from typing import TextIO

from .devices import Device, PDFDevice, PNGDevice, PSDevice, SVGDevice
from .geometry import Point2D
from .shapes import PointShape, PolylineShape, ShapeRegistry, registry

#: Formats :func:`show_sample` can render, mapped to the device class used.
FILE_DEVICES: dict[str, type[SVGDevice | PNGDevice | PDFDevice]] = {
    "svg": SVGDevice,
    "png": PNGDevice,
    "pdf": PDFDevice,
}


def make_corners(scale: float) -> list[Point2D]:
    """The 5 corner points of a pentagon centred at (200, 200)."""
    corners = []
    for i in range(5):
        pt = Point2D()
        pt.move_by(cmath.rect(scale, i * 2 / 5 * math.pi))  # make-polar
        pt.move_by(200, 200)
        corners.append(pt)
    return corners


def build_sample() -> ShapeRegistry:
    """Fill the registry with the sample shapes and return it."""
    registry.clear()
    corners = make_corners(100)
    # a pentagon in green
    PolylineShape(color=(0, 1, 0), closed=True, points=corners)
    # a star shape (the original comment says blue, but the color is red)
    PolylineShape(
        color=(1, 0, 0),
        closed=True,
        points=[corners[i] for i in (0, 2, 4, 1, 3)],
    )
    # put dots in each corner of the star
    for pt in make_corners(90):
        PointShape(point=pt)
    return registry


def shape_sample(out: TextIO | None = None, device: Device | None = None) -> None:
    """Draw the sample on ``device`` (default: PostScript to ``out``/stdout)."""
    shapes = build_sample()
    (device if device is not None else PSDevice(out)).draw(shapes)


_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>shapelib sample</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 2rem; background: #f4f4f4; color: #222; }}
  main {{ display: flex; flex-wrap: wrap; gap: 1.5rem; }}
  figure {{ margin: 0; background: #fff; padding: 1rem; border: 1px solid #ddd; }}
  figcaption {{ margin-top: .5rem; font-weight: 600; text-align: center; }}
  img, iframe {{ display: block; width: 400px; height: 400px; border: 0; }}
</style>
</head>
<body>
<h1>shapelib sample</h1>
<main>
{figures}
</main>
</body>
</html>
"""


def _figure(fmt: str, name: str) -> str:
    src = html.escape(name)
    # Browsers show PDFs in their built-in viewer, which needs a frame.
    media = (
        f'<iframe src="{src}" title="PDF output"></iframe>'
        if fmt == "pdf"
        else f'<img src="{src}" alt="{fmt.upper()} output">'
    )
    return f"<figure>{media}<figcaption>{fmt.upper()}</figcaption></figure>"


def show_sample(
    formats: Iterable[str] = ("svg", "png", "pdf"),
    directory: str | Path | None = None,
) -> Path:
    """Render the sample in each format, then open a browser page showing them.

    Files go into ``directory`` (default: a new temporary directory, left in
    place so the browser can still load it). Returns the HTML page's path.
    """
    formats = list(formats)
    unknown = [f for f in formats if f not in FILE_DEVICES]
    if unknown:
        raise ValueError(f"unknown format(s) {unknown}; choose from {list(FILE_DEVICES)}")
    outdir = Path(directory) if directory is not None else Path(
        tempfile.mkdtemp(prefix="shapelib-")
    )
    outdir.mkdir(parents=True, exist_ok=True)
    figures = []
    for fmt in formats:
        name = f"sample.{fmt}"
        shape_sample(device=FILE_DEVICES[fmt](outdir / name))
        figures.append(_figure(fmt, name))
    page = outdir / "index.html"
    page.write_text(_PAGE.format(figures="\n".join(figures)), encoding="utf-8")
    webbrowser.open(page.resolve().as_uri())
    return page
