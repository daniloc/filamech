"""Isolated upper arm prototypes. All input distances are printed mm."""
from functools import lru_cache
from manifold3d import CrossSection, Manifold
from armature import joint, skeleton as K
from armature.scale import S, real
from armature.solids import box


@lru_cache
def arm(extra=0., radius=joint.KEYHOLE*S):
    """Move the relief hole independently of the cup, ball, shaft and armor port."""
    stock = K.upper_arm()
    if extra == 0 and radius == joint.KEYHOLE*S:
        return stock
    if not 0 <= extra <= 1.5 or not 1.0 <= radius <= 1.5:
        raise ValueError("outside the upper arm test range")
    # Restore only the stock keyhole flanks from the same plain-slot jaw.
    # Keep the outside of the bone, grooves and port exactly as manufactured.
    slot = joint.SLOT_BACK
    r, w = real(radius), joint.SLOT_W / 2
    root = slot + real(extra) - r
    patch = box(-joint.KEYHOLE-.1, joint.KEYHOLE+.1, -slot-.1, -slot+2*joint.KEYHOLE+.1, -9, 9)
    body = stock + (patch ^ K.up(joint.cup_end(17, keyhole=0)))
    cut = CrossSection.square((2*w, root)).translate((-w, -root))
    cut += CrossSection.circle(r, 48).translate((0, -root))
    return body - Manifold.extrude(cut, 30).translate((0, 0, -15))


# A controlled two-factor screen. Keep the same ball and assembly direction.
TRIALS = {"A": (0., 58), "B": (.8, 58), "C": (0., 70), "D": (.8, 70)}


def trial(code, marked=True):
    """Keep the mid-plane lip angle. Open only the flanks along the neck channel."""
    from math import radians, tan
    extra, angle = TRIALS[code]
    body = arm(extra)
    if angle != joint.MOUTH:
        tool = Manifold.cylinder(16, 0, 16, 96)
        tool = tool.scale((tan(radians(joint.MOUTH)), tan(radians(angle)), 1))
        body -= tool.rotate((-90, 0, 0))
    # Identification dots on the solid stem between the port ring and elbow.
    if marked:
        count = list(TRIALS).index(code)
        for i in range(count):
            x = real((i-(count-1)/2)*1.6)
            body -= Manifold.cylinder(real(.65), real(.45), real(.45), 24).translate(
                (x, -24.7, joint.TOP-real(.4)))
    return body


def ball_handle():
    """One reference ball, printed in the same orientation as a shoulder on the chest."""
    return joint.ball_end(30)


def entry(solid, angles=(0, 5, 10), lateral_mm=0., mesh_mm=.13):
    """Lateral clearance deficit of each leading jaw vs an incoming smooth ball.

    The center travels toward the origin along a ray in YZ. Project each
    sampled surface point onto the ray to find closest approach. The result
    is a rigid translation proxy, not displacement of the real bending jaw.
    """
    import numpy as np
    # Clip away the seated half, stem and split root. Only score the mouth.
    vertices = (solid ^ box(-12,12,0,8,-10,10)).scale(S).refine_to_length(mesh_mm).to_mesh()
    x,y,z = vertices.vert_properties[:,:3].astype(float).T
    result = []
    for angle in angles:
        c,s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        distance = np.maximum(0., c*y-s*z)
        square = (joint.R*S)**2-(y-distance*c)**2-(z+distance*s)**2
        for sign in (-1,1):
            need = np.where((sign*x>0) & (square>0),
                            np.sqrt(np.maximum(square,0))-sign*(x-lateral_mm), -np.inf)
            j = np.argmax(need)
            result.append(dict(tilt_deg=angle, side=sign, offset_mm=lateral_mm,
                               deficit_mm=max(0.,float(need[j])), travel_mm=float(distance[j]),
                               point_mm=[float(q[j]) for q in (x,y,z)]))
    return result


def textured_entry(solid, tilt=0):
    """Bound one jaw's opening along a centered path with the real ball.

    Rotate the jaw into the travel frame. The projected silhouettes give an
    upper bound for the whole sweep (including positions beyond the seat).
    Then find an actual collision before seating, within .01 mm of that bound.
    """
    import numpy as np
    jaw = (solid ^ box(0, 12, 0, 8, -10, 10)).scale(S).rotate((tilt, 0, 0))
    ball = ball_handle().rotate((0, 0, 90)).scale(S)
    # The handle beyond the head never reaches the jaw.
    assert jaw.bounding_box()[4] < joint.R*S
    head = ball ^ box(-5, 5, -5, joint.R*S, -5, 5)
    a = jaw.rotate((90, 0, 0)).project()
    b = head.rotate((90, 0, 0)).project()
    lo, hi = 0., 2.
    assert (a.translate((hi, 0)) ^ b).is_empty()
    for _ in range(13):
        x = (lo+hi)/2
        if (a.translate((x, 0)) ^ b).is_empty():
            hi = x
        else:
            lo = x
    lower = hi - .01
    shifted = jaw.translate((lower, 0, 0))
    for y in np.arange(0., 4.01, .05):
        if (shifted ^ ball.translate((0, y, 0))).volume() > 1e-8:
            return dict(tilt_deg=tilt, lower_mm=lower, upper_mm=hi, contact_at_mm=float(y))
    raise ValueError("Could not confirm the projected opening along the entry path")
