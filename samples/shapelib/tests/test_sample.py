import io

import pytest

from shapelib import make_corners, registry, shape_sample, show_sample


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


def test_show_sample_writes_files_and_opens_browser(tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr("webbrowser.open", opened.append)
    page = show_sample(directory=tmp_path)
    assert page == tmp_path / "index.html"
    assert opened == [page.resolve().as_uri()]
    html = page.read_text()
    for fmt in ("svg", "png", "pdf"):
        assert (tmp_path / f"sample.{fmt}").stat().st_size > 0
        assert f'src="sample.{fmt}"' in html


def test_show_sample_subset_and_unknown_format(tmp_path, monkeypatch):
    monkeypatch.setattr("webbrowser.open", lambda url: None)
    show_sample(["svg"], directory=tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["index.html", "sample.svg"]
    with pytest.raises(ValueError, match="unknown format"):
        show_sample(["gif"], directory=tmp_path)
