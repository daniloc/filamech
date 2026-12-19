"""Small solid-modelling helpers shared by everything. Nothing here knows about robots.

Solids are manifold3d Manifolds. `+` joins, `-` cuts, `^` intersects. All dimensions are millimetres.
"""
from math import cos, radians, sin

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, Mesh, OpType, triangulate

from .scale import real

ROUND = 2.4      # default edge radius of rounded()
BEVEL = real(.3)  # the edge taken off the bed side of rounded(), one and a half layers


def union(items):
    return Manifold.batch_boolean(list(items), OpType.Add)


def hull(*solids):
    return Manifold.batch_hull(list(solids))


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rounded(outline, z0, z1, r=ROUND):
    """Extrude an outline (points or CrossSection) with rounded edges and corners, inside the same size.

    The bed side is not rounded: its walls drop straight to a small bevel, so nearly the whole outline grips the bed.
    """
    cs = outline if isinstance(outline, CrossSection) else CrossSection([outline])
    low = r * sin(radians(50))
    ball = Manifold.sphere(r, 24).trim_by_plane((0, 0, 1), 0).to_mesh().vert_properties[:, :3]
    ring = lambda rad, z: [(rad * cos(radians(t)), rad * sin(radians(t)), z) for t in range(0, 360, 15)]
    tool = np.vstack([ball, ring(r, BEVEL - low), ring(r - BEVEL, -low)])
    core = [np.asarray(q) for q in cs.offset(-r, JoinType.Miter).simplify(.01).to_polygons()]
    flat = np.vstack(core)
    pieces = []
    for tri in triangulate(core):      # swell each triangle of the shrunken outline by the rounding tool
        pts = [tool + (*flat[k], z) for k in tri for z in (z0 + low, z1 - r)]
        pieces.append(Manifold.hull_points(np.vstack(pts)))
    return union(pieces)


def rod(r, p0, axis, length, n=40):
    c = Manifold.cylinder(length, r, r, n)
    if axis == "x": c = c.rotate((0, 90, 0))
    if axis == "y": c = c.rotate((-90, 0, 0))
    return c.translate(p0)


def prism(poly, z0, z1):
    return Manifold.extrude(CrossSection([poly]), z1 - z0).translate((0, 0, z0))


def chamfer_pts(x0, x1, y0, y1, c):
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def chamfered(x0, x1, y0, y1, z0, z1, c):
    return prism(chamfer_pts(x0, x1, y0, y1, c), z0, z1)


def mirrored(pts):
    """Close a right-hand outline, listed bottom to top, with its mirror image."""
    return pts + [(-x, y) for x, y in reversed(pts)]


def soft(x0, x1, y0, y1, z0, z1, r=.9):
    """Box with rounded edges."""
    pts = [Manifold.sphere(r, 12).translate((x, y, z)) for x in (x0 + r, x1 - r) for y in (y0 + r, y1 - r) for z in (z0 + r, z1 - r)]
    return Manifold.batch_hull(pts)


def facet(pts, z0, z1, c0=.8, c1=2.5):
    """Convex outline with beveled edges top and bottom."""
    cs = CrossSection([pts if CrossSection([pts]).area() > 0 else pts[::-1]])
    lay = lambda q, z: np.array([(x, y, z) for x, y in q.to_polygons()[0]])
    return Manifold.hull_points(np.vstack([lay(cs.offset(-c0, JoinType.Miter), z0), lay(cs, z0 + c0), lay(cs, z1 - c1), lay(cs.offset(-c1, JoinType.Miter), z1)]))


def ex(pts, z0, z1, grow=0.0):
    """Extrude an outline, listed in either direction, optionally grown by some clearance."""
    c = CrossSection([pts])
    c = c if c.area() > 0 else CrossSection([pts[::-1]])
    return Manifold.extrude(c.offset(grow, JoinType.Miter) if grow else c, z1 - z0).translate((0, 0, z0))


def loft(*sections):
    """Hull through octagonal sections given as (y, x0, x1, z0, z1, corner)."""
    pts = []
    for y, x0, x1, z0, z1, c in sections:
        for x, z in ((x0 + c, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1), (x0 + c, z1), (x0, z1 - c), (x0, z0 + c)):
            pts.append((x, y, z))
    return Manifold.hull_points(np.array(pts, float))


def both(m):
    """The solid and its mirror image across the figure's middle."""
    return m + m.mirror((1, 0, 0))


def read_stl(path):
    """A binary STL as a solid."""
    tri = np.frombuffer(open(path, "rb").read()[84:], np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"]
    points, index = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    return Manifold(Mesh(points.astype(np.float32), index.reshape(-1, 3).astype(np.uint32)))


def stl_bytes(man, drop=True):
    """drop: lower it onto the bed, z = 0."""
    m = man.to_mesh()
    tri = m.vert_properties[:, :3][m.tri_verts]
    if drop:
        tri = tri - [0, 0, tri[..., 2].min()]
    rec = np.zeros(len(tri), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    rec["n"] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    rec["v"] = tri
    return b"ball_joint".ljust(80, b" ") + np.uint32(len(tri)).tobytes() + rec.tobytes()


def write_stl(man, path, drop=True):
    with open(path, "wb") as fh:
        fh.write(stl_bytes(man, drop))
