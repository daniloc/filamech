"""Concept study of panel layout on the boxy armor, run from repo root."""
from armature import skeleton as K, hands, shells, sets
from armature.sets import sleek
from armature.fit import bone
from armature.solids import box, union, ex, chamfer_pts, hull
from manifold3d import Manifold as M, CrossSection as CS, JoinType
import numpy as np,itertools,subprocess,zlib,struct,base64,json,shutil
from pathlib import Path
src=Path(__file__).resolve().parent
out=src.parents[1]/"out/armory/Maintenance-study"
def case(x,X,y,Y,z,Z,r=1):
 a=np.array([x,y,z]);b=np.array([X,Y,Z])
 return M.hull_points(np.array([np.where(mask,b-shift,a+shift) for mask in itertools.product([0,1],repeat=3) for shift in set(itertools.permutations([0,r,r]))],float))
def rect(x,X,y,Y,r=.5):
 return chamfer_pts(x,X,y,Y,min(r,(X-x)*.45,(Y-y)*.45))
def pad(poly,d):
 return CS([poly]).offset(d,JoinType.Miter).to_polygons()[0]
def solid(p,z,d=.99,lip=.27):
 # Convex pocket with a highlight around its lip.
 q=pad(p,-lip)
 return M.hull_points(np.array([(x,y,l) for l,ps in ((z+.8,p),(z,p),(z-lip,q),(z-d,q)) for x,y in ps],float))
def hatch(p,z,r=.96,d=1.14,setback=.18):
 return ex(p,z-d,z+.9)-ex(p,z-d-.2,z+1.1,-r) + ex(p,z-setback,z+.5)
def screw(x,y,z,r=1.1):
 return M.cylinder(1.7,r,r,16).translate((x,y,z-1.05))
def bolt(x,y,z):
 return screw(x,y,z,1.45)-M.cylinder(2,.74,.74,6).translate((x,y,z-1.4))
def slot(x,X,y,z,w=1.38,d=1.4):
 return solid(rect(x,X,y-w/2,y+w/2,.34),z,d,.20)
def bank(x,X,y,Y,z,n,vertical=False):
 m=solid(rect(x,X,y,Y,1.25),z,.63,.36)
 if vertical:
  for a in np.linspace(x+1.7,X-1.7,n):m+=solid(rect(a-.68,a+.68,y+1.3,Y-1.3,.3),z-.62,1.24,.16)
 else:
  for a in np.linspace(y+1.7,Y-1.7,n):m+=slot(x+1.2,X-1.2,a,z-.62)
 return m
def port(x,y,z,r=5.8):
 def cyl(a,b,dep,n=36):return M.cylinder(dep+.08,a,b,n).translate((x,y,z-dep))
 ann=cyl(r-.68,r,1.52,8)-cyl(r-2.04,r-2.46,1.72)
 return ann+cyl(r-3,r-2.7,1.42,8)+cyl(r,r,.22,8)
def segment(a,b,z,w=1.05,d=1.08):
 return hull(*(M.cylinder(d+2,w/2,w/2,8).translate((x,y,z-d)) for x,y in (a,b)))
def path(ps,z,w=1.05,d=1.08):
 return union(segment(a,b,z,w,d) for a,b in zip(ps,ps[1:]))
def hatchA(z):
 p=[(-15,14),(-12,11),(0,11),(0,18),(5,23),(5,35),(2,38),(-15,38)]
 door=hatch(p,z,1,1.31,.15)
 # Two continuous hinge lands interrupt the cut.
 for h in (18,31):
  door-=box(-16,-12,h-1.9,h+1.9,z-3,z+2)
 return door
