"""The insides of the armor: joint clearances, plugs and snap-off supports, for any outside shape.

A set draws a solid skin and passes it here. What comes back fits the skeleton, clears the joints and prints
without slicer supports. Pairs come back as Shell(solid, supports) for front and back.

Frames: x to the figure's left, y up, z forward. Torso: y = 0 at the waist joint. Hips: between the hip balls.
Thigh: the hip ball. Shin: the knee ball. Sleeve: the elbow ball. Pad: the shoulder ball, in the arm bone's own frame.
"""
from typing import NamedTuple

import numpy as np
from manifold3d import CrossSection, Manifold

from .joint import BED, BONE_W, RO, TOP, cup_end
from .plugs import FLAT, PLUG_R, WEB, brim, plug
from .reach import elbow_bowl, elbow_sweep, hip_sweep, shoulder_socket, swept
from .skeleton import (ARM_PORTS, CHEST_PORTS, CHEST_W, FOREARM, HEAD_BED, HIP_X, LEG, LEG_PORTS, NECK_STEM, 
                       SHOULDER_Y, WAIST_HALF, WEDGE_Y1, CHEST_Y1, chest_space, pelvis_outline)
from .skeleton import thigh as thigh_bone
from .scale import real
from .solids import BEVEL, both, box, chamfered, ex, hull, loft, mirrored, rod, union

GAP = .15                       # each leg shell stops this far from its seam
PLUG_FIT = .12                  # gap round a pressed-in trim piece
TIP_GAP = 1.2                   # between two plugs that have to share a port
MID = (BED + TOP) / 2           # middle of a bone's thickness
TORSO_TOP = 42.4                # torso shells are cut flat here, which is the face they print on
TORSO_SEAM = (-.6, -1.0)        # where the torso's front stops and its back starts
TORSO_AIR = real(.25)           # fitting clearance under the rib covers
BACK_GAP = real(.4)             # more room around the printed chest, including the bed face
YOKE_AIR = real(.2)             # but only this beside the shoulders
HIPS_TOP = 10.5
# Keep the outline origins stable for saved designs. Trim the final hems
# to the nearest peg flat, leaving the port and editor stations untouched.
THIGH_LOW, PAD_LOW = -31.0, -21.6
THIGH_BED = LEG_PORTS[1][1] - FLAT
PAD_BED = ARM_PORTS[0][1] - FLAT
JAW_ROOM, JAW_TOP = 9.6, 11.2   # inside a head the neck jaws need this half width free, up to this far above the ball


class Shell(NamedTuple):
    solid: Manifold
    supports: Manifold          # webs and brims that snap off; they belong in the STL but not in the picture


def rod_y(r, y0, y1, n=64):
    return Manifold.cylinder(y1 - y0, r, r, n).rotate((-90, 0, 0)).translate((0, y0, 0))


LIP, LIP_AIR, LIP_OVER, LIP_ROOT = real(.6), real(.15), real(1.6), real(1.2)   # the lip that hides a seam: thickness, air under it, how far it laps, how much of it is fused on


def _wider(m, d):
    return m + m.translate((d, 0, 0)) + m.translate((-d, 0, 0))


def lip(skin, shell, seam):
    """A raised lip along the sides of the front shell that laps over the edge of the back one, so the seam reads as
    one plate over another and not as a gap. skin: the set's solid shape; shell: the same, hollowed, before it is split.
    The walls are too thin to halve, so the lip stands proud. It keeps clear of the back shell all the way on."""
    z0, z1, edge = seam - LIP_OVER, seam + GAP + LIP_ROOT, seam + GAP
    slab = lambda a, b: box(-90, 90, -90, 90, a, b)
    def passing(d):      # the skin grown by d, everywhere it is while the back shell slides out of the lip
        m = _wider(skin, d) ^ slab(-90, edge)
        return union(m.translate((0, 0, -k * LIP_OVER / 4)) for k in range(5))
    near = _wider(shell, LIP_AIR + LIP + real(.4))                      # only where there is a wall to cover
    over = ((passing(LIP_AIR + LIP) - passing(LIP_AIR)) ^ slab(z0, edge)) ^ near
    root = (_wider(shell, LIP_AIR + LIP) - (skin.translate((.3, 0, 0)) ^ skin.translate((-.3, 0, 0)))) ^ slab(seam, z1)
    return over + root


