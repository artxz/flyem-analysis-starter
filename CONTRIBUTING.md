# Contributing

This repository has one maintainer. Issues and pull requests are welcome and are handled
on a best-effort basis, so expect replies to take a while.

## What is stable, and what to copy and edit

| Part | Status | What that means for you |
| --- | --- | --- |
| `src/flyem_analysis_starter/`: the names each subpackage lists in `__all__`, plus `config` | **Stable** | Safe to import from your own code. A public name is removed or renamed only after one release that warns (`DeprecationWarning`); `CHANGELOG.md` says what to change. |
| File names and columns of the hosted data | **Stable** | A change gets a new data release and a changelog entry. |
| Names starting with `_`, and everything not in `__all__` | Not stable | May change in any release. |
| `tutorials/`, `examples/` | Not stable | Teaching material: copy a notebook and edit it. They change whenever the library does; don't expect to merge them into a fork. |
| `deferred/` | Not stable | Code waiting for missing dependencies. |

Releases are tagged `v0.x.y`. Data releases are tagged separately, `data-<dataset>-r<n>`.

## Working in a fork

Keep your own analysis outside `src/`, `tutorials/` and `examples/`, for example in an
`analysis/` folder. Upstream changes then merge without conflicts. Copy a tutorial into
your folder rather than editing it in place.

## Setting up for development

```bash
pixi install
pixi run -e dev pre-commit install   # ruff, strips notebook outputs, keeps .ipynb/.py pairs in sync
pixi run smoke                       # imports the full stack, one tiny neuPrint query
pixi run -e dev pytest -m "not data and not neuprint"
```

Tests marked `data` need the downloaded data (`pixi run fetch-data`); tests marked
`neuprint` need a token in `.env`. `pixi run smoke` skips its query without a token.

Code is linted and formatted with ruff (settings in `pyproject.toml`); the pre-commit
hook runs it, or run `pixi run -e dev ruff check --fix .` and `pixi run -e dev ruff format .`.
Two files kept identical to their upstream copies are excluded.

GitHub Actions (`.github/workflows/ci.yml`) runs one job on Linux, Windows and macOS for
pull requests, pushes to `main` and once a month: ruff and `pixi run -e dev check-pairs`
(every notebook matches its `.py`), `fetch-data`, `pytest -m "not neuprint"`, and the
notebooks that need no token (tutorials `00`, `02`–`04` and
`examples/paper_figs/visual_pathways_layers`).

CI has no neuPrint token. Before merging a change that could affect them, run these
locally with yours: `pixi run smoke`, `pixi run -e dev pytest` (no `-m` filter),
tutorials `01` and `05`, and, for plotting or data changes, `examples/paper_figs/male_cns`
and `optic_lobe`.

Notebooks are stored as `.ipynb` plus a paired `.py` (Jupytext percent format). Edit
either one; `pixi run lab` keeps them in sync, or run `pixi run jupytext --sync <file>`.
If a pre-commit hook changes files, `git add` them and commit again.

## Pull requests

A pull request into `src/` needs:

- tests for new or changed behaviour (`tests/`)
- a line in `CHANGELOG.md` under "Unreleased", if the stable API changes
- an update to `tests/public_api.txt`, if names are added to or removed from `__all__`
- docstrings and type hints on public functions

A pull request that adds or changes a tutorial needs the notebook to pass
Restart & Run All, with outputs stripped (the pre-commit hook does this).

Code or data copied from another repository needs a note saying where it came from (the
repository, path and commit) and its licence: a header in a copied module, or a row in
`src/flyem_analysis_starter/params/README.md` for package data.

Pull requests are merged with merge commits, so the commit SHAs you cite stay valid.

## Making a release

Releases are installed from their Git tag; nothing is published to PyPI.

1. On a branch, set `version` in both `pyproject.toml` and `pixi.toml`, run
   `pixi install` (it updates `pixi.lock`), and move the changelog's "Unreleased"
   entries under a new `## x.y.z (date)` heading. Bump the README install line's tag.
2. Merge the pull request once CI is green.
3. Tag the merge commit on `main` and push the tag:
   `git tag -a vx.y.z -m "vx.y.z" && git push origin vx.y.z`.

If `pixi.toml` pins a fork commit, tag that commit on the fork too
(`flyem-analysis-starter-vx.y.z`), so it stays on GitHub if the fork's branch is
rebased or deleted.