def chest(i,z,level=3):
 a=[];b=[];c=[]
 if i==1:
  a=[hatchA(z)]
  b=[solid(rect(-1.3,2.9,25,32,1),z,1.68,.42)-box(-.7,2.6,28.4,30.15,z-2,z-.56),
     bank(7,15.15,13,23.5,z,4)]
  c=[slot(-11.8,-5,34.7,z),screw(-11.4,14.8,z),screw(1.2,34.8,z),bolt(12.4,35,z),bolt(12.4,30.7,z)]
  for h in (18,31):c+=[segment((-12.55,h-1.9),(-12.55,h+1.9),z,.94)]
 elif i==2:
  a=[hatch([(-14.5,9),(12,9),(14.5,11.5),(14.5,27),(-10.5,27),(-14.5,23)],z,1.05,1.22,.28)]
  b=[bank(-10.9,11.4,12.3,23.9,z-.28,8,True),solid(rect(-14.4,-4.2,32,38.5,.7),z,1.35,.32)]
  b[-1]-=box(-12.95,-9.4,32.8,37.7,z-1.9,z-.46)
  c=[screw(12,36.5,z),screw(7.6,36.5,z),slot(-1.2,13,31,z,1),slot(-1.2,6,33,z,1)]
 elif i==3:
  a=[path([(-19,16),(-10.6,16),(-7,19.6),(-7,34),(-2.8,38.2),(9,38.2),(13,34.2),(18,34.2)],z,1.08)]
  b=[port(3,27.25,z,7.34),path([(3,6),(3,14),(7,18),(18.5,18)],z,3.2,1.35)]
  b[-1]-=path([(3,5),(3,14),(7,18),(19,18)],z+.1,1.32,2)
  c=[solid(rect(-14.5,-10.4,22.7,35,.8),z,1.34),screw(-12.4,19.7,z),bolt(-11.4,11.8,z)]
  c += [slot(9,14,y,z,1.14) for y in [10.5,12.9]]
 return union((a if level>=1 else [])+(b if level>=2 else [])+(c if level>=3 else []))
def side(p): return p.rotate((0,90,0))
def left(p): return p.rotate((0,-90,0))
def rear(m):
    """Draw in the viewer's coordinates looking at the back of the robot."""
    return m.rotate((0, 180, 0))


def exhaust(z):
    """Blind, swept fan slots around a hex cap. The rim sits on a second step."""
    def disk(radius, depth):
        return M.cylinder(depth+.2, radius, radius, 64).translate((0, 0, z-depth))

    rim = disk(10.3, 1.08) - disk(9.25, 1.3)
    tray = disk(8.3, .63) - disk(2.8, .83)
    blade = [(3.6, -.3), (6, -2.9), (6.9, -3.1), (7.5, -.6),
             (7.1, .1), (3.6, 1.35)]
    vents = union(ex(blade, z-2.22, z+.15).rotate((0, 0, a))
                  for a in range(0, 360, 40))
    return rim + tray + vents + bolt(0, 0, z)


def power_lines(points, z):
    return path(points, z, 3.35, 1.12) - path(points, z+.1, 1.3, 1.5)


def backplate(i):
    # Fit the narrowest flat face. The broad chamfers start at x=±13.3.
    z = 11.7
    if i == 1:
        # A slide-out pack, with a finger pull and a short status strip.
        outline = [(-11.9, 15), (-9.1, 12.2), (4.3, 12.2), (6.6, 14.5),
                   (6.6, 33), (3.4, 36.2), (-10.4, 36.2), (-11.9, 34.7)]
        pack = hatch(outline, z, 1.15, 1.38, .27)
        pull = solid(rect(-8.8, 3.5, 26.7, 32.8, 1.4), z-.27, 1.86, .46)
        pull -= box(-7.8, 2.5, 29.1, 31.4, z-2.6, z-.66)
        marks = union(slot(8.4, 12, y, z, 1.4, 1.05) for y in (18, 20.6, 23.2))
        return (pack + pull + marks + bolt(10.1, 33.5, z) + bolt(10.1, 14, z)
                + slot(-8.6, 3.3, 17.3, z, 2.4, 1.33)
                + slot(-7.7, -2.3, 21, z, 1.12, 1.25))
    if i == 2:
        fan = exhaust(z).translate((0, 25.8, 0))
        screws = union(screw(x, y, z, 1.03) for x in (-10.55, 10.55)
                       for y in (18.3, 34.4))
        return fan + screws + slot(-11.6, 3, 13.3, z, 1.55) + slot(4.5, 11.6, 13.3, z, 1.55)
    if i == 3:
        # Pair the body socket with a smaller return and a dogleg conduit.
        feed = power_lines([(-4.55, 22.35), (-4.55, 19.55), (-1.65, 16.65), (2.7, 16.65)], z)
        pins = union(screw(x, y, z-1.41, 1.03) for x, y in
                     [(-4.55, 30.55), (-6.35, 27.35), (-2.75, 27.35)])
        return (port(-4.55, 28.5, z, 7.05) + port(6.7, 16.65, z, 5.03)
                + pins + feed + path([(1.5, 36.4), (5.6, 32.3), (5.6, 26.7), (8, 24.3), (12, 24.3)], z)
                + bolt(10, 34.8, z) + slot(-11.7, -8.4, 13.8, z)
                + slot(-11.7, -8.4, 16.5, z))
    raise ValueError(i)


