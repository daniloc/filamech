"""The snap-fit ball and cup joint (rev 3) used all over the armature. PETG, 0.4 mm nozzle.

Run:  .venv/bin/python ball_joint.py     # writes out/joint_ball_r3.stl and out/joint_cup_r3.stl

Both parts print flat, as exported, without supports. The cup's two jaws bend within their layers,
not across them. All dimensions are millimetres.
Joint frame: ball centre at the origin, the cup opens toward +x and the neck leaves along +x, z is up off the bed.
"""
from math import cos, pi, radians, sin, tan
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType, triangulate

OUT = Path(__file__).parent / "out"

BALL_D = 12.0
SQUEEZE = 0.15        # cup is this much smaller than the ball, per side. More = stiffer joint.
MOUTH = 58            # the cup wraps the ball to this angle from the neck. Less = harder to pop out, less tilt.
JAW, TAPER = 1.8, 0.5 # shell wall at the sides; the outside sits this far back, so the tips are thinner
SLOT_W, SLOT_BACK = 2.5, 11.0   # slot that lets the jaws spread. Longer = easier to snap on.
NECK, NECK_ROUND = 5.0, 1.0
CHANNEL, FLARE = 3.2, 0.25      # half width of the opening the neck folds into, and how fast it widens
BED, TOP = -5.3, 4.8            # underside and top face of every joint and bone
BONE_W, ROUND = 10.0, 2.4
HOLE = 3.3

# --- click texture. Set TEXTURE = False for a smooth joint.
TEXTURE = True
DIMPLE_RINGS = 9      # rings of dimples from pole to pole, about 2.1 mm apart
DIMPLE_W, DIMPLE_H = 1.8, 0.30
BUMP_W, BUMP_H = 1.1, 0.25   # shallower than the dimple, so a seated joint grips like a smooth one
ROLL = 4.0            # turns the dimple pattern about the neck so the bumps seat when straight
# Two bumps per jaw, as (x, y, z) on the ball's surface. Each sits over a dimple when the joint is
# straight. Placed by simulation so both jaws click together when swinging and twisting.
BUMPS = [(1.04, 4.78, -3.47), (-1.04, 4.90, 3.30), (1.04, -4.78, 3.47), (-1.04, -4.90, -3.30)]

R, RC = BALL_D / 2, BALL_D / 2 - SQUEEZE
RO = R + JAW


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

    The bed-side curve stops where it would overhang past 50 degrees, leaving a flat to print on.
    """
    cs = outline if isinstance(outline, CrossSection) else CrossSection([outline])
    low = r * sin(radians(50))
    tool = Manifold.sphere(r, 24).trim_by_plane((0, 0, 1), -low).to_mesh().vert_properties[:, :3]
    core = [np.asarray(q) for q in cs.offset(-r, JoinType.Miter).simplify(.01).to_polygons()]
    flat = np.vstack(core)
    pieces = []
    for tri in triangulate(core):      # swell each triangle of the shrunken outline by the rounding tool
        pts = [tool + (*flat[k], z) for k in tri for z in (z0 + low, z1 - r)]
        pieces.append(Manifold.hull_points(np.vstack(pts)))
    return union(pieces)


def cap_radius(w, h):
    """Radius of the sphere whose cap is w wide and h high."""
    return (w * w / 4 + h * h) / (2 * h)


def dimple_dirs():
    """Unit vectors of the dimples: rings around the neck axis, alternate rings staggered."""
    out = []
    for j in range(DIMPLE_RINGS + 1):
        t = pi * j / DIMPLE_RINGS
        m = max(1, round(pi * R * sin(t) / (pi * R / DIMPLE_RINGS)) * 2)
        for i in range(m):
            a = 2 * pi * (i + (j % 2) / 2) / m + radians(ROLL)
            out.append((cos(t), sin(t) * cos(a), sin(t) * sin(a)))
    return out


def teardrop(half, fillet=3.0, length=20.0):
    """Round head flowing into a stem of the given half width, as a 2D outline along -x."""
    c = CrossSection.circle(RO, 120).translate((-TAPER, 0)) + CrossSection.square((length, 2 * half)).translate((-length, -half))
    return c.offset(fillet, JoinType.Round, 2, 60).offset(-fillet, JoinType.Round, 2, 60)


def neck_sweep(back=True):
    """Cutter: everywhere the neck goes as it folds from straight ahead to straight up or down.
    back=False leaves the bed side closed behind the ball, with a little slack since it can't flex."""
    c, w = CHANNEL, CHANNEL + 10 * FLARE
    f = CrossSection([[(0, -c), (4.5, -c), (14.5, -w), (14.5, w), (4.5, c), (0, c)]])
    s = Manifold.revolve(f, 96).rotate((90, 0, 0)) ^ box(0, 20, -20, 20, -20, 20)
    cone = Manifold.cylinder(4, c, c, 48) + Manifold.cylinder(10, c, w, 48).translate((0, 0, 4))
    under = cone.rotate((180, 0, 0)) if back else Manifold.sphere(R + .25, 64) ^ box(-3.5, 3.5, -3.5, 3.5, -20, -4)
    return s + cone + under