def split(solid, seam):
    return solid ^ box(-60, 60, -90, 60, seam + GAP, 60), solid ^ box(-60, 60, -90, 60, -60, seam - GAP)


def _torso_lap():
    """A common tapered rail and rebate for independently shaped front and rear plates.

    Follow the ribs up to the arm sweep. Start inside the chest wall, then
    grow the overlap on a ramp as the upside-down print approaches the waist.
    """
    edge, back = TORSO_SEAM
    tip = back - LIP_OVER
    # The shoulder socket takes over at the upper end of the rail.
    flank = [(11.45, 1.2), (16.95, 18.2), (16.95, 23.0)]
    def strip(inner, outer, z0, z1):
        outline = [(x+outer, y) for x, y in flank] + [(x+inner, y) for x, y in reversed(flank)]
        return ex(outline, z0, z1)
    root = strip(-1.65, LIP, edge, edge+LIP_ROOT)
    lap = strip(0, LIP, tip, edge)
    ramp = ex([(0, tip), (16, tip), (23, edge+LIP_ROOT), (0, edge+LIP_ROOT)], -40, 40)
    ramp = ramp.transform(np.array([[0,0,1,0], [1,0,0,0], [0,1,0,0]], float))
    # The recess runs past the free edge of the lip and leaves 0.25 mm of air.
    recess = strip(-TORSO_AIR, 6, tip-TORSO_AIR, back+.1)
    return both((root + lap) ^ ramp), both(recess ^ ramp.translate((0, .6, -TORSO_AIR)))


TORSO_ROOT = TOP + .35, BED - .3        # where the torso's plugs leave the front and back shells
TORSO_REACH = real(5.9)                 # how far they go into the chest


def torso_plugs(front):
    """(plugs, webs) of one torso shell. The front takes the two outer ports and the back the middle one, so each
    can go almost right through. Longer prongs push in with less force than three short ones, and don't strain."""
    root, tip = (TORSO_ROOT[0], TOP - TORSO_REACH) if front else (TORSO_ROOT[1], BED + TORSO_REACH)
    pegs, webs = Manifold(), Manifold()
    for x, y in CHEST_PORTS:
        if bool(x) != front:
            continue
        # The webs run toward the flat top, which is the bed. Above the outer pair they meet the shell's own roof.
        roof = CHEST_Y1 + .35 - (abs(x) + .5 - 6) * .4 if front else None
        peg, web = plug(x, y, root, tip, -1, roof, rib_start=real(3.7))
        if front:       # the web's far end hangs past that roof: carry it to the bed, with a one-layer foot
            end = tip + real(.3)
            web += box(x - WEB / 2, x + WEB / 2, roof, TORSO_TOP, end, end + real(1))
            web += box(x - real(1), x + real(1), TORSO_TOP - real(.2), TORSO_TOP, end - real(.5), TORSO_SEAM[0] + real(.2))
        pegs, webs = pegs + peg, webs + web
    return pegs, webs


