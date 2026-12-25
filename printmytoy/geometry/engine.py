"""Trusted CAD functions only. A request contains dimensions, never executable geometry."""
import base64
from dataclasses import replace
from functools import lru_cache
import json
from math import isfinite
from pathlib import Path

from armature import armory, body_profiles, catalog, fit, profiles, visor
from armature.parts import SITES as WORN
from armature.scale import real
from armature.sets import sleek
from armature.solids import ex, facet, union
from ..scripts.bake import FAMILIES, mesh
from ..scripts.checks import check_motion, check_seating, printable, require
from . import jet, tools
from .specs import SLOTS, SPECS, PAIR, SITES

ROOT = Path(__file__).resolve().parents[1]
KITS = {r['id']:r['family'] for p in (ROOT/'robots').glob('*.json') if "family" in (r:=json.loads(p.read_text()))}
GRID = ((14,16,18),(14,16,18),(15,17,18),(20,85))


def fields(obj, allowed):
    require(type(obj) is dict and set(obj)<=set(allowed), f'Expected fields {", ".join(allowed)}')


def dimensions(site, supplied):
    limits = SPECS[site]['fields']
    fields(supplied, limits)
    out = {}
    for name,(default,lo,hi) in limits.items():
        value = supplied.get(name, default)
        require(type(value) in (float,int) and isfinite(value) and lo<=value<=hi
                and abs(value*10-round(value*10))<1e-8, f'{site}.{name} must be {lo}–{hi} in 0.1 increments')
        out[name] = value
    return out


def outline(site, shape, dims):
    data = SPECS[site]
    rounding = shape.get('roundness',75)
    require(type(rounding) is int and 0<=rounding<=100, 'roundness must be an integer from 0 to 100')
    creases = shape.get('creases',[])
    require(type(creases) is list and len(creases)<=3 and all(k in data['sections'] for k in creases),
            f"Choose crease names from {data['sections']}")
    values = [round(v*10) for v in dims.values()]
    h = values[2:9:3]
    require(min(h[1]-h[0],h[2]-h[1]) >= round(data['gap']*10),
            f"{site} sections must be at least {data['gap']} mm apart")
    return ([values[i] for i in (0,1,3,4,6,7)] + h + [rounding]*3 +
            [int(name in creases) for name in data['sections']])


def knuckles(d):
    # The new guard grows from inside the existing knuckle land, clear of
    # the wrist, finger bores and bed. The whole guarded fist is one print.
    points = [(real(d[k]/2),y) for k,y in
              [('wristWidth',-6),('knuckleWidth',-8.4),('tipWidth',-11.6)]]
    polygon = points + [(-x,y) for x,y in reversed(points)]
    guard = facet(polygon,8.3,9.3+real(d['rise']),.3,.55)
    hand = catalog.hands()[0].parts[0]
    return [replace(hand, solid=hand.solid+guard)]


def boot(d, faceted):
    bulk = d['bulk']
    require(int(bulk)==bulk,'Use an integer boot bulk')
    stock, = profiles.editors()['foot'][1]('foot',[int(bulk)],gem=faceted)
    # Bevel the toe and heel in plan above the inside bed face.
    # A 1:1 taper only removes material outside the moving socket.
    t = bulk/100
    toe,heel,out = 23+5*t, -15.5-2*t, 11+4*t
    a,b = real(d['toeBevel']),real(d['heelBevel'])
    plan = [(heel,-40),(toe,-40),(toe,out-a),(toe-a,out),(heel+b,out),(heel,out-b)]
    cutter = ex(plan,-60,60).rotate((90,0,0))
    return [replace(stock,solid=stock.solid ^ cutter)]


def sculpt(site, shape):
    allowed = ['dimensions']
    if site!='hand':
        allowed += ['surface']
    if site not in ('foot','hand'):
        allowed += ['roundness','creases']
    if site=='head':
        allowed.append('visor')
    if site=='shin':
        allowed.append('calf')
    fields(shape,allowed)
    require(bool(shape),'Give the new shape at least one parameter')
    d = dimensions(site,shape.get('dimensions',{}))
    surface = shape.get('surface','smooth')
    require(surface in ('smooth','faceted'),'Unknown surface')
    gem = surface=='faceted'
    if site=='hand':
        return knuckles(d)
    if site=='foot':
        return boot(d,gem)
    values = outline(site,shape,d)
    if site=='head':
        lens = shape.get('visor','Capsule')
        require(lens in visor.SHAPES,'Choose Capsule, X, Cross or T')
        values += [visor.SHAPES.index(lens)] + [round(d[k]*10) for k in d if k.startswith('visor')]
    if site=='shin' and 'calf' in shape:
        fields(shape['calf'],d)
        values += outline(site,shape,dimensions(site,{**d,**shape['calf']}))
    # The constructor cuts the actual socket, peg, shell lips and breakaways.
    return armory.resolve(site+('L' if site in PAIR else ''),
                          ['gem' if gem else 'sleek',5,5,0,1,0,*values])


@lru_cache(maxsize=4)
def family(kit):
    require(kit in KITS,'Unknown kit')
    return dict(FAMILIES[KITS[kit]]())


