"""Exercise the actual downloadable files in an isolated Bambu Studio CLI. Never dispatch prints."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from armature.solids import read_stl
from armature.slicing import PROFILES, STUDIO
from .checks import require
from .seam_check import check_seams


def check(path, ext, frame_names, count=33):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        extra = []
        if ext=='stl':
            settings = json.loads((PROFILES/'process_0.20.json').read_text())
            settings.update(wall_loops='6',sparse_infill_density='15%',sparse_infill_pattern='gyroid',wall_generator='arachne',seam_position='random',outer_wall_speed=['50'],bridge_speed=['25'],enable_support='0',brim_type='no_brim')
            (work/'process.json').write_text(json.dumps(settings))
            extra = ['--load-settings',f"{PROFILES/'machine_a1_0.4.json'};{work/'process.json'}",'--load-filaments',PROFILES/'filament_pla_basic.json','--curr-bed-type','Textured PEI Plate']
        proof = ['--export-3mf', 'proof.3mf'] if '--studio' in sys.argv else []
        args = [STUDIO, '--datadir', tmp, *extra, '--orient', '0', '--arrange', '0',
                '--slice', '0', *proof, '--outputdir', tmp, path]
        run = subprocess.run(args, cwd=tmp, capture_output=True, timeout=120)
        require(run.returncode==0, (run.stderr+run.stdout)[-900:])
        result = json.loads((work/'result.json').read_text())
        require(result['return_code']==0, result['error_string'])
        plate_info, = result['sliced_plates']
        spool, = plate_info['filaments']
        warning = plate_info.get('warning_message', '')
        require('floating' not in warning.lower(), f'{path.name}: {warning}')
        require(not any('support' in feature.lower() and seconds>0
                        for feature,seconds in plate_info['feature_type_times'].items()), 'added supports')
        objects = plate_info.get('objects', [])
        if ext=='stl':
            # Studio omits the object list for an imported single STL.
            body = read_stl(path)
            x,y,z,X,Y,Z = body.bounding_box()
            require(min(x,y)>=0 and max(X,Y)<=256 and abs(z)<.01 and Z>0, 'STL outside bed')
            require(len(body.decompose())==count, 'incomplete STL')
        for obj in objects:
            b = obj['bbox']
            require(min(b['x'],b['y'])>=0 and abs(b['z'])<.01 and b['x']+b['width']<=256
                    and b['y']+b['depth']<=256 and obj['triangle_count']>0, f"off bed: {obj}")
        if ext=='3mf':
            with ZipFile(path) as z:
                config = ET.fromstring(z.read('Metadata/model_settings.config'))
                names = set()
                for obj in config.findall('object'):
                    fields = {v.get('key'):v.get('value') for v in obj.findall('metadata')}
                    name = fields['name']
                    names.add(name)
                    frame = name in frame_names or name.startswith('cap_')
                    require(fields['wall_loops']==('6' if frame else '2') and fields['sparse_infill_density']==('15%' if frame else '10%') and fields['enable_support']=='0','object profile lost')
                    require(fields['layer_height']==('0.12' if name=='visor' else '0.2'), 'layer height lost')
                    require(fields['wall_generator']=='arachne' and fields['sparse_infill_pattern']=='gyroid','process changed')
                    if frame:
                        require(fields['seam_position']=='random','frame seam changed')
                require(len(names)==len(objects)==count and names=={o['name'] for o in objects}, 'missing part')
        report = dict(seconds=int(plate_info['total_predication']), grams=round(spool['total_used_g'],2),
                      warning=warning, studio=bool(proof))
        if proof:
            with ZipFile(work/'proof.3mf') as z:
                code = z.read('Metadata/plate_1.gcode')
        else:
            code = (work/'plate_1.gcode').read_bytes()
        if ext == '3mf':
            report['sockets'] = check_seams(path,code,Path(__file__).resolve().parents[1]/'public/kits')
        if not proof:
            require(b'EXECUTABLE_BLOCK_END' in code and len(code)>10000, 'incomplete toolpath')
            if ext=='3mf':
                require(len(set(re.findall(rb'; start printing object[^\n]+', code)))==len(objects),'missing toolpaths')
            return report
        with ZipFile(work/'proof.3mf') as z:
            plate, = ET.fromstring(z.read('Metadata/slice_info.config')).findall('plate')
            meta = {v.get('key'):v.get('value') for v in plate.findall('metadata')}
            require(meta['outside']==meta['support_used']=='false','outside bed or added supports')
            require(len(z.read('Metadata/plate_1.gcode'))>10000,'empty plate')
            if ext=='3mf':
                require(len(plate.findall('object'))==count,'missing parts')
                objects = ET.fromstring(z.read('Metadata/model_settings.config')).findall('object')
                require(len(objects)==count,'lost project objects')
                for obj in objects:
                    fields = {v.get('key'):v.get('value') for v in obj.findall('metadata')}
                    frame = fields['name'] in frame_names or fields['name'].startswith('cap_')
                    require(fields['wall_loops']==('6' if frame else '2') and fields['sparse_infill_density']==('15%' if frame else '10%') and fields['enable_support']=='0','object profile lost')

            return report


def main():
    root = Path(__file__).resolve().parents[1]
    kits = root/'public/kits'
    report = {}
    catalog = json.loads((kits/'catalog.json').read_text())
    for robot in catalog['robots']:
        for ext,expected in robot['files'].items():
            path = kits/robot['id']/('robot.'+ext)
            require(hashlib.sha256(path.read_bytes()).hexdigest()==expected, 'artifact changed')
            report[expected] = check(path, ext, catalog['frame'],robot['pieces'])
            print(path,report[expected],flush=True)
        with ZipFile(kits/robot['id']/'colors.zip') as z, tempfile.TemporaryDirectory() as tmp:
            guide = z.read('Print guide.txt').decode()
            total = 0
            for label in robot['filaments'].values():
                count = int(re.search(re.escape(label)+r' \((\d+) pieces?\)',guide).group(1))
                total += count
                plate = Path(tmp)/'spool.stl'
                plate.write_bytes(z.read(label+'.stl'))
                print(label, check(plate,'stl',catalog['frame'],count),flush=True)
            require(total==robot['pieces'],'incomplete color plates')
    with tempfile.TemporaryDirectory() as tmp:
        sample = Path(tmp)/'custom.3mf'
        subprocess.run(['node','--test','--test-name-pattern=One plate preserves','tests/kit.test.js'],
                       cwd=root, env={**os.environ,'PMT_SAMPLE':str(sample)}, check=True)
        print('Mixed editor export', check(sample, '3mf', catalog['frame']), flush=True)
    (kits/'slice-report.json').write_text(json.dumps(report,indent=2))
    # Ship display times on fresh checkouts without treating them as release proof.
    times = {digest: row['seconds'] for digest, row in report.items()}
    (root/'src/print-times.json').write_text(json.dumps(times,indent=2)+'\n')


if __name__=='__main__':
    main()