def torso(front, back):
    """Two outer plugs hold the front and one in the middle holds the back. The back gets a more forgiving pocket."""
    g = .35
    stem_half = 3.1
    def bones(z0, z1, neck0, neck1):
        # Open toward the side each shell slides in from.
        shoulder = box(-17.4, 17.4, SHOULDER_Y-5.35, SHOULDER_Y+5.35, z0, z1)
        stem = box(-30, 30, SHOULDER_Y-stem_half, SHOULDER_Y+stem_half, neck0, neck1)
        return shoulder + stem + box(-5.4, 5.4, 34, 60, z0, z1)
    arms = both(shoulder_socket(CHEST_W / 2 + NECK_STEM, SHOULDER_Y))
    keep = box(-60, 60, 0, TORSO_TOP, -60, 60)
    rail, recess = _torso_lap()
    # The square ends of the shoulder and yoke pockets can pinch the
    # front wall down to nothing. Clip both at 45° across the rounded
    # bone corner. Leave the neck opening and arm sweep at full size.
    corner = CHEST_W / 2 + SHOULDER_Y + BONE_W / 2
    start = SHOULDER_Y + stem_half
    bevel = ex([(corner-start, start), (corner-TORSO_TOP, TORSO_TOP),
                (30, TORSO_TOP), (30, start)], -60, 60)
    pocket = (chest_space() + bones(-60, TOP + g, -60, 3.0)) - both(bevel)
    f = ((front + rail) ^ keep) - pocket - arms
    rear = BED - BACK_GAP
    # The rounded wedge projects beyond its nominal sloping sides. Start
    # the straight shoulder a little earlier to clear that extra width.
    allowance = real(.17)
    slope = (CHEST_W / 2 - WAIST_HALF) / WEDGE_Y1
    sil = mirrored([(WAIST_HALF+allowance, -5), (WAIST_HALF+allowance, 0),
                    (CHEST_W / 2, WEDGE_Y1 - allowance/slope),
                    (CHEST_W / 2, SHOULDER_Y + 5), (6, CHEST_Y1)])
    # Beside the shoulders the wall is pinched between the bone and the swing of a padded arm. The plugs
    # locate the shell to 0.14, so less air is enough there; with the full gap the wall is under one line wide.
    beside = CHEST_W / 2 + YOKE_AIR
    k = (back ^ keep) - (ex(sil, rear, 60, BACK_GAP) ^ box(-beside, beside, -90, 90, -90, 90)) - bones(BED-.3, 60, BED-.3, 60) - arms - recess
    # Keep small seating pads at the ports. Moving the peg roots back
    # would also lengthen their interference ribs and tighten the fit.
    k += union(rod(3.5, (x, y, rear-.1), "z", BED-.3-rear+.1) for x, y in CHEST_PORTS)
    (pf, wf), (pk, wk) = torso_plugs(True), torso_plugs(False)
    return Shell(f + pf, wf), Shell(k + pk, wk)


# Front-panel service pocket for the short end of a 2 mm hex key.
# The uncut back seam is the fulcrum. Leave a stop against the bone.
PRY_SPAN, PRY_OPENING, PRY_STOP = real(3.2), real(2.6), real(.9)
PRY_BEVEL, PRY_RUN = real(.55), LIP + LIP_AIR + real(.45)


def leg_release(front, *, thigh):
    """Interrupt the overlap only at the upper peg. Close the pocket at 45°
    in print order, including the cantilevered tail of the seam cover.
    Thighs are handed. Either side of an interchangeable shin can face out.
    """
    seam, up = (0, 1) if thigh else (MID, -1)
    wall = TOP + .3 if thigh else 5.3
    start = wall + PRY_STOP
    y = LEG_PORTS[0][1]
    half, seat = PRY_SPAN/2, PRY_OPENING-GAP
    tail = -LIP_OVER-real(.1)
    bevel = PRY_BEVEL
    # In the (print height, forward) plane, give the cover a little
    # extra run so its proud root can also grow outward at 45 degrees.
    root = GAP + LIP_ROOT
    run = PRY_RUN
    def pocket(roof):
        yz = [(-half-bevel, tail), (-half-bevel, seat-bevel), (-half, seat),
              (half, seat), *roof]
        return ex(yz, start, 40).transform(np.array(
            [[0, 0, 1, 0], [up, 0, 0, y], [0, 1, 0, seam]], float))

    normal = pocket([(half+seat-tail, tail)])
    extended = pocket([(half+seat-root, root), (half+seat-root+run, root),
                       (half+seat-tail+run, tail)])
    # Limit the cut at the root with a plane sloping out from the skin.
    # Behind the root, let the full strip grow back toward the rear.
    for side in ((1,) if thigh else (1, -1)):
        h = y + up*(half+seat-root)
        z = seam + root + real(.01)
        edge = front.ray_cast((side*40, h, z), (0, h, z))[0].position[0]
        x0 = abs(edge) - real(.3)
        plane = (1, -up, -1)
        ramp = extended.trim_by_plane(plane, (x0-up*h-seam-root) / np.linalg.norm(plane))
        cut = normal + ramp + (extended ^ box(0, 40, -60, 0, -20, seam+GAP))
        front -= cut if side == 1 else cut.mirror((1, 0, 0))
    return front


