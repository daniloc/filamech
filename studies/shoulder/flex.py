"""Comparative plane stress screen on a cross-section of the printed cup.

Only ranks variants under the same lip opening. Isotropic, small displacement,
unit thickness and unit modulus. Not a material or fracture prediction.
"""
import json
from pathlib import Path

import numpy as np
import triangle
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
from manifold3d import CrossSection
from armature.scale import S
from .parts import arm


def section(solid, z, spacing, base=-9.1):
    outline = solid.scale(S).slice(z) ^ CrossSection.square((16, 14)).translate((-8, base))
    poly, = outline.simplify(.003).to_polygons()
    indices = np.arange(len(poly))
    triangulation = triangle.triangulate({
        "vertices": poly, "segments": np.column_stack((indices, np.roll(indices,-1)))
    }, f"pq28a{spacing**2/2:.7f}Q")
    return triangulation['vertices'], triangulation['triangles'].astype(int)


def solve(points, faces, base, load, poisson=.35):
    """Linear triangles, rows of B give xx, yy and engineering xy strain."""
    x, y = points[faces].transpose(2, 0, 1)
    dx = np.roll(y,-1,axis=1)-np.roll(y,1,axis=1)
    dy = np.roll(x,1,axis=1)-np.roll(x,-1,axis=1)
    area = (x*dx).sum(axis=1)/2
    if np.any(area<=0):
        raise ValueError('inverted triangle')
    b = np.zeros((len(faces),3,6))
    b[:,0,::2] = b[:,2,1::2] = dx
    b[:,1,1::2] = b[:,2,::2] = dy
    b /= 2*area[:,None,None]
    d = np.array([[1,poisson,0],[poisson,1,0],[0,0,(1-poisson)/2]])/(1-poisson**2)
    local = area[:,None,None]*(b.transpose(0,2,1) @ d @ b)
    idx = (faces[:,:,None]*2+np.arange(2)).reshape(-1,6)
    i,j = np.broadcast_arrays(idx[:,:,None],idx[:,None,:])
    k = coo_matrix((local.ravel(),(i.ravel(),j.ravel())),shape=(points.size,points.size)).tocsr()
    free = np.repeat(points[:,1]>base+1e-6,2)
    u = np.zeros(points.size)
    u[free] = spsolve(k[free][:,free],load.ravel()[free])
    xx,yy,xy = np.einsum('ijk,ik->ji',b,u[idx])
    principal = .5*(xx+yy+np.hypot(xx-yy,xy))
    return u.reshape(-1,2),principal,area


def screen(solid, z=0., spacing=.11, base=-9.1):
    pts,tri = section(solid,z,spacing,base)
    # Distribute unit opening load over the inner lip on each side.
    edges = np.sort(np.vstack((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]])),axis=1)
    edges, counts = np.unique(edges,axis=0,return_counts=True)
    a,b = edges[counts==1].T
    mid = (pts[a]+pts[b])/2
    weights = np.linalg.norm(pts[a]-pts[b],axis=1)
    load = np.zeros_like(pts)
    for sign in (-1,1):
        sel = (mid[:,1]>1.52)&(mid[:,1]<2.14)&(sign*mid[:,0]>0)&(sign*mid[:,0]<3.58)
        if not sel.any():
            raise ValueError('missing lip load patch')
        for ends in (a,b):
            np.add.at(load[:,0],ends[sel],sign*.5*weights[sel]/weights[sel].sum())
    u, strain, area = solve(pts,tri,base,load)
    # Compare at equal mean jaw displacement. Suppress point singularities
    # by reporting the highest area-weighted mean over a nozzle-wide patch.
    compliance = (u*load).sum()/2
    centers = pts[tri].mean(axis=1)
    tree = cKDTree(centers)
    def peak(mask):
        candidates = centers[mask]
        nearby = tree.query_ball_point(candidates,.2)
        avg = np.array([np.average(strain[k],weights=area[k]) for k in nearby])/compliance
        return float(avg.max()), candidates[avg.argmax()].round(2).tolist()
    x,y = centers.T
    return dict(root=peak((y<-4)&(abs(x)<2.2)&(y>base+.22)),
                side=peak((y<.7)&(abs(x)>2.2)&(y>base+.22)), stiffness=1/compliance)


def patch_check():
    """A unit square at zero Poisson ratio extends uniformly under unit traction."""
    points = np.array([[0., 0.], [1., 0.], [1., 1.], [0., 1.]])
    faces = np.array([[0, 1, 2], [0, 2, 3]])
    load = np.zeros_like(points)
    load[2:, 1] = .5
    displacement, principal, area = solve(points, faces, 0., load, poisson=0.)
    np.testing.assert_allclose(displacement, load*2, atol=1e-10)
    np.testing.assert_allclose(principal, 1.)
    np.testing.assert_allclose(area, .5)


def compare():
    """Sensitivity to section, triangle size and how far down we hold the arm."""
    patch_check()
    results = []
    for z in (0., 1., -1.):
        for spacing, base in ((.15, -9.1), (.09, -9.1), (.075, -9.45), (.09, -8.9)):
            a, b = (screen(arm(extra), z, spacing, base) for extra in (0., .8))
            change = {key: 100*(b[key][0]/a[key][0]-1) for key in ("root", "side")}
            change["stiffness"] = 100*(b["stiffness"]/a["stiffness"]-1)
            results.append(dict(z_mm=z, spacing_mm=spacing, base_mm=base,
                                stock=a, longer=b, change_pct=change))
    return results


if __name__ == "__main__":
    cases = compare()
    path = Path(__file__).resolve().parents[2] / "out/Shoulder-R1/flex.json"
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(cases, indent=2))
    for key in ("root", "side", "stiffness"):
        values = [case["change_pct"][key] for case in cases]
        print(f"{key}  {min(values):+.1f}% to {max(values):+.1f}%")
