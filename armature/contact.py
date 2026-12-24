"""Bed attachment in printed mm. Measure each independent print through its base."""
from dataclasses import dataclass

import numpy as np

# Design floors for this figure scale and a 0.4 mm nozzle. The height term
# ramps in for short inserts. A wide plate under a narrow neck earns no credit.
FRACTION = .25
AREA_PER_MM = 1.
FULL_HEIGHT = 12.
BASE = (.001, .10, .30, .32, .50, .56, .70, .80)


class WeakContact(ValueError):
    pass


@dataclass(frozen=True)
class Contact:
    height: float
    foot: float
    attached: float
    peak: float

    @property
    def required(self):
        return max(FRACTION*self.peak, AREA_PER_MM*self.height*min(1., self.height/FULL_HEIGHT))


def measure(body):
    """Common solid column through the first layers, excluding thin brim extensions.

    Use the slice centers for both 0.20/0.20 and 0.20/0.24 recipes. The
    comparison section is sampled above the brim at most 0.5 mm apart.
    """
    z, top = body.bounding_box()[2::3]
    h = top - z
    if h <= 0:
        raise WeakContact("Empty or flat print")
    foot = body.slice(z + min(.1, h/2))
    column = foot
    for depth in BASE:
        if depth < h and depth != .1:
            column = column ^ body.slice(z + depth)
    start = min(.30, h/2)
    heights = np.linspace(start, h-.001, max(2, int(np.ceil((h-start)/.5))+1))
    peak = max(body.slice(z+t).area() for t in heights)
    return Contact(h, foot.area(), column.area(), peak)


def require(name, mesh):
    """Check separately so a large neighbor can't carry a loose insert."""
    if mesh.is_empty():
        raise WeakContact(f"{name} has no printable body")
    z = mesh.bounding_box()[2]
    for i, body in enumerate(mesh.decompose(), 1):
        if body.bounding_box()[2] > z + .01:
            raise WeakContact(f"{name} body {i} starts above the bed")
        c = measure(body)
        if c.attached < c.required:
            raise WeakContact(f"{name} body {i} has {c.attached:.2f} mm² continuous bed contact, "
                              f"needs {c.required:.2f} mm². Widen the base or reorient the part.")
