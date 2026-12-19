"""Build an example participant ZIP for the public CDO agent SDK."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from . import agents

MANIFEST = dict(schema="cdo.submission.v1", api="cdo.agent.jsonl.v1",
                algorithm_id="dcbo_local_search", language="python", entrypoint="agent.py")

DRIVER = '''
from cdo_agent import Agent


def main():
    channel = Agent()
    node = Node(channel.node_id, channel.dimension,
                (channel.lower_bound, channel.upper_bound), channel.seed, channel.max_fes)
    solver = LocalSearch(node, **PARAMS)
    inbox = {}
    step = 0
    while not channel.budget_reached:
        batch = solver.ask(channel.weights, inbox, node.budget-channel.fes)
        x = solver.tell(channel.evaluate_batch(batch))
        if channel.check_consensus(x) or channel.budget_reached:
            break
        for peer in channel.neighbors:
            if not channel.send_vectors(peer, [x], tag=step):
                raise RuntimeError("undelivered vector")
        inbox = {}
        for peer in channel.neighbors:
            msg = channel.receive(peer=peer, tag=step)["message"]
            if msg is None or msg["kind"] != "vectors" or len(msg["vectors"]) != 1:
                raise RuntimeError("missing peer vector")
            inbox[peer] = np.asarray(msg["vectors"][0], dtype=float)
        step += 1
    channel.finish(x)


if __name__ == "__main__":
    main()
'''


def pack(output, *, scale=.12, mix=.65):
    if any(type(v) not in (int, float) or not 0 < v <= 1 for v in (scale, mix)):
        raise ValueError("invalid search settings")
    source = Path(agents.__file__).read_text(encoding="utf8")
    source += "\nPARAMS = " + repr(dict(scale=scale, mix=mix)) + "\n" + DRIVER
    compile(source, "agent.py", "exec")
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "x") as archive:
        archive.writestr(ZipInfo("submission.json"), json.dumps(MANIFEST, sort_keys=True))
        archive.writestr(ZipInfo("agent.py"), source)


class Oracle:
    """Organizer-only adapter for the companion Session class."""
    def __init__(self, problem):
        from .problem import Problem
        if type(problem) is not Problem:
            raise ValueError("SDK example requires continuous global replicas")
        self.n, self.d, self.bounds = problem.n, problem.d, problem.bounds
        self._problem = problem

    def neighbor_weights(self, node):
        return {j: float(w) for j, w in enumerate(self._problem.weights[node])
                if node != j and w > 0}

    def evaluate(self, node, points):
        return self._problem.local(node, points).tolist()


def main():
    cli = argparse.ArgumentParser(description="Build a local-search participant ZIP")
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--model", type=Path)
    args = cli.parse_args()
    params = {}
    if args.model:
        model = json.loads(args.model.read_text(encoding="utf8"))
        if (model.get("schema") != "dcbo.local-search.v1"
                or set(model["params"]) != {"scale", "mix"}):
            cli.error("invalid frozen model")
        params = model["params"]
    pack(args.output, **params)


if __name__ == "__main__":
    main()
