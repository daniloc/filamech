"""Hand-length solid wrist lock for upright, face-down tool prints."""
from manifold3d import Manifold

from armature import fit, rings, skeleton
from armature.scale import real, S
from armature.solids import hull, rod, union
from ..scripts.checks import require


def _grip_ribs():
    """Four narrow crush ribs in the straight bore beyond the lock pockets."""
    radius = real(.4)
    x = skeleton.SHAFT_D/2 + skeleton.SHAFT_FIT + real(.05) - radius
    # Taper both ends, so the pilot leads on insertion and the first
    # printed layer of each rib grows out of the shaft at less than 45°.
    rib = hull(rod(radius, (x, real(4.6), 0), 'y', real(4.2), 20),
               rod(radius, (x-real(.3), real(4.2), 0), 'y', real(5), 20))
    return union(rib.rotate((0, a, 0)) for a in range(0, 360, 90)).translate((0, rings.WRIST, 0))


def _pilot():
    """Extend the solid bayonet to hand depth. Split fingers need a flat print."""
    r, length = skeleton.SHAFT_D/2, skeleton.SHAFT_LEN
    shoulder = length - real(.6)
    start = skeleton.LOCK_Y1
    stem = rod(r, (0, start, 0), 'y', shoulder-start, 48)
    tip = Manifold.cylinder(length-shoulder, r, r-real(.6), 48).rotate((-90, 0, 0))
    return (stem + tip.translate((0, shoulder, 0))).translate((0, rings.WRIST, 0))


def attach(body):
    """Keep the standard lug positions while guiding the cap deeper in the bore."""
    return rings.twist_muzzle(body) + _pilot() + _grip_ribs()


def check(cap, core):
    # Measure the intended crush separately so it cannot mask a missing
    # lug or require relaxing the insertion and quarter-turn limits.
    ribs = _grip_ribs()
    grip = cap ^ ribs

    def interference(out):
        return fit.overlap(grip.translate((0, -real(out), 0)), core) * S**3

    require(.12 < interference(0) < .24 and
            max(interference(out) for out in range(1, 11)) < .26,
            'Check tool shaft grip')
    lock = cap - ribs

    def bite(angle, offset=0):
        turned = lock.translate((0, -rings.WRIST, 0)).rotate((0, angle, 0))
        return fit.overlap(turned.translate((0, rings.WRIST-offset, 0)), core)

    way = min((1, -1), key=lambda sign: bite(sign*45))
    require(bite(90*way, 6) < .01 and bite(90*way) < .01 and
            max(bite(way*a) for a in range(30, 91, 15)) < .05,
            'Blocked cap insertion')
    require(bite(0) < .5 and bite(0, 1) > .5 and bite(-way*20) > .3, 'Wrist lock failed')
