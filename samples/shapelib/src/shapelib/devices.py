"""Output devices. ``draw``/``draw-path`` dispatch on (shape, device),
which is realised with the Visitor pattern: a device is the visitor and
each shape's ``accept_path`` selects the device method for its type.

Trade-off: adding a device means subclassing :class:`Device`; adding a
shape type means adding a ``draw_*_path`` method to :class:`Device`.
"""

from __future__ import annotations

import io
import os
import sys
from abc import ABC, abstractmethod
from collections.abc import Iterable
from functools import singledispatchmethod
from pathlib import Path
from typing import BinaryIO, TextIO, Union
from xml.sax.saxutils import quoteattr

from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas as pdf_canvas

from .shapes import Color, PointShape, PolylineShape, Shape

#: Where a file device writes: a filesystem path or a binary stream.
Output = Union[str, "os.PathLike[str]", BinaryIO]

#: Radius of the dot drawn for a :class:`PointShape` (matches ``PSDevice``).
POINT_RADIUS = 1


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


class PageDevice(Device):
    """Base for devices that render one page into a file.

    Coordinates follow PostScript: the origin is the bottom-left corner of a
    ``width`` x ``height`` page and y grows upwards. ``draw(shapes)`` writes one
    complete document to ``out``; drawing again overwrites it.
    """

    def __init__(self, out: Output, width: float = 400, height: float = 400) -> None:
        self.out = out
        self.width = width
        self.height = height
        self._in_page = False

    def begin_page(self) -> None:
        self._start()
        self._in_page = True

    def end_page(self) -> None:
        if not self._in_page:
            raise RuntimeError("end_page() called without begin_page()")
        self._in_page = False
        self._write(self._finish())

    def draw_shape(self, shape: Shape) -> None:
        if not self._in_page:
            raise RuntimeError(
                f"{type(self).__name__} draws whole pages: call begin_page() first, "
                "or pass an iterable of shapes to draw()"
            )
        shape.accept_path(self)

    @abstractmethod
    def _start(self) -> None:
        """Set up an empty page."""

    @abstractmethod
    def _finish(self) -> bytes:
        """Return the encoded document for the current page."""

    def _write(self, data: bytes) -> None:
        if isinstance(self.out, (str, os.PathLike)):
            Path(self.out).write_bytes(data)
        else:
            self.out.write(data)

    @staticmethod
    def _polyline_points(shape: PolylineShape) -> list[tuple[float, float]]:
        pts = [pt.to_list() for pt in shape.points]
        if shape.closed and len(pts) > 2:
            pts.append(pts[0])
        return pts


def _hex_color(color: Color) -> str:
    return "#" + "".join(f"{round(max(0.0, min(1.0, c)) * 255):02x}" for c in color)


class SVGDevice(PageDevice):
    """Writes an SVG document."""

    def _start(self) -> None:
        self._elements: list[str] = []

    def _style(self, shape: Shape) -> str:
        return (
            f'fill="none" stroke={quoteattr(_hex_color(shape.color))} '
            f'stroke-width="{shape.thickness}"'
        )

    def draw_point_path(self, shape: PointShape) -> None:
        x, y = shape.point.to_list()
        self._elements.append(
            f'<circle cx="{x}" cy="{y}" r="{POINT_RADIUS}" {self._style(shape)}/>'
        )

    def draw_polyline_path(self, shape: PolylineShape) -> None:
        if len(shape.points) < 2:
            return
        tag = "polygon" if shape.closed else "polyline"
        pts = " ".join(f"{x},{y}" for x, y in (p.to_list() for p in shape.points))
        self._elements.append(f'<{tag} points="{pts}" {self._style(shape)}/>')

    def _finish(self) -> bytes:
        w, h = self.width, self.height
        body = "\n".join(f"    {e}" for e in self._elements)
        doc = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">\n'
            # Flip y so the page uses PostScript coordinates.
            f'  <g transform="translate(0 {h}) scale(1 -1)">\n'
            f"{body}\n"
            "  </g>\n"
            "</svg>\n"
        )
        return doc.encode("utf-8")


class PNGDevice(PageDevice):
    """Writes a PNG image (via Pillow) on a white background.

    ``scale`` is pixels per page unit. Shapes are drawn at ``supersample`` times
    the final size and then downsampled, which antialiases the lines.
    """

    def __init__(
        self,
        out: Output,
        width: float = 400,
        height: float = 400,
        *,
        scale: float = 1,
        supersample: int = 4,
    ) -> None:
        super().__init__(out, width, height)
        self.scale = scale
        self.supersample = supersample

    def _start(self) -> None:
        k = self.scale * self.supersample
        size = (round(self.width * k), round(self.height * k))
        self._image = Image.new("RGB", size, "white")
        self._draw = ImageDraw.Draw(self._image)

    def _px(self, x: float, y: float) -> tuple[float, float]:
        k = self.scale * self.supersample
        return (x * k, (self.height - y) * k)

    def _stroke(self, shape: Shape) -> tuple[str, int]:
        k = self.scale * self.supersample
        return _hex_color(shape.color), max(1, round(shape.thickness * k))

    def draw_point_path(self, shape: PointShape) -> None:
        color, width = self._stroke(shape)
        cx, cy = self._px(*shape.point.to_list())
        # Pillow strokes inside the bounding box, so grow it by half the width
        # to centre the stroke on the circle, as PostScript does.
        r = POINT_RADIUS * self.scale * self.supersample + width / 2
        self._draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=width)

    def draw_polyline_path(self, shape: PolylineShape) -> None:
        if len(shape.points) < 2:
            return
        color, width = self._stroke(shape)
        pts = [self._px(x, y) for x, y in self._polyline_points(shape)]
        self._draw.line(pts, fill=color, width=width, joint="curve")

    def _finish(self) -> bytes:
        size = (round(self.width * self.scale), round(self.height * self.scale))
        image = self._image.resize(size, Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        return buf.getvalue()


class PDFDevice(PageDevice):
    """Writes a single-page PDF (via reportlab).

    PDF shares PostScript's coordinate system, so no flipping is needed.
    """

    def _start(self) -> None:
        self._buf = io.BytesIO()
        # invariant=1 omits timestamps/IDs so output is reproducible.
        self._canvas = pdf_canvas.Canvas(
            self._buf, pagesize=(self.width, self.height), invariant=1
        )

    def _stroke(self, shape: Shape) -> None:
        self._canvas.setStrokeColorRGB(*shape.color)
        self._canvas.setLineWidth(shape.thickness)

    def draw_point_path(self, shape: PointShape) -> None:
        self._stroke(shape)
        self._canvas.circle(*shape.point.to_list(), POINT_RADIUS, stroke=1, fill=0)

    def draw_polyline_path(self, shape: PolylineShape) -> None:
        if len(shape.points) < 2:
            return
        self._stroke(shape)
        path = self._canvas.beginPath()
        first, *rest = (p.to_list() for p in shape.points)
        path.moveTo(*first)
        for pt in rest:
            path.lineTo(*pt)
        if shape.closed:
            path.close()
        self._canvas.drawPath(path, stroke=1, fill=0)

    def _finish(self) -> bytes:
        self._canvas.showPage()
        self._canvas.save()
        return self._buf.getvalue()
