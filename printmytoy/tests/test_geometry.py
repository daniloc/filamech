"""Exercise the same generator as the local and Cloudflare geometry servers."""
import json
from pathlib import Path

import pytest

from printmytoy.geometry import engine
from printmytoy.geometry.specs import SLOTS, SPECS

HERE = Path(__file__).parent


def test_agent_contract_matches_cad():
    assert json.loads((HERE.parent / "src/profiles.json").read_text()) == SPECS


def test_sleeves_reject_retired_geometry_source():
    with pytest.raises(ValueError, match="Expected fields kit, shape, tool"):
        engine.resolve('forearm', 'left', json.dumps(dict(kit='prism', profile=[16, 16, 17, 20])))


def test_complete_suit():
    shapes = {e["part"]: e["shape"] for e in json.loads((HERE / "armor.json").read_text())}
    slots = {k: dict(kit="prism", shape=shapes[part]) for k, (part, _) in SLOTS.items()}
    *previews, final = engine.generate(slots)
    assert {r["preview"] for r in previews} == set(slots) == set(final["prints"])
    assert all("prints" not in row for row in previews)
    assert sum(len(p) for p in final["prints"].values()) == 22
    assert all(len(r["pieces"]) == len(final["prints"][r["preview"]]) for r in previews)
    for side in "LR":
        assert final["checks"][side]["poses"] == 133
        assert final["checks"][side]["gap"] >= .05


@pytest.mark.parametrize("site,shape", [
    ("head", {"visor": "X", "dimensions": {"visorHeight": 2}}),
    ("head", {"dimensions": {"browHeight": 11.9, "faceHeight": 11.1}}),
    ("hand", {"dimensions": {"rise": 2.35}}),
    ("foot", {"dimensions": {"toeBevel": 6.1}}),
    ("shin", {"calf": {"mesh": 1}}),
    ("chest", {"mesh": "raw"}),
])
def test_reject_unsupported_shape(site, shape):
    with pytest.raises(ValueError):
        engine.sculpt(site, shape)


def test_failed_fit_never_releases_print_meshes(monkeypatch):
    slots = {k: dict(kit="prism") for k in SLOTS}
    slots["handL"]["shape"] = {"dimensions": {"rise": 2.1}}
    def collision(_):
        raise ValueError("joint collision")
    monkeypatch.setattr(engine, "check_side", collision)
    stream = engine.generate(slots)
    first = next(stream)
    assert first["preview"] == "handL" and "prints" not in first
    with pytest.raises(ValueError, match="joint collision"):
        next(stream)


def test_detached_hip_tip_is_rejected_even_if_too_thin_for_a_nozzle():
    from armature.solids import box
    from printmytoy.scripts.checks import check_body

    # The two little flanks hang from the upper layers of a single solid.
    back = box(-4, 4, 3, 6, 0, 4)
    side = box(4.2, 4.4, 0, 2, .4, 4) + box(3, 4.4, 0, 4, 1.4, 4)
    with pytest.raises(ValueError, match="detached waist edge"):
        check_body("pelvis_back", back + side + side.mirror((1, 0, 0)))


def test_two_tool_stacks_are_separate_checked_parts():
    slots = {k: dict(kit='maintenance') for k in SLOTS}
    for side, cap, heights in [('L','wrench',[19,2,2,2,3]), ('R','cannon',[26,2])]:
        rings = [dict(height=h, thickness=1.6 if i%2 else 3.4,
                      profile=('round','square','hex','octagon')[i%4]) for i,h in enumerate(heights)]
        slots['forearm'+side]['tool'] = dict(cap=cap, rings=rings)
        slots['hand'+side]['shape'] = {'dimensions':{'rise':2.1}}
    *views, final = engine.generate(slots)
    assert {v['preview'] for v in views} == set(final['prints']) == {'forearmL','forearmR'}
    assert len(final['prints']['forearmL']) == 6
    assert len(final['prints']['forearmR']) == 4
    for row in final['checks'].values():
        assert row['poses']==133 and row['gap']>=.05


@pytest.mark.parametrize('bad', [dict(height=18),dict(height=20),dict(thickness=1),dict(profile='raw'),dict(flare=1.9),dict(flare=6.1),dict(flare=3.05)])
def test_reject_malformed_rings_before_preview(bad):
    slots = {k:dict(kit='prism') for k in SLOTS}
    collar = dict(height=19,thickness=2,profile='round')
    slots['forearmL']['tool'] = dict(cap='wrench', rings=[{**collar,**bad},{**collar,'height':9}])
    with pytest.raises(ValueError):
        next(engine.generate(slots))


