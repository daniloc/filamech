"""Slice replacement lower legs or only the four fronts with release pockets."""
import argparse

from armature import fit, preflight, slicing
from armature.scale import S
from armature.solids import read_stl, write_stl
from . import plate

NAME = plate.NAME + "-Ankles"


def build(*, fronts=False):
    name = plate.NAME + "-Leg-Fronts" if fronts else NAME
    dest = plate.dest.parent / name
    dest.mkdir(parents=True, exist_ok=True)
    paths = []
    for hand, armor in plate.sets(bell=True):
        for site in (("thigh", "shin") if fronts else ("shin",)):
            panels = armor.worn[site]
            for check in preflight.analyze({site: panels}, offset_mm=.05, tolerance_mm=.05, step_mm=.25):
                assert check.status == "clear", check
            for part in panels:
                if fronts and not part.name.endswith("_front"):
                    continue
                path = dest / f"{part.name}_{hand}.stl"
                write_stl(part.print_for(hand).scale(S), path)
                mesh = read_stl(path)
                assert len(mesh.decompose()) == 1 and fit.printability(mesh, .24) == (0, []), path
                paths.append(str(path.with_suffix("")))
    assert len(paths) == 4
    return slicing.cut(name, dict(parts=paths, filament="pla", walls=2, infill="10%",
                       process=dict(name=name, layer_height="0.24", initial_layer_print_height="0.2",
                                    wall_generator="arachne", min_bead_width="80%", enable_arc_fitting="0")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fronts", action="store_true", help="Reuse the existing backs")
    print(build(**vars(parser.parse_args())))
