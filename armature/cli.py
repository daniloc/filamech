"""Command line. `armature --help` lists the commands."""
import argparse
import functools
import http.server

from . import build, slicing


def main():
    ap = argparse.ArgumentParser(prog="armature", description="Build, check and slice the armature and its armor.")
    sub = ap.add_subparsers(dest="do", required=True)
    sub.add_parser("build", help="write every STL and the viewer's data")
    sub.add_parser("list", help="names of everything printable")
    s = sub.add_parser("slice", help="make 3MF plates for an A1 with Bambu Studio")
    s.add_argument("plates", nargs="*", help="plates from prints/plates.toml; all of them if none are named")
    v = sub.add_parser("view", help="serve the viewer, armor designer and cannon forge on this computer")
    v.add_argument("--port", type=int, default=8791)
    sub.add_parser("spec", help="rewrite docs/spec.json and the connector table in docs/SYSTEM.md from the code")
    c = sub.add_parser("check", help="does an STL of your own fit? It is armor for one site, modelled around that bone's STL at printed size")
    c.add_argument("stl")
    c.add_argument("--as", dest="site", required=True, help="chest, chest_back, pelvis, upper_arm, forearm, thigh or shin")
    c.add_argument("--lay", help="how it goes on the bed: flat (as modelled), stand (+y up) or headfirst (+y down). Each site has a usual one")
    a = ap.parse_args()

    if a.do == "build":
        files = build.stls()
        print(f"{len(files)} STLs in {build.STL.relative_to(build.ROOT)}/, viewer data in {build.viewer().relative_to(build.ROOT)} and {build.forge().relative_to(build.ROOT)}")
    elif a.do == "list":
        from . import catalog
        print(*catalog.printables(), sep="\n")
    elif a.do == "spec":
        from . import spec
        print(*(p.relative_to(build.ROOT) for p in spec.write()), sep="\n")
    elif a.do == "check":
        from . import check
        passed, report = check.run(a.stl, a.site, a.lay)
        print(report)
        raise SystemExit(0 if passed else 1)
    elif a.do == "slice":
        every = slicing.plates()
        unknown = set(a.plates) - set(every)
        if unknown:
            raise SystemExit(f"No such plate: {', '.join(sorted(unknown))}. There are: {', '.join(every)}")
        for name in a.plates or every:
            minutes, grams = slicing.cut(name, every[name])
            print(f"{name:14} {minutes // 60}h {minutes % 60:02}m  {grams:5.1f} g  {every[name]['about']}", flush=True)
    elif a.do == "view":
        from .armory import Handler

        class ArmoryServer(http.server.ThreadingHTTPServer):
            # A saved design can request all 14 slot previews at once.
            request_queue_size = 32

        handler = functools.partial(Handler, directory=build.ROOT)
        print(f"Armory  http://127.0.0.1:{a.port}/armory/\nViewer  http://127.0.0.1:{a.port}/viewer/\nForge   http://127.0.0.1:{a.port}/forge/\nCtrl-C to stop", flush=True)
        try:
            with ArmoryServer(("127.0.0.1", a.port), handler) as server:
                server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
