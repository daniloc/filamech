"""Assembly key for the R4 left leg. Orange highlights the black key."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from studies.maintenance.detail import png
from . import leg
from .leg_plate import OUT


def assembly():
    tris = []
    black, teal = (57, 64, 77), (18, 165, 162)

    def show(part, color, x, y, view):
        mesh = part.rotate((0, view, 0)).rotate((11, 0, 0)).translate((x, y, 0)).to_mesh()
        tri = mesh.vert_properties[mesh.tri_verts, :3]
        tris.append(np.concatenate([tri, np.broadcast_to(color, (len(tri), 1, 3))], axis=1))

    thigh = leg.thigh().rotate((0, 90, 0))
    front, rear = leg.thigh_shells()
    for x, y, view, bend, armored in [
        (-75, 1, -25, 0, False), (-44, 5, -33, 0, True), (-6, 8, -63, 45, True)
    ]:
        show(thigh.rotate((-bend, 0, 0)), black, x, y, view)
        show(leg.shin(), black, x, y, view)
        if armored:
            for part in (front, rear):
                show(part.rotate((-bend, 0, 0)), teal, x, y, view)
            for part in (leg.boot(), leg.guard()):
                show(part, teal, x, y, view)
            show(leg.pin(), black, x, y, view)

    for part, color in [
        (thigh, black), (leg.shin(), black),
        (leg.guard().translate((0, 0, 25)), teal),
        (leg.pin().translate((26, 0, 0)), (215, 100, 28)),
        (front.translate((0, 0, 21)), teal), (rear.translate((0, 0, -21)), teal)
    ]:
        show(part, color, 56, 0, -51)

    src = Path(__file__).resolve().parents[1] / 'maintenance/detail-render.cpp'
    w, h = 1602, 810
    with TemporaryDirectory() as work:
        renderer = Path(work) / 'render'
        subprocess.run(['c++', '-O3', '-std=c++17', src, '-o', renderer], check=True)
        raw = subprocess.check_output([renderer, str(w*2), str(h*2), '18'],
                                      input=np.concatenate(tris).astype('f').tobytes())
    pixels = np.frombuffer(raw, np.uint8).reshape(h, 2, w, 2, 3)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'assembly.png').write_bytes(png(pixels.mean(axis=(1, 3)).astype(np.uint8)))


if __name__ == '__main__':
    assembly()
