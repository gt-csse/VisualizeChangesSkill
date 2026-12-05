import io
import xml.etree.ElementTree as ET

import pytest
from PIL import Image

from shapelib import (
    PDFDevice,
    PNGDevice,
    Point2D,
    PointShape,
    PolylineShape,
    SVGDevice,
    shape_sample,
)
from shapelib.__main__ import main

SVG = "{http://www.w3.org/2000/svg}"


def render(device_cls, shapes, **kwargs):
    out = io.BytesIO()
    device_cls(out, **kwargs).draw(shapes)
    return out.getvalue()


def test_svg_elements_and_styles():
    shapes = [
        PointShape(point=Point2D(10, 20), color=(1, 0, 0), thickness=3),
        PolylineShape(points=[Point2D(0, 0), Point2D(5, 0), Point2D(5, 5)]),
        PolylineShape(points=[Point2D(0, 0), Point2D(5, 0), Point2D(5, 5)], closed=True),
        PolylineShape(points=[Point2D()]),  # too short: no element
    ]
    root = ET.fromstring(render(SVGDevice, shapes, width=100, height=50))
    assert root.get("viewBox") == "0 0 100 50"
    group = root.find(f"{SVG}g")
    assert group.get("transform") == "translate(0 50) scale(1 -1)"
    circle, open_line, polygon = list(group)
    assert circle.tag == f"{SVG}circle"
    assert (circle.get("cx"), circle.get("cy"), circle.get("r")) == ("10", "20", "1")
    assert circle.get("stroke") == "#ff0000" and circle.get("stroke-width") == "3"
    assert open_line.tag == f"{SVG}polyline"
    assert open_line.get("points") == "0,0 5,0 5,5"
    assert polygon.tag == f"{SVG}polygon"
    assert all(el.get("fill") == "none" for el in group)


def test_png_size_and_pixels():
    # A thick green horizontal line along y=10 on a 40x20 page, scaled 2x.
    line = PolylineShape(color=(0, 1, 0), thickness=4, points=[Point2D(0, 10), Point2D(40, 10)])
    image = Image.open(io.BytesIO(render(PNGDevice, [line], width=40, height=20, scale=2)))
    assert image.format == "PNG" and image.size == (80, 40)
    assert image.getpixel((40, 20)) == (0, 255, 0)  # on the line
    assert image.getpixel((40, 2)) == (255, 255, 255)  # background


def test_png_y_axis_points_up():
    dot = PointShape(point=Point2D(10, 35), thickness=2)
    image = Image.open(io.BytesIO(render(PNGDevice, [dot], width=20, height=40)))
    # y=35 from the bottom is pixel row 5 from the top.
    assert image.getpixel((10, 5))[0] < 128
    assert image.getpixel((10, 35)) == (255, 255, 255)


def test_pdf_is_single_page_and_reproducible():
    shapes = [PointShape(), PolylineShape(points=[Point2D(), Point2D(1, 1)], closed=True)]
    data = render(PDFDevice, shapes, width=300, height=200)
    assert data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF")
    assert b"/Count 1" in data and b"/MediaBox [ 0 0 300 200 ]" in data
    assert render(PDFDevice, shapes, width=300, height=200) == data


@pytest.mark.parametrize("device_cls", [SVGDevice, PNGDevice, PDFDevice])
def test_single_shape_needs_a_page(device_cls):
    with pytest.raises(RuntimeError, match="begin_page"):
        device_cls(io.BytesIO()).draw(PointShape())


@pytest.mark.parametrize("device_cls", [SVGDevice, PNGDevice, PDFDevice])
def test_writes_to_path(tmp_path, device_cls):
    path = tmp_path / "out"
    shape_sample(device=device_cls(path))
    assert path.stat().st_size > 0


@pytest.mark.parametrize(
    ("name", "magic"), [("a.svg", b"<?xml"), ("a.png", b"\x89PNG"), ("a.pdf", b"%PDF")]
)
def test_cli_picks_format_from_extension(tmp_path, name, magic):
    path = tmp_path / name
    main([str(path)])
    assert path.read_bytes().startswith(magic)


def test_cli_format_flag_overrides_extension(tmp_path):
    path = tmp_path / "out.ps"
    main([str(path), "--format", "svg"])
    assert path.read_bytes().startswith(b"<?xml")
