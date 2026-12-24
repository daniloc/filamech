"""Local R4 plate builder. 0.4 A1, external black or AMS silk PLA."""
import json
import zipfile
from unittest.mock import patch
from xml.etree import ElementTree as ET
from armature import fit, contact, slicing, seams
from armature.solids import read_stl, write_stl
from armature.scale import S
from studies.shoulder.skeleton_plate import silk_profile
from . import leg

OUT = slicing.PLATES.parent / 'Leg-R4'
COLORS = dict(Black='#000000', Teal='#008080', Red='#C52C18')


def meshes(label):
    if label == 'Frame':
        yield 'captive_knee', leg.thigh(True) + leg.shin()
        yield 'cross_key', leg.pin()
    elif label == 'Shin':
        yield 'greave', leg.guard().rotate((0,180,0))
    elif label == 'Trim':
        for p in [*leg.kit().worn['thigh'],leg.kit().end('foot').parts[0]]:
            yield p.name, p.print_for('left').scale(S)
    else:
        raise ValueError(label)


def export(labels):
    OUT.mkdir(parents=True, exist_ok=True)
    paths = []
    for label in labels:
        for k,m in meshes(label):
            path = OUT/(k+'.stl')
            write_stl(m,path)
            mesh = read_stl(path)
            pieces = mesh.decompose()
            assert len(pieces) == (2 if k=='captive_knee' else 1), k
            if k=='captive_knee':
                assert pieces[0].min_gap(pieces[1],1) > .39
            contact.require(k,mesh)
            for part in pieces:
                assert abs(part.bounding_box()[2]) < .001 and part.volume()>0
                assert fit.printability(part)==(0,[]), k
                print(k, round(contact.measure(part).attached,1),flush=True)
            paths.append(path)
    return paths


def build(color, *labels):
    paths = export(labels)
    name = 'Leg-R4-'+'-'.join(labels)+'-'+color
    shade = COLORS[color]
    plate = slicing.plates()['figure_bones']
    plate.update(parts=[str(p.with_suffix('')) for p in paths],filament='silk')
    plate['process'].update(filament_colour=[shade],enable_arc_fitting='0',
                            brim_type='no_brim',outer_wall_speed=['40'],
                            elefant_foot_compensation='0.12')
    if 'Frame' not in labels:
        plate.update(walls=4,infill='15%')
    profile_dir = OUT / name
    profile_dir.mkdir(exist_ok=True)
    with patch.dict(slicing.FILAMENTS,silk=silk_profile(profile_dir,shade)):
        print(name, slicing.cut(name,plate))
    with zipfile.ZipFile(slicing.PLATES/(name+'.3mf')) as z:
        assert z.testzip() is None
        cfg=json.loads(z.read('Metadata/project_settings.config'))
        assert cfg['filament_ids']==['GFL96'] and cfg['filament_colour']==[shade]
        assert cfg['printer_model']=='Bambu Lab A1' and cfg['nozzle_diameter']==['0.4']
        assert cfg['layer_height']==cfg['initial_layer_print_height']=='0.2'
        assert cfg['enable_support']=='0' and cfg['brim_type']=='no_brim'
        info=ET.fromstring(z.read('Metadata/slice_info.config'))
        assert len(info.findall('plate'))==1
        assert sorted(o.get('name') for o in info.findall('.//object') if o.get('skipped')=='false')==sorted(p.name for p in paths)
        print([w.attrib for w in info.findall('.//warning')])
        (OUT/(name+'.png')).write_bytes(z.read('Metadata/plate_1.png'))
    for label, rows in seams.on_plate(name):
        print(label, seams.stack(rows,lambda x,y:True))


if __name__=='__main__':
    import sys
    build(*sys.argv[1:])
