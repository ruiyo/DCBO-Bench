"""Local DCBO benchmark tools."""
import argparse
import json
from pathlib import Path

from .applications import dplib, mrclam, rendezvous, prepare_dplib
from .multi_agent import allocation, navigation
from .dynamic import Event, paired
from .f28 import F28, prepare
from .numerical import bbob
from .problem import shifted_sphere
from .partial import sensor_ring
from .runtime import run
from .spec import describe


def select(args):
    if args.case in ("uav", "slots", "vmas"):
        return {"uav": rendezvous, "slots": allocation, "vmas": navigation}[args.case](
            seed=args.dataset_seed)
    if args.case in ("mrclam", "mrclam-range"):
        return mrclam(args.root or "work/MRCLAM_Dataset1", bearing=args.case == "mrclam")
    if args.case == "dplib":
        return dplib(args.root or "work/pglib_opf_case5_pjm_2regions.m")
    if args.case == "sensors":
        return sensor_ring(seed=args.dataset_seed)
    if args.case == "sphere":
        return shifted_sphere(seed=args.dataset_seed)
    if args.case.startswith("bbob-"):
        return bbob(int(args.case.split("-")[1]))
    if args.case.startswith("F") and args.case[1:].isdigit():
        return F28(args.root or "work/f28").problem(args.case)
    raise ValueError("expected sphere, F1..F28, bbob-1..24, mrclam, mrclam-range, dplib, uav, sensors, slots or vmas")


def main():
    parser = argparse.ArgumentParser(prog="dcbo")
    commands = parser.add_subparsers(required=True, dest="command")
    download = commands.add_parser("prepare-f28")
    download.add_argument("--root", default="work/f28")
    info = commands.add_parser("describe")
    info.add_argument("--case", default="sphere")
    info.add_argument("--root")
    info.add_argument("--dataset-seed", type=int, default=2026)
    info.add_argument("--budget", type=int, default=1000)
    info.add_argument("--output", type=Path)
    power = commands.add_parser("prepare-dplib")
    power.add_argument("--root", default="work/pglib_opf_case5_pjm_2regions.m")
    bench = commands.add_parser("run")
    bench.add_argument("--case", default="sphere")
    bench.add_argument("--root")
    bench.add_argument("--budget", type=int, default=1000)
    bench.add_argument("--seed", type=int, default=1001)
    bench.add_argument("--dataset-seed", type=int, default=2026)
    bench.add_argument("--backend", choices=["serial", "process"], default="serial")
    bench.add_argument("--stop-on-consensus", action="store_true")
    bench.add_argument("--tol", type=float, default=.001)
    bench.add_argument("--stable-window", type=int, default=1)
    bench.add_argument("--trace-every", type=int, default=0)
    bench.add_argument("--output", type=Path)
    pair = commands.add_parser("paired")
    pair.add_argument("--case", default="sphere")
    pair.add_argument("--root", default="work")
    pair.add_argument("--manifest", type=Path, required=True)
    pair.add_argument("--seed", type=int, default=1001)
    pair.add_argument("--dataset-seed", type=int, default=2026)
    pair.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "prepare-dplib":
        problem = prepare_dplib(args.root)
        print(problem.key, problem.bounds)
        return
    if args.command == "prepare-f28":
        prepare(args.root)
        suite = F28(args.root)
        for name in suite.config:
            p = suite.problem(name)
            print(name, p.n, p.d)
        return
    if args.command == "describe":
        result = describe(select(args), args.budget, args.case)
    elif args.command == "paired":
        config = json.loads(args.manifest.read_text(encoding="utf8"))
        events = [Event(**e) for e in config.pop("events")]
        result = paired(select(args), events, seed=args.seed, **config)
    else:
        result = run(select(args), backend=args.backend, budget=args.budget,
                     seed=args.seed, stop_on_consensus=args.stop_on_consensus,
                     tol=args.tol, stable_window=args.stable_window, trace_every=args.trace_every)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(result, out, allow_nan=False)
    print(json.dumps({k: v for k, v in result.items()
                      if k not in ("solutions", "trace", "sent", "fes", "static", "dynamic")}, allow_nan=False))


if __name__ == "__main__":
    main()