@pytest.mark.parametrize("layer", [.2, .12])
def test_wrench_collar_grows_from_the_handle(layer):
    from armature.parts import Part
    from armature.scale import S
    from armature.rings import WRIST
    from printmytoy.geometry.tools import wrench

    body = Part("cap_wrench", wrench(), lay="stand").print_for("").scale(S)
    bed = body.bounding_box()[2]
    assert len(body.slice(bed + layer / 2).decompose()) == 2
    # From the straight handle to the wrist face every new layer must lie
    # within a 45 degree expansion of the previous one. This catches flat
    # ledges that are attached to the body but unsupported from underneath.
    previous = body.slice(bed + layer / 2)
    for i in range(1, int((WRIST * S - bed) / layer) + 1):
        height = (i + .5) * layer
        current = body.slice(bed + height)
        if bed + height >= (WRIST - 10) * S:
            assert (current - previous.offset(layer + .001)).area() < 1e-5, height
        previous = current


@pytest.mark.parametrize('profile', ['round', 'square', 'hex', 'octagon'])
@pytest.mark.parametrize('height,wall,flare', [(19, 1.6, 6), (26, 3.4, 3.5)])
def test_flare_stays_below_the_elbow(profile, height, wall, flare):
    from armature.scale import real
    from printmytoy.geometry import tools
    from printmytoy.scripts.checks import printable

    collar = dict(profile=profile, thickness=wall, height=height)
    tool = dict(cap='cannon', rings=[collar, dict(profile='round', thickness=2, height=28-height)])
    straight = tools.build(tool)[0].solid
    collar['flare'] = flare
    parts = tools.build(tool)
    tools.check_stack(parts)
    printable(parts[0], 'left')
    wide = parts[0].solid
    assert wide.volume() > straight.volume()
    assert (wide-straight).bounding_box()[4] <= wide.bounding_box()[1]+real(7)+1e-5
    assert (straight-wide).volume() < 1e-5


def test_breakwater_chest_is_smooth_up_to_the_authored_rib_crease():
    import base64
    import numpy as np

    spec = json.loads((HERE.parent/'public/examples/breakwater.json').read_text())['slots']['chest']
    recipe = json.dumps(spec)
    _, triangles, cuts = engine.preview('chest', '', recipe)[0]['mesh']
    body = engine.resolve('chest', '', recipe)[0].marked('')
    assert cuts == pytest.approx([20.15])
    assert len(base64.b64decode(triangles)) == 12*body.num_tri()
    # Trace the outer face through the former dents on both sides of the ribs.
    points = body.to_mesh().vert_properties[:, :3]
    face = points[(points[:, 2] > 14) & (points[:, 1] >= 11.79) & (points[:, 1] <= cuts[0]+.01)]
    heights = np.unique(face[:, 1])
    assert heights[[0, -1]] == pytest.approx([11.8, cuts[0]])
    assert np.all((np.diff(heights) > .4) & (np.diff(heights) < .56))
    traces = []
    for y in heights:
        row = face[face[:, 1] == y]
        row = row[row[:, 0].argsort()]
        traces.append(np.interp([-12, -9, 0, 9, 12], row[:, 0], row[:, 2]))
    assert np.all(np.diff(traces, axis=0) >= 0)


def test_breakwater_shoulder_wall_survives_slicing():
    from dataclasses import replace
    from armature import skeleton, walls
    from armature.scale import S
    from armature.solids import box
    from printmytoy.scripts.checks import printable

    spec = json.loads((HERE.parent/'robots/breakwater.json').read_text())['slots']['chest']
    part, = engine.resolve('chest', '', json.dumps(spec))
    printable(part, '')
    # Layer 14 of the orange PETG print. A 0.8 mm path must connect
    # both sides to the chest, even with all removable webs excluded.
    panel = replace(part, supports=None).print_for('').scale(S)
    section = panel.slice(panel.bounding_box()[2] + 2.7).offset(-walls.TWO_LINES/2)
    left, _, right, _ = section.bounds()
    assert len(section.decompose()) == 1 and left < -11 and right > 11

    # Restore the old square relief at just one shoulder. The mesh is
    # still watertight but the slicer loses the corner on this layer.
    y = skeleton.SHOULDER_Y
    pocket = box(0, 17.4, y-5.35, y+5.35, -60, skeleton.TOP+.35)
    damaged = replace(part, solid=part.solid-pocket)
    assert damaged.solid.genus() == 0
    with pytest.raises(ValueError, match='too thin beside shoulder'):
        printable(damaged, '')


