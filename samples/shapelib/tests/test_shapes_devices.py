import io

from shapelib import Point2D, PointShape, PolylineShape, PSDevice, registry


def render(target):
    out = io.StringIO()
    PSDevice(out).draw(target)
    return out.getvalue().splitlines()


def test_registry_prepends():
    a = PointShape()
    b = PointShape()
    assert list(registry) == [b, a]


def test_point_shape():
    s = PointShape(point=Point2D(1, 2), color=(1, 0, 0), thickness=3)
    assert render(s) == [
        "gsave",
        "newpath 1 2 1 0 360 arc closepath",
        "1 0 0 setrgbcolor",
        "3 setlinewidth",
        "stroke",
        "grestore",
    ]


def test_polyline_open_and_closed():
    pts = [Point2D(0, 0), Point2D(1, 0), Point2D(1, 1)]
    open_lines = render(PolylineShape(points=pts))
    assert open_lines[1:5] == ["newpath", "0 0 moveto", "1 0 lineto", "1 1 lineto"]
    assert open_lines[5] == "closepath"
    closed_lines = render(PolylineShape(points=pts, closed=True))
    assert closed_lines[5:7] == ["0 0 lineto", "closepath"]


def test_polyline_too_short_draws_no_path():
    assert render(PolylineShape(points=[Point2D()]))[:2] == ["gsave", "0 0 0 setrgbcolor"]


def test_draw_list_framing():
    lines = render([PointShape(), PointShape()])
    assert lines[0] == "%%" and lines[-1] == "showpage"
    assert lines.count("gsave") == 2
