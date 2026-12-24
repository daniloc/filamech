"""Build one consistent set of display assets and print files from the named recipes."""
import base64
from dataclasses import replace
import gzip
import hashlib
import io
from itertools import product
import json
from pathlib import Path
import re
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from armature import ball_ties, catalog, contact, fit, project, skeleton, slicing, solids
from armature.sets import sleek
from armature.scale import S
from .checks import check_cuff, check_mixed, check_body, check_motion, check_seating, printable, require
from .maintenance import service

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = {'service': service, 'gem': lambda: [(s, sleek.build(gem=True)) for s in ('left','right')]}
PAIRS = {'upper_arm','forearm','thigh','shin','foot'}
SETTINGS = dict(wall_loops='6', sparse_infill_density='15%', seam_position='random',
                outer_wall_speed='50', bridge_speed='25')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def compressed(value):
    return gzip.compress(json.dumps(value,separators=(',',':')).encode(),compresslevel=4,mtime=0)


def mesh(body, preview=False):
    m = (body.simplify(.085) if preview else body).to_mesh()
    def encode(arr):
        return base64.b64encode(arr.tobytes()).decode()
    return [encode(m.vert_properties[:,:3].astype('<f4')),encode(m.tri_verts.astype('<u4'))]


def skeleton_parts(stage):
    all_parts = catalog.printables()
    bodies, view = [], {}
    ties = 0
    for item in slicing.plates()['figure_bones']['parts']:
        path, _, count = item.partition(' x')
        name = path.split('/')[-1]
        raw = all_parts[path]
        contact.require(path, raw)
        tied = ball_ties.attach(name, raw)
        if name == 'upper_arm':
            # The subtraction also leaves two isolated slivers under the ball.
            # Only the connected grip moves in the removal drawing.
            grip = max((tied-raw).decompose(), key=lambda part: part.volume())
            (stage/'tab.bin').write_bytes(compressed([mesh(raw), mesh(grip)]))
        check_body(path, tied)
        n = int(count or 1)
        ties += n*len(ball_ties.anchors(name))
        for idx in range(n):
            bodies.append((name+('_'+str(idx+1) if n>1 else ''),tied))
    for name in skeleton.BONES:
        view[name] = mesh(catalog.bone(name), True)
    view['reactor'] = mesh(skeleton.reactor(True), True)
    view['fist'] = mesh(catalog.hands()[0].parts[0].solid, True)
    require(len(bodies)==13 and ties==11,'frame inventory changed')
    return bodies, view


def pieces(armor, hand):
    for name in [*armor.worn, 'head','foot']:
        if hand=='right' and name not in PAIRS:
            continue
        side = hand if name in PAIRS else ''
        slot = name + side[:1].upper()
        parts = armor.worn[name] if name in armor.worn else armor.end(name).parts
        for p in parts:
            key = p.name + ('_'+side if side else '')
            yield slot, key, p, side


def write_project(items, name, frame_names):
    # One spool and a stable object id for every piece, with stronger frame settings.
    color = '#F6F6F2'
    laid = [project.Item(k,m,color,k=='visor') for k,m in items]
    output = io.BytesIO()
    with ZipFile(io.BytesIO(project.write(laid,{color:name}))) as src, ZipFile(output,'w') as dst:
        for key in src.namelist():
            data = src.read(key)
            if key == 'Metadata/model_settings.config':
                xml = ET.fromstring(data)
                require(len(xml.findall('plate'))==1 and len(xml.findall('object'))==len(items),'3MF inventory')
                # The packer outputs objects in placement order. Assign by stable name.
                for obj in xml.findall('object'):
                    if obj.find("metadata[@key='name']").get('value') not in frame_names:
                        continue
                    for setting,value in SETTINGS.items():
                        field = obj.find(f"metadata[@key='{setting}']")
                        if field is None:
                            field = ET.SubElement(obj,'metadata',key=setting)
                        field.set('value',value)
                data = ET.tostring(xml)
            from zipfile import ZipInfo
            dst.writestr(ZipInfo(key),data,compress_type=ZIP_DEFLATED,compresslevel=4)
    return output.getvalue()


