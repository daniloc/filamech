"""Check the actual frame toolpaths, including both copies of each socket."""
import base64
import gzip
import json
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
from armature import joint, seams
from armature.scale import S
from .checks import require


def check_seams(path, code, kits):
    with ZipFile(path) as project:
        config = ET.fromstring(project.read('Metadata/model_settings.config'))
        model = ET.fromstring(project.read('3D/3dmodel.model'))
    starts = seams._starts(code.decode().splitlines())
    names = {o.get('id'): o.find("metadata[@key='name']").get('value') for o in config.findall('object')}
    transforms = {o.get('objectid'): np.fromstring(o.get('transform'),sep=' ').reshape(4,3)
                  for o in model.findall('{*}build/{*}item')}
    checked = 0
    for instance in config.find('plate').findall('model_instance'):
        info = {m.get('key'):m.get('value') for m in instance.findall('metadata')}
        oid = info['object_id']
        name = names[oid]
        if name not in {f'{k}_{n}' for k in ('thigh','shin','upper_arm','forearm') for n in (1,2)}:
            continue
        mat = transforms[oid]
        require(np.allclose(mat[:3], np.eye(3)), 'unexpected part rotation')
        rows = np.asarray(starts[int(info['identify_id'])])
        rows[:,1:3] -= mat[3,:2]
        # Canonical 3MFs center each local mesh before placement. The custom
        # packer retains the original print-space origin instead.
        if path.name=='robot.3mf':
            raw = json.loads(gzip.decompress((kits/(name+'.part')).read_bytes()))[0]
            pts = np.frombuffer(base64.b64decode(raw),dtype='<f4').reshape(-1,3)
            rows[:,1:3] += (pts.min(axis=0)[:2]+pts.max(axis=0)[:2])/2
        region = lambda x,y: -joint.SLOT_BACK*S-2 < y < .5
        peak,layers,at = seams.stack(rows,region)
        require(0<peak<=.4*layers, f'{name}: {peak}/{layers} starts at {at}')
        checked += 1
    require(checked==8, 'missing frame starts')
    return checked