def thigh(m):
    """Front and back of the left thigh, drawn facing front. They stand on their lower ends to print."""
    # room inside: the bone, and the cup with its jaws opening front to back
    m = m.trim_by_plane((0, 1, 0), THIGH_BED)
    skin = m
    bowl = Manifold.extrude(CrossSection([[(-5.3, -11.6), (5.3, -11.6), (9.4, -7.5), (9.4, 30), (-9.4, 30), (-9.4, -7.5)]]), 60 + TOP + .4)     # (z, y) outline
    cuts = box(BED - .3, TOP + .3, -60, 0, -5.3, 5.3) + bowl.rotate((0, 90, 0)).mirror((0, 0, 1)).translate((-60, 0, 0)) + hip_sweep()
    m -= cuts
    f, b = split(m, 0)
    f += lip(skin, m, 0) - cuts
    f = leg_release(f, thigh=True)
    pf, wf = plug(MID, LEG_PORTS[0][1], 5.3, -4.8, 1, bed=THIGH_BED)
    pb, wb = plug(MID, LEG_PORTS[1][1], -5.3, 4.8, 1, bed=THIGH_BED)
    # Only brim the shell. Leave both prongs and the slot clear to the tip.
    w = PLUG_R + real(.5)
    notch = box(MID-w, MID+w, THIGH_BED-1, THIGH_BED+1, -5.3-.1, 10)
    return Shell(f + pf, wf + brim(f, 1)), Shell(b + pb, wb + (brim(b, 1) - notch))


def _shin_edge(skin):
    """Both sides seen straight on, with any rapid inward taper filled in.

    The overhanging strip has to print by itself behind the shin. Even where
    the body can narrow abruptly, neither edge of the strip may move faster
    than one layer per layer. Keep the actual bulges and fill only the dips.
    """
    outline = np.vstack(skin.project().to_polygons())
    edges = []
    for side in (-1, 1):
        x, y = outline[outline[:, 0]*side > 0].T
        heights, index = np.unique(y, return_inverse=True)
        radius = np.zeros(len(heights))
        np.maximum.at(radius, index, side*x)
        run = .94*heights
        radius = np.maximum.accumulate(radius+run)-run
        radius = np.maximum.accumulate((radius-run)[::-1])[::-1]+run
        edges.append(np.column_stack((side*radius, heights))[::side])
    return CrossSection([np.vstack(edges)])


def tuck_calf(skin, calf):
    """Bevel an independently flared calf where it enters the shin lip."""
    contour = _shin_edge(skin)
    # Leave clearance behind the overlap, then open out toward the full
    # flare. Shear each side separately so the slope along y stays intact.
    end = MID-LIP_OVER-LIP_AIR
    for side in (-1, 1):
        outside = CrossSection.square((40, 90)).translate((0 if side > 0 else -40, -70)) - contour
        straight = Manifold.extrude(outside, -end).translate((0, 0, end))
        bevel = Manifold.extrude(outside, 20).transform(np.array(
            [[1, 0, side*2, 0], [0, 1, 0, 0], [0, 0, -1, end]], float))
        calf -= straight + bevel
    return calf


