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
    v = sub.add_parser("view", help="open the viewer on this computer")
    v.add_argument("--port", type=int, default=8791)
    a = ap.parse_args()

    if a.do == "build":
        files = build.stls()
        print(f"{len(files)} STLs in {build.STL.relative_to(build.ROOT)}/, viewer data in {build.viewer().relative_to(build.ROOT)}")
    elif a.do == "list":
        from . import catalog
        print(*catalog.printables(), sep="\n")
    elif a.do == "slice":
        every = slicing.plates()
        unknown = set(a.plates) - set(every)
        if unknown:
            raise SystemExit(f"No such plate: {', '.join(sorted(unknown))}. There are: {', '.join(every)}")
        for name in a.plates or every:
            minutes, grams = slicing.cut(name, every[name])
            print(f"{name:14} {minutes // 60}h {minutes % 60:02}m  {grams:5.1f} g  {every[name]['about']}", flush=True)
    elif a.do == "view":
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=build.VIEWER)
        print(f"http://127.0.0.1:{a.port}  (Ctrl-C to stop)")
        try:
            http.server.ThreadingHTTPServer(("127.0.0.1", a.port), handler).serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
