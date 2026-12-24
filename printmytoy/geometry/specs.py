"""Discoverable dimensions from the Armory generators, expressed in printed mm."""
import json
from pathlib import Path
from armature import profiles, visor

PAIR = ('upper_arm', 'forearm', 'thigh', 'shin', 'foot', 'hand')
SITES = ('head','chest','chest_back','upper_arm','forearm','hand','pelvis','thigh','shin','foot')
SLOTS = {site+suffix:(site, {'L':'left','R':'right','':''}[suffix])
         for site in SITES for suffix in (('L','R') if site in PAIR else ('',))}


def describe():
    specs = {}
    for site, cfg in profiles.editor_data().items():
        if site=='foot':
            continue
        fields = {}
        for i,name in enumerate(cfg['names']):
            for kind,index in [('Width',2*i),('Depth',2*i+1),('Height',6+i)]:
                key = name[0].lower() + name.title().replace(' ','')[1:] + kind
                fields[key] = [n/10 for n in (cfg['defaults'][index],*cfg['limits'][index])]
        specs[site] = dict(fields=fields, sections=list(cfg['names']), gap=cfg['minGap']/10,
                           rows=[[round(float(v),6) for v in row] for row in cfg['rows']],
                           depth=cfg['depth'], symmetricLimit=cfg.get('symmetricLimit'))
    specs['head']['fields'].update({
        key:[v/10 for v in (visor.DEFAULT[i], *visor.LIMITS[i])]
        for i,key in enumerate(('','visorWidth','visorHeight','visorOffset','visorStroke')) if i})
    specs['foot'] = dict(fields={'bulk':[50,0,100],'toeBevel':[3.2,2.8,6.0],'heelBevel':[3.0,2.8,4.5]})
    specs['hand'] = dict(fields={'wristWidth':[5,4,6], 'knuckleWidth':[6,4.4,6.4],
                                  'tipWidth':[4,2,5.6], 'rise':[1.6,.8,3.2]})
    return specs


SPECS = describe()
if __name__=='__main__':
    dest = Path(__file__).resolve().parents[1]/'src'/'profiles.json'
    dest.write_text(json.dumps(SPECS,indent=2)+'\n')
