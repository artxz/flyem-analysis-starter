# AGENTS.md

Context for AI coding assistants working in this repository. Tool-specific additions go in
sibling files (`CLAUDE.md` imports this one).

## Project

**flyem-analysis-starter** (import `flyem_analysis_starter`) is a starting point for
analysing FlyEM connectome data, mainly the male central nervous system (male CNS, neuPrint
`male-cns:v1.0`) and FlyWire/FAFB (`flywire-fafb:v783b`). It provides a Pixi environment,
downloadable prebuilt data, a small tested library, tutorials and a gallery of paper
figures. The plan and its status are in `docs/plan.md`; terms are defined in
`docs/glossary.md`.

## Layout

```text
src/flyem_analysis_starter/
  config.py           # every path and constant: PROJECT_ROOT, DATA_DIR, CACHE_DIR, DATASETS
  neuprint_client.py  # connect(), get_client(); lazy, raises NeuprintConnectionError
  data/               # load_meta/prop/inprop/flow, fetch_data; build.py and publish.py (maintainer)
  eyemap/             # eye maps, coords2
  plotting/           # plot_2d_cns, plot_3d_cns, cached fetchers, roi_assets
  params/             # package data; params/README.md lists sources and licences
  smoke.py            # `pixi run smoke`: import the heavy stack, one tiny neuPrint query
tutorials/            # 00_setup … 05_plot_neurons (.ipynb paired with .py)
examples/paper_figs/  # gallery: male CNS, optic lobe, visual pathways figures
deferred/             # ol_rf.py, waiting for missing upstream modules
tests/                # pytest; markers `data` (needs downloaded files) and `neuprint` (needs a token)
tools/check_pairs.py  # `pixi run -e dev check-pairs`: every notebook matches its .py
.github/workflows/    # ci.yml: one job on PRs, main and monthly (no neuPrint token)
```

## Key concepts

- `meta` is the neuron table; `meta.idx` is each neuron's row **and** its row and column in
  the matrices (it equals the row number).
- `prop[i, j]` = synapses from neuron `i` (pre, **rows**) onto `j` (post, **columns**),
  scipy CSC. `inprop` = `prop` divided by column sums (fraction of `j`'s input from `i`),
  derived by `data.load_inprop()`, never stored.
- **Instance** = type + side (`LC10a_R`); most analyses group by instance. Grouping rule:
  **sum over presynaptic** neurons, **average over postsynaptic** neurons
  (`connectome_interpreter.group_paths(..., combining_method="mean")`).
- **Effective weight**: product of `inprop` along a path, summed over paths of one length.
- `meta.sign`: acetylcholine +1, GABA/glutamate −1, others 0. The pathway tutorials treat
  other transmitters and L1 as +1.
- `coords` = `"x,y"` with `x = hex2 - hex1`, `y = hex2 + hex1`, shared by both optic lobes;
  `coords2` separates the eyes (right eye positive x, left eye mirrored to negative x).
- Flow layers (hitting times) come from `connectome_interpreter.find_instance_flow`
  seeded from one eye's visual inputs (20 steps, threshold 0.1, `config.FLOW_METHOD`).
- neuPrint positions are 8 nm voxels for the male CNS. In neuprint-python,
  `NeuronCriteria(bodyId=, type=, instance=)` are OR'd together, not AND'd.

## Rules

- **Environment:** run everything through Pixi (`pixi run …`, `pixi run -e dev pytest`).
  Python is pinned to 3.11. navis and connectome_interpreter come from pinned fork commits
  in `pixi.toml`; don't change them casually.
- **Notebooks:** `tutorials/` and `examples/` hold `.ipynb` + `.py:percent` pairs. Edit the
  `.py`, then `pixi run jupytext --sync <file>` (not a jupytext on `PATH`, which may be an
  older version). Pre-commit hooks strip outputs and check the pairs; if a hook modifies
  files, `git add` them and commit again. Each tutorial must pass Restart & Run All.
- **Paths:** the library never reads from the repository root. Package data goes through
  `config.params_path()`, downloads into `config.DATA_DIR`, caches into `config.CACHE_DIR`.
  Never build paths from `.env` or `PIXI_PROJECT_ROOT`.
- **Public API:** the names in each subpackage's `__all__`, plus `config`, are stable. Changing
  them needs `tests/public_api.txt`, a `CHANGELOG.md` entry and, for removals, one release
  with a `DeprecationWarning`. Public names need docstrings and type hints.
- **Data:** `cache/` and `local/` are gitignored; never commit data files. `cache/data/` is
  filled only by `fetch-data` (or a deliberate copy of a `build-data` output).
  `params/data_manifest.json` is written only by `publish-data`.
- **Secrets:** the neuPrint token is `NEUPRINT_APPLICATION_CREDENTIALS` in `.env`. Never
  print it or write it into a notebook. Notebook outputs are stripped before commit.
- **Tests:** `pixi run -e dev pytest -m "not data and not neuprint"` needs neither data nor
  a token; drop the `-m` filter locally when both are available.
- **Lint and CI:** ruff (settings in `pyproject.toml`) runs in pre-commit and in CI;
  it skips `*.ipynb` (linted through their `.py` pairs) and the two upstream copies. CI (`.github/workflows/ci.yml`)
  is deliberately one simple job: lint, `fetch-data`, `pytest -m "not neuprint"`, and the
  notebooks that need no token. It has no neuPrint token, so run anything that queries
  neuPrint locally (see `CONTRIBUTING.md`). A new token-free notebook goes into its list.
  A `pyproject.toml` change also changes `pixi.lock` (the editable package's hash);
  commit both, since CI installs `--locked`.
- **Git:** pull requests are merged with merge commits (not squash or rebase), because
  release notes and docs cite commit SHAs.
