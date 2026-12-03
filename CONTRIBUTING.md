# Contributing

This repository has one maintainer. Issues and pull requests are welcome and handled on a
best-effort basis, so replies may take a while. The roadmap and design decisions are in
[docs/plan.md](docs/plan.md).

## What is stable

| Part | Stable? | What that means |
| --- | --- | --- |
| `src/flyem_analysis_starter/`: names in each subpackage's `__all__`, plus `config` | **Yes** | Safe to import. A name is removed or renamed only after one release that raises a `DeprecationWarning`, and `CHANGELOG.md` says what to change. |
| File names and columns of the hosted data | **Yes** | Any change gets a new data release and a changelog entry. |
| Names starting with `_`, and anything not in `__all__` | No | May change in any release. |
| `tutorials/`, `examples/` | No | Teaching material: copy a notebook and edit the copy. |
| `deferred/` | No | Code waiting for missing dependencies. |

Code releases are tagged `vx.y.z`. Data releases are tagged separately, as
`data-<dataset>-r<n>`.

## Development setup

```bash
pixi install
pixi run -e dev pre-commit install   # ruff, strips notebook outputs, checks .ipynb/.py pairs
pixi run smoke                       # imports the full stack, one tiny neuPrint query
pixi run -e dev pytest -m "not data and not neuprint"
```

Tests marked `data` need `pixi run fetch-data`. Tests marked `neuprint` need a token in
`.env`.

- **Lint:** ruff, with settings in `pyproject.toml`. It runs in pre-commit, or by hand
  with `pixi run -e dev ruff check --fix .` and `pixi run -e dev ruff format .`. Ruff
  skips `.ipynb` files (their `.py` pairs are linted instead) and two files kept
  identical to their upstream copies.
- **Notebooks:** each is an `.ipynb` plus a paired `.py` (Jupytext percent format). Edit
  either one. `pixi run lab` keeps the pair in sync, or run
  `pixi run jupytext --sync <file>`. If a pre-commit hook changes files, `git add` them
  and commit again.

## Continuous integration and checks to run by hand

GitHub Actions (`.github/workflows/ci.yml`) runs one job on Linux, Windows and macOS for
pull requests, pushes to `main`, and once a month. The job runs ruff,
`pixi run -e dev check-pairs`, `fetch-data`, `pytest -m "not neuprint"`, and the
notebooks that need no token: tutorials `00` and `02`–`04`, and
`examples/paper_figs/visual_pathways_layers`.

CI has no neuPrint token. Before merging a change that could affect them, run these
locally with your token:

- `pixi run smoke`
- `pixi run -e dev pytest` (no `-m` filter)
- tutorials `01` and `05`
- for plotting or data changes, `examples/paper_figs/male_cns` and `optic_lobe`

## Pull requests

A pull request into `src/` needs:

- tests for new or changed behaviour (`tests/`)
- a line under "Unreleased" in `CHANGELOG.md`, if the stable API changes
- an update to `tests/public_api.txt`, if names are added to or removed from `__all__`
- docstrings and type hints on public functions

A new or changed tutorial must pass Restart & Run All, with outputs stripped (the
pre-commit hook strips them). A new notebook that needs no token goes into CI's notebook
list.

Code or data copied from another repository needs a note saying where it came from
(repository, path and commit) and under what licence. Put it in a header in a copied
module, or as a row in `src/flyem_analysis_starter/params/README.md` for package data.

Pull requests are merged with merge commits, not squash or rebase, so commit SHAs cited
in the docs stay valid.

## Rebuilding the data

This is maintainer work, and it needs a token and this repository's Pixi environment,
because the pinned navis and connectome_interpreter forks are not on PyPI.
`build-data` writes to `cache/build/<tag>/`, never over the downloaded files, and
`--compare` checks the result against them:

```bash
pixi run build-data --dataset malecns_v1.0 --compare
```

| Step | Male CNS | FAFB-FlyWire |
| --- | --- | --- |
| `matrices` (meta and connectivity, mostly the neuPrint download) | about 16 min | about 6 min |
| `flow` (hitting-time layers) | about 5 min | about 1.5 min |

Times are on a laptop, so neither step needs the cluster. The flow step is fast because
of the batched `BayesianTraversalModel` in the navis fork (navis-org/navis#202), and
`config.FLOW_METHOD = "legacy"` keeps its results byte-identical to the published files.
`pixi run publish-data` uploads a build as a new data release and updates
`params/data_manifest.json`.

## Making a release

Releases are installed from their Git tag. Nothing is published to PyPI.

1. On a branch, set `version` in both `pyproject.toml` and `pixi.toml` and run
   `pixi install`, which updates `pixi.lock`. Move the changelog's "Unreleased" entries
   under a new `## x.y.z (date)` heading, and update the tag in the README install line.
2. Merge the pull request once CI is green.
3. Tag the merge commit on `main` and push the tag:
   `git tag -a vx.y.z -m "vx.y.z" && git push origin vx.y.z`.
4. On a new branch, set both versions to the next development version (for example
   `0.2.0.dev0`), run `pixi install`, and merge. Installs from `main` then report a
   different version from the tag.

If `pixi.toml` pins a fork commit, also tag that commit on the fork
(`flyem-analysis-starter-vx.y.z`), so it stays on GitHub if the fork's branch is rebased
or deleted.
