# flyem-analysis-starter

A starting point for analysing FlyEM connectome data: the male central nervous system
(male CNS) and FlyWire/FAFB. It gives you

- a reproducible [Pixi](https://pixi.sh) environment with neuprint-python, navis,
  connectome_interpreter, flybrains and cloud-volume, the same on Windows, macOS and Linux
- prebuilt neuron tables and connectivity matrices, downloaded with one command
- a small tested library, `flyem_analysis_starter`, for loading the data, eye-map
  coordinates and plotting neurons over brain outlines
- tutorials that each teach one idea, and a gallery that reproduces published figures

Fork or clone it to start your own analysis. Status and plans: [docs/plan.md](docs/plan.md).

## Quickstart

Install Pixi (see [pixi.sh](https://pixi.sh) for Windows), then:

1. Clone the repository and set up `.env` **before anything else**. The repository
   expects it: it holds your neuPrint token and any optional settings.

   ```bash
   git clone https://github.com/artxz/flyem-analysis-template.git
   cd flyem-analysis-template
   cp .env.example .env   # Windows Command Prompt: copy .env.example .env
   ```

   Then get a token and paste it into `.env` (see [neuPrint token](#neuprint-token)).

2. Install, download the data and start Jupyter:

   ```bash
   pixi install          # the environment, a few minutes the first time
   pixi run smoke        # optional: checks the environment and your token in seconds
   pixi run fetch-data   # male CNS data, about 90 MB
   pixi run lab          # Jupyter Lab
   ```

Open `tutorials/00_setup.ipynb` to check everything, then work through the tutorials in
order.

### neuPrint token

1. Sign in at [neuprint.janelia.org](https://neuprint.janelia.org) with a Google account
   and open **Account** to copy your token.
2. Paste it into `.env` after `NEUPRINT_APPLICATION_CREDENTIALS=` (copy `.env.example`
   to `.env` first if you skipped step 1 above).
3. Restart any running notebook kernel.

`.env` is gitignored. The same token opens every dataset on the server.

## Tutorials

| Notebook | Teaches | Needs |
| --- | --- | --- |
| [00_setup](tutorials/00_setup.py) | Checks the environment, data folders, data and token | — |
| [01_query_neuprint](tutorials/01_query_neuprint.py) | Find neurons, connections and synapses in neuPrint; your own Cypher query | token |
| [02_connectivity_matrices](tutorials/02_connectivity_matrices.py) | `meta`, `prop` vs `inprop`, type vs instance, grouping | data |
| [03_pathways](tutorials/03_pathways.py) | Signs, effective weights, barcode plots, pathway graphs | data |
| [04_receptive_fields](tutorials/04_receptive_fields.py) | The eye's hex lattice, receptive fields for one and both eyes | data |
| [05_plot_neurons](tutorials/05_plot_neurons.py) | Skeletons, meshes, brain outlines, ROIs and synapses | token |

Each runs top to bottom in about a minute on a laptop. The `.py` files are the same
notebooks in plain text (Jupytext); open either.

The gallery in [examples/paper_figs/](examples/paper_figs/) reproduces figures from Berg et
al. 2026 (male CNS), Nern et al. 2025 (optic lobe) and Hoeller, Zhao et al. 2026 (visual
pathways). These notebooks are longer and need the token.

Terms such as `prop`, `inprop`, instance, hex coordinates and flow layers are explained in
the [glossary](docs/glossary.md).

## Using the package from your own project

The package installs into any Python 3.11+ environment from a release tag on GitHub (it
is not published to PyPI):

```bash
pip install "flyem-analysis-starter[all] @ git+https://github.com/artxz/flyem-analysis-template.git@v0.1.0"
```

Drop `@v0.1.0` to install the latest `main` instead; [CHANGELOG.md](CHANGELOG.md) lists
what each release changed.

The extras are `neuprint`, `plotting`, `analysis` and `all`; without them you get only
the data loaders. Then, in Python:

```python
from flyem_analysis_starter import data

data.fetch_data("malecns_v1.0")  # once; checks hashes, skips files already there
meta = data.load_meta("malecns_v1.0")
inprop = data.load_inprop("malecns_v1.0")
```

Where files go:

| What | In a clone | In an installed copy | Override in `.env` |
| --- | --- | --- | --- |
| Downloaded data | `cache/data/` | per-user data folder (`platformdirs`) | `FLYEM_DATA_DIR` |
| Caches (skeletons, meshes, synapses, ROIs) | `cache/` | per-user cache folder | `FLYEM_CACHE_DIR` |

`print(flyem_analysis_starter.config.DATA_DIR)` shows the folder in use. An installed copy
reads `.env` from the current working folder.

Rebuilding the data (`build-data`) needs the Pixi environment of this repository, because
it uses navis and connectome_interpreter versions that are not on PyPI yet.

## Data

| Dataset tag | neuPrint dataset | Files | Licence |
| --- | --- | --- | --- |
| `malecns_v1.0` | `male-cns:v1.0` | `meta`, `prop`, right-eye flow layers | [CC BY 4.0](https://male-cns.janelia.org/download/) |
| `flywire-fafb-v783b` | `flywire-fafb:v783b` | `meta`, `prop`, left-eye flow layers | [CC BY-NC 4.0](https://flywire.ai/guidelines) (non-commercial) |

The files are derived from neuPrint by `pixi run build-data` (code in
`src/flyem_analysis_starter/data/build.py`) and hosted as release assets of this
repository, one release per build (`data-<dataset>-r<n>`). Each release names the commit
that built it, and `fetch-data` checks every file against the SHA-256 hash in the package.

If you use the data, cite the dataset:

- **Male CNS:** Berg S, Beckett IR, Costa M, et al. (2026). Sexual dimorphism in the
  complete *Drosophila* male central nervous system connectome. *Cell* 189(18),
  5504–5526. <https://doi.org/10.1016/j.cell.2026.08.015>
- **FlyWire:** Dorkenwald S, Matsliah A, Sterling AR, et al. (2024). Neuronal wiring
  diagram of an adult brain. *Nature* 634, 124–138. And Schlegel P, Yin Y, Bates AS, et
  al. (2024). Whole-brain annotation and multi-connectome cell typing of *Drosophila*.
  *Nature* 634, 139–152.

The eye-map coordinates in `04` additionally come from the eyemap archive (see
Acknowledgements).

### Rebuilding the data (maintainers)

`build-data` needs the token. It writes to `cache/build/<tag>/`, never over the downloaded
files, and `--compare` checks the result against them:

```bash
pixi run build-data --dataset malecns_v1.0 --compare
```

| Step | Male CNS | FlyWire |
| --- | --- | --- |
| `matrices` (meta and connectivity, mostly neuPrint download) | about 16 min | about 6 min |
| `flow` (hitting-time layers) | about 5 min | about 1.5 min |

Times are on a laptop; neither step needs the cluster. The flow step took about 3 hours
with navis 1.11. It is fast now because the environment uses navis with the batched
`BayesianTraversalModel` (navis-org/navis#202); `config.FLOW_METHOD = "legacy"` keeps the
results byte-identical to the published files. `pixi run publish-data` uploads a build as
a new release.

## Project layout

```text
├── pixi.toml / pixi.lock        # environment and tasks (lab, fetch-data, build-data, …)
├── pyproject.toml               # package metadata, Jupytext and pytest config
├── .env.example                 # neuPrint token and optional overrides
├── src/flyem_analysis_starter/  # the library (installed editable by `pixi install`)
│   ├── config.py                # DATA_DIR, CACHE_DIR, dataset registry
│   ├── neuprint_client.py       # lazy neuPrint connection
│   ├── data/                    # load and download data; build and publish (maintainers)
│   ├── eyemap/                  # eye maps, hex coordinates
│   ├── plotting/                # neurons over brain outlines
│   └── params/                  # lookup tables shipped with the package
├── tutorials/                   # 00–05 (.ipynb paired with .py)
├── examples/paper_figs/         # gallery
├── deferred/                    # code waiting for missing dependencies
├── docs/                        # plan, glossary
├── tests/
├── tools/                       # development scripts (notebook pair check)
└── .github/workflows/           # CI: one job on pull requests, main and monthly
```

## Troubleshooting

- **First check:** `pixi run smoke` imports the full stack (neuprint, navis,
  connectome_interpreter, torch, cloud-volume, flybrains) and runs one tiny neuPrint
  query, so a broken environment or token shows up in seconds.
- **A notebook cannot find a data file:** run `pixi run fetch-data`, or check
  `config.DATA_DIR` if you set `FLYEM_DATA_DIR`.
- **`NeuprintConnectionError`:** the token is missing or wrong; see "neuPrint token".
- **`fetch-data` says a file is locked (Windows):** close notebooks that have the data
  open and run it again.
- **The kernel crashes after a dependency moved from PyPI to conda-forge in `pixi.toml`:**
  stale pip files survive `pixi install`. Delete the `.pixi` folder and run
  `pixi install` again.

## Help and contributing

Questions and bug reports: [GitHub issues](https://github.com/artxz/flyem-analysis-template/issues).
For the neuPrint data itself, see the help pages on the neuPrint website. To contribute,
see [CONTRIBUTING.md](CONTRIBUTING.md); one maintainer reviews on a best-effort basis.

## Acknowledgements and third-party code

Installed libraries this repository builds on:

| Library | Used for | Licence |
| --- | --- | --- |
| [neuprint-python](https://github.com/connectome-neuprint/neuprint-python) | neuPrint queries | BSD-3-Clause |
| [navis](https://github.com/navis-org/navis) | neuron plotting, traversal model (pinned to a fork commit until navis-org/navis#202 is released) | GPL-3.0-or-later |
| [connectome_interpreter](https://github.com/YijieYin/connectome_interpreter) | paths, effective connectivity, flow, hex plots (pinned to a fork commit) | MIT |
| [navis-flybrains](https://github.com/navis-org/navis-flybrains) | transforms between template brains | GPL-3.0-or-later |
| [cloud-volume](https://github.com/seung-lab/cloud-volume) | meshes and brain shells | BSD-3-Clause |

Code and data adapted from other repositories (details in each file's header and in
[params/README.md](src/flyem_analysis_starter/params/README.md)):

| Source | What came from it | Licence |
| --- | --- | --- |
| [reiserlab/visualpathways](https://github.com/reiserlab/visualpathways) | `plotting/plotter.py` (adapted), `plotting/ng_view.py` and `deferred/ol_rf.py` (copied), the data-build and flow code in `data/`, the optic-lobe lookup tables in `params/` | GPL-3.0 |
| [reiserlab/male-drosophila-visual-system-connectome-code](https://github.com/reiserlab/male-drosophila-visual-system-connectome-code) (Nern et al. 2025) | earlier version of `plotter.py`; the optic-lobe gallery reproduces its figures | GPL-3.0 |
| [Eyemap archive](https://artxz.github.io/eyemap-archive) (Reiser Lab) | the bundled male CNS eye map; `download-eyemaps` fetches others | data CC BY-SA 4.0 (cite Zhao et al. 2022 and Nern et al. 2025) |
| [flyconnectome/2025malecns](https://github.com/flyconnectome/2025malecns) | connectivity clusters, downloaded at run time by the male CNS gallery, not redistributed | none stated |

## Licence

GPL-3.0 ([LICENSE](LICENSE)), the licence of reiserlab/visualpathways, from which parts
of the code and the optic-lobe lookup tables are adapted (see above). You can use,
change and share the code, including in your own analyses; if you distribute a modified
version or software that includes it, it must also be under GPL-3.0 with its source
available. Your analysis results and figures are not affected.

The data have their own licences (see [Data](#data)), and so does the bundled eye map
(CC BY-SA 4.0).
