# flyem-analysis-starter

A ready-made starting point for analysing FlyEM connectomes: the male central nervous
system (male CNS, neuPrint `male-cns:v1.0`) and FAFB-FlyWire (`flywire-fafb:v783b`).
Fork or clone it and build your own analysis on top. You get:

- **An environment that just works:** one [Pixi](https://pixi.sh) command installs
  neuprint-python, navis, connectome_interpreter, flybrains and cloud-volume, the same on
  Windows, macOS and Linux.
- **Data:** prebuilt neuron tables and connectivity matrices, downloaded with one command.
- **Tutorials** that each teach one idea, and a **gallery** that reproduces published
  figures.
- **A small tested library,** `flyem_analysis_starter`, for loading the data, eye-map
  coordinates and plotting neurons over brain outlines.

## Get started

1. **Install [Pixi](https://pixi.sh)** (once per computer), then open a new terminal:

   ```bash
   curl -fsSL https://pixi.sh/install.sh | sh    # macOS and Linux
   ```

   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm -useb https://pixi.sh/install.ps1 | iex"   # Windows
   ```

2. **Clone the repository and add your neuPrint token:**

   ```bash
   git clone https://github.com/artxz/flyem-analysis-template.git
   cd flyem-analysis-template
   cp .env.example .env    # Windows Command Prompt: copy .env.example .env
   ```

   Sign in at [neuprint.janelia.org](https://neuprint.janelia.org) with a Google account,
   open **Account**, copy your token, and paste it into `.env` after
   `NEUPRINT_APPLICATION_CREDENTIALS=`. One token opens every neuPrint dataset,
   FAFB-FlyWire included (see [Tokens for FAFB-FlyWire](#tokens-for-fafb-flywire)), and
   `.env` is never committed. Tutorials `02`–`04` run without a token, so you can also
   skip this step for now.

3. **Install, download the data and start Jupyter:**

   ```bash
   pixi install          # a few minutes the first time
   pixi run smoke        # optional: checks the environment and your token in seconds
   pixi run fetch-data   # male CNS data, about 90 MB
   pixi run lab          # opens Jupyter Lab
   ```

4. **Open `tutorials/00_setup.ipynb`**, which checks your setup, then work through the
   tutorials in order.

If you add or change the token while Jupyter is running, restart the notebook kernel.

## Tutorials

| Notebook | What you learn | Needs |
| --- | --- | --- |
| [00_setup](tutorials/00_setup.py) | Check the environment, data folders, data and token | — |
| [01_query_neuprint](tutorials/01_query_neuprint.py) | Find neurons, connections and synapses in neuPrint; write a Cypher query | token |
| [02_connectivity_matrices](tutorials/02_connectivity_matrices.py) | `meta`, `prop` and `inprop`; type vs instance; grouping | data |
| [03_pathways](tutorials/03_pathways.py) | Signs, effective weights, barcode plots, pathway graphs | data |
| [04_receptive_fields](tutorials/04_receptive_fields.py) | The eye's hex lattice; receptive fields for one and both eyes | data |
| [05_plot_neurons](tutorials/05_plot_neurons.py) | Skeletons, meshes, brain outlines, ROIs and synapses | token |

Each runs top to bottom in about a minute on a laptop. Every notebook has a `.py` twin
holding the same code as plain text (via Jupytext). You can open either one, and saving
one updates the other.

The **gallery** in [examples/paper_figs/](examples/paper_figs/) reproduces figures from
Berg et al. 2026 (`male_cns`, male CNS), Nern et al. 2025 (`optic_lobe`, optic lobe) and
Hoeller, Zhao et al. 2026 (`visual_pathways_layers`, visual pathways). These notebooks are
longer. The first two need the token.

Unfamiliar terms (`prop`, `inprop`, instance, hex coordinates, flow layers, …) are
explained in the [glossary](docs/glossary.md).

## Where to put your own work

Keep your analysis in a folder of your own, for example `analysis/`, and copy any tutorial
you want to adapt into it. If you leave `src/`, `tutorials/` and `examples/` untouched,
updates from this repository merge without conflicts. Everything runs through Pixi:
`pixi run lab` for notebooks, `pixi run python my_script.py` for scripts, and
`pixi add <package>` to add a dependency.

| Folder | Contents |
| --- | --- |
| `tutorials/`, `examples/paper_figs/` | The notebooks above |
| `src/flyem_analysis_starter/` | The library |
| `cache/` | Downloaded data (`cache/data/`) and cached skeletons, meshes and synapses (gitignored) |
| `docs/` | [Glossary](docs/glossary.md) and [project plan](docs/plan.md) |

## Using the package in another project

You can install the library into any Python 3.11+ environment from a release tag. It is
not on PyPI.

```bash
pip install "flyem-analysis-starter[all] @ git+https://github.com/artxz/flyem-analysis-template.git@v0.1.0"
```

Drop `@v0.1.0` to get the latest `main`. [CHANGELOG.md](CHANGELOG.md) lists what each
release changed. The extras are `neuprint`, `plotting`, `analysis` and `all`. Without
extras you get only the data loaders.

```python
from flyem_analysis_starter import data

data.fetch_data("malecns_v1.0")  # once; verifies hashes and skips files already present
meta = data.load_meta("malecns_v1.0")
inprop = data.load_inprop("malecns_v1.0")
```

In a clone, data goes to `cache/data/` and caches to `cache/`. In an installed copy, both
go to your per-user data and cache folders. To move them, set `FLYEM_DATA_DIR` or
`FLYEM_CACHE_DIR` in `.env`, which an installed copy reads from the current folder.
`flyem_analysis_starter.config.DATA_DIR` shows the folder in use.

## Data

| Dataset tag | neuPrint dataset | Files | Licence |
| --- | --- | --- | --- |
| `malecns_v1.0` | `male-cns:v1.0` | `meta`, `prop`, right-eye flow layers | [CC BY 4.0](https://male-cns.janelia.org/download/) |
| `flywire-fafb-v783b` | `flywire-fafb:v783b` | `meta`, `prop`, left-eye flow layers | [CC BY-NC 4.0](https://flywire.ai/guidelines) (non-commercial) |

`pixi run fetch-data` downloads the male CNS data. Add `--dataset flywire-fafb-v783b` for
FAFB-FlyWire, or `--all` for both. The files are built from neuPrint by the code in
`src/flyem_analysis_starter/data/` and hosted as GitHub releases of this repository
(`data-<dataset>-r<n>`). Each file is checked against its SHA-256 hash on download.
[CONTRIBUTING.md](CONTRIBUTING.md#rebuilding-the-data) explains how to rebuild them.

### Tokens for FAFB-FlyWire

Nothing in this repository needs a separate FlyWire token:

- **Downloading the data:** `pixi run fetch-data --dataset flywire-fafb-v783b` needs no
  token at all, because the files are public.
- **Querying neuPrint:** your neuPrint token from step 2 of
  [Get started](#get-started) also opens FAFB-FlyWire, which is on a different server
  (neuprint-cns.janelia.org). Connect with the dataset tag, which picks the right server
  even if `.env` sets `NEUPRINT_SERVER_URL`:

  ```python
  from flyem_analysis_starter import neuprint_client

  client = neuprint_client.connect(dataset="flywire-fafb-v783b")
  ```

You need a FlyWire token, also called a CAVE token, only to use FlyWire's own servers,
for example with [caveclient](https://caveconnectome.github.io/CAVEclient/) or
[fafbseg](https://fafbseg-py.readthedocs.io). Neither is installed here. To set one up:

1. Add the client to the environment with `pixi add --pypi caveclient`.
2. Open <https://global.daf-apis.com/auth/api/v1/create_token>, sign in with a Google
   account, and copy the token. Accept FlyWire's terms of service if asked. A new token
   invalidates your previous one, so if you already have a token, copy it from
   <https://global.daf-apis.com/sticky_auth/settings/tokens> instead.
3. Save it once from a terminal, not from a notebook you might commit:

   ```bash
   pixi run python -c "from caveclient import CAVEclient; CAVEclient().auth.save_token(token=input('Token: '))"
   ```

   This stores the token in `~/.cloudvolume/secrets/`, outside the repository, where
   caveclient and fafbseg find it.

If you use the data, cite the papers for each dataset you use:

**Male CNS**

- Berg S, Beckett IR, Costa M, et al. (2026). Sexual dimorphism in the complete
  *Drosophila* male central nervous system connectome. *Cell* 189(18), 5504–5526.
  <https://doi.org/10.1016/j.cell.2026.08.015>
- Nern A, Loesche F, Takemura S, et al. (2025). Connectome-driven neural inventory of a
  complete visual system. *Nature* 641, 1225–1237.
  <https://doi.org/10.1038/s41586-025-08746-0>

**FAFB-FlyWire**

- Zheng Z, Lauritzen JS, Perlman E, et al. (2018). A complete electron microscopy volume
  of the brain of adult *Drosophila melanogaster*. *Cell* 174(3), 730–743.e22.
  <https://doi.org/10.1016/j.cell.2018.06.019>
- Dorkenwald S, Matsliah A, Sterling AR, et al. (2024). Neuronal wiring diagram of an
  adult brain. *Nature* 634, 124–138. <https://doi.org/10.1038/s41586-024-07558-y>
- Schlegel P, Yin Y, Bates AS, et al. (2024). Whole-brain annotation and
  multi-connectome cell typing of *Drosophila*. *Nature* 634, 139–152.
  <https://doi.org/10.1038/s41586-024-07686-5>

The eye maps used in tutorial `04` come from the eyemap archive (see
[Acknowledgements](#acknowledgements-and-third-party-code)).

## Troubleshooting

- **Something is broken and you're not sure what:** run `pixi run smoke`. It imports the
  whole stack and runs one tiny neuPrint query, so a broken environment or token shows up
  in seconds.
- **A notebook can't find a data file:** run `pixi run fetch-data`. If you set
  `FLYEM_DATA_DIR`, check that it points where you expect.
- **`NeuprintConnectionError`:** the token is missing or wrong. Redo step 2 of
  [Get started](#get-started), then restart the kernel.
- **`fetch-data` says a file is locked (Windows):** close the notebooks that have the data
  open, then run it again.
- **The kernel crashes after a `pixi.toml` change moved a package from PyPI to
  conda-forge:** old pip files survive `pixi install`. Delete the `.pixi` folder and run
  `pixi install` again.

## Help and contributing

Ask questions and report bugs in
[GitHub issues](https://github.com/artxz/flyem-analysis-template/issues). For questions
about the neuPrint data itself, see the help pages on the neuPrint website. To contribute,
see [CONTRIBUTING.md](CONTRIBUTING.md). One maintainer reviews on a best-effort basis.

## Acknowledgements and third-party code

Libraries this repository builds on:

| Library | Used for | Licence |
| --- | --- | --- |
| [neuprint-python](https://github.com/connectome-neuprint/neuprint-python) | neuPrint queries | BSD-3-Clause |
| [navis](https://github.com/navis-org/navis) | neuron plotting, traversal model (pinned to a fork commit until navis-org/navis#202 is released) | GPL-3.0-or-later |
| [connectome_interpreter](https://github.com/YijieYin/connectome_interpreter) | paths, effective connectivity, flow, hex plots (pinned to a fork commit) | MIT |
| [navis-flybrains](https://github.com/navis-org/navis-flybrains) | transforms between template brains | GPL-3.0-or-later |
| [cloud-volume](https://github.com/seung-lab/cloud-volume) | meshes and brain shells | BSD-3-Clause |

Code and data adapted from other repositories. Each file's header and
[params/README.md](src/flyem_analysis_starter/params/README.md) give the details.

| Source | What came from it | Licence |
| --- | --- | --- |
| [reiserlab/visualpathways](https://github.com/reiserlab/visualpathways) | `plotting/plotter.py` (adapted), `plotting/ng_view.py` and `deferred/ol_rf.py` (copied), the data-build and flow code in `data/`, the optic-lobe lookup tables in `params/` | GPL-3.0 |
| [reiserlab/male-drosophila-visual-system-connectome-code](https://github.com/reiserlab/male-drosophila-visual-system-connectome-code) (Nern et al. 2025) | earlier version of `plotter.py`; the optic-lobe gallery reproduces its figures | GPL-3.0 |
| [Eyemap archive](https://artxz.github.io/eyemap-archive) (Reiser Lab) | the bundled male CNS eye map; `pixi run download-eyemaps` fetches others | data CC BY-SA 4.0 (cite Zhao et al. 2022 and Nern et al. 2025) |
| [flyconnectome/2025malecns](https://github.com/flyconnectome/2025malecns) | connectivity clusters, downloaded at run time by the male CNS gallery, not redistributed | none stated |

## Licence

GPL-3.0 ([LICENSE](LICENSE)), inherited from reiserlab/visualpathways, which parts of the
code and the optic-lobe lookup tables are adapted from. You can use, change and share the
code, including in your own analyses. If you distribute a modified version, or software
that includes it, that must also be under GPL-3.0 with its source available. The licence
does not cover your analysis results or figures.

The data have their own licences (see [Data](#data)), and so does the bundled eye map
(CC BY-SA 4.0).