def shin(m):
    """Front and back of a shin, shrouding the knee and the ankle. They stand upside down to print."""
    length = LEG
    # A straight pull all the way down both sides. Fuse the root before
    # cutting the joint space so the moving knee and ankle stay clear.
    edge = _shin_edge(m)
    wider = lambda d: edge.translate((d, 0)) + edge.translate((-d, 0))
    outside = wider(LIP_AIR+LIP)
    m += Manifold.extrude(outside, LIP_ROOT).translate((0, 0, MID+GAP))
    cover = Manifold.extrude(outside - wider(LIP_AIR), LIP_OVER+GAP).translate((0, 0, MID-LIP_OVER))
    # The rear knee rim stands on two narrow prongs. Give each a full
    # bearing face for the first 2 mm, then blend into the calf. Keep it
    # behind the sliding lip and cut the entire joint sweep through it.
    m += loft((3, -11.4, 11.4, -13.4, -3.8, 2),
              (0, -11.4, 11.4, -13.4, -3.8, 2),
              (-6, -9, 9, -10, -4, 2))
    m -= box(-5.3, 5.3, -60, 0, BED - .3, TOP + .3) + rod_y(9.6, -5, 40) + Manifold.cylinder(4.4, 5.2, 9.6, 64).rotate((-90, 0, 0)).translate((0, -9.4, 0)) + elbow_sweep().mirror((0, 0, 1))
    m -= Manifold.sphere(11.2, 64).translate((0, -length, 0)) + rod_y(10.9, -length - 20, -length)
    # behind the kneecap the wall runs on to the foot of the front plug's web, sloped so it prints
    m += Manifold.hull_points(np.array([(x, y, z) for x in (-2.4, 2.4) for y, z in ((-9.6, TOP + .3), (-5.2, TOP + .3), (-.8, 9.7), (-.8, 10.4), (-9.6, 10.4))], float))
    f, b = split(m, MID)
    f += cover
    # the rims taper to points round the knee's opening; cut them back to where there is enough to stand on
    f, b = f ^ box(-60, 60, -90, 5.2, -60, 60), b ^ box(-60, 60, -90, 3, -60, 60)
    f = leg_release(f, thigh=False)
    (pf, wf), (pb, wb) = plug(0, LEG_PORTS[0][1], TOP + .3, BED + .2, -1), plug(0, LEG_PORTS[1][1], BED - .3, TOP - .2, -1)
    return Shell(f + pf, wf + brim(f, -1)), Shell(b + pb, wb + brim(b, -1))


def _hip_waist(m):
    """Both halves print waist down. Grow their flanks out from the bed face."""
    # The thigh sweep and waist pocket leave two fine tips on each half.
    # They used to start in mid-air, several layers before meeting the shell.
    # First let the sides widen, then let them turn in towards the seam.
    # Even at a corner the two runs together stay below 1 mm per mm of rise.
    slope = .7
    half = real(3.8)
    flare = HIPS_TOP - real(1.4)
    bottom = -30
    sides = ex(mirrored([(half + slope*(flare-bottom), bottom),
                         (half, flare), (half, HIPS_TOP+1)]), -40, 40)
    wrap = HIPS_TOP - real(2.35)
    back, front = BED - .3, TOP + .3
    # Draw the opening in (height, depth) and extrude it across the waist.
    opening = ex([(HIPS_TOP+1, back), (wrap, back),
                  (wrap - (front-MID)/slope, MID),
                  (wrap, front), (HIPS_TOP+1, front)], -40, 40).rotate((90, 0, 90))
    return (m ^ sides) - opening


def hips(m, thigh_armor):
    """Front and back of the hips. thigh_armor is everything worn on the left thigh; its whole range is kept clear."""
    leg = thigh_bone().rotate((0, 90, 0))
    room = swept(thigh_armor, range(0, 91, 5)) + swept(leg, range(0, 91, 5))
    m -= ex(pelvis_outline(), BED - .3, TOP + .3, .3)
    m -= box(-6.6, 6.6, -5.35, 5.35, BED - .3, TOP + .3) + box(-30, 30, -3.1, 3.1, BED - .3, 3)                            # hip stems and necks
    s = room.translate((HIP_X, 0, 0))
    m -= s + s.mirror((1, 0, 0))
    m -= Manifold.hull_points(np.array([(x, y, z) for x in (-6.6, 6.6) for y, z in ((-5.2, TOP + .3), (-5.2, BED - .3), (-10.6, MID))], float))       # 45 degree ceiling under the hips
    f, b = split(_hip_waist(m), MID)
    (pf, wf), (pb, wb) = plug(0, 0, TOP + .3, MID + TIP_GAP / 2, -1), plug(0, 0, BED - .3, MID - TIP_GAP / 2, -1)
    return Shell(f + pf, wf), Shell(b + pb, wb)


