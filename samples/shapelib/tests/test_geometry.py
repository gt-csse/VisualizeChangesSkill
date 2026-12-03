import pytest

from shapelib import Point2D, Vector2D


def test_defaults_and_str():
    assert str(Point2D()) == "[[0.0, 0.0]]"
    assert str(Vector2D(1, 2)) == "<<1, 2>>"


def test_move_by_numbers():
    p = Point2D()
    p.move_by(3, 4)
    assert p.to_list() == (3, 4)


def test_move_by_vector():
    p = Point2D(1, 1)
    p.move_by(Vector2D(2, 3))
    assert p == Point2D(3, 4)


def test_move_by_complex():
    p = Point2D()
    p.move_by(complex(5, -2))
    assert p == Point2D(5, -2)


def test_move_by_unsupported():
    with pytest.raises(TypeError):
        Point2D().move_by("nope")
    with pytest.raises(TypeError):
        Point2D().move_by(1)


def test_equality():
    assert Point2D(1, 2) == Point2D(1, 2)
    assert Point2D(1, 2) != Point2D(2, 1)