def plate(items, dst, name, frame_names, count):
    require(len(items)==len(dict(items))==count,'missing or duplicate objects')
    bounds = [m.bounding_box() for _,m in items]
    sizes = [(b[3]-b[0], b[4]-b[1]) for b in bounds]
    layout, = project.arrange(sizes)
    placed = []
    for i, (_,m) in enumerate(items):
        x,y = layout[i]
        a,b,c,u,v,_ = bounds[i]
        placed.append(m.translate((x-(a+u)/2,y-(b+v)/2,-c)))
    body = solids.union(placed)
    require(len(body.decompose())==count, 'touching prints')
    (dst/'robot.stl').write_bytes(solids.stl_bytes(body))
    reopened = solids.read_stl(dst/'robot.stl')
    require(len(reopened.decompose())==count and abs(reopened.volume()-body.volume()) < .1,'STL round trip')
    project_bytes = write_project(items,name,frame_names)
    with ZipFile(io.BytesIO(project_bytes)) as archive:
        config = ET.fromstring(archive.read('Metadata/model_settings.config'))
        assigned = {o.find("metadata[@key='name']").get('value') for o in config.findall('object')
                    if o.find("metadata[@key='wall_loops']").get('value') == '6'}
        require(assigned == frame_names, '3MF frame settings mismatch')
    (dst/'robot.3mf').write_bytes(project_bytes)
    return [round(float(x),2) for x in np.subtract(body.bounding_box()[3:],body.bounding_box()[:3])]


def export_mesh(dst, body):
    (dst.with_suffix('.part')).write_bytes(compressed(mesh(body)))


def cleanup(dst, p, body, side):
    # Separate the removable web and rim for the illustrated guide.
    # Use the same transforms as the plate, without changing the print.
    aids = p.supports.decompose()
    require(len(aids) == 2, 'check guide web and rim')
    _, rim = sorted(aids, key=lambda m: m.bounding_box()[1])
    shell = replace(p, supports=rim).print_for(side).scale(S)
    (dst/'cleanup.bin').write_bytes(compressed([mesh(shell), mesh(body-shell)]))


def bake_design(dst, slots, bones):
    # Use the same constructors, print checks and complete assembly proof as live edits.
    from ..geometry.engine import generate, resolve, SLOTS
    def unpaint(value):
        if isinstance(value, dict):
            return {k:unpaint(v) for k,v in value.items() if k not in ('color','plugColor')}
        if isinstance(value, list):
            return [unpaint(v) for v in value]
        return value
    specs = unpaint(slots)
    view = {}
    for row in generate(specs):
        if 'preview' in row:
            view[row['preview']] = row['pieces']
    items = [(key,m) for key,m in bones if not key.startswith('fist_')]
    count = 33
    for slot,spec in specs.items():
        if 'tool' in spec:
            tool = spec['tool']
            count += len(tool['rings']) - 1 + int(tool['cap']=='cannon')
        if slot.startswith('hand') and 'tool' in specs['forearm'+slot[-1]]:
            continue
        site,hand = SLOTS[slot]
        parts = resolve(site,hand,json.dumps(spec,sort_keys=True,separators=(',',':')))
        for piece,p,data in zip(view[slot],parts,row['prints'][slot],strict=True):
            key = piece['key']
            body = p.print_for(hand).scale(S)
            items.append((key,body))
            (dst/(key+'.part')).write_bytes(compressed(data))
            if key == 'shin_front_left':
                cleanup(dst,p,body,hand)
    checks = {side:row['checks'][side[0].upper()] for side in ('left','right')}
    return items,view,checks,count


