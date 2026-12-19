"""Reproducible repeated runs with a compact per-instance summary."""
from argparse import ArgumentParser, Namespace
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, stdev

from .cli import select
from .dynamic import Event, paired
from .runtime import run


def _encode(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2)


def _save(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(_encode(data)+"\n", encoding="utf8")
    temp.replace(path)


def _compact(row):
    return {k: v for k, v in row.items() if k not in ("trace", "solutions", "sent")}


def _compact_pair(pair):
    a, b = pair["static"], pair["dynamic"]
    last = b["trace"][-1]
    return dict(problem=pair["problem"], seed=pair["seed"], budget=pair["budget"],
                rounds=pair["rounds"], evaluations=sum(b["fes"]), fes=b["fes"],
                static_evaluations=sum(a["fes"]), static_on_live=last["static_on_live"],
                fitness_gap=last["fitness_gap"], fitness=last["fitness"],
                disagreement=last["disagreement"], consensus=last["consensus"],
                messages=b["messages"], dropped=b["dropped"],
                payload_bytes=b["payload_bytes"], transitions=pair["transitions"])


def summary(rows):
    if not rows or len({r["problem"] for r in rows}) != 1:
        raise ValueError("expected one instance")
    def stats(values):
        return dict(mean=mean(values), sample_sd=stdev(values) if len(values)>1 else None)

    out = dict(problem=rows[0]["problem"], repetitions=len(rows),
               consensus_rate=mean(r["consensus"] for r in rows),
               success_rate=mean(r["consensus"] and r.get("feasible", True) for r in rows))
    for field in ("fitness", "disagreement", "evaluations", "messages", "payload_bytes",
                  "communication", "conflicts", "fitness_gap", "static_evaluations", "dropped"):
        if field in rows[0]:
            out[field] = stats([r[field] for r in rows])
    if "transitions" in rows[0]:
        out["transitions"] = []
        for segments in zip(*(r["transitions"] for r in rows)):
            transition = dict(start=segments[0]["start"], last=segments[0]["last"])
            for field in ("stable_after_rounds", "quality_after_rounds", "joint_after_rounds"):
                observed = [s[field] for s in segments if s[field] is not None]
                transition[field] = dict(confirmed=len(observed),
                                         censored=len(rows)-len(observed),
                                         mean_if_confirmed=mean(observed) if observed else None)
            out["transitions"].append(transition)
    return out


def execute(config, output, *, resume=False):
    """Single writer. Atomically retain every completed seed and check resumed inputs."""
    if set(config) != {"cases", "seeds"}:
        raise ValueError("expected cases and seeds")
    cases, seeds = config["cases"], config["seeds"]
    if (not isinstance(seeds, list) or not seeds or any(type(s) is not int or s < 0 for s in seeds)
            or len(set(seeds)) != len(seeds) or not isinstance(cases, list) or not cases):
        raise ValueError("expected nonempty cases and distinct integer seeds")
    output = Path(output)
    manifest = output/"manifest.json"
    if output.exists():
        if not resume or not manifest.is_file():
            raise FileExistsError("use --resume on an existing study")
        if _encode(json.loads(manifest.read_text(encoding="utf8"))) != _encode(config):
            raise ValueError("study configuration changed")
    else:
        output.mkdir(parents=True)
        _save(manifest, config)

    results = []
    for k, case in enumerate(cases):
        if set(case)-{"case", "root", "dataset_seed", "protocol"}:
            raise ValueError("unknown case field")
        p = select(Namespace(case=case["case"], root=case.get("root"),
                             dataset_seed=case.get("dataset_seed", 2026)))
        protocol = case["protocol"].copy()
        if "events" in protocol:
            events = [Event(**e) for e in protocol.pop("events")]
            mode = "paired"
        else:
            mode = "static"
        if "budget" not in protocol or "seed" in protocol:
            raise ValueError("specify per-node budget and use the common seed list")
        rows = []
        for seed in seeds:
            key = f"case-{k:03d}-seed-{seed}"
            path = output/(key+".json")
            fingerprint = sha256(_encode([case, p.key, seed, "local-search-v1"]).encode()).hexdigest()
            if path.exists():
                saved = json.loads(path.read_text(encoding="utf8"))
                row = saved["result"]
                if (saved["fingerprint"] != fingerprint or row["seed"] != seed
                        or row["problem"] != p.key or row["budget"] != protocol["budget"]
                        or saved["checksum"] != sha256(_encode(row).encode()).hexdigest()):
                    raise ValueError("checkpoint mismatch: "+key)
            else:
                if mode == "paired":
                    row = _compact_pair(paired(p, events, seed=seed, **protocol))
                else:
                    row = _compact(run(p, seed=seed, **protocol))
                _save(path, dict(fingerprint=fingerprint, result=row,
                                 checksum=sha256(_encode(row).encode()).hexdigest()))
                print("completed", key, p.key, flush=True)
            rows.append(row)
        results.append(dict(case_index=k, mode=mode, **summary(rows)))
    _save(output/"summary.json", results)
    return results


def main():
    parser = ArgumentParser(description="Run a resumable LocalSearch study")
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    execute(json.loads(args.config.read_text(encoding="utf8")), args.output, resume=args.resume)


if __name__ == "__main__":
    main()
