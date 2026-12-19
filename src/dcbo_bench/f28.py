"""CDO 2025 public suite. Only the organizer reads these files."""
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np

from .problem import Problem

REF = "35d670dcbdeaeacb41d1a8df3ad111d591eb294e"
UPSTREAM = ("https://raw.githubusercontent.com/iamrice/"
            "Proposal-for-Competition-on-Black-box-Consensus-based-Distributed-Optimization/"
            + REF + "/Benchmarks/")
DIGESTS = {
    "default_config.json": "2c29e82031a3b465db04702223212d5b3766f4037d485f8543ebc0b9c8723c1d",
    "data/A_20n100D": "d10ed4097f725d4811edabb52ec4d089c6a97b15d93cf94e46a2488cc5f83dbd",
    "data/A_40n100D": "61d20258afa2e6fd7f34fcee2b8f49817842f1e8d5be17d9fbe8c7a623c00db5",
    "data/A_81n100D": "89bc355204f5a42d554e13563d72b18024b854e5f0df1141b5369d0d208beef1",
    "data/R_100D": "2ec37f842fc1ebcdb4d0eea2919533d9f6844f17448efd1672436dd207a34bc7",
    "data/W_20n": "91d48215e7cf830b4cfcbaacf9685fc92bb1212ee726ecec1143b7814c061dba",
    "data/W_40n": "a4a3862b7b14b3dd1f23c73f5252006f088b2bb7527c17186d2aad827b44095f",
    "data/W_81n": "72352c0adce1a8606dff4ffcc932d60fb64f849129b14f997770b5427e7715f3",
    "data/xopt_100D": "578fd11b8015c1b3c71086e3eca0dbe3a19c4bdbd7e7e671d5dfe4674565d46f"
}


def _verified(name, data):
    if hashlib.sha256(data).hexdigest() != DIGESTS[name]:
        raise ValueError("CDO file integrity error: " + name)
    return data


def prepare(root):
    """Fetch only missing public inputs. Never overwrite unrecognized files."""
    for name in DIGESTS:
        path = Path(root) / name
        if path.exists():
            _verified(name, path.read_bytes())
            continue
        with urlopen(UPSTREAM + name, timeout=60) as response:
            data = _verified(name, response.read(1_000_000))
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(data)


def _kernel(name, z):
    # In the original C++ functions the linear term sees transformed coordinates.
    axis = np.linspace(0., 1., z.shape[1])
    if name in ("elliptic", "schwefel"):
        h = np.log(np.where(z == 0, 1., abs(z)))
        a = np.where(z > 0, 10., 5.5)
        b = np.where(z > 0, 7.9, 3.1)
        z = np.sign(z) * np.exp(h + 0.049 * (np.sin(h*a) + np.sin(h*b)))
    if name == "elliptic":
        f = np.sum(z**2 * 1e6**axis, axis=1)
    elif name == "schwefel":
        y = np.maximum(z, 0.)
        z = np.minimum(z, 0.) + y ** (1. + 0.2 * axis * np.sqrt(y))
        f = np.sum(z.cumsum(axis=1)**2, axis=1)
    elif name == "rosenbrock":
        a = z[:, :-1]
        f = np.sum(100 * (a**2 - z[:, 1:])**2 + (a-1)**2, axis=1)
    elif name == "griewank":
        scale = np.sqrt(np.arange(1, z.shape[1]+1))
        f = 1 + np.sum(z**2, axis=1)/4000 - np.prod(np.cos(z/scale), axis=1)
    else:
        raise ValueError(name)
    return f, z


class F28:
    def __init__(self, root):
        def read(name):
            return _verified(name, (Path(root)/name).read_bytes())

        self.config = json.loads(read("default_config.json"))["benchmarks"]
        self.config["F11"]["base_function"] = "schwefel"
        self.data = {name[5:]: np.loadtxt(io.BytesIO(read(name)))
                     for name in DIGESTS if name.startswith("data/")}

    def problem(self, case):
        if case not in self.config:
            raise ValueError("expected F1 through F28")
        c = self.config[case]
        n, d = c["node_num"], c["dimension"]
        w = self.data[f"W_{n}n"]
        slopes = self.data[f"A_{n}n{d}D"]
        shift = self.data[f"xopt_{d}D"] if c["if_shift"] else 0
        rotation = self.data[f"R_{d}D"] if c["if_rotate"] else np.eye(d)
        kinds = c["base_function"] if c["heterogeneous"] else [c["base_function"]]

        def evaluate(i, batch):
            f, y = _kernel(kinds[i % len(kinds)], (batch - shift) @ rotation.T)
            return f + c["weight"] * (y @ slopes[i])

        def objective(x):
            z = (rotation @ (x - shift))[None]
            if len(kinds) == 1:
                return _kernel(kinds[0], z)[0][0]
            return np.mean([evaluate(i, x[None])[0] for i in range(n)])

        return Problem("cdo-2025-" + case, d, (c["lower_bound"], c["upper_bound"]),
                       w, evaluate, objective)