def sleeve(m):
    """Forearm armor: slides up from the wrist before the hand goes in, and shrouds the elbow. Prints on its wrist end."""
    end = -FOREARM + .3
    # Follow the bone's bed bevel at the four grip corners. The same
    # clearance on the flats now leaves two lines under a narrow facet.
    grip = chamfered(-6.7, 6.7, -5.5, 5.5, 0, 60, BEVEL).rotate((90, 0, 0))
    m = m - (elbow_bowl(-9) + grip)
    # Two bands of four rounded ridges steady the cuff without dragging
    # over the whole bone. Ramp both ends for insertion and for printing.
    def ridge(side, y, z):
        x = side * (6.7 + real(.072))
        radius = real(.4)
        def section(at, shift):
            return rod(radius, (x+side*shift, at, z), "y", real(.1), 20)
        return hull(section(y, radius), section(y+radius, 0),
                    section(y+real(1.9), 0), section(y+real(2.3), radius))
    return m + union(ridge(k, end+real(start), z) for k in (-1, 1)
                     for z in (-2.5, 2.5) for start in (1.5, 7.0))


def pad_room():
    """Cutter for a shoulder pad that slides on from outside: the arm bone, and its cup with the jaws open."""
    slot = lambda y0, y1, half: box(-half, half, y0, y1, -60, TOP + .2)
    # Sweep the side walls back to the face before the cup opening
    # divides the crown into a cap and two fragile pointed tips.
    crown = ex([(4.5, -3), (-TOP-.2, 1), (-TOP-.2, 30), (60, 30), (60, -3)],
               -40, 40).rotate((0, 90, 0))
    return slot(-60, 60, BONE_W / 2 + .3) + slot(-12, 30, RO + .5) + crown


def pad(m):
    """Shoulder pad with a full-depth plug. Stands on its lower end to print."""
    y, root = ARM_PORTS[0][1], TOP + .2
    m = m.trim_by_plane((0, 1, 0), PAD_BED)
    p, web = plug(0, y, root, -4.6, 1, bed=PAD_BED, rib_start=real(3.7))
    # Set the wall back locally to give the plug a flared foot. Its narrow
    # end stops before the port. Keep the underside flat beside the web.
    depth = real(.5)
    seat = ex([(-root-depth, PAD_LOW-1), (-root, PAD_LOW-1), (-root, y+4+depth),
               (-root-depth, y+4)], -4, 4).rotate((0, 90, 0))
    foot = Manifold.cylinder(depth+.1, PLUG_R, PLUG_R+depth+.1, 40).translate((0, y, root))
    foot ^= box(-5, 5, y-FLAT, 0, 0, 10)
    return Shell(m - pad_room() - seat + foot + p, web)


def neck_socket():
    """Neck cup opening down, ball at the origin. A nape plate, split down the middle, rides on the two
    jaws: it hides the ball from behind and opens with them. It stops the head tipping back past about 30 degrees."""
    c = cup_end(17, floor=HEAD_BED, slim=2.0, back=False).rotate((0, 0, -90))
    for k in (1, -1):
        edge = lambda y, z: [(k * x, yy, z) for x, yy in ((.5, y), (6, y), (7.5, y + 1.6), (7.5, 3.4), (6.5, 4.5), (.5, 4.5))]
        c += Manifold.hull_points(np.array(edge(-5.6, HEAD_BED) + edge(-3.4, -6.4), float))
    return c