@lru_cache(maxsize=100)
def resolve(site, side, recipe):
    spec = json.loads(recipe)
    fields(spec,['kit','profile','shape','tool'])
    require(spec.get('kit') in KITS,'Unknown source kit')
    if 'tool' in spec:
        require(site=='forearm' and set(spec)=={'kit','tool'}, 'Tools replace the forearm sleeve')
        return tools.build(spec['tool'])
    if 'shape' in spec:
        require('profile' not in spec,'Choose either shape or profile')
        parts = sculpt(site,spec['shape'])
        if site in ('chest','chest_back'):
            # A through-hole in the backing can still be a manifold solid.
            body = parts[0].solid
            require(body.genus() == 0 and len(body.decompose()) == 1,
                    f'{site}: panel must stay continuous over the mounts')
        return parts
    if 'profile' in spec:
        q = spec['profile']
        require(site=='forearm' and type(q) is list and len(q)==4 and
                all(type(v) is int and v in values for v,values in zip(q,GRID)), 'Invalid cuff profile')
        a,b,c,r = q
        sleeve = sleek.build().worn['forearm'][0]
        return [replace(sleeve,solid=sleek.gauntlet([x*10 for x in (a,a,b,b,c,c)]+sleek.HEIGHTS+[r]*3+[0]*3))]
    if site=='hand':
        return catalog.hands()[0].parts
    base = family(spec['kit'])[side or 'left']
    return base.worn[site] if site in WORN else base.end(site).parts


@lru_cache(maxsize=48)
def checked_print(site,hand,recipe):
    rows = []
    for p in resolve(site,hand,recipe):
        body = printable(p,hand)
        if site=='forearm':
            require(fit.overlap(p.solid,fit.bone('forearm'))<4.5,'Forearm grip too tight')
        rows.append(mesh(body))
    return rows


@lru_cache(maxsize=32)
def check_side(recipes):
    parts = {site:resolve(site,side,key) for site,side,key in recipes}
    base = sleek.build(gem=True)
    armor = replace(base,key='custom',worn={k:parts[k] for k in WORN},
                    ends=[replace(base.end(k),parts=parts[k]) for k in ('head','foot')])
    seated=armor
    if len(parts['forearm'])>1:
        # Check the stack as one sleeve on the insertion path. The cap uses
        # the wrist lock, not the sliding bore, and is checked separately.
        stack=tools.check_stack(parts['forearm'])
        sleeve=replace(stack[0], solid=union(p.solid for p in stack))
        seated=replace(armor, worn={**armor.worn,'forearm':[sleeve]})
    else:
        tools.check_wrench_sleeve(armor.on('forearm'))
    return dict(gap=round(check_seating(seated),5), poses=check_motion(armor))


@lru_cache(maxsize=48)
def preview(site, hand, recipe):
    """Reuse the unchanged sections when an agent refines a suit."""
    parts = resolve(site,hand,recipe)
    spec = json.loads(recipe)
    shape = spec.get('shape', {})
    panel = 'shape' in spec and site in ('chest','chest_back') and shape.get('surface','smooth') == 'smooth'
    if panel:
        # Preserve the actual skin topology and explicitly split shading at
        # authored creases, even where the dihedral angle becomes shallow.
        profile = body_profiles.PROFILES[site]
        values = outline(site, shape, dimensions(site,shape.get('dimensions',{})))
        heights = [row[0] for row, crease in zip(profile.sections(values),values[12:15]) if crease]
    rows = []
    for p in parts:
        body = p.marked(hand)
        if p.mirrored(hand):
            body = body.mirror((1,0,0))
        data = mesh(body,not panel and p.name not in ('ring_1', 'cap_cannon', 'cap_accelerator', 'bell_plug'))
        if panel:
            data.append(heights)
        rows.append(dict(key=p.name+('_'+hand if hand else ''),trim=p.color=='trim',
                         mesh=data))
        if p.name in ('cap_cannon', 'cap_accelerator', 'bell_plug'):
            motion = jet.motion(body, spec['tool'].get('jet', jet.DEFAULT),
                                insert=p.name == 'bell_plug', accelerator=p.name == 'cap_accelerator')
            rows[-1]['jetMoves'] = base64.b64encode(motion.tobytes()).decode()
    return rows


def generate(slots, *, preview_only=False):
    require(type(slots) is dict and set(slots)==set(SLOTS),'Expected a complete robot')
    recipes = {k:json.dumps(v,sort_keys=True,separators=(',',':')) for k,v in slots.items()}
    custom = []
    for slot,(site,hand) in SLOTS.items():
        spec = slots[slot]
        require(type(spec) is dict, 'Invalid recipe')
        if site=='hand' and isinstance(slots['forearm'+slot[-1]],dict) and 'tool' in slots['forearm'+slot[-1]]:
            continue
        if 'shape' not in spec and 'tool' not in spec:
            continue
        try:
            rows = preview(site,hand,recipes[slot])
            custom.append(slot)
            yield dict(preview=slot,pieces=rows)
        except ValueError as exc:
            raise ValueError(f'{slot}: {exc}') from exc
    require(custom,'No custom shapes')
    if preview_only:
        return
    outputs = {}
    for slot in custom:
        try:
            outputs[slot] = checked_print(*SLOTS[slot],recipes[slot])
        except ValueError as exc:
            raise ValueError(f'{slot}: {exc}') from exc
    proof = {}
    for suffix in ('L','R'):
        row = tuple((site,hand,recipes[k]) for k,(site,hand) in SLOTS.items() if not hand or k.endswith(suffix))
        try:
            proof[suffix] = check_side(row)
        except ValueError as exc:
            raise ValueError(f'{suffix} side: {exc}') from exc
    yield dict(prints=outputs,checks=proof)