def rear_trim(i, k):
    """Small echoes on the shoulder, cuff, thigh and calf. Keep joint openings clear."""
    # +X on the unposed shoulder faces backwards once mounted.
    p, w, t, c = 10.4, 11.5, 10.6, 12.1
    if i == 1:
        pad = slot(-8.5, -1.3, -14.7, p) + screw(-6.3, -10.8, p)
        wrist = (hatch(rect(-5.8, 5.8, -28, -14.5, 1.8), w)
                 + slot(-3.1, 3.1, -18, w))
        thigh = slot(-4.8, 2.8, -22, t) + screw(2.2, -18.7, t)
        calf = (hatch(rect(-6.8, 6.8, -32, -13.4, 2.2), c, 1.1)
                + slot(-4, 4, -17.4, c, 1.8) + bolt(2.5, -27.3, c))
        if k < 0:
            pad = slot(-8.5, -1.3, -14.7, p) + slot(-8.5, -1.3, -12, p)
            wrist = slot(-5, 5, -25, w) + bolt(-3.4, -20, w)
            calf = (path([(-9, -20), (1, -20), (4, -23), (9, -23)], c)
                    + slot(-5.6, .5, -29, c) + screw(4.2, -29, c))
    elif i == 2:
        pad = union(slot(-8.5, -1.3, y, p) for y in (-15.5, -12.8, -10.1))
        wrist = bank(-5.9, 5.9, -28, -16, w, 4)
        thigh = slot(-4.8, 2.8, -22, t) + slot(-4.8, 2.8, -19.3, t)
        calf = bank(-6.6, 6.6, -30, -14, c, 5)
        if k < 0:
            pad = slot(-8.5, -1.3, -15.5, p) + bolt(-6.5, -11.2, p)
            wrist = union(slot(-5, 4, y, w) for y in (-26, -23.3, -20.6))
            calf = bank(-6.6, 6.6, -33, -21, c, 4) + slot(-5.4, .2, -16, c)
    elif i == 3:
        pad = bolt(-6.1, -14.9, p) + bolt(-6.1, -10.3, p)
        wrist = port(0, -22, w, 5.6) if k > 0 else power_lines(
            [(-7.9, -15), (-2, -15), (2, -19), (2, -29)], w)
        thigh = path([(-5.4, -17), (-1, -17), (2, -20), (2, -25)], t)
        calf = power_lines([(-8.6, -16), (-1, -16), (3, -20), (3, -32)], c)
        if k < 0:
            pad = path([(-8.5, -15), (-5.3, -15), (-2.3, -12), (-2.3, -8)], p, 1.25, 1.3)
            calf = port(-.2, -26, c, 6.3) + slot(-5.3, 2.3, -15, c)
    # Thin wall behind each shoulder cup, so recesses only go 0.8 units deep.
    pad = side(pad.scale((1, 1, .55)).translate((0, 0, p*.45)))
    return pad, rear(wrist), rear(thigh), rear(calf)


def helmet_band(i):
    # A narrow strip above the moving jaws. The rear plane is the print bed.
    z = -K.HEAD_BED
    if i == 1:
        return slot(-8.4, 2.6, 14.2, z, 1.55, 1.1) + screw(6.8, 14.2, z)
    if i == 2:
        return union(slot(x-1.95, x+1.95, 14.2, z, 1.5, 1.1) for x in (-5.8, 0, 5.8))
    return bolt(-7.3, 14, z) + bolt(7.3, 14, z) + slot(-3.3, 3.3, 14, z)


