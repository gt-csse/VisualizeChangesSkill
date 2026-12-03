"""2D points and vectors (``<2d-point>`` and ``<2d-vector>``)."""

from __future__ import annotations

from dataclasses import dataclass
from functools import singledispatchmethod


@dataclass
class Vector2D:
    """A 2D displacement (``<2d-vector>``)."""

    x: float = 0.0
    y: float = 0.0

    def __str__(self) -> str:  # write-object
        return f"<<{self.x}, {self.y}>>"


@dataclass
class Point2D:
    """A mutable 2D point (``<2d-point>``).

    Equality (``object-equal?``) is the dataclass-generated ``__eq__``.
    """

    x: float = 0.0
    y: float = 0.0

    def __str__(self) -> str:  # write-object
        return f"[[{self.x}, {self.y}]]"

    def to_list(self) -> tuple[float, float]:
        """``point->list``: the coordinates as an ``(x, y)`` tuple."""
        return (self.x, self.y)

    # ``move-by!`` is a multimethod specialised on the type of its second
    # argument, so it maps naturally onto single dispatch on that argument.
    @singledispatchmethod
    def move_by(self, dx, dy=None) -> None:
        """Move the point in place.

        Accepts ``move_by(dx, dy)``, ``move_by(Vector2D)`` or ``move_by(complex)``.
        """
        if dy is None:
            raise TypeError(f"move_by: unsupported displacement {dx!r}")
        self.x += dx
        self.y += dy

    @move_by.register
    def _(self, vec: Vector2D) -> None:
        self.move_by(vec.x, vec.y)

    @move_by.register
    def _(self, c: complex) -> None:
        self.move_by(c.real, c.imag)