def test_perforated_panel_is_blocked_before_preview(monkeypatch):
    from armature.parts import Part
    from armature.solids import box

    panel = box(-5, 5, -5, 5, -2, 2) - box(-1, 1, -1, 1, -3, 3)
    assert panel.genus() == 1
    monkeypatch.setattr(engine, 'sculpt', lambda *_: [Part('chest_front', panel)])
    recipe = json.dumps(dict(kit='prism', shape=dict(roundness=93)))
    with pytest.raises(ValueError, match='continuous over the mounts'):
        engine.preview('chest', '', recipe)


@pytest.mark.parametrize('profile', ['round', 'square', 'hex', 'octagon'])
def test_short_rings_reach_collar_width(profile):
    from armature.scale import S
    from printmytoy.geometry import tools
    from printmytoy.scripts.checks import printable

    collar = dict(profile='square', height=19, thickness=2.5, flare=6)
    rings = [collar, *(dict(profile=profile, height=h, thickness=6.7) for h in (3, 3.5, 2.5))]
    tool = dict(cap='cannon', rings=rings)
    parts = tools.build(tool)
    stack = tools.check_stack(parts)
    assert len(stack) == 4
    for ring in stack:
        bounds = ring.solid.bounding_box()
        assert (bounds[3]-bounds[0])*S == pytest.approx(24.8)
        printable(ring, 'left')
    for index, thickness in [(0, 3.5), (1, 6.8)]:
        invalid = rings.copy()
        invalid[index] = dict(invalid[index], thickness=thickness)
        with pytest.raises(ValueError, match='thickness'):
            tools.build(dict(tool, rings=invalid))


def _jet_stack(**changes):
    from printmytoy.geometry import jet
    return dict(cap='cannon', jet={**jet.DEFAULT, **changes}, rings=[
        dict(profile='round', height=19, thickness=2.5, flare=6),
        dict(profile='octagon', height=9, thickness=6.7)])


@pytest.mark.parametrize('profile', ['round', 'square', 'hex', 'octagon'])
@pytest.mark.parametrize('cap', ['cannon', 'accelerator'])
@pytest.mark.parametrize('width,bell,length', [(20, 8, 16), (30, 22, 16), (30, 8, 29), (24, 14, 28), (20, 12, 29)])
def test_jet_prints_from_both_lips_and_keeps_the_lock(cap, profile, width, bell, length):
    import numpy as np
    from printmytoy.geometry import tools
    from printmytoy.scripts.checks import printable, check_body

    parts = tools.build(dict(_jet_stack(profile=profile, width=width, bell=bell, length=length), cap=cap))
    tools.check_stack(parts)
    body = printable(parts[-1], 'left')
    assert parts[-1].name == 'cap_'+cap
    check_body(parts[-1].name, body, .12)
    assert parts[-2].name == 'bell_plug'
    insert = printable(parts[-2], 'left')
    check_body('bell_plug', insert, .12)
    assert insert.genus() == 0
    assert insert.bounding_box()[2] == pytest.approx(body.bounding_box()[2])
    # The center and perimeter of the face both touch the bed. The narrow
    # gap between them closes by the third 0.2 mm layer without a bridge.
    base = insert.bounding_box()[2]
    for depth in (.01, .1, .3):
        face = insert.slice(base+depth)
        assert face.num_contour() == 3 and len(face.decompose()) == 2
    assert insert.slice(base+.5).num_contour() == 1
    mesh = insert.to_mesh()
    tri = mesh.vert_properties[mesh.tri_verts, :3]
    above = tri[tri[:, :, 2].max(axis=1) > base+.001]
    normals = np.cross(above[:,1]-above[:,0], above[:,2]-above[:,0])
    assert np.all(normals[:,2] >= -np.linalg.norm(normals,axis=1)/np.sqrt(2)-1e-5)
    bed = body.bounding_box()[2]
    assert len(body.slice(bed+.1).decompose()) == 2
    assert body.genus() == 0
    mesh = body.to_mesh()
    tri = mesh.vert_properties[mesh.tri_verts, :3]
    h = tri[:, :, 2].max(axis=1)-bed
    outside = tri[(h>.001) & (h<length-.001)]
    normals = np.cross(outside[:,1]-outside[:,0], outside[:,2]-outside[:,0])
    assert np.all(normals[:,2] >= -np.linalg.norm(normals,axis=1)/np.sqrt(2)-1e-5)