def mold(i,level=3,wide=True, *, unposed=None):
 # Scaling a mask in its face plane leaves all recess depths unchanged.
 def fit(m,scale,y=0,x=0):
  if not wide:return m
  return m.scale((scale,scale,1)).translate((x*(1-scale),y*(1-scale),0))
 def front(m):return fit(m,.82,24)
 def wall(m):return side(fit(m,.82,24))
 def temple(m):return side(fit(m,.8,7))
 def brow(m):return fit(m,.8,7)
 def shoulder(m):return fit(m,.82,-8)
 # Only 1.695 units of material beside the shoulder cup.
 def cheek(m):
  return left(shoulder(m).scale((1,1,.45)).translate((0,0,10.4*.55)))
 def wrist(m):return fit(m,.85,-18)
 def knee(m):return fit(m,.87,-21)

 stock=sets.load('sleek')
 t=(0,K.WAIST_Y,K.POST_Z-K.BORE_Z)
 shell=[202,210,206]; joint=[54,68,74]; glass=[255,153,38];dark=[79,97,107]
 meshes=[]
 def add(m,color=shell):
  if m.is_empty() or m.status().name!='NoError':raise ValueError(m.status())
  meshes.append((m,color))
 add(bone('pelvis'),joint)
 add(bone('chest').translate(t),joint)
 add(stock.on('pelvis'),dark)
 flat=case(-17.9,17.9,6,42.4,-11.7,17.3,4.6 if wide else 1.5)+case(-13.3,13.3,1.2,10,-10.5,16,2.8 if wide else 1)
 cap=case(-13.4,13.4,-5,19.5,-12,14.2,3.65 if wide else 1.3)
 if i:
  flat-=rear(backplate(i))
  face=front(chest(i,17.3,level))
  if wide and i==3:face ^= box(-25,25,11.4,42,10,20)
  flat-=face
  if i==3:
   if level>=2:flat-=wall(path([(-19,18),(-7,18),(-3,14),(-3,6)],17.9,3.2,1.35)-path([(-19,18),(-7,18),(-3,14),(-3,6)],18,1.32,2))
   flat-=wall(path([(-19,34.2),(-11,34.2),(-7,38.2),(-7,43)],17.9))
   if wide:
    # Continue both grooves over the 45 degree face, at constant normal depth.
    def bridge(y,w,d):
     return box(-4.2,4.2,y-w/2,y+w/2,-d,1).rotate((0,45,0)).translate((15.6,24+(y-24)*.82-y,15))
    flat-=bridge(34.2,.82*1.08,1.08)
    if level>=2:flat-=bridge(18,.82*3.2,1.35)-bridge(18,.82*1.32,2)
   cap-=temple(port(0,7,13.4,4.48))
   cap-=brow(slot(-10,-4,15,14.2))
  if i==1:
   flat-=wall(slot(-14,-7,13.6,17.9)+slot(-14,-7,16.2,17.9))
   cap-=temple(hatch(rect(-10,7,2.8,16.5,2.2),13.4)+slot(-7,0,12.9,13.4)+screw(3.65,6,13.4))
   cap-=brow(bolt(9.9,15,14.2))
  if i==2:
   cap-=temple(bank(-9,6,5,15,13.4,5,True))
   cap-=brow(slot(-10,-2,14.8,14.2)+slot(-10,-2,12.5,14.2))
   flat-=wall(bank(-14,-6,12,21,17.9,3))
 a,b=shells.torso(flat ^ box(-40,40,0,48,-.6,44),flat ^ box(-40,40,0,48,-44,-1))
 add((a.solid+b.solid).translate(t))
 h,g=sleek.visor(True,skin_override=cap,lens_values=(0,122 if wide else 142,37,-14,18))
 if i:h-=rear(helmet_band(i))
 for m,c in [(h,shell),(g,glass)]:add(m.translate((0,K.NECK_Y,0)).translate(t),c)
 if unposed is not None:
  unposed.update(chest=(a,b),helmet=(h,g))
 for k in (1,-1):
  def pair(m,c):add(m if k==1 else m.mirror((1,0,0)),c)
  def arm(m,c=shell):pair(m.rotate((0,0,15)).translate((26,33,0)).translate(t),c)
  def fore(m,c=shell):arm(m.rotate((-16,0,0)).translate((0,-36,0)),c)
  def leg(m,c=shell):pair(m.rotate((0,0,6)).translate((15,0,0)),c)
  def shin(m,c=shell):leg(m.translate((0,-44,0)),c)
  arm(bone('upper_arm').rotate((0,90,0)),joint)
  fore(bone('forearm'),joint)
  fore(hands.fist().mirror((1,0,0)).rotate((0,90,0)).translate((0,-K.FOREARM,0)),joint)
  leg(bone('thigh').rotate((0,90,0)),joint)
  shin(bone('shin'),joint)
  pad=case(-10.4,10.4,-21.6,5,-4.4,12.4,3.05 if wide else 1.25)
  gauntlet=case(-10.8,10.8,-35.2,-.7,-11.5,11.5,3.3 if wide else 1.1)
  thigh=case(-7.6,9.4,-31,4,-10.6,10.6,2.65 if wide else 1)
  calf=case(-11.6,11.6,-44,3,-12.1,12.3,3.45 if wide else 1.4)
  if i==1:
   if k==1:
    pad-=shoulder(hatch(rect(-8,8,-18,2,2.4),12.4)+slot(-5,1,-2,12.4)+screw(4,-14,12.4))
    pad-=cheek(slot(1,8,-14.8,10.4)+slot(1,8,-12.2,10.4))
    gauntlet-=wrist(slot(-7.4,-1.5,-28,11.5)+screw(5.7,-28,11.5))
    calf-=knee(hatch([(-8.6,-33),(5,-33),(8.6,-29.4),(8.6,-11),(-8.6,-11)],12.3)+solid(rect(-5,3,-17,-14,.6),12.3,1.4)+bolt(4.6,-28.5,12.3))
    calf-=side(knee(slot(-7,2,-31,11.6)+slot(-7,2,-28.5,11.6)))
   else:
    pad-=cheek(bolt(6,-1,10.4)+bolt(6,-5.5,10.4))
    gauntlet-=wrist(hatch(rect(-8,8,-32,-10,1.6),11.5)+bank(-5,5,-28,-19,11.5,3))
    calf-=knee(path([(-12,-27),(-4,-27),(0,-31),(12,-31)],12.3)+slot(0,8,-7,12.3))
    thigh-=slot(-4,3,-22,10.6)
  if i==2:
   if k==1:
    pad-=shoulder(bank(-7.7,7.7,-17.5,-2,12.4,5))+cheek(bolt(5.6,-.4,10.4))
    gauntlet-=side(wrist(hatch(rect(-8,8,-31,-9,2),10.8)+bank(-5,5,-28,-17,10.8,4)))
    gauntlet-=wrist(path([(-11,-25),(2,-25),(6,-21),(11,-21)],11.5)+slot(1,7,-28,11.5))
    calf-=knee(slot(-7,2,-31,12.3)+slot(-7,2,-28,12.3))
   else:
    pad-=cheek(bank(.1,9,-15,-3,10.4,4))
    gauntlet-=wrist(slot(-6,2,-14,11.5)+bolt(5,-28,11.5))
    calf-=knee(bank(-8.2,8.2,-32,-15,12.3,6)+path([(-12,-10),(3,-10),(6,-7),(12,-7)],12.3))
  if i==3:
   if k==1:
    pad-=shoulder(port(-.4,-8,12.4,6.7))+cheek(path([(-3,-12),(3,-12),(7,-8),(13,-8)],10.4))
    gauntlet-=side(wrist(port(0,-19,10.8,6.4)+slot(-4,4,-28,10.8)))
    gauntlet-=wrist(bolt(4,-28,11.5)+bolt(-.4,-28,11.5))
    calf-=knee(path([(-12,-22),(-4,-22),(1,-17),(1,-11),(12,-11)],12.3))
    calf-=side(knee(hatch(rect(-8,6,-30,-10,1.6),11.6)))
   else:
    pad-=cheek(slot(1,8,-16,10.4))
    gauntlet-=wrist(path([(-12,-20),(-2,-20),(3,-15),(12,-15)],11.5)+slot(-7,-1,-24,11.5))
    calf-=knee(port(-1,-24,12.3,6.3)+path([(-11,-12),(-4,-12),(-1,-15),(-1,-18)],12.3,1.6))
  # Secondary details use the same vocabulary on the smaller thigh plates.
  if i==1 and k==1:thigh-=hatch(rect(-3.9,5.6,-24,-12,1.7),10.6)+slot(-2,2,-15,10.6)
  if i==2:
   if k==1:thigh-=slot(-2,4,-22,10.6)+slot(-2,4,-19.5,10.6)
   else:thigh-=bank(-4,5,-24,-14,10.6,3)
  if i==3:
   if k==1:thigh-=path([(-8,-22),(-1,-22),(2,-19),(10,-19)],10.6)
   else:thigh-=bolt(2,-20,10.6)+bolt(2,-24,10.6)
  if i:
   p,w,tplate,c=rear_trim(i,k)
   pad-=p
   gauntlet-=w
   thigh-=tplate
   calf-=c
  if unposed is not None:
   unposed[k]=dict(pad=pad,gauntlet=gauntlet,thigh=thigh,calf=calf)
  arm(shells.pad(pad).solid.rotate((0,90,0)))
  fore(shells.sleeve(gauntlet-sleek._elbow_opening()))
  leg(union([part.solid for part in shells.thigh(thigh)]))
  shin(union([part.solid for part in shells.shin(calf-sleek.ankle_cut())]))
  foot=case(-14,22,-20,-16,-9,11,1.65 if wide else 1)+case(-13,21,-17,-9,-9,11,2.7 if wide else 1)+case(10,19,-14,-5,-8,10,2.35 if wide else 1)+case(-14,-9,-17,-5,-9,10,1.9 if wide else 1)+K.cup_end(16,floor=-9,slim=2.).rotate((0,0,90))
  if unposed is not None:unposed["boot"]=foot
  shin(foot.mirror((0,0,1)).rotate((0,-81,-6)).translate((0,-44,0)),dark)
 return meshes

