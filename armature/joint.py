"""The snap-fit ball and cup (rev 3) that every posable joint uses.

Both print flat, so the cup's two jaws bend along their layers, not across them.
Joint frame: ball centre at the origin, the cup opens toward +x and the neck leaves along +x, z is up off the bed.
"""
from math import cos, pi, radians, sin, tan

from manifold3d import CrossSection, JoinType, Manifold

from .scale import S, real
from .solids import box, hull, rect, rounded, union

BALL_D = 12.0
SQUEEZE = real(0.30)  # cup is this much smaller than the ball, per side. More = stiffer joint.
MOUTH = 58            # the cup wraps the ball to this angle from the neck. Less = harder to pop out, less tilt.
JAW, TAPER = 1.8, 0.5 # shell wall at the sides; the outside sits this far back, so the tips are thinner
SLOT_W, SLOT_BACK = 2.5, 11.0   # slot that lets the jaws spread. Longer = easier to snap on.
NECK, NECK_ROUND = 5.0, 1.0
CHANNEL, FLARE = 3.2, 0.25      # half width of the opening the neck folds into, and how fast it widens
BED, TOP = -5.3, 4.8            # underside and top face of every joint and bone
BONE_W = 10.0

# --- click texture. Set TEXTURE = False for a smooth joint.
TEXTURE = True
DIMPLE_RINGS = round(pi * BALL_D / 2 * S / 2.1)      # rings of dimples from pole to pole, about 2.1 mm apart: a smaller ball carries fewer
DIMPLE_W, DIMPLE_H = real(1.8), real(0.42)
BUMP_W, BUMP_H = real(1.2), real(0.36)   # shallower than the dimple, so a seated joint grips like a smooth one
ROLL = 0.0            # turns the dimple pattern about the neck
# Two bumps per jaw, as (x, y, z) on the ball's surface, in the thick middle of the jaw.
# Each sits over a dimple of the middle ring when the joint is straight.
BUMPS = [(0, s * BALL_D / 2 * cos(radians(15)), t * BALL_D / 2 * sin(radians(15))) for s in (1, -1) for t in (1, -1)]

R, RC = BALL_D / 2, BALL_D / 2 - SQUEEZE
RO = R + JAW


def cap_radius(w, h):
    """Radius of the sphere whose cap is w wide and h high."""
    return (w * w / 4 + h * h) / (2 * h)


def dimple_dirs(rings=DIMPLE_RINGS, roll=ROLL):
    """Unit vectors of the dimples: rings around the neck axis, alternate rings staggered."""
    out = []
    for j in range(rings + 1):
        t = pi * j / rings
        m = max(1, round(sin(t) * rings) * 2)
        for i in range(m):
            a = 2 * pi * (i + (j % 2) / 2) / m + radians(roll)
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


def coupons():
    """The joint on two short handles, for testing a printer or filament: (ball, cup)."""
    hole = Manifold.cylinder(40, 1.65, 1.65, 32).translate((0, 0, -20))
    return ball_end(31) - hole.translate((25, 0, 0)), cup_end(34) - hole.translate((-28, 0, 0))



def grip_cups():
    """Two stiffer cups for the same ball, to find more grip: {marks on the handle: cup}.
    One groove: thicker jaws. Two grooves: thicker jaws and bigger bumps, for more click."""
    global JAW, RO, BUMP_H, BUMP_W
    keep, out = (JAW, RO, BUMP_H, BUMP_W), {}
    try:
        for marks, jaw, bump, wide in ((1, real(1.47), BUMP_H, BUMP_W), (2, real(1.47), real(.40), real(1.5))):
            JAW, RO, BUMP_H, BUMP_W = jaw, R + jaw, bump, wide
            cup = cup_end(34)
            out[marks] = cup - union(box(-30 + 3 * i, -28.8 + 3 * i, -9, 9, TOP - real(.6), 9) for i in range(marks))
    finally:
        JAW, RO, BUMP_H, BUMP_W = keep
    return out
