"""Refuse missing geometry, gaps and collisions before emitting public assets."""
from dataclasses import replace
from math import isfinite
from armature import contact, fit, preflight, walls
from armature.scale import S


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_body(name, body, layer=.2):
    require(body.status().name == 'NoError' and isfinite(body.volume()) and body.volume() > 0
            and len(body.decompose()) == 1, f'{name}: expected one solid')
    contact.require(name, body)
    if name in ('pelvis_front', 'pelvis_back'):
        # Before the plug web starts at 2 mm, even the thinnest tip
        # must belong to the waist, including on custom MCP outlines.
        bed = body.bounding_box()[2]
        for i in range(int(2 / layer)):
            height = (i + .5) * layer
            require(len(body.slice(bed + height).decompose()) == 1,
                    f'{name}: detached waist edge at {height:.2f} mm')
    floating, islands = fit.printability(body, layer)
    require(not floating and not islands, f'{name}: unsupported starts at {islands}')


def printable(part, hand):
    body = part.print_for(hand).scale(S)
    if part.color != 'trim':
        solid = replace(part, supports=None).print_for(hand).scale(S)
        walls.require(part.name, solid)
    check_body(part.name, body)
    if part.color == 'trim':
        check_body(part.name, body, .12)
    return body


def check_motion(armor):
    f = fit.Figure(armor)
    samples = 0
    def clear(motion, volume, limit=.3):
        nonlocal samples
        samples += 1
        require(volume < limit, f'{armor.key}: {motion} overlap {volume:.4g} design mm³')
    for angle in (0, 15, 30, 45, 60, 75, 90, 100):
        for forward in range(0,360,45):
            clear(f'arm {angle}/{forward}', f.arm(angle, forward, True))
    for turn in (0, 30, 60):
        clear(f'waist {turn}', fit.overlap(f.torso_over_hips(turn), f.hips))
    for out in (0, 45, 90):
        for kick in (-60,-30,0,30,60,90,100):
            hip, body = f.leg(out, kick)
            clear(f'leg {out}/{kick}', max(hip,body))
    for bend in (-10,0,30,60,90):
        for twist in (0,30):
            clear(f'knee {bend}/{twist}', f.knee(bend, twist))
    for bend in (-25,0,20,45,75,90):
        for twist in (0,45,90):
            clear(f'elbow {bend}/{twist}', f.elbow(armor.on('forearm'),bend,twist,0,False))
        clear(f'padded elbow {bend}', f.elbow(armor.on('forearm'),bend,90,0,True))
    for pitch,roll in ((-27,0),(27,0),(0,0),(0,-30),(0,30)):
        clear(f'ankle {pitch}/{roll}', f.ankle(armor.end('foot'),pitch,roll),1.5)
    for nod,turn in ((0,0),(-25,0),(25,0),(0,45),(0,90),(0,180)):
        clear(f'neck {nod}/{turn}', f.head(armor.end('head'),nod,turn=turn),1.5)
    return samples


def check_seating(armor):
    rows = preflight.analyze(armor.worn, offset_mm=0, tolerance_mm=.05, step_mm=.5)
    require(len(rows) == 16, 'incomplete preflight')
    for check in rows:
        require(check.status == 'clear', f'{armor.key}: {check}')
    return min(c.gap_mm for c in rows)


def check_mixed(sets):
    # Each joint compares two neighboring sites. Exercise all pairs from the
    # catalog, using the original orientation for each side's relief.
    for a in sets:
        for b in sets:
            if a is b:
                continue
            worn = {**a.worn, **{k: b.worn[k] for k in ('upper_arm', 'pelvis', 'shin')}}
            # Leg travel compares the thigh against both hips and chest.
            # Swap the thigh too for the thigh vs. chest comparison.
            check_motion(replace(a, worn=worn, ends=b.ends))
            check_motion(replace(a, worn={**worn, 'thigh': b.worn['thigh'], 'shin': a.worn['shin']},
                                 ends=b.ends))


def check_cuff(key, part, figures):
    row, = preflight.analyze({'forearm': [part]}, offset_mm=0, tolerance_mm=.05, step_mm=.5)
    require(row.status=='clear', f'{key}: {row}')
    for figure in figures:
        for bend in (-25, 0, 20, 45, 75, 90):
            require(figure.elbow(part.solid, bend, 90, 0, True) < .3, f'{key}: padded elbow {bend}')
