"""Generate the revised Maintenance test plate in the selected broad 45° mix."""
from dataclasses import replace, asdict
import json
import zipfile
from xml.etree import ElementTree
from armature import fit, preflight, plugs, shells, skeleton as K, slicing
from armature.sets import sleek
from armature.scale import real, S
from armature.solids import union, box, loft, prism, write_stl, read_stl
from .detail import mold, out

NAME = "Maintenance-R4"
dest = out.parent / NAME


def torso(template, shell, front):
    if not front:
        return replace(template, solid=shell.solid, supports=shell.supports)
    # Relieve the lower front ribs, then put back the plugs that crossed the cut.
    pegs, webs = shells.torso_plugs(True)
    return replace(template, solid=shell.solid-K.chest_space(.53)+pegs, supports=webs)


def bell_panels(calf):
    """Carry the chamfered faces out around the ankle before cutting the boot opening."""
    # Start below the service hatches. At the joint the 11.2 radius cut
    # needs a real side wall behind the separate 0.6 mm seam cover.
    start = (-33.5, -11.6, 11.6, -12.1, 12.3, 3.45)
    rim = (-39.5, -13.05, 13.05, -13.1, 13.3, 3.45)
    skin = calf + loft(start, rim) + loft(rim, (-K.LEG, *rim[1:]))
    # Cut through the full wall from front to back. A depth-based bevel
    # tangent to the ankle sphere leaves a knife edge at the toe and heel.
    y = -K.LEG
    arch = [(-9.8, y-1), (9.8, y-1), (9.8, y), (5.4, y+5.2),
            (-5.4, y+5.2), (-9.8, y)]
    # Form the overlap on the uninterrupted outside outline first.
    # The inner corners of the arch would pull the lip into the rear panel.
    cut = prism(arch, -20, 20)
    return tuple(p._replace(solid=p.solid - cut) for p in shells.shin(skin))


def sets(*, bell=True):
    stock = sleek.build()
    service, cooling, tool = {}, {}, {}
    for i, shapes in enumerate([service,cooling,tool],1):
        mold(i, wide=True, unposed=shapes)
    head, lens = service["helmet"]
    # The styling mockup fills the bottom of the cup's flex slot.
    # Leave both jaws and the stress-relief hole free, including the bed side.
    cup = K.cup_end(16, floor=K.FOOT_BED, slim=2.).rotate((0,0,90))
    foot = service["boot"] - box(-9.6,9.6,-11.9,30,-30,30) + cup
    ends = [replace(stock.end(kind), parts=[replace(t, solid=m) for t,m in zip(stock.end(kind).parts, solids, strict=True)])
            for kind,solids in [('head',[head,lens]), ('foot',[foot])]]
    for k,hand in [(1,'left'),(-1,'right')]:
        worn = {}
        for site,raw in zip(('chest','chest_back'),service['chest']):
            worn[site] = [torso(stock.worn[site][0],raw,site=='chest')]
        pad = (tool if k==1 else cooling)[k]['pad']
        gauntlet = (cooling if k==1 else service)[k]['gauntlet']
        thigh = shells.thigh(service[k]['thigh'])
        # Keep the corner chamfers in plan, but carry the full section to
        # the bed. The old three-way bevel left only points on the brim.
        calf = service[k]['calf'] + loft((3, -11.6, 11.6, -12.1, 12.3, 3.45),
                                         (-1, -11.6, 11.6, -12.1, 12.3, 3.45))
        shin = bell_panels(calf) if bell else shells.shin(calf - sleek.ankle_cut())
        hips = shells.hips(sleek.hips(shells.HIPS_TOP), thigh[0].solid+thigh[1].solid)
        for site, pair in [('upper_arm',[shells.pad(pad)]),('thigh',thigh),('shin',shin),('pelvis',hips)]:
            worn[site] = [replace(t,solid=p.solid,supports=p.supports)
                          for t,p in zip(stock.worn[site],pair,strict=True)]
        worn['forearm']=[replace(stock.worn['forearm'][0],solid=shells.sleeve(gauntlet-sleek._elbow_opening()))]
        yield hand,replace(stock,key=NAME, label=NAME, worn=worn, ends=ends)


def make():
    dest.mkdir(parents=True, exist_ok=True)
    printed = {}
    results = {}
    for hand,armor in sets():
        checks = preflight.analyze(armor.worn, offset_mm=.05, tolerance_mm=.05, step_mm=.25)
        results[hand] = [asdict(check) for check in checks]
        for check in checks:
            assert check.status == 'clear', (hand,check)
        for part in armor.parts():
            paired = part.name in ('shoulder','gauntlet','boot') or part.name.startswith(('shin_', 'thigh_'))
            if hand=='right' and not paired:
                continue
            key = part.name+('_'+hand if paired else '')
            path = dest / (key+'.stl')
            write_stl(part.print_for(hand if paired else '').scale((S,S,S)), path)
            mesh = read_stl(path)
            assert mesh.volume()>0 and len(mesh.decompose())==1, key
            assert abs(mesh.bounding_box()[2])<1e-5, key
            assert fit.printability(mesh,.24)==(0,[]), key
            printed[key] = path
    assert len(printed)==20
    (dest/'assembly.json').write_text(json.dumps(results, indent=2))
    return sorted(printed.values())


def build():
    paths = make()
    name = NAME+'-0.24'
    settings = dict(parts=[str(p.with_suffix('')) for p in paths], filament='pla',
                    walls=2, infill='10%', process={'name': 'Maintenance 0.24mm',
                    'layer_height':'0.24', 'initial_layer_print_height':'0.2',
                    'wall_generator':'arachne', 'min_bead_width':'80%'})
    minutes, grams = slicing.cut(name, settings)
    path = slicing.PLATES/(name+'.3mf')
    with zipfile.ZipFile(path) as plate:
        assert plate.testzip() is None
        info = ElementTree.fromstring(plate.read('Metadata/slice_info.config'))
        assert len(info.findall('plate'))==1
        assert sorted(p.name for p in paths)==sorted(
            obj.get('name') for obj in info.findall('.//object') if obj.get('skipped')=='false')
        config = json.loads(plate.read('Metadata/project_settings.config'))
        assert config['layer_height']=='0.24' and config['enable_support']=='0'
    print(path, minutes, 'min', grams, 'g')


if __name__ == '__main__':
    build()