def png(rgb):
 def num(x):return struct.pack('!I',x)
 def chunk(k,b):return num(len(b))+k+b+num(zlib.crc32(k+b))
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',num(rgb.shape[1])+num(rgb.shape[0])+bytes([8,2,0,0,0]))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+r.tobytes() for r in rgb)))+chunk(b'IEND',b'')
def draw(meshes,view,tilt,s,cen,w,h):
 tris=[]
 for m,c in meshes:
  mesh=m.translate(tuple(-v for v in cen)).rotate((0,view,0)).rotate((tilt,0,0)).to_mesh()
  tri=mesh.vert_properties[mesh.tri_verts,:3]
  tris.append(np.concatenate([tri,np.broadcast_to(c,(len(tri),1,3))],axis=1))
 raw=subprocess.check_output([str(out/'detail-render'),str(w*2),str(h*2),str(2*s)],input=np.concatenate(tris).astype('f').tobytes())
 return png(np.frombuffer(raw,np.uint8).reshape(h,2,w,2,3).mean(axis=(1,3)).astype(np.uint8))

def pack(m,color):
 mesh=m.to_mesh()
 def encode(a):return base64.b64encode(a.tobytes()).decode()
 assert len(mesh.vert_properties)<65536
 return [color,encode(mesh.vert_properties[:,:3].astype('<f4')),encode(mesh.tri_verts.astype('<u2'))]

