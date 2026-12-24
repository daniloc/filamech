"""Printable service-hatch edition of the broad Maintenance study."""
from dataclasses import replace

from armature import shells, reach, skeleton as K
from armature.sets import sleek
from armature.solids import box, both
from studies.maintenance import detail, plate


def reinforce(front):
    # The study's rectangular shoulder pocket ends just 0.33 mm from the
    # outside. Follow the yoke up to the neck opening, protecting the full
    # arm sweep. Keep the deeper relief at the ribs and both plug seats.
    cheek = box(K.CHEST_W/2 + shells.YOKE_AIR, 17.9, 23, 38.35, -.6, 5.45)
    stem = box(0, 16.9, K.SHOULDER_Y-4.3, K.SHOULDER_Y+4.3, -60, 4.3)
    sweep = reach.shoulder_socket(K.CHEST_W/2 + K.NECK_STEM, K.SHOULDER_Y)
    relief = box(0, 30, K.SHOULDER_Y-3.1, K.SHOULDER_Y+3.1, -60, 3)
    return replace(front, solid=front.solid + both(cheek - stem - sweep - relief))


def service():
    original = {}
    detail.mold(1, wide=True, unposed=original)
    for hand, armor in plate.sets():
        shape = original[1 if hand == 'left' else -1]
        pad = shells.pad(shape['pad'])
        sleeve = shells.sleeve(shape['gauntlet'] - sleek._elbow_opening())
        worn = dict(armor.worn)
        worn['upper_arm'] = [replace(worn['upper_arm'][0], solid=pad.solid, supports=pad.supports)]
        worn['forearm'] = [replace(worn['forearm'][0], solid=sleeve)]
        worn['chest'] = [reinforce(worn['chest'][0])]
        yield hand, replace(armor, worn=worn, key='maintenance', label='Maintenance')
