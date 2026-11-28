# ---
# jupyter:
#   jupytext:
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.5
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # 00 · Setup check
#
# Run this notebook once after installing, to check that everything the other
# tutorials need is in place. Each section says what to do if its check fails.
#
# 1. the Python environment and the analysis libraries
# 2. where the package keeps data and caches
# 3. the downloaded data
# 4. the neuPrint token (needed only for tutorials `01` and `05` and the
#    gallery)
#
# **Before you start:** in a terminal, in the project folder, run
#
# ```bash
# pixi install          # the environment (a few minutes the first time)
# pixi run fetch-data   # the male CNS data, about 90 MB
# pixi run lab          # Jupyter Lab, then open this notebook
# ```

# %% [markdown]
# ## 1. Environment
#
# The notebook should run in the Pixi environment of this project. If an import
# below fails, run `pixi install` again and pick the project's kernel.

# %%
import importlib.metadata as md
import os
import sys

print(f"Python {sys.version.split()[0]} from {sys.prefix}")

packages = [
    "flyem-analysis-starter",
    "numpy",
    "pandas",
    "scipy",
    "neuprint-python",
    "navis",
    "connectome-interpreter",
    "flybrains",
    "cloud-volume",
    "plotly",
]
for name in packages:
    try:
        print(f"  {name:24s} {md.version(name)}")
    except md.PackageNotFoundError:
        print(f"  {name:24s} NOT INSTALLED")

# %% [markdown]
# ## 2. Where files live
#
# `config` decides every location. In a clone of this repository, downloaded
# data goes to `cache/data/` and caches to `cache/`; both are gitignored. Set
# `FLYEM_DATA_DIR` or `FLYEM_CACHE_DIR` in `.env` to put them somewhere else
# (for example a larger disk).

# %%
from flyem_analysis_starter import config, data

print(f"project folder: {config.PROJECT_ROOT}")
print(f"data folder:    {config.DATA_DIR}")
print(f"cache folder:   {config.CACHE_DIR}")
print("datasets:       " + ", ".join(config.DATASETS))

# %% [markdown]
# ## 3. Data
#
# `fetch_data()` does the same as `pixi run fetch-data`: it downloads the
# dataset's files into the data folder and checks each one against the hash in
# the package. Files that are already there and correct are skipped, so running
# it again is quick.

# %%
DATASET = "malecns_v1.0"

if DATASET in data.hosted_datasets():
    paths = data.fetch_data(DATASET)
else:
    # Until the first data release is published, use the files already present.
    print(f"No hosted release for {DATASET} yet; checking {config.DATA_DIR} instead.")

meta = data.load_meta(DATASET)
prop = data.load_prop(DATASET)
print(f"meta: {len(meta):,} neurons; prop: {prop.shape}, {prop.nnz:,} connected pairs")

# %% [markdown]
# If this cell fails with `FileNotFoundError`, the data is not downloaded yet:
# run `pixi run fetch-data` in a terminal, then run the cell again. Tutorials
# `02`–`04` need nothing more than this.
#
# ## 4. neuPrint token
#
# Tutorials `01` and `05`, and the gallery, query neuPrint. They need a personal
# token:
#
# 1. sign in at <https://neuprint.janelia.org> and open **Account** to copy your
#    token
# 2. copy `.env.example` to `.env` in the project folder
# 3. paste the token after `NEUPRINT_APPLICATION_CREDENTIALS=`
# 4. restart the kernel
#
# `.env` is gitignored, so the token is never committed. Don't paste it into a
# notebook.

# %%
from flyem_analysis_starter.neuprint_client import NeuprintConnectionError, connect

token = os.environ.get("NEUPRINT_APPLICATION_CREDENTIALS", "")
if not token or token == "your_token_here":
    print("No token set: tutorials 01 and 05 will not run (02-04 are fine).")
else:
    try:
        client = connect()
        n = client.fetch_custom("MATCH (n:Neuron) RETURN count(n) AS n").n.iloc[0]
        print(f"Connected to {client.dataset}: {n:,} neurons")
    except NeuprintConnectionError as err:
        print(err)

# %% [markdown]
# ## Next
#
# - `01_query_neuprint`: query neurons, connections and synapses
# - `02_connectivity_matrices`: the downloaded tables and matrices
# - `03_pathways`, `04_receptive_fields`: multi-hop connectivity on the eye
# - `05_plot_neurons`: draw neurons over the brain outline