REAR_VIEW = ('rear', 164, 7, 11.85, (0, 45, 0), 1110, 1040)

def build(wide, pictures=True):
 dest=out/'wide' if wide else out
 dest.mkdir(parents=True,exist_ok=True)
 variants=[]
 for i in [0,1,2,3]:
  m=mold(i,wide=wide)
  assert len(m)==26
  for j,(mesh,_) in enumerate(m):
   if j in (3,4,5,11,12,13,14,15,21,22,23,24,25):
    pieces=mesh.decompose()
    assert len(pieces)==(2 if j in (3,13,14,23,24) else 1), (wide,i,j,[q.volume() for q in pieces])
    assert all(q.volume()>0 for q in pieces)
  variants.append([pack(mesh,c) if not i or j in (3,4,5,11,12,13,14,21,22,23,24) else None for j,(mesh,c) in enumerate(m)])
  print(dest.name,i,'geometry',flush=True)
 (dest/'cases.json').write_text(json.dumps(variants,separators=(',',':')))
 if not pictures:return
 for i in [1,2,3,0]:
  m=mold(i,wide=wide)
  for label,view,tilt,s,cen,w,h in [REAR_VIEW, ('upper',-25,10,12.4,(0,45,2),1110,1040),('body',-27,7,5.22,(0,-12,0),790,1100),('face',0,2,5.22,(0,-12,0),790,1100),('chest',-18,10,20.6,(0,35,6),1040,906)]:
   (dest/f'{label}{i}.png').write_bytes(draw(m,view,tilt,s,cen,w,h))
   print(dest.name,label,i,flush=True)
  if i:
   for level in [1,2]:
    (dest/f'chest{i}-{level}.png').write_bytes(draw(mold(i,level,wide),-18,10,20.6,(0,35,6),1040,906))

if __name__=='__main__':
 out.mkdir(parents=True,exist_ok=True)
 subprocess.run(['clang++','-std=c++17','-O3',str(src/'detail-render.cpp'),'-o',str(out/'detail-render')],check=True)
 for wide in (True,False):
  build(wide)
 for f in ['index.html','mix.js']:shutil.copyfile(src/f,out/f)
