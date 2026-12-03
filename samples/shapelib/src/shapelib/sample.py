"""The sample drawing from ``shape-sample``."""

from __future__ import annotations

import cmath
import math
from typing import TextIO

from .devices import PSDevice
from .geometry import Point2D
from .shapes import PointShape, PolylineShape, registry


def make_corners(scale: float) -> list[Point2D]:
    """The 5 corner points of a pentagon centred at (200, 200)."""
    corners = []
    for i in range(5):
        pt = Point2D()
        pt.move_by(cmath.rect(scale, i * 2 / 5 * math.pi))  # make-polar
        pt.move_by(200, 200)
        corners.append(pt)
    return corners


def shape_sample(out: TextIO | None = None) -> None:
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
    PSDevice(out).draw(registry)
