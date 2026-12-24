"""Guard the physical control and isolate variables on the R1 plate."""
import numpy as np
import pytest

from armature import fit, joint, seams, skeleton as K
from armature.scale import S
from armature.solids import box
from studies.shoulder.parts import TRIALS, entry, textured_entry, trial


def test_contiguous_arcs_are_one_wall_and_travels_reset_the_start():
    lines = """; Z_HEIGHT: 0.2
; start printing object, unique label id: 12
G1 X15 Y17
; FEATURE: Outer wall
G2 X14 Y12 I2 J2 E.15
G1 F3600
M204 S6000
G3 X13 Y11 I-1 J-1 E.013
G1 X13 Y9 E.12
G1 X18 Y8 E-.03
G1 E.3
; FEATURE: Inner wall
G1 X19 Y7 E.05
; stop printing object, unique label id: 12"""
    assert seams._starts(lines.splitlines()) == {12: [(.2,15,17,True),(.2,18,8,False)]}


@pytest.mark.parametrize("code", TRIALS)
def test_trial_fits_existing_balls_and_port(code):
    m = trial(code)
    stock = K.upper_arm()
    assert len(m.decompose()) == 1 and fit.printability(m.scale(S)) == (0, [])
    assert m.bounding_box() == pytest.approx(stock.bounding_box())
    extra, _ = TRIALS[code]
    end = m.ray_cast((0,0,0), (0,-14,0))[0].position[1]
    assert -end*S == pytest.approx(joint.SLOT_BACK*S+extra, abs=.001)
    if not extra:
        assert (m-stock).volume() < 1e-6
    # The elbow ball, armor port, grooves and the four click bumps stay put.
    diff = (m-stock)+(stock-m)
    for keep in [box(-12,12,-45,-26,-12,12), box(-12,12,-23.3,-14,-12,12),
                 box(-12,12,-2,1.4,-12,12)]:
        assert fit.overlap(diff,keep) < 1e-6
    ball = K.chest().translate((-K.CHEST_W/2-K.NECK_STEM, -K.SHOULDER_Y,0)).rotate((0,-90,0))
    assert .95 < fit.overlap(m,ball)/fit.overlap(stock,ball) < 1.01
    if code == "A":
        assert diff.volume() < 1e-6


def test_entry_alignment_and_convergence():
    def values(code,mesh):
        return np.array([row["deficit_mm"] for row in entry(trial(code),mesh_mm=mesh)])
    a,c = values("A",.13),values("C",.13)
    assert np.allclose(a,values("A",.08),atol=.01)
    assert np.allclose(c,values("C",.08),atol=.01)
    assert np.allclose(a,values("B",.13),atol=.01)
    assert np.allclose(c,values("D",.13),atol=.01)
    assert np.all(c < a) and a[0] < a[-1]
    shifted = entry(trial("A"),angles=(0,),lateral_mm=.1)
    assert shifted[1]["deficit_mm"]-shifted[0]["deficit_mm"] == pytest.approx(.2,abs=.001)


def test_dimpled_ball_still_benefits_from_flank_relief():
    for tilt in (0, 5, 10):
        stock = textured_entry(trial("A"), tilt)
        relieved = textured_entry(trial("C"), tilt)
        assert relieved["upper_mm"] < stock["lower_mm"]
        assert stock["lower_mm"] < entry(trial("A"), angles=(tilt,))[0]["deficit_mm"]