@pytest.mark.parametrize('tool', ['wrench', 'cannon', 'accelerator'])
def test_cap_reaches_hand_depth_and_only_ribs_press_during_insertion(tool):
    import numpy as np
    from armature import fit, rings, skeleton
    from armature.scale import real, S
    from armature.solids import box
    from printmytoy.geometry import tools

    spec = _jet_stack(profile='octagon', length=21)
    spec['cap'] = tool
    if tool == 'wrench':
        del spec['jet']
    parts = tools.build(spec)
    tools.check_stack(parts)
    cap = parts[-1].solid.translate((0, -rings.WRIST, 0))
    core = fit.bone('forearm').translate((0, -rings.WRIST, 0))
    depth = cap.bounding_box()[4]
    assert depth == pytest.approx(skeleton.wrist_shaft().bounding_box()[4])
    assert (skeleton.wrist_socket().bounding_box()[4]-depth)*S == pytest.approx(.4*S)

    # Trace the actual solid, including the ribs. On entry the lugs must
    # clear the slots, then the quarter turn brings them into contact.
    def contact(out, angle):
        return (cap.rotate((0, angle, 0)).translate((0, -real(out), 0)) ^ core).volume()*S**3
    for out in np.arange(0, 10.1, .25):
        assert contact(out, -90) < .26
    for angle in range(-90, -14, 5):
        assert .12 < contact(0, angle) < .24
    assert contact(0, 0) < .3 < contact(.5, 0)

    # Four separate contacts, each with 0.05 mm nominal radial compression.
    pilot = cap ^ box(-9, 9, real(4), depth+1, -9, 9)
    band = pilot.rotate((90, 0, 0)).scale(S).slice(6)
    bore = (skeleton.SHAFT_D/2 + skeleton.SHAFT_FIT)*S
    assert band.bounds() == pytest.approx((-bore-.05, -bore-.05, bore+.05, bore+.05))
    assert len((pilot ^ core).decompose()) == 8  # groove divides each rib in two
    tri = pilot.to_mesh()
    xyz = tri.vert_properties[tri.tri_verts, :3]
    above = xyz[xyz[:,:,1].max(axis=1) > real(4)+.001]
    normals = np.cross(above[:,1]-above[:,0], above[:,2]-above[:,0])
    assert np.all(normals[:,1] >= -np.linalg.norm(normals,axis=1)/np.sqrt(2)-1e-5)


def test_jet_live_mesh_reaches_new_dimensions_without_moving_lock():
    import base64
    import numpy as np
    from armature import rings
    from armature.scale import S

    recipe = json.dumps(dict(kit='prism',tool=_jet_stack()))
    cap = engine.preview('forearm', 'left', recipe)[-1]
    v = np.frombuffer(base64.b64decode(cap['mesh'][0]),dtype='<f4').reshape(-1,3)
    motion = np.frombuffer(base64.b64decode(cap['jetMoves']),dtype='<f4').reshape(len(v),3,3)
    assert not motion[v[:,1]>rings.WRIST].any()
    after = v + np.einsum('i,nij->nj', [2.4, 7.4, 7], motion)
    assert (rings.WRIST-after[:,1].min())*S == pytest.approx(29)
    rims = after[np.isclose(after[:,1],after[:,1].min())]
    assert np.unique(np.round(np.linalg.norm(rims[:,[0,2]],axis=1)*S, 2)) == pytest.approx([9.62,10.77,13.28,14.75])


@pytest.mark.parametrize('edit', [dict(width=30.1),dict(bell=20,width=27),dict(length=15),
                                  dict(profile='star'),dict(bell=9.95)])
def test_bad_jet_rejected_before_preview(edit):
    with pytest.raises(ValueError):
        engine.preview('forearm', 'left', json.dumps(dict(kit='prism',tool=_jet_stack(**edit))))


