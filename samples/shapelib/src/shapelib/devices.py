"""Output devices. ``draw``/``draw-path`` dispatch on (shape, device),
which is realised with the Visitor pattern: a device is the visitor and
each shape's ``accept_path`` selects the device method for its type.

Trade-off: adding a device means subclassing :class:`Device`; adding a
shape type means adding a ``draw_*_path`` method to :class:`Device`.
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from collections.abc import Iterable
from functools import singledispatchmethod
from typing import TextIO

from .shapes import PointShape, PolylineShape, Shape


class Device(ABC):
    @singledispatchmethod
    def draw(self, shapes: Iterable[Shape]) -> None:
        """Draw a single shape or an iterable of shapes."""
        self.begin_page()
        for shape in shapes:
            self.draw(shape)
        self.end_page()

    @draw.register
    def _(self, shape: Shape) -> None:
        self.draw_shape(shape)

    @abstractmethod
    def begin_page(self) -> None: ...

    @abstractmethod
    def end_page(self) -> None: ...

    @abstractmethod
    def draw_shape(self, shape: Shape) -> None: ...

    @abstractmethod
    def draw_point_path(self, shape: PointShape) -> None: ...

    @abstractmethod
    def draw_polyline_path(self, shape: PolylineShape) -> None: ...


class PSDevice(Device):
    """Writes PostScript to a text stream (``<ps-device>``)."""

    def __init__(self, out: TextIO | None = None) -> None:
        self.out = out if out is not None else sys.stdout

    def _emit(self, *words: object) -> None:
        print(*words, file=self.out)

    def begin_page(self) -> None:
        self._emit("%%")

    def end_page(self) -> None:
        self._emit("showpage")

    def draw_shape(self, shape: Shape) -> None:
        self._emit("gsave")
        shape.accept_path(self)
        self._emit(*shape.color, "setrgbcolor")
        self._emit(shape.thickness, "setlinewidth")
        self._emit("stroke")
        self._emit("grestore")

    def draw_point_path(self, shape: PointShape) -> None:
        self._emit("newpath", *shape.point.to_list(), "1 0 360 arc closepath")

    def draw_polyline_path(self, shape: PolylineShape) -> None:
        pts = shape.points
        if len(pts) < 2:
            return
        self._emit("newpath")
        self._emit(*pts[0].to_list(), "moveto")
        for pt in pts[1:]:
            self._emit(*pt.to_list(), "lineto")
        if shape.closed:
            self._emit(*pts[0].to_list(), "lineto")
        self._emit("closepath")
