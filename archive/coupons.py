"""Test coupons for the armature joints.

Generates three printable coupons, one per joint type:

  hinge  toothed ring + sprung pawl, with a push pin that makes the click
         firmer (seat near the pawl root) or locks it (seat behind the nub)
  ball   ball in an open socket, held and snugged by a printed set screw
         pushing a keyed, cupped pad
  plug   split peg with a click ridge (the elbow plug) and a block with
         three plain holes at different clearances

Run:  .venv/bin/python coupons.py            # writes out/*.step and out/*.stl
      .venv/bin/python coupons.py --preview  # also writes out/preview.html

Every part is exported in the orientation it should be printed in.
All dimensions are millimetres. Change numbers in `Params`, not in the code.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from math import cos, degrees, radians, sin, sqrt
from pathlib import Path

from bd_warehouse.thread import IsoThread
from build123d import (
    Align,
    Axis,
    Box,
    Circle,
    Compound,
    Cone,
    Cylinder,
    Plane,
    Polygon,
    Pos,
    Rectangle,
    Rot,
    Sphere,
    export_step,
    export_stl,
    extrude,
    revolve,
)

C, MIN, MAX = Align.CENTER, Align.MIN, Align.MAX
OUT = Path(__file__).parent / "out"


@dataclass
class Params:
    # --- fits (radial, per side). These are the numbers the coupons exist to check.
    slide: float = 0.20  # parts that must move freely against each other
    press: float = 0.05  # parts pushed together by hand and expected to stay

    # --- toothed hinge
    ring_d: float = 22.0  # toothed ring, tip to tip
    teeth: int = 24  # 24 teeth = 15 degree steps
    tooth_depth: float = 1.2
    ring_h: float = 6.0  # thickness of ring and pawl housing
    beam_t: float = 1.6  # pawl arm thickness (the spring)
    beam_span: float = 100.0  # degrees of arc the pawl arm covers
    slot_w: float = 1.8  # gap behind the arm; must exceed tooth_depth
    slit_w: float = 1.0  # cut that frees the end of the arm
    wall: float = 2.4  # housing wall outside the slot
    nub_fit: float = 0.34  # nub half-width as a fraction of one tooth step
    pin_d: float = 3.0  # firm/lock push pin
    pin_head_d: float = 4.4
    seat_bite: float = 0.9  # how far a pin seat breaks into the slot
    boss_wall: float = 1.8  # material around a pin seat
    firm_at: float = 0.25  # firm seat position, as a fraction of arm length from the root
    plate_t: float = 3.0
    axial_play: float = 0.2
    axle_d: float = 6.0  # cap peg that holds the stack together
    m3_bore: float = 3.3  # optional M3 bolt through the axle; 0 to omit
    cap_t: float = 2.0
    arm_w: float = 12.0
    arm_len: float = 50.0
    weight_hole_d: float = 4.0  # for hanging a test weight

    # --- ball joint
    ball_d: float = 18.0
    ball_clear: float = 0.15  # socket is loose at rest; the pin takes up the slack
    ball_flat_lat: float = 50.0  # ball is cut flat this many degrees below its equator, for printing
    socket_wall: float = 2.6
    socket_front: float = 7.0  # how far the socket extends past the ball centre at the pin
    socket_lip: float = 4.0  # ... and everywhere else
    stud_t: float = 6.0  # square peg that carries the ball
    stud_neck_w: float = 7.5
    stud_len: float = 75.0
    thread_d: float = 8.0
    thread_pitch: float = 1.5
    thread_clear: float = 0.25  # radial clearance between printed threads
    thread_len: float = 8.0  # threaded length in the socket boss
    screw_len: float = 11.0
    screw_flat: float = 6.0  # screw is printed lying down on a flat this far apart
    nose_len: float = 2.0
    handle_w: float = 20.0
    handle_h: float = 6.0
    boss_r: float = 7.5
    pad_w: float = 7.0  # square, so it cannot turn with the ball
    pad_t: float = 2.4
    flange_t: float = 4.0

    # --- forearm plug
    plug_d: float = 8.0
    plug_len: float = 14.0
    plug_spring: float = 0.10  # peg is printed this much oversize per side
    plug_fits: tuple = (0.05, 0.10, 0.15)  # the three holes in the test block
    plug_flat: float = 6.0
    plug_slot_w: float = 2.0
    plug_slot_into_base: float = 3.0
    ridge_h: float = 0.4
    ridge_from: float = 11.2  # ridge position along the peg, from its base
    ridge_to: float = 13.4


# ---------------------------------------------------------------- helpers


def pol(r: float, a_deg: float) -> tuple[float, float]:
    return (r * cos(radians(a_deg)), r * sin(radians(a_deg)))


def sector(r0: float, r1: float, a0: float, a1: float, step: float = 1.0):
    """Annular sector as a polygon (angles in degrees)."""
    n = max(2, int(abs(a1 - a0) / step) + 1)
    angs = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    pts = [pol(r1, a) for a in angs] + [pol(r0, a) for a in reversed(angs)]
    return Polygon(*pts, align=None)


def zcyl(r: float, h: float, z: float = 0.0, x: float = 0.0, y: float = 0.0):
    return Pos(x, y, z) * Cylinder(r, h, align=(C, C, MIN))


def box(x0, x1, y0, y1, z0, z1):
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=(MIN, MIN, MIN))


def on_bed(part):
    """Drop a part so its lowest point sits at z = 0, centred in x and y."""
    bb = part.bounding_box()
    return Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * part


def named(part, label: str):
    part.label = label
    return part


# ---------------------------------------------------------------- toothed hinge


def hinge_geometry(p: Params) -> dict:
    """Radii and angles shared by the hinge parts."""
    g = {}
    g["Rt"] = p.ring_d / 2
    g["Rv"] = g["Rt"] - p.tooth_depth
    g["Rb"] = g["Rt"] + p.slide  # housing bore
    g["r1"] = g["Rb"] + p.beam_t  # back of the pawl arm
    g["r2"] = g["r1"] + p.slot_w  # far side of the slot
    g["Ro"] = g["r2"] + p.wall
    g["step"] = 360 / p.teeth
    g["a0"] = 90 - p.beam_span / 2  # arm root
    g["a1"] = 90 + p.beam_span / 2  # arm free end
    g["slit"] = degrees(p.slit_w / g["r1"])
    g["nub_half"] = p.nub_fit * g["step"]
    g["a_nub"] = g["a1"] - g["slit"] - g["nub_half"] - 1.0
    g["r_seat"] = g["r2"] + p.pin_d / 2 - p.seat_bite
    g["a_lock"] = g["a_nub"]
    g["a_firm"] = g["a0"] + p.firm_at * (g["a_nub"] - g["a0"])
    g["R_cap"] = g["r_seat"] - p.pin_head_d / 2 - 0.3
    g["z_top"] = p.plate_t + p.ring_h  # top of the housing when assembled
    return g


def hinge_thigh(p: Params):
    """Plate, arm and toothed ring. Prints as modelled, plate down."""
    g = hinge_geometry(p)
    fv = ft = 0.08 * g["step"]  # small flats in the valleys and on the tips
    pts = []
    for k in range(p.teeth):
        c = g["a_nub"] + k * g["step"]  # a valley sits under the nub when the arms are in line
        pts += [
            pol(g["Rv"], c - fv),
            pol(g["Rv"], c + fv),
            pol(g["Rt"], c + g["step"] / 2 - ft),
            pol(g["Rt"], c + g["step"] / 2 + ft),
        ]
    wheel_h = p.ring_h + p.axial_play
    plate = extrude(Circle(g["Ro"]) + Pos(0, p.arm_len / 2) * Rectangle(p.arm_w, p.arm_len), p.plate_t)
    wheel = Pos(0, 0, p.plate_t) * extrude(Polygon(*pts, align=None), wheel_h)
    part = plate + wheel
    part -= zcyl(p.axle_d / 2 + p.press, wheel_h + 0.1, z=p.plate_t)
    if p.m3_bore:
        part -= zcyl(p.m3_bore / 2, p.plate_t + 0.2, z=-0.1)
    part -= zcyl(p.weight_hole_d / 2, p.plate_t + 0.2, z=-0.1, y=p.arm_len - 6)
    return named(part, "hinge_thigh")


def hinge_shin_sketch(p: Params):
    g = hinge_geometry(p)
    Rb, r1, r2 = g["Rb"], g["r1"], g["r2"]
    seats = (g["a_lock"], g["a_firm"])

    s = Circle(g["Ro"]) + Pos(0, -p.arm_len / 2) * Rectangle(p.arm_w, p.arm_len)
    for a in seats:
        s += Pos(*pol(g["r_seat"], a)) * Circle(p.pin_d / 2 + p.boss_wall)
    s -= Circle(Rb)
    s -= sector(r1, r2, g["a0"], g["a1"])  # slot behind the arm
    s -= sector(Rb - 1, r2, g["a1"] - g["slit"], g["a1"])  # frees the end of the arm

    # Nub: a tooth on the free end of the arm that drops into a valley of the ring.
    an, nh = g["a_nub"], g["nub_half"]
    tip_r = g["Rv"] + 0.15
    s += Polygon(
        pol(Rb + 0.3, an - nh),
        pol(Rb + 0.3, an + nh),
        pol(Rb, an + nh),
        pol(tip_r, an + 0.6),
        pol(tip_r, an - 0.6),
        pol(Rb, an - nh),
        align=None,
    )

    # A bump on the back of the arm at each seat reaches the pin, so the pin
    # is a stop and the arm stays unstressed at rest.
    bump_top = g["r_seat"] - p.pin_d / 2 - p.press - 0.05
    for a in seats:
        half = degrees(0.8 / r1)
        s += sector(r1 - 0.2, bump_top, a - half, a + half)
    for a in seats:
        s -= Pos(*pol(g["r_seat"], a)) * Circle(p.pin_d / 2 + p.press)
    s -= Pos(0, -(p.arm_len - 6)) * Circle(p.weight_hole_d / 2)
    return s


def hinge_shin(p: Params):
    """Housing with the pawl arm. A flat extrusion, so the arm bends along its layers."""
    return named(extrude(hinge_shin_sketch(p), p.ring_h), "hinge_shin")


def hinge_cap(p: Params):
    """Cap with a peg that presses into the ring. Prints disc down, peg up."""
    g = hinge_geometry(p)
    part = zcyl(g["R_cap"], p.cap_t) + zcyl(p.axle_d / 2, p.ring_h, z=p.cap_t)
    if p.m3_bore:
        part -= zcyl(p.m3_bore / 2, p.cap_t + p.ring_h + 0.2, z=-0.1)
    return named(part, "hinge_cap")


def hinge_pin(p: Params):
    """Push pin. Prints head down."""
    part = zcyl(p.pin_head_d / 2, 1.5) + zcyl(p.pin_d / 2, p.ring_h - 0.4, z=1.5)
    return named(part, "hinge_pin")


def hinge_assembly(p: Params, pin_at: str | None = "lock") -> dict:
    g = hinge_geometry(p)
    parts = {
        "thigh": hinge_thigh(p),
        "shin": Pos(0, 0, p.plate_t) * hinge_shin(p),
        "cap": Pos(0, 0, g["z_top"] + p.axial_play + p.cap_t) * Rot(180, 0, 0) * hinge_cap(p),
    }
    if pin_at:
        a = g["a_lock"] if pin_at == "lock" else g["a_firm"]
        x, y = pol(g["r_seat"], a)
        parts["pin"] = Pos(x, y, g["z_top"] + 1.5) * Rot(180, 0, 0) * hinge_pin(p)
    return parts


# ---------------------------------------------------------------- ball joint
# Model frame for the socket: ball centre at the origin, socket opens toward +x,
# the set screw comes down the z axis. That is also how the socket prints, so
# the thread stands vertical.


def _external_thread(p: Params, length: float):
    th = IsoThread(p.thread_d, p.thread_pitch, length, external=True, end_finishes=("fade", "fade"))
    rod = zcyl(th.min_radius, length) + th
    return rod & zcyl(p.thread_d / 2 + 1, length), th.min_radius


def ball_socket(p: Params):
    Rc = p.ball_d / 2 + p.ball_clear
    S = Rc + p.socket_wall  # half-size of the socket block
    xf, xl = p.socket_front, p.socket_lip

    body = box(-S, xf, -S, S, -S, S)
    body += box(-S - 16, xl, -S - 8, S + 8, -S, -S + p.flange_t)  # flange to clamp or tape down
    body += zcyl(p.boss_r, p.thread_len + 0.01, z=S - 0.01) & box(-S, xf, -S, S, 0, 99)

    # Cut the front back everywhere except under the screw boss, so the stud
    # can swing further. The 45 degree slope keeps it printable without support.
    wedge = Plane.XZ * Polygon((xl, -S - 1), (xf + 1, -S - 1), (xf + 1, xf + 1 - xl + 1.4), (xl, 1.4), align=None)
    body -= extrude(wedge, 2 * S + 40, both=True)

    # Cavity: half a sphere at the back, straight bore to the front. There is
    # no snap lip: the cupped pad, backed by the screw, is what keeps the ball in.
    body -= Sphere(Rc)
    body -= Rot(0, 90, 0) * zcyl(Rc, xf + 1)

    pw = p.pad_w + 0.3
    body -= box(-pw / 2, pw / 2, -pw / 2, pw / 2, 5.0, S)  # pocket that guides the pad

    th = IsoThread(
        p.thread_d + 2 * p.thread_clear,
        p.thread_pitch,
        p.thread_len,
        external=False,
        end_finishes=("square", "square"),
    )
    body -= zcyl(th.root_radius, p.thread_len + 0.2, z=S - 0.1)
    body += Pos(0, 0, S) * th
    return named(body, "ball_socket")


def ball_pad(p: Params):
    """Pad between screw and ball, modelled in place (cup facing down)."""
    Rb = p.ball_d / 2
    h = p.pad_w / 2
    part = box(-h, h, -h, h, Rb - 2.0, Rb + p.pad_t) - Sphere(Rb)
    return named(part, "ball_pad")


def ball_screw(p: Params):
    """Set screw, modelled thread-up: handle, thread, plain nose."""
    rod, min_r = _external_thread(p, p.screw_len)
    part = Box(p.handle_w, p.screw_flat, p.handle_h, align=(C, C, MIN))
    part += Pos(0, 0, p.handle_h) * rod
    part += zcyl(min_r - 0.4, p.nose_len, z=p.handle_h + p.screw_len)
    # Two flats: the screw prints lying on one, so its layers run along its length.
    part &= Box(99, p.screw_flat, 99)
    return named(part, "ball_screw")


def ball_ball(p: Params):
    """Ball, modelled as printed: flat on the bed, square hole opening downward."""
    Rb = p.ball_d / 2
    zc = Rb * sin(radians(p.ball_flat_lat))
    part = Pos(0, 0, zc) * Sphere(Rb) & box(-Rb, Rb, -Rb, Rb, 0, 2 * Rb)
    side = p.stud_t + 2 * p.press
    part -= box(-side / 2, side / 2, -side / 2, side / 2, -0.1, ball_hole_depth(p))
    return named(part, "ball_ball")


def ball_hole_depth(p: Params) -> float:
    return p.ball_d / 2


def ball_stud(p: Params):
    """Lever with a square peg for the ball. Prints flat, so the neck is strong."""
    peg = ball_hole_depth(p) - 0.3
    n, a = p.stud_neck_w / 2, 5.0
    t = p.stud_t / 2
    outline = Polygon(
        (-peg, -t), (0, -t), (0, -n), (10, -n), (16, -a), (p.stud_len, -a),
        (p.stud_len, a), (16, a), (10, n), (0, n), (0, t), (-peg, t),
        align=None,
    )  # fmt: skip
    part = extrude(outline, p.stud_t)
    part -= zcyl(p.weight_hole_d / 2, p.stud_t + 0.2, z=-0.1, x=p.stud_len - 6)
    return named(part, "ball_stud")


def ball_assembly(p: Params, screw_dz: float = 0.0) -> dict:
    """Parts in place with the ball clamped down onto the floor of the socket."""
    Rb = p.ball_d / 2
    drop = -p.ball_clear
    flat_x = Rb * sin(radians(p.ball_flat_lat))
    pad_top = Rb + p.pad_t + drop
    z_h = pad_top + p.screw_len + p.nose_len  # underside of the screw handle
    ball = Pos(0, 0, drop) * Rot(0, -90, 0) * Pos(0, 0, -flat_x) * ball_ball(p)
    stud = Pos(flat_x, 0, drop) * Pos(0, 0, -p.stud_t / 2) * ball_stud(p)
    screw = Pos(0, 0, z_h + p.handle_h + screw_dz) * Rot(180, 0, 0) * ball_screw(p)
    return {
        "socket": ball_socket(p),
        "pad": Pos(0, 0, drop) * ball_pad(p),
        "ball": ball,
        "stud": stud,
        "screw": screw,
    }


# ---------------------------------------------------------------- forearm plug


def plug_peg(p: Params):
    """Elbow stub with the split peg, modelled peg-up. Prints lying on a flat."""
    rp = p.plug_d / 2 + p.plug_spring
    L, h = p.plug_len, p.ridge_h
    a, d = p.ridge_from, p.ridge_to
    profile = Plane.XZ * Polygon(
        (0, 0), (rp, 0), (rp, a), (rp + h, a + h), (rp + h, d - 2.5 * h),
        (rp, d), (rp, L - 0.6), (rp - 0.6, L), (0, L),
        align=None,
    )  # fmt: skip
    part = revolve(profile, Axis.Z)
    part += box(-8, 8, -p.plug_flat / 2, p.plug_flat / 2, -18, 0)
    # Slot between the two prongs, run into the base so the prongs are long
    # enough to flex without overstraining.
    s = p.plug_slot_w / 2
    part -= box(-s, s, -9, 9, -p.plug_slot_into_base, L + 0.1)
    part -= Pos(0, 0, -p.plug_slot_into_base) * Rot(90, 0, 0) * Cylinder(s + 0.3, 20)
    part -= Pos(0, 0, -12) * Rot(90, 0, 0) * Cylinder(p.weight_hole_d / 2, 20)
    part &= Box(99, p.plug_flat, 99)
    return named(part, "plug_peg")


def plug_block(p: Params):
    """Stand-in forearm: three plain holes with a groove, loosest fit on the right.

    The notches on the front face count the hole number (1, 2, 3).
    """
    pitch, depth, H = 16.0, p.plug_len + 0.6, 20.0
    n = len(p.plug_fits)
    part = box(0, pitch * n, 0, pitch, 0, H)
    for i, fit in enumerate(p.plug_fits):
        cx, cy = pitch * (i + 0.5), pitch / 2
        r = p.plug_d / 2 + fit
        part -= zcyl(r, depth, z=H - depth, x=cx, y=cy)
        part -= Pos(cx, cy, H - 0.6) * Cone(r, r + 0.6, 0.6, align=(C, C, MIN))
        part -= zcyl(
            r + p.ridge_h + 0.1,
            (p.ridge_to - p.ridge_from) + 0.6,
            z=H - p.ridge_to - 0.3,
            x=cx,
            y=cy,
        )
        for j in range(i + 1):
            part -= zcyl(0.8, 4.0, z=H - 4.0, x=cx + (j - i / 2) * 2.6, y=0)
    return named(part, "plug_block")


def plug_assembly(p: Params, hole: int = 1) -> dict:
    pitch, H = 16.0, 20.0
    peg = Pos(pitch * (hole + 0.5), pitch / 2, H) * Rot(180, 0, 0) * plug_peg(p)
    return {"block": plug_block(p), "peg": peg}


# ---------------------------------------------------------------- print plates


def lay_on_flat(part):
    """Turn a part modelled along z so it lies on its -y flat."""
    return Rot(90, 0, 0) * part


def print_parts(p: Params) -> dict[str, list]:
    """Every part, in print orientation, grouped by coupon."""
    return {
        "hinge": [
            hinge_thigh(p),
            hinge_shin(p),
            hinge_cap(p),
            hinge_pin(p),
        ],
        "ball": [
            ball_socket(p),
            named(Rot(180, 0, 0) * ball_pad(p), "ball_pad"),
            named(lay_on_flat(ball_screw(p)), "ball_screw"),
            ball_ball(p),
            ball_stud(p),
        ],
        "plug": [
            named(lay_on_flat(plug_peg(p)), "plug_peg"),
            plug_block(p),
        ],
    }


def plate(parts: list, gap: float = 6.0):
    """Lay parts out in a row on the bed."""
    placed, x = [], 0.0
    for part in parts:
        label = part.label
        part = on_bed(part)
        size = part.bounding_box().size
        part = named(Pos(x + size.X / 2, 0, 0) * part, label)
        placed.append(part)
        x += size.X + gap
    return Compound(children=placed)


# ---------------------------------------------------------------- checks


def overlap(a, b) -> float:
    """Volume two parts share, in mm^3. Zero means they do not collide."""
    try:
        common = a & b
    except Exception:
        return float("nan")
    if common is None:
        return 0.0
    try:
        return float(sum(s.volume for s in common.solids()))
    except Exception:
        return float(getattr(common, "volume", 0.0) or 0.0)


def report(p: Params) -> None:
    g = hinge_geometry(p)
    arm_len = radians(g["a_nub"] - g["a0"]) * (g["Rb"] + p.beam_t / 2)
    strain = 3 * p.tooth_depth * p.beam_t / (2 * arm_len**2)
    firm_len = arm_len * (1 - p.firm_at)
    strain_firm = 3 * p.tooth_depth * p.beam_t / (2 * firm_len**2)
    print("hinge")
    print(f"  housing diameter {2 * g['Ro']:.1f} mm (bosses reach {2 * (g['r_seat'] + p.pin_d / 2 + p.boss_wall):.1f})")
    print(f"  pawl arm length {arm_len:.1f} mm, peak strain {strain:.2%} free, {strain_firm:.2%} with the firm pin")
    print(f"  firm pin stiffens the click by about {(arm_len / firm_len) ** 3:.1f}x")
    for pin_at in ("lock", "firm"):
        a = hinge_assembly(p, pin_at)
        pairs = [("thigh", "shin"), ("cap", "shin"), ("cap", "thigh"), ("pin", "shin"), ("pin", "cap"), ("pin", "thigh")]
        txt = ", ".join(f"{x}/{y} {overlap(a[x], a[y]):.2f}" for x, y in pairs)
        print(f"  overlap, pin in {pin_at} seat (mm^3): {txt}")

    print("ball")
    a = ball_assembly(p)
    pairs = [("ball", "socket"), ("pad", "socket"), ("pad", "ball"), ("stud", "socket"), ("stud", "ball"), ("screw", "pad")]
    print("  overlap (mm^3): " + ", ".join(f"{x}/{y} {overlap(a[x], a[y]):.2f}" for x, y in pairs))
    # The screw and socket threads only mesh at the right turn of the screw, so
    # slide the screw through one pitch and take the best case.
    best = min(
        overlap(ball_assembly(p, screw_dz=p.thread_pitch * k / 12)["screw"], a["socket"]) for k in range(12)
    )
    print(f"  screw/socket thread overlap at best phase: {best:.2f} mm^3")
    Rc = p.ball_d / 2 + p.ball_clear
    engaged = (Rc + p.socket_wall + p.thread_len) - (p.ball_d / 2 + p.pad_t - p.ball_clear + p.nose_len)
    print(f"  thread engaged when clamped: {min(engaged, p.thread_len):.1f} mm ({min(engaged, p.thread_len) / p.thread_pitch:.1f} turns)")

    print("plug")
    for i, fit in enumerate(p.plug_fits):
        a = plug_assembly(p, i)
        print(f"  hole {i + 1} (fit {fit:.2f}): squeeze per side {p.plug_spring - fit:+.2f} mm, overlap {overlap(a['peg'], a['block']):.2f} mm^3")

    print("parts (print orientation)")
    for name, parts in print_parts(p).items():
        for part in parts:
            bb = on_bed(part).bounding_box().size
            ok = "ok" if part.is_valid else "INVALID"
            print(f"  {part.label:12s} {bb.X:6.1f} x {bb.Y:5.1f} x {bb.Z:5.1f} mm  {part.volume / 1000 * 1.24:5.1f} g solid PLA  {ok}")


# ---------------------------------------------------------------- preview


def preview(p: Params) -> None:
    """Line drawings of each coupon, assembled, written to out/preview.html."""
    from build123d import ExportSVG, LineType

    def svg(shapes: list, origin, name: str, up=(0, 0, 1)) -> str:
        visible, hidden = [], []
        for s in shapes:
            v, h = s.project_to_viewport(origin, viewport_up=up, look_at=(0, 0, 0))
            visible += v
            hidden += h
        size = max(*Compound(children=visible).bounding_box().size)
        ex = ExportSVG(scale=520 / size, margin=10)
        ex.add_layer("visible", line_weight=0.35)
        ex.add_layer("hidden", line_weight=0.15, line_type=LineType.ISO_DOT)
        ex.add_shape(visible, layer="visible")
        ex.add_shape(hidden, layer="hidden")
        path = OUT / f"{name}.svg"
        ex.write(str(path))
        return path.read_text().split("?>", 1)[-1]

    def centred(parts: dict) -> list:
        c = Compound(children=list(parts.values())).bounding_box().center()
        return [Pos(-c.X, -c.Y, -c.Z) * s for s in parts.values()]

    views = [
        ("Toothed hinge, from above (pin in the lock seat)", svg(centred(hinge_assembly(p)), (0, 0, 200), "hinge_top", up=(0, 1, 0))),
        ("Toothed hinge", svg(centred(hinge_assembly(p)), (120, -160, 140), "hinge_iso")),
        ("Ball joint, from the side", svg(centred(ball_assembly(p)), (0, -200, 0), "ball_side")),
        ("Ball joint", svg(centred(ball_assembly(p)), (160, -160, 120), "ball_iso")),
        ("Forearm plug, peg in hole 2", svg(centred(plug_assembly(p)), (120, -180, 120), "plug_iso")),
    ]
    body = "".join(f"<figure><figcaption>{t}</figcaption>{s}</figure>" for t, s in views)
    (OUT / "preview.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Joint coupons</title>"
        "<style>body{font:15px system-ui;margin:24px;background:#fff;color:#111}"
        "figure{display:inline-block;margin:0 16px 24px 0;vertical-align:top}"
        "figcaption{font-weight:600;margin-bottom:6px}svg{max-width:560px;height:auto}</style>" + body
    )


# ---------------------------------------------------------------- main


def main() -> None:
    p = Params()
    OUT.mkdir(exist_ok=True)
    for name, parts in print_parts(p).items():
        export_step(plate(parts), str(OUT / f"coupon_{name}.step"))
        for part in parts:
            export_stl(on_bed(part), str(OUT / f"{part.label}.stl"), tolerance=0.01, angular_tolerance=0.1)
    report(p)
    if "--preview" in sys.argv:
        preview(p)
    print(f"written to {OUT}")


if __name__ == "__main__":
    main()
