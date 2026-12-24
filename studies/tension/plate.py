"""Run python -m studies.tension.plate to slice locally. No printer connection."""
import json
import zipfile
from unittest.mock import patch
from xml.etree import ElementTree as ET

from armature import contact, fit, slicing, seams
from armature.solids import read_stl, write_stl
from studies.shoulder.skeleton_plate import silk_profile
from .knee import pieces

NAME = 'Knee-PIP-Guard-R1'
OUT = slicing.PLATES.parent / NAME


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    a, b, g = pieces().values()
    # Keep the two individually closed shells in a single layout so auto
    # arrangement cannot separate or turn them relative to each other.
    for label, solid, count in [('knee', a+b, 2), ('guard', g, 1)]:
        path = OUT / f'{label}.stl'
        write_stl(solid, path)
        mesh = read_stl(path)
        parts = mesh.decompose()
        assert len(parts) == count
        for m in parts:
            assert m.volume() > 0 and fit.printability(m) == (0, [])
            print(label, contact.measure(m))
        if count == 2:
            assert parts[0].min_gap(parts[1], 1) > .39
    plate = slicing.plates()['figure_bones']
    plate.update(parts=[str(OUT / name) for name in ('knee', 'guard')], filament='silk')
    plate['process'].update(filament_colour=['#000000'], enable_arc_fitting='0',
                            brim_type='no_brim', outer_wall_speed=['40'],
                            elefant_foot_compensation='0.12')
    with patch.dict(slicing.FILAMENTS, silk=silk_profile(OUT, '#000000')):
        print('minutes, g', slicing.cut(NAME, plate))
    with zipfile.ZipFile(slicing.PLATES / (NAME + '.3mf')) as z:
        assert z.testzip() is None
        cfg = json.loads(z.read('Metadata/project_settings.config'))
        assert cfg['filament_ids'] == ['GFL96'] and cfg['filament_colour'] == ['#000000']
        assert cfg['printer_model'] == 'Bambu Lab A1' and cfg['nozzle_diameter'] == ['0.4']
        assert cfg['layer_height'] == cfg['initial_layer_print_height'] == '0.2'
        assert cfg['wall_loops'] == '6' and cfg['enable_support'] == '0'
        assert cfg['brim_type'] == 'no_brim' and cfg['enable_arc_fitting'] == '0'
        info = ET.fromstring(z.read('Metadata/slice_info.config'))
        assert len(info.findall('plate')) == 1
        assert sorted(o.get('name') for o in info.findall('.//object') if o.get('skipped') == 'false') == ['guard.stl', 'knee.stl']
        print('warnings', [w.attrib for w in info.findall('.//warning')])
        (OUT / 'plate.png').write_bytes(z.read('Metadata/plate_1.png'))


    for label, rows in seams.on_plate(NAME):
        worst, layers, spot = seams.stack(rows, lambda x, y: True)
        print(label, worst, layers, spot)
        assert worst <= .4 * layers


if __name__ == '__main__':
    build()
