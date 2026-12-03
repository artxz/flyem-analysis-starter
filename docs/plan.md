# Plan

What this repository is for, where it stands, what is still open and the decisions behind
it. The history of how it was built (phases 0–5, November 2026) is in git:
`git show 2e86f0e:docs/plan.md` is the full plan before it was condensed.

## Purpose

A shared starting point for analysing FlyEM connectome data, for analysts who are new to
the data or the tooling. They fork or clone it instead of assembling an environment, data
pipeline and plotting code from scratch. It provides a Pixi environment, prebuilt male CNS
and FlyWire/FAFB data, a small tested library (`flyem_analysis_starter`), tutorials that
each teach one idea, and a gallery that reproduces published figures.

It does not hold anyone's ongoing research (that lives in forks or separate repositories),
and it does not replace neuprint-python, navis or connectome_interpreter: it combines them
for FlyEM workflows.

Two uses are supported: a clone or fork (the main path, since the tutorials and Pixi tasks
live here), and installing the package into another project from a Git tag.

## Success criteria

A new analyst clones the repository, runs two commands and has a working connectivity
notebook in under 15 minutes, with no help from the authors. Concretely:

- `pixi install` and `pixi run fetch-data`, then tutorial `02`, take under 15 minutes on
  Windows, macOS and Linux. CI runs this path on all three on every pull request (3–10 min
  per job with the environment cached).
- Every tutorial runs top to bottom on a fresh clone: `00` and `02`–`04` with no `.env`
  (checked in CI), and `01` and `05` with a token (checked by hand).
- Nothing a tutorial needs sits in a gitignored folder, apart from downloaded data.
- The built wheel, installed outside the repository, can `fetch_data()`, load `meta` and
  `prop` and draw an ROI outline (`test_installed_wheel_outside_repo` in CI).
- A newcomer can look up `prop`, `inprop`, instance, type and hex coordinates in
  [glossary.md](glossary.md).

## Status (2026-12-03)

`v0.1.0` is released (install from the Git tag), and `main` is at `0.2.0.dev0`. The data
releases `data-malecns_v1.0-r1` and `data-flywire-fafb-v783b-r1` are published, so a
fresh clone works end to end. CI is one job on three systems with no neuPrint token, and
`main` requires it to pass.

## Open items

1. **Pip installs get PyPI navis and connectome-interpreter, not the forks.** The
   `plotting` and `analysis` extras in `pyproject.toml` list them unpinned, so the
   Git-URL install in the README gets the PyPI releases. The Pixi environment pins the
   forks. Features that may break in a pip install:
   - `eyemap.eyemap_dir()`'s docstring says to pass `eyemap_dir=` to
     `connectome_interpreter.hex_heatmap()` and `plot_mollweide_projection()`. This
     argument came from the fork, and tutorial `04` uses it. If PyPI lacks it, the call
     fails with a `TypeError`.
   - `data/flow.py` passes `method=` to `find_instance_flow`, which PyPI lacks, so
     `build-data` needs the Pixi environment (CONTRIBUTING says so).

   To do: check which PyPI releases have `eyemap_dir=`. Then say in the README which
   features need the forks, or point the extras at the fork commits.
2. **Purge the old commits that held an email address.** Ask GitHub Support to purge
   `fafd5d2`, `ea662bd` and `fdd6fb4`, which held the owner's email in notebook outputs.
   No branch reaches them, but GitHub still serves them by SHA through the fork network.
   Only the repository owner can file this. Moving to a new repository would not remove
   them, and it would break the data URLs and the cited SHAs.
3. **A hand-timed fresh-clone run** by someone who did not build the repository (success
   criteria).
4. **Upstream the fork changes** once navis-org/navis#202 is merged, then switch
   `pixi.toml` to released versions. This also resolves item 1.
5. **Move `deferred/ol_rf.py` and `s3_effconn` into the library** (as `rf.py` and an
   optional `build-data` step). `ol_rf.py` needs eight modules that were never committed:
   `utils.config`, `utils.cache`, `utils.core_data`, `utils.ol_data`, `utils.vic`,
   `utils.alpha_shape`, `utils.external_rf` and `utils.polarity`. Recover or rewrite them
   first. No tutorial or gallery notebook needs them.

## Decisions

- **Public repository**, GPL-3.0-only. The licence matches reiserlab/visualpathways,
  which `plotter.py`, `ng_view.py`, `ol_rf.py` and the `params/` tables come from, and
  which has no "or later" notice.
- **One maintainer.** The stable API is narrow (see CONTRIBUTING): the names in `__all__`,
  `config`, and the hosted data's file names and columns. Tutorials and examples are
  copy-and-edit material. With no second reviewer, required CI checks gate `main`
  instead of required reviews.
- **Distribution:** from a Git tag only, nothing on PyPI. A PyPI publishing step per
  release is not worth it for one maintainer.
- **Simple CI:** one job, no neuPrint secret. Anything that queries neuPrint is checked
  by hand (CONTRIBUTING lists the checks). The monthly run turns the Pixi cache off, so
  a package that disappears from a channel shows up even with no commits. GitHub pauses
  scheduled workflows after 60 days without repository activity.
- **Paths:** the library never reads from the repository root. Package data is read with
  `config.params_path()`, downloads go to `DATA_DIR` and caches to `CACHE_DIR`, and
  `config.py` is the only module that builds paths. `.env` holds only secrets and
  overrides, never the location of the root. This follows connectome_interpreter, navis
  and flybrains.
- **Data hosting:** GitHub release assets on this repository, one release per dataset
  build, tagged `data-<dataset>-r<n>` and created with `--latest=false`. Assets are never
  replaced: a rebuild gets a new tag and new manifest entries. The trade-offs are no DOI,
  and the data goes with the repository. Each manifest entry holds a list of URLs, so a
  mirror such as a Zenodo archive can be added later.
- **Data licences:** male CNS is CC BY 4.0. For FlyWire, flywire.ai/guidelines says
  CC BY-NC 4.0, while the Zenodo connectivity record says CC BY 4.0. We use the stricter
  one. A later `-r2` release can loosen it if FlyWire confirms CC BY.
- **Fork pins:** navis `ecb4e5b` (navis-org/navis#202, batched `BayesianTraversalModel`)
  and connectome_interpreter `d2f9f16` (adds `method`), pinned with `rev =` to the
  commits that built the published flow files. Both carry the tag
  `flyem-analysis-starter-v0.1.0` on their fork, so they stay on GitHub if their branches
  move. `config.FLOW_METHOD = "legacy"` keeps the navis < 1.12 maths, so rebuilds are
  byte-identical.

## Notes for rebuilding data

- The male CNS `prop.npz` hash depends on the build platform. The zip entries record the
  operating system that made them, so a Windows build and a Unix build differ by one
  byte with identical arrays. `test_local_data_matches_manifest` catches this.
- The connectivity download is chunked (20,000 presynaptic neurons per
  `fetch_adjacencies` call), because one call for the whole male CNS ran out of memory
  on a 16 GB machine.