def cup_end(stem, width=BONE_W, texture=TEXTURE, floor=None, slim=1.0, back=True):
    """Cup opening toward +x with a stem running back to x = -stem.
    floor: carry the jaws straight down to this z, for a part that is wider than the joint on the bed side;
    slim: how far that lower part is set in from the jaws; back=False hides the ball from the bed side."""
    # outside: round in every direction, flowing into the stem, flat only on the bed and the top
    half = teardrop(6.6) ^ CrossSection.square((60, 30)).translate((-30, 0))
    q = half.to_polygons()[0][:, ::-1]
    prof = CrossSection([q])
    prof = prof if prof.area() > 0 else CrossSection([q[::-1]])
    s = Manifold.revolve(prof, 96).rotate((0, 90, 0))
    s = s if s.bounding_box()[3] < 12 else s.rotate((0, 0, 180))
    s ^= Manifold.extrude(teardrop(width / 2), TOP - BED).translate((0, 0, BED))
    a, b = -SLOT_BACK - .3, -SLOT_BACK - 2.5
    long = rounded(rect(-80, 0, -width / 2, width / 2), BED, TOP)
    solid = (s ^ box(a, 50, -50, 50, -50, 50)) + hull(s ^ box(a, a + .01, -50, 50, -50, 50), long ^ box(b, b + .01, -50, 50, -50, 50))
    if -stem < b - .05:
        solid += rounded(rect(-stem, b + 5.5, -width / 2, width / 2), BED, TOP) ^ box(-90, b + .02, -50, 50, -50, 50)
    if floor is not None:
        solid += Manifold.extrude(teardrop(width / 2).offset(-slim), -3.6 - floor).translate((0, 0, floor)) ^ box(-stem, 50, -50, 50, -50, 50)
    # inside
    w, t = SLOT_W / 2, radians(MOUTH)
    slot = CrossSection.square((SLOT_BACK - w, SLOT_W)).translate((-(SLOT_BACK - w), -w)) + CrossSection.circle(w, 24).translate((-(SLOT_BACK - w), 0))
    solid -= Manifold.extrude(slot, 40).translate((0, 0, -20)) + Manifold.sphere(RC, 96) + neck_sweep(back)
    solid -= Manifold.cylinder(20, 0, 20 * tan(t), 96).rotate((0, 90, 0))     # mouth, square to the ball, so the lip keeps its full wall
    solid ^= box(-90, RC * cos(t) + .5, -50, 50, -50, 50)     # blunts only the outer corner of the tips; the lip sits behind it
    if texture:
        rb = cap_radius(BUMP_W, BUMP_H)
        c = (RC - BUMP_H + rb) / R
        solid += union(Manifold.sphere(rb, 20).translate((x * c, y * c, z * c)) for x, y, z in BUMPS)
    return solid


def ball_end(stem, width=BONE_W, roll=0.0, z1=TOP, texture=TEXTURE):
    """Ball at the origin with its neck along +x, widening to a stem that ends at x = stem."""
    ball = Manifold.sphere(R, 96)
    if texture:
        rd = cap_radius(DIMPLE_W, DIMPLE_H)
        c = R - DIMPLE_H + rd
        ball -= union(Manifold.sphere(rd, 24).translate((x * c, y * c, z * c)) for x, y, z in dimple_dirs() if x < .85).rotate((roll, 0, 0))
    n, f, k = NECK / 2, -BED, NECK_ROUND
    sq = CrossSection([rect(k - n, n - k, k - n, n - k)]).offset(k, JoinType.Round, 2, 24)
    neck = Manifold.extrude(sq, 10).rotate((0, 90, 0))
    side = [(6.6, -n), (6.6 + f - n, -f), (10, -f), (10, 0), (6.6, 0)]        # drops at 45 degrees to the bed
    neck += Manifold.extrude(CrossSection([side]), 2 * n).rotate((90, 0, 0)).translate((0, n, 0))
    body = ball + neck
    if stem > 9.3:
        body += rounded(rect(9.3, stem, -width / 2, width / 2), BED, z1)
    return body ^ box(-60, 200, -60, 60, BED, 60)


def write_stl(man, path):
    m = man.to_mesh()
    tri = m.vert_properties[:, :3][m.tri_verts]
    tri = tri - [0, 0, tri[..., 2].min()]
    rec = np.zeros(len(tri), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    rec["n"] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    rec["v"] = tri
    with open(path, "wb") as fh:
        fh.write(b"ball_joint".ljust(80, b" ") + np.uint32(len(tri)).tobytes() + rec.tobytes())


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    hole = Manifold.cylinder(40, HOLE / 2, HOLE / 2, 32).translate((0, 0, -20))
    b = ball_end(31) - hole.translate((25, 0, 0))
    c = cup_end(34) - hole.translate((-28, 0, 0))
    for name, man in (("ball", b), ("cup", c)):
        bb = man.bounding_box()
        print(name, "pieces", len(man.decompose()), "size", [round(bb[i + 3] - bb[i], 1) for i in range(3)], "volume", round(man.volume(), 1))
        write_stl(man, OUT / f"joint_{name}_r3.stl")

    if TEXTURE:
        # Click check: overlap (mm3) of the bumps alone with the ball, jaws spread to rest on it.
        # Near zero means the bumps are seated in dimples; peaks are the ridges between clicks.
        bumps = cup_end(34) - cup_end(34, texture=False)
        half = box(-20, 20, 0, 20, -20, 20)
        jaws = (bumps ^ half).translate((0, SQUEEZE, 0)) + (bumps ^ half.translate((0, -20, 0))).translate((0, -SQUEEZE, 0))
        for label, k, end in (("swing", (0, 1, 0), 90), ("side", (0, 0, 1), 25), ("twist", (1, 0, 0), 90)):
            print(label, [round((b.rotate([a * q for q in k]) ^ jaws).volume(), 3) for a in range(0, end + 1, 5)])
