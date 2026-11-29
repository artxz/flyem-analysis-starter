"""Smoke test for the full environment: `pixi run smoke`.

Imports the heavy stack the tutorials use (neuprint-python, navis,
connectome_interpreter, torch, cloud-volume, flybrains), runs a small torch and
numpy calculation in the same process (a duplicate OpenMP runtime crashes here
rather than halfway through a notebook), then runs one tiny neuPrint query.

The query needs `NEUPRINT_APPLICATION_CREDENTIALS` (in `.env` or the
environment). Without it the query is skipped, unless `--require-neuprint` is
given. Exits non-zero on the first failure. Not part of the stable API.
"""

from __future__ import annotations

import argparse
import importlib
import os
import sys
import time

# {import name: distribution name shown in the report}
STACK = {
    "numpy": "numpy",
    "scipy": "scipy",
    "pandas": "pandas",
    "torch": "pytorch",
    "neuprint": "neuprint-python",
    "navis": "navis",
    "connectome_interpreter": "connectome-interpreter",
    "cloudvolume": "cloud-volume",
    "flybrains": "flybrains",
    "trimesh": "trimesh",
}


def check_imports() -> None:
    """Import every package in `STACK` and print its version."""
    for module_name, dist in STACK.items():
        start = time.perf_counter()
        module = importlib.import_module(module_name)
        version = getattr(module, "__version__", "unknown")
        print(f"  {dist:24s} {version:16s} {time.perf_counter() - start:5.1f} s")


def check_openmp() -> None:
    """Run numpy, scipy and torch maths together, which loads their OpenMP runtimes."""
    import numpy as np
    import scipy.sparse as sp
    import torch

    rng = np.random.default_rng(0)
    a = rng.random((300, 300))
    m = sp.random(300, 300, density=0.05, random_state=0, format="csc")
    t = torch.from_numpy(a) @ torch.from_numpy(a)
    expected = a @ a
    assert np.allclose(t.numpy(), expected)
    assert np.allclose((m @ a), m.toarray() @ a)
    print(f"  torch threads: {torch.get_num_threads()}; numpy, scipy and torch agree")


def check_neuprint(require: bool) -> None:
    """Count the LC10a_R neurons in the default dataset with one Cypher query."""
    from neuprint import fetch_custom

    # Importing the client imports config, which loads `.env`.
    from flyem_analysis_starter.neuprint_client import connect

    if not os.environ.get("NEUPRINT_APPLICATION_CREDENTIALS"):
        msg = "no NEUPRINT_APPLICATION_CREDENTIALS (see .env.example)"
        if require:
            raise SystemExit(f"neuPrint query: {msg}")
        print(f"  skipped: {msg}")
        return
    client = connect()
    df = fetch_custom(
        "MATCH (n:Neuron {instance: 'LC10a_R'}) RETURN count(n) AS n", client=client
    )
    n = int(df["n"].iloc[0])
    assert n > 0, "no LC10a_R neurons returned"
    print(f"  {client.dataset} on {client.server}: {n} LC10a_R neurons")


def main(argv: list[str] | None = None) -> int:
    """Run the checks in order and return the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--require-neuprint",
        action="store_true",
        help="fail, rather than skip, when no neuPrint token is set",
    )
    args = parser.parse_args(argv)

    print(f"Python {sys.version.split()[0]} at {sys.executable}")
    print("Imports:")
    check_imports()
    print("OpenMP:")
    check_openmp()
    print("neuPrint:")
    check_neuprint(args.require_neuprint)
    print("Smoke test passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