def bake_robot(stage, recipe, bones, sets):
    dst = stage/recipe['id']
    dst.mkdir()
    print('Checking',recipe['id'],flush=True)
    if 'slots' in recipe:
        items,view,checks,count = bake_design(dst,recipe['slots'],bones)
    else:
        family = recipe['family']
        items, view, checks, count = bones.copy(), {}, {}, 33
        for hand,armor in FAMILIES[family]():
            sets[hand].append(armor)
            checks[hand] = dict(gap=round(check_seating(armor),5), poses=check_motion(armor))
            for slot,key,p,side in pieces(armor,hand):
                try:
                    body = printable(p,side)
                except ValueError as e:
                    raise ValueError(f'{key} ({hand}): {e}') from e
                items.append((key,body))
                export_mesh(dst/key, body)
                if key == 'shin_front_left':
                    cleanup(dst,p,body,side)
                view.setdefault(slot,[]).append(dict(key=key,trim=p.color=='trim',mesh=mesh(p.solid,True)))
    (dst/'model.bin').write_bytes(compressed(view))
    frame_names = {key for key,_ in bones}
    reinforced = {k for k,_ in items if k in frame_names or k.startswith('cap_')}
    size = plate(items,dst,recipe['name'],reinforced,count)
    files = {ext:digest((dst/('robot.'+ext)).read_bytes()) for ext in ('3mf','stl')}
    print(recipe['id'],checks,size,files,flush=True)
    return dict(**recipe,files=files,pieces=count,dimensions=size,checks=checks)


def cuffs(stage, figures):
    # Every combination is built by the Armory generator and checked before becoming a selectable part.
    path = stage/'cuffs'
    path.mkdir()
    template = sleek.build().worn['forearm'][0]
    for wrist,middle,elbow,curve in product((14,16,18),(14,16,18),(15,17,18),(20,85)):
        key = f'{wrist}-{middle}-{elbow}-{curve}'
        values = [x*10 for x in (wrist,wrist,middle,middle,elbow,elbow)] + sleek.HEIGHTS + [curve]*3 + [0]*3
        p = replace(template,solid=sleek.gauntlet(values))
        body = printable(p,'')
        require(fit.overlap(p.solid, fit.bone('forearm')) < 4.5, key+' grip')
        check_cuff(key, p, figures)
        (path/(key+'.bin')).write_bytes(compressed(mesh(p.solid,True)))
        export_mesh(path/key,body)


def bake():
    public = ROOT/'public'
    public.mkdir(exist_ok=True)
    recipes = [json.loads(p.read_text()) for p in sorted((ROOT/'robots').glob('*.json'))]
    recipes.sort(key=lambda r:r['number'])
    require([r['number'] for r in recipes]==list(range(1,len(recipes)+1)), 'invalid kit sequence')
    require(recipes and len(set(r['id'] for r in recipes))==len(recipes), 'missing or duplicate robot')
    with tempfile.TemporaryDirectory(dir=ROOT,prefix='.staging-') as tmp:
        stage = Path(tmp)/'kits'
        stage.mkdir()
        bones, view = skeleton_parts(stage)
        (stage/'frame.bin').write_bytes(compressed(view))
        for key,body in bones:
            export_mesh(stage/key,body)
        robots = []
        sets = {'left': [], 'right': []}
        for recipe in recipes:
            require(re.fullmatch('[a-z][a-z0-9-]*',recipe['id']), 'unsafe robot id')
            require(len(recipe['colors'])==4 and all(re.fullmatch('#[0-9a-fA-F]{6}',c) for c in recipe['colors']), 'invalid palette')
            require(isinstance(recipe['revision'],int) and recipe['revision']>0, 'invalid revision')
            robots.append(bake_robot(stage,recipe,bones,sets))
        print('Checking custom profiles',flush=True)
        for variants in sets.values():
            check_mixed(variants)
        cuffs(stage,[fit.Figure(a) for variants in sets.values() for a in variants])
        manifest = dict(robots=robots,frame=[k for k,_ in bones],version=1)
        (stage/'catalog.json').write_text(json.dumps(manifest,indent=2))
        for p in stage.rglob('*'):
            require(p.stat().st_size < 25*1024*1024, f'oversize asset: {p.name}')
        prev = public/'kits'
        if prev.exists():
            report = prev/'slice-report.json'
            if report.exists():
                results = json.loads(report.read_text())
                hashes = {h for r in robots for h in r['files'].values()}
                if hashes == set(results):
                    (stage/'slice-report.json').write_bytes(report.read_bytes())
            prev.rename(Path(tmp)/'last')
        stage.rename(prev)
        print('Catalog ready', flush=True)


if __name__ == '__main__':
    bake()
