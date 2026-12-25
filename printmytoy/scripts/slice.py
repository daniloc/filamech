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


def check(path, ext, frame_names, count=33, *, color=None, keys=None):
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
        spools = plate_info['filaments']
        require(bool(spools), 'No filament used')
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
                palette = json.loads(z.read('Metadata/project_settings.config'))['filament_colour']
                require(len(config.findall('plate')) == 1, 'Expected a single plate')
                require(len(palette)==1 and (color is None or palette[0]==color.upper()), 'Expected one matching spool')
                used = {s['id'] for s in spools if s['main_used_g']>0}
                require(used==set(range(1,len(palette)+1)), 'Slicer dropped a filament')
                names = set()
                for obj in config.findall('object'):
                    fields = {v.get('key'):v.get('value') for v in obj.findall('metadata')}
                    name = fields['name']
                    names.add(name)
                    require(int(fields['extruder']) in used, f'Invalid filament for {name}')
                    frame = name in frame_names or name.startswith('cap_')
                    require(fields['wall_loops']==('6' if frame else '2') and fields['sparse_infill_density']==('15%' if frame else '10%') and fields['enable_support']=='0','object profile lost')
                    require(fields['layer_height']==('0.12' if name=='visor' else '0.2'), 'layer height lost')
                    require(fields['wall_generator']=='arachne' and fields['sparse_infill_pattern']=='gyroid','process changed')
                    if frame:
                        require(fields['seam_position']=='random','frame seam changed')
                require(len(names)==len(objects)==count and names=={o['name'] for o in objects}, 'missing part')
                if keys is not None:
                    require(names==set(keys), 'part on wrong plate')
        report = dict(seconds=int(plate_info['total_predication']), grams=round(sum(s['total_used_g'] for s in spools),2),
                      warning=warning, studio=bool(proof))
        if proof:
            with ZipFile(work/'proof.3mf') as z:
                code = z.read('Metadata/plate_1.gcode')
        else:
            code = (work/'plate_1.gcode').read_bytes()
        if ext == '3mf':
            require(('; filament_colour = '+';'.join(palette)+'\n').encode() in code, 'G-code lost the palette')
            report['color'] = palette[0]
            report['sockets'] = check_seams(path,code)
            if color is None:
                require(report['sockets']==8,'missing frame starts')
        if not proof:
            require(b'EXECUTABLE_BLOCK_END' in code and len(code)>10000, 'incomplete toolpath')
            if ext=='3mf' and count==1:
                # Studio omits the multi-object start comments for a lone part.
                oid = config.find("plate/model_instance/metadata[@key='identify_id']").get('value')
                require(set(re.findall(rb'^; OBJECT_ID: (\d+)', code, re.M))=={oid.encode()}
                        and b'; FEATURE: Outer wall' in code, 'missing single-object toolpath')
            elif ext=='3mf':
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
            folder = kits/robot['id']
            archive = folder/('colors-3mf.zip' if ext=='3mf' else 'colors.zip')
            require(hashlib.sha256(archive.read_bytes()).hexdigest()==expected, 'artifact changed')
            with ZipFile(archive) as z, tempfile.TemporaryDirectory() as tmp:
                path = folder/('robot.'+ext)
                require(z.read('Alternative/Complete robot - Single color.'+ext)==path.read_bytes(), 'combined plate mismatch')
                report[expected] = check(path,ext,catalog['frame'],robot['pieces'])
                print(path, report[expected],flush=True)
                plates = robot['plates']
                require(sorted(plates[0]['keys'])==sorted(catalog['frame']), 'starter must include both fists')
                proofs = []
                for row in plates:
                    name = row['name']
                    plate = Path(tmp)/('spool.'+ext)
                    plate.write_bytes(z.read(name+'.'+ext))
                    proof = check(plate,ext,catalog['frame'],len(row['keys']),color=row['color'],keys=row['keys'])
                    proofs.append(proof)
                    print(name,proof,flush=True)
                if ext=='3mf':
                    require(proofs[0]['sockets']==8 and all(p['sockets']==0 for p in proofs[1:]),
                            'all eight sockets must be on the starter')
                report[expected]['plates'] = proofs
    with tempfile.TemporaryDirectory() as tmp:
        sample = Path(tmp)/'custom.3mf'
        subprocess.run(['node','--test','--test-name-pattern=One plate preserves','tests/kit.test.js'],
                       cwd=root, env={**os.environ,'PMT_SAMPLE':str(sample)}, check=True)
        print('Mixed editor export', check(sample, '3mf', catalog['frame']), flush=True)
    (kits/'slice-report.json').write_text(json.dumps(report,indent=2))
    # Ship display times on fresh checkouts without treating them as release proof.
    def usage(row):
        return {k:row[k] for k in ('seconds','grams')}
    times = {digest:dict(alternative=usage(row),plates=[usage(p) for p in row['plates']])
             for digest,row in report.items()}
    (root/'src/print-times.json').write_text(json.dumps(times,indent=2)+'\n')


if __name__=='__main__':
    main()
