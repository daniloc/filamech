"""Removable first-layer anchors for flat skeleton STLs on textured PEI.

Coordinates are in printed mm. Only the slice copy changes. The ball's
own little patch otherwise prints alone until the neck grows across.
"""

from . import skeleton as K
from .scale import S
from .solids import box, prism, rod, union


def anchors(name):
    """Ball center and heading toward its parent, in bed coordinates."""
    if name in ('thigh', 'shin', 'upper_arm'):
        length = K.UPPER_ARM if name == 'upper_arm' else K.LEG
        return [(0, -length*S, 90)]
    if name == 'pelvis':
        return [(-K.HIP_X*S, 0, 0), (K.HIP_X*S, 0, 180)]
    if name == 'chest':
        x = (K.CHEST_W/2 + K.NECK_STEM)*S
        return [(-x, K.SHOULDER_Y*S, 0), (x, K.SHOULDER_Y*S, 180),
                (0, K.NECK_Y*S, -90)]
    return []


def _tie(height):
    """The strap runs along +X toward the bone. Pull the grip toward +Y."""
    strip = box(0, 7.2, -1, 1, 0, height)
    tab = rod(1.65, (4.15, 2, 0), 'z', height)
    # Draw the rising tab in YZ. Its foot sits inside the original round
    # pad. A 45° underside gives a nail room under the free end.
    rise = 1.6
    profile = [(1.55, 0), (3, 0), (3 + rise, rise), (1.55 + rise, rise)]
    grip = prism(profile, 3.25, 4.85).rotate((90, 0, 90))
    return strip + tab + grip.translate((0, 0, height))


def attach(name, mesh, height=.2):
    poses = anchors(name)
    if not poses:
        return mesh
    z = mesh.bounding_box()[2]
    tie = _tie(height)
    tied = mesh + union(tie.rotate((0, 0, angle)).translate((x, y, z))
                        for x, y, angle in poses)
    # A large parent can pass the global area rule with a detached ball.
    # Require one continuous island at the first layer's slice center.
    if len(tied.slice(z+height/2).decompose()) != 1:
        raise ValueError(f'{name}: first-layer ball tie did not reach the body')
    return tied
