"""Shared description of a three-section Envelope editor, in local part coordinates."""
from dataclasses import dataclass
from functools import cached_property

from . import shells, visor
from .scale import S
from .sets import sleek


@dataclass(frozen=True)
class Profile:
    names: tuple
    rows: list                  # design coordinates, (y, left, right, back, front)
    ranges: list                # offsets from the nominal spans and heights in printed tenths
    base: float
    center: tuple
    size: float
    roundness: int = 75
    gap: int = 20
    depth: str = "both"
    width: str = "both"
    axes: tuple = (0, 1, 2)
    symmetric_limit: int | None = None  # printed tenths of width gain before only the outside grows

    @cached_property
    def defaults(self):
        spans = [round(d*10*S) for _, l, r, b, f in self.rows for d in (r-l, f-b)]
        heights = [round((row[0]-self.base)*10*S) for row in self.rows]
        return spans + heights + [self.roundness]*3 + [0]*3

    @cached_property
    def limits(self):
        return [(v+lo, v+hi) for v, (lo, hi) in zip(self.defaults, self.ranges)] + [(0, 100)]*3 + [(0, 1)]*3

    def data(self):
        return dict(names=self.names, rows=self.rows, defaults=self.defaults, limits=self.limits,
                    scale=S, minGap=self.gap, center=self.center, size=self.size,
                    depth=self.depth, width=self.width, axes=self.axes, quadrant=sleek.QUADRANT,
                    symmetricLimit=self.symmetric_limit)

    def sections(self, values):
        if len(values) != 15 or any(type(v) is not int or not lo <= v <= hi
                                    for v, (lo, hi) in zip(values, self.limits)):
            raise ValueError("invalid section values")
        if len(set(values[9:12])) != 1 or min(values[7]-values[6], values[8]-values[7]) < self.gap:
            raise ValueError("invalid roundness or spacing")
        d = [(v-base)/(10*S) for v, base in zip(values, self.defaults)]
        rows = []
        for i, (y, l, r, b, f) in enumerate(self.rows):
            w, z = d[2*i:2*i+2]
            back = z/2 if self.depth == "both" else z if self.depth == "back" else 0
            left = w/2 if self.width == "both" else 0
            if self.symmetric_limit is not None:
                left = min(left, self.symmetric_limit/(20*S))
            rows.append((y+d[i+6], l-left, r+w-left, b-back, f+z-back))
        return rows

    def skin(self, rows, values, gem=False, *, nominal_rows=None, **kwargs):
        """Apply only the deltas at matching stations, retaining mechanical anchors."""
        sections = self.sections(values)
        lookup = {row[0]: i for i, row in enumerate(self.rows)}
        creases, adjusted = [], []
        for row in rows:
            i = lookup.get(row[0])
            if i is None:
                adjusted.append(row)
                continue
            new = [v+(a-b) for v, a, b in zip(row, sections[i], self.rows[i])]
            if values[12+i]:
                creases.append(new[0])
            # Keep some curvature at the square end to avoid knife edges at sockets.
            delta = values[9]-self.roundness
            exponent = row[-1]
            if delta > 0:
                exponent += (2-exponent)*delta/(100-self.roundness)
            elif delta < 0:
                exponent *= 1-1.5*delta/self.roundness
            adjusted.append((*new, exponent))
        if any(a[0] >= b[0] for a, b in zip(adjusted, adjusted[1:])):
            raise ValueError("section crosses a fixed station")
        stations = []
        if gem:
            reference = nominal_rows or rows
            nominal = [reference[0][0], *(r[0] for r in self.rows), reference[-1][0]]
            moved = [rows[0][0], *(r[0] for r in sections), rows[-1][0]]
            for i, (a, b) in enumerate(zip(moved, moved[1:])):
                count = sleek.gem_count(nominal[i+1]-nominal[i])
                stations.extend(a+(b-a)*j/count for j in range(count))
            # Bias ordinary samples toward even spacing. Seat an explicit
            # crease exactly at its handle without changing the face count.
            for j, y in enumerate(stations):
                if y not in creases:
                    even = moved[0] + j*(moved[-1]-moved[0])/len(stations)
                    stations[j] = .55*y + .45*even
        return sleek.skin(adjusted, gem=gem, n=sleek.gem_sides(nominal_rows or rows) if gem else None,
                          creases=creases, stations=stations, **kwargs)


def editors():
    """Look up each shape and its constructor without loading them while defining Profile."""
    from . import body_profiles, end_profiles, leg_profiles
    return {site: (p, module.parts) for module in (body_profiles, end_profiles, leg_profiles)
            for site, p in module.PROFILES.items()}


def editor_data():
    data = {site: p.data() for site, (p, _) in editors().items()}
    data["foot"]["dial"] = {"min": 0, "max": 100, "default": 50}
    data["head"]["visor"] = visor.editor_data()
    data["shin"]["seams"] = (shells.MID+shells.GAP, shells.MID-shells.GAP)
    data["forearm"] = dict(sleek.profile_data(), names=("Wrist", "Middle", "Upper"),
                           center=(0, -16, 0), size=63, depth="both", axes=(0, 1, 2))
    return data


def supported_skin(rings, center=(0.0, 0.0), gem=False, top_first=False, limit=.88):
    """Restrict outward growth between layers to the printable cone."""
    import numpy as np
    from manifold3d import CrossSection, JoinType

    sequence = rings[::-1] if top_first else rings
    origin = np.asarray(center)
    supported_rings = [sequence[0]]
    for above in sequence[1:]:
        below = supported_rings[-1]
        y = abs(above[0, 1] - below[0, 1])
        # Leave margin for the diagonals of the mesh between slices.
        reach = y * (sleek.MAX_SLOPE if gem else limit)
        support = CrossSection([below[:, (0, 2)]]).offset(reach, JoinType.Round, 64)
        if gem:
            supported = CrossSection([above[:, (0, 2)]]) ^ support
            vertices = supported.to_polygons()[0]
            above = np.column_stack((vertices[:, 0], np.full(len(vertices), above[0, 1]), vertices[:, 1]))
        else:
            # Cast each ring vertex along its own ray into the supported outline.
            # This preserves angular correspondence as the shell flares.
            boundary = support.to_polygons()[0] - origin
            edge = np.roll(boundary, -1, axis=0) - boundary
            rays = above[:, (0, 2)] - origin
            cross = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
            det = cross(rays[:, None], edge)
            with np.errstate(divide="ignore", invalid="ignore"):
                length = cross(boundary, edge) / det
                fraction = cross(boundary, rays[:, None]) / det
            length = np.min(np.where((length > 0) & (fraction >= 0) & (fraction <= 1), length, np.inf), axis=1)
            above[:, (0, 2)] = origin + rays * np.minimum(1, length[:, None])
        supported_rings.append(above)
    if top_first:
        supported_rings.reverse()
    if gem:
        return sleek._gem_bands(supported_rings)
    base = (center[0], supported_rings[0][0, 1], center[1])
    top = (center[0], supported_rings[-1][0, 1], center[1])
    return sleek._close_rings(supported_rings, base, top)
