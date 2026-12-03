import io

from shapelib import make_corners, registry, shape_sample


def test_make_corners():
    corners = make_corners(100)
    assert len(corners) == 5
    assert corners[0].to_list() == (300.0, 200.0)


def test_shape_sample():
    out = io.StringIO()
    shape_sample(out)
    lines = out.getvalue().splitlines()
    assert len(registry) == 7
    assert lines[0] == "%%" and lines[-1] == "showpage"
    assert lines.count("gsave") == 7
    assert "0 1 0 setrgbcolor" in lines and "1 0 0 setrgbcolor" in lines