@pytest.mark.parametrize('profile', ['round', 'square', 'hex', 'octagon'])
def test_jet_outer_cowl_follows_the_unbroken_profile(profile):
    import numpy as np
    from armature import rings
    from armature.scale import S
    from printmytoy.geometry import jet

    settings = dict(jet.DEFAULT, profile=profile)
    sections, _, _ = jet._sections(**settings)
    jacket = [row for row in sections
              if .2 < 1 + (row[0,1]-rings.WRIST)*S/settings['length'] < .6]
    assert jacket
    for row in jacket:
        x, _, z = row.T
        scale = np.hypot(x,z) / jet._outline(profile, np.arctan2(z,x))
        assert np.ptp(scale) < 1e-6


@pytest.mark.parametrize('profile', ['round', 'square', 'hex', 'octagon'])
def test_plug_preview_tracks_the_bell_and_length(profile):
    import base64
    import numpy as np
    from armature.rings import WRIST
    from armature.scale import S

    recipe = json.dumps(dict(kit='prism',tool=_jet_stack(profile=profile)))
    plug, cap = engine.preview('forearm', 'left', recipe)[-2:]
    assert (plug['key'], cap['key']) == ('bell_plug_left','cap_cannon_left')
    v = np.frombuffer(base64.b64decode(plug['mesh'][0]),dtype='<f4').reshape(-1,3)
    motion = np.frombuffer(base64.b64decode(plug['jetMoves']),dtype='<f4').reshape(len(v),3,3)
    assert not motion[:,0].any()
    assert np.allclose(motion[:,2,1], -1/S)
    moved = v + np.einsum('i,nij->nj', [2.4, 7.4, 7], motion)
    front = moved[np.isclose(moved[:,1],WRIST-29/S)]
    assert np.ptp(front[:,0])*S == pytest.approx(22-2*1.85)
    # A drag must keep the incision inset fixed along every flat and curve.
    from printmytoy.geometry import jet
    angles = np.arctan2(front[:,2],front[:,0])
    radii = np.hypot(front[:,0],front[:,2])*S / jet._outline(profile, angles)
    assert np.unique(np.round(radii[radii > 0], 3)) == pytest.approx([7.61, 8.25, 9.15])


def test_accelerator_drag_matches_final_coils_and_keeps_wrist_fixed():
    import base64
    import numpy as np
    from armature import rings
    from printmytoy.geometry import jet

    tool = dict(_jet_stack(width=24, bell=14, length=28), cap='accelerator')
    recipe = json.dumps(dict(kit='prism', tool=tool))
    cap = engine.preview('forearm', 'left', recipe)[-1]
    assert cap['key'] == 'cap_accelerator_left'
    v = np.frombuffer(base64.b64decode(cap['mesh'][0]), dtype='<f4').reshape(-1, 3)
    motion = np.frombuffer(base64.b64decode(cap['jetMoves']), dtype='<f4').reshape(len(v), 3, 3)
    assert not motion[v[:,1]>rings.WRIST].any()
    after = v + np.einsum('i,nij->nj', [3, 2, -4], motion)
    final = jet.cannon(profile='round', width=27, bell=16, length=24, accelerator=True)
    # Restrict the comparison to the loft. The lock union can retriangulate the seat.
    expected = final.to_mesh().vert_properties[:,:3]
    loft = after[after[:,1]<rings.WRIST-.01]
    assert len(loft) == sum(expected[:,1]<rings.WRIST-.01)
    for height in np.unique(np.round(loft[:,1], 3)):
        row = loft[np.abs(loft[:,1]-height)<.001]
        target = expected[np.abs(expected[:,1]-height)<.001]
        distances = np.linalg.norm(row[:,None,:]-target[None,:,:], axis=2)
        assert distances.min(axis=1).max() < .0001


def test_rendered_layer_lines_follow_the_print_direction():
    """src/lay.json tells the viewer how each part lies on the bed."""
    import re
    from armature import catalog
    from printmytoy.scripts.bake import FAMILIES, pieces
    from printmytoy.geometry import tools
    rings = [dict(profile='round', height=19, thickness=2.8), dict(profile='round', height=9, thickness=3)]
    parts = [p for family in FAMILIES.values() for hand, armor in family() for _, _, p, _ in pieces(armor, hand)]
    parts += catalog.hands()[0].parts
    for cap in ('wrench', 'cannon', 'accelerator'):
        parts += tools.build(dict(cap=cap, rings=rings))
    expected = {re.sub(r'^ring_\d+$', 'ring', p.name): p.lay for p in parts}
    assert json.loads((Path(__file__).parents[1]/'src'/'lay.json').read_text()) == expected
