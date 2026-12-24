"""Separate slide-on rings and blunt, nonfunctional quarter-turn toy caps."""
from math import cos, sin, pi, isfinite
from . import jet, wrist
from armature import fit, rings, reach, skeleton
from armature.parts import Part
from armature.scale import real, S
from armature.solids import ex, hull, rod
from ..scripts.checks import require

PROFILES = ('round','square','hex','octagon')


def validate_tool(tool):
    require(type(tool) is dict and set(tool) in ({'rings','cap'}, {'rings','cap','jet'}) and tool['cap'] in ('wrench','cannon','accelerator'),
            'Choose a wrench, cannon or accelerator cap')
    if 'jet' in tool:
        settings = tool['jet']
        require(tool['cap']!='wrench' and type(settings) is dict and set(settings)==set(jet.DEFAULT)
                and settings['profile'] in PROFILES, 'Choose a valid cap profile')
        for field,lo,hi in [('width',20,30), ('length',16,29), ('bell',8,22)]:
            value = settings[field]
            require(type(value) in (int,float) and lo<=value<=hi and abs(value*10-round(value*10))<1e-7,
                    f'Cap {field} must be {lo}–{hi} mm in tenths')
        require(settings['width']-settings['bell']>=8-1e-7, 'Leave 4 mm per side for the cowl and gap')
    rows = tool['rings']
    require(type(rows) is list and 2<=len(rows)<=5,'Use 2–5 rings')
    total = 0
    for i,row in enumerate(rows):
        required={'profile','height','thickness'}
        require(type(row) is dict and required<=set(row)<=required.union({'flare'} if not i else set()) and row['profile'] in PROFILES,
                'Choose round, square, hex or octagon')
        # Both rims can reach 12.4 mm to a flat. The short rings start
        # 0.7 mm closer to the axis and never surround the elbow joint.
        for field,lo,hi in [('height',19 if not i else 2,26 if not i else 9),('thickness',1.6,6.7 if i else 3.4)]:
            n = row[field]
            require(type(n) in (float,int) and isfinite(n) and lo<=n<=hi and abs(n*10-round(n*10))<1e-7,
                    f'Ring {i+1} {field} must be {lo}–{hi} mm in tenths')
        if 'flare' in row:
            flare=row['flare']
            require(type(flare) in (float,int) and isfinite(flare) and row['thickness']<=flare<=6
                    and abs(flare*10-round(flare*10))<1e-7, 'Collar flare must be between wall thickness and 6 mm')
        total += round(row['height']*10)
    require(total==280,'Ring heights must total 28 mm from elbow to wrist')


def band(profile, low, high, radius, bevel=.55):
    if profile=='square':
        return rings.block(low,high,radius,bevel,2.5)
    n={'round':64,'hex':6,'octagon':8}[profile]
    def slice_at(r,a,b):
        # Dimension to flats so a change of profile never shrinks the bore wall.
        angles = [(2*i+1)*pi/n for i in range(n)]
        points = [(r*cos(t)/cos(pi/n),r*sin(t)/cos(pi/n)) for t in angles]
        return ex(points,a,b).rotate((-90,0,0))
    return hull(slice_at(radius,low+bevel,high-bevel),slice_at(radius-bevel,low,high))


def wrench():
    # Print on both jaw tips. The sloped inside shoulders meet at a short
    # bridge. The collar grows out of the handle, leaving the post vertical.
    outline=[(-14,-31),(14,-31),(14,-18),(7,-10),(7,-3),(-7,-3),(-7,-10),(-14,-18)]
    jaw = ex(outline,-6,6) - ex([(-7,-34),(7,-34),(7,-23),(1,-17),(-1,-17),(-7,-23)],-8,8)
    # Start inside the 14 x 12 handle and flare 4.25 over 4.5 units.
    # The top bevel, wrist seat and locking post stay unchanged.
    collar = hull(rod(5.75,(0,-9.5,0),'y',1,48),
                  rod(10,(0,-5,0),'y',4,48),
                  rod(8,(0,-1,0),'y',1,48))
    return wrist.attach((jaw+collar).translate((0,rings.WRIST,0)))


def check_wrench_sleeve(sleeve):
    # The jaw collar ends at the wrist plane. The sleeve must finish
    # before it, and its bore must leave the rotating post clear.
    require(sleeve.bounding_box()[1] >= rings.WRIST, 'Sleeve extends over wrench seat')
    post = rod(skeleton.LOCK_R+real(.05), (0,rings.WRIST,0), 'y',skeleton.SHAFT_LEN,48)
    require(fit.overlap(post, sleeve)<.01, 'Sleeve blocks the wrench post')


def build(tool):
    validate_tool(tool)
    parts=[]
    low=rings.STACK_END
    for i,row in reversed(list(enumerate(tool['rings']))):
        high=low+real(row['height'])
        radius=real((6.4 if not i else 5.7)+row['thickness'])
        blank=band(row['profile'],low,high,radius)
        if not i and row.get('flare',0)>row['thickness']:
            # Only the wrist-side 7 mm may flare. This leaves at least 12 mm
            # around the moving elbow and puts the wide end on the bed.
            rim=band(row['profile'],low,low+real(3),real(6.4+row['flare']))
            neck=band(row['profile'],low+real(5),low+real(7),radius)
            blank+=hull(rim,neck)
        # The original Brick has an interference fit at the cup flare and
        # bore corners. Relieve these locally, retaining only the crush ribs.
        solid=blank-rings.hole(low-1,high+1).scale((1,1,1.04))
        if not i:
            solid-=reach.elbow_bowl(-5.2)
        solid+=rings.ribs(low,high)
        parts.append(Part('ring_'+str(i+1),solid,lay='stand'))
        low=high
    parts.reverse()
    if tool['cap']=='wrench':
        return [*parts, Part('cap_wrench',wrench(),lay='stand')]
    settings = tool.get('jet',jet.DEFAULT)
    return [*parts, Part('bell_plug',jet.plug(**settings),lay='stand'),
            Part('cap_'+tool['cap'], jet.cannon(**settings, accelerator=tool['cap']=='accelerator'), lay='stand')]


def check_plug(cap, insert):
    """Check the lead-in, light crush fit and positive stop in printed units."""
    def interference(distance):
        return fit.overlap(cap,insert.translate((0,real(distance),0))) * S**3

    require(abs(cap.bounding_box()[1]-insert.bounding_box()[1])<real(.01),
            'Bell plug must sit flush')
    seated = interference(0)
    require(interference(-2)<.001 and .02<seated<.25 and
            all(interference(offset) <= seated+.005 for offset in (-1.5,-1,-.5)),
            'Check bell plug grip and insertion')
    require(interference(.2)>seated+.4, 'Missing bell plug stop')


def check_stack(parts):
    """Exercise sleeve insertion, the bell press fit and the keyed wrist lock."""
    *stack,cap = parts
    if cap.name in ('cap_cannon', 'cap_accelerator'):
        plug = stack.pop()
        require(plug.name == 'bell_plug', 'Missing bell plug')
        check_plug(cap.solid, plug.solid)
    core=fit.bone('forearm')
    for p in stack:
        for distance in (0,3,8,15,25):
            require(fit.overlap(p.solid.translate((0,-distance,0)),core)<4.5,p.name+' jams on the core')
    first=stack[0].solid
    require(fit.overlap(first.translate((0,1,0)),core)>fit.overlap(first,core)+.5,'Missing elbow stop')
    for a,b in zip(stack, [*stack[1:],cap]):
        require(fit.overlap(a.solid,b.solid)<.01,'Overlapping stack pieces')
    wrist.check(cap.solid, core)
    return stack
