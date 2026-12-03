"""Drawable shapes (``<shape>``, ``<point-shape>``, ``<polyline-shape>``)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .geometry import Point2D

if TYPE_CHECKING:
    from .devices import Device

Color = tuple[float, float, float]


class ShapeRegistry:
    """Collects every shape created (replaces the global ``*shapes*``).

    New shapes are prepended, like ``push!``, so iteration order matches
    the original program (most recently created first).
    """

    def __init__(self) -> None:
        self._shapes: list[Shape] = []

    def add(self, shape: Shape) -> None:
        self._shapes.insert(0, shape)

    def clear(self) -> None:
        self._shapes.clear()

    def __iter__(self) -> Iterator[Shape]:
        return iter(list(self._shapes))

    def __len__(self) -> int:
        return len(self._shapes)


registry = ShapeRegistry()


@dataclass(eq=False, kw_only=True)
class Shape(ABC):
    """Base shape. Creating one registers it (``initialize`` + ``push!``)."""

    color: Color = (0, 0, 0)
    thickness: float = 2

    def __post_init__(self) -> None:
        registry.add(self)

    @abstractmethod
    def accept_path(self, device: Device) -> None:
        """Visitor hook for ``draw-path``: call the device method for this shape type."""


@dataclass(eq=False, kw_only=True)
class PointShape(Shape):
    point: Point2D = field(default_factory=Point2D)

    def accept_path(self, device: Device) -> None:
        device.draw_point_path(self)


@dataclass(eq=False, kw_only=True)
class PolylineShape(Shape):
    points: list[Point2D] = field(default_factory=list)
    closed: bool = False

    def accept_path(self, device: Device) -> None:
        device.draw_polyline_path(self)
