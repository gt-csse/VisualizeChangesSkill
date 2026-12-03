"""Python port of Gauche's ``examples/oointro.scm``.

Gauche's multimethods are mapped onto Python idioms:

* ``move-by!`` (dispatch on the 2nd argument's type) -> ``functools.singledispatchmethod``
* ``draw`` / ``draw-path`` (dispatch on shape x device) -> Visitor pattern
* ``write-object`` / ``object-equal?`` -> ``__str__`` / ``__eq__``
"""

from .devices import Device, PSDevice
from .geometry import Point2D, Vector2D
from .sample import make_corners, shape_sample
from .shapes import PointShape, PolylineShape, Shape, ShapeRegistry, registry

__all__ = [
    "Device",
    "PSDevice",
    "Point2D",
    "Vector2D",
    "Shape",
    "PointShape",
    "PolylineShape",
    "ShapeRegistry",
    "registry",
    "make_corners",
    "shape_sample",
]
