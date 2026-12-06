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
# # 05 · Plotting neurons
#
# This tutorial draws neurons from neuPrint over an outline of the brain, the
# kind of figure that shows where a cell type sits and what it looks like.
#
# You will learn:
#
# 1. how to draw the brain outline that ships with the package (no network)
# 2. how to plot neuron skeletons over it as vector graphics (`plot_2d_cns`)
# 3. how to plot neuron meshes in an interactive 3-D view (`plot_3d_cns`)
# 4. how to add a brain region (ROI) and synapses to a plot
# 5. where fetched skeletons and meshes are cached, and how to save figures
#
# **Needs:** a neuPrint token in `.env` (see tutorial `01`). The first run
# downloads a few skeletons and meshes (under a minute); later runs read them
# from the cache.

# %%
from pathlib import Path

import matplotlib.pyplot as plt
import navis
import numpy as np
from matplotlib.patches import Polygon
from neuprint import NeuronCriteria as NC
from neuprint import fetch_neurons

from flyem_analysis_starter import config
from flyem_analysis_starter.neuprint_client import connect
from flyem_analysis_starter.plotting import (
    get_roi,
    get_skeleton,
    get_synapses,
    plot_2d_cns,
    plot_3d_cns,
    roi_assets,
    save_figure,
)

client = connect()

# %% [markdown]
# ## 1. The brain outline
#
# Outlines of the male CNS brain are part of the package, so drawing them needs
# no download. There are two regions, `brain` (central brain plus both optic
# lobes) and `cb` (central brain only), each in three views: `xy` (anterior),
# `xz` (dorsal) and `zy` (lateral). In the anterior view you face the fly, so
# its right side is on the left of the plot. Each outline is a list of rings: the first
# is the outer boundary, later ones are holes such as the opening for the
# oesophagus.
#
# Coordinates are neuPrint voxels (8 nm), the same as skeletons and synapses.

# %%
print("regions:", roi_assets.REGIONS, "views:", roi_assets.VIEWS)

fig, axes = plt.subplots(1, 2, figsize=(10, 3.5))
for ax, region in zip(axes, roi_assets.REGIONS):
    for i, ring in enumerate(roi_assets.get_outline_rings(region, "xy")):
        ax.add_patch(
            Polygon(ring[:, :2], fill=False, lw=1, color="k" if i == 0 else "grey")
        )
    ax.autoscale()
    ax.invert_yaxis()  # neuPrint y points ventral; flip so dorsal is up
    ax.set_aspect("equal")
    ax.set_title(f"region '{region}', anterior view")
    ax.axis("off")
plt.show()

# %% [markdown]
# ## 2. Skeletons over the outline
#
# Pick one neuron each of three visual projection types from the right optic
# lobe. `fetch_neurons` (tutorial `01`) finds them by instance.

# %%
instances = ["LC10a_R", "LC10b_R", "LC10d_R"]
neurons, _ = fetch_neurons(NC(instance=instances))
picked = neurons.sort_values("bodyId").groupby("instance").head(1)
body_ids = picked.bodyId.tolist()
cell_types = picked.type.tolist()
picked[["bodyId", "type", "instance"]]

# %% [markdown]
# `plot_2d_cns` fetches the skeletons, draws them in the anterior view and puts
# the outline behind them. It is built on matplotlib, so the result stays
# editable vector graphics when saved as PDF or SVG. `outline_fill=True` draws
# a grey silhouette instead of a line; `zoom` crops in around the centre.

# %%
fig, ax = plot_2d_cns(
    body_ids, celltype=cell_types, show_outline=True, outline_fill=True,
    palette="Set1", linewidth=1, figsize=(9, 5),
)  # fmt: skip
ax.set_title(", ".join(instances))
plt.show()

# %% [markdown]
# Other views use the matching stored outline: `view=("x", "z")` is the dorsal
# view. Pass `ax=` to draw several views into one figure.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
plot_2d_cns(body_ids, show_outline=True, palette="Set1", ax=axes[0])
plot_2d_cns(body_ids, show_outline=True, palette="Set1", view=("x", "z"), ax=axes[1])
axes[0].set_title("anterior (x, -y)")
axes[1].set_title("dorsal (x, z)")
plt.show()

# %% [markdown]
# ## 3. Meshes in 3-D
#
# A skeleton is a tree of points along the neuron's midline; a mesh is its
# surface. `plot_3d_cns` draws meshes (or skeletons) in an interactive plotly
# view that you can rotate and zoom. `mesh_lod` picks the level of detail:
# higher numbers are coarser and lighter (2 is fine for a handful of neurons).

# %%
fig3d = plot_3d_cns(
    body_ids, celltype=cell_types, show_meshes=True, show_outline=True,
    palette="Set1", zoom=3.5, width=800, height=450,
)  # fmt: skip
fig3d.show()

# %% [markdown]
# ## 4. Brain regions and synapses
#
# `get_roi` fetches a brain region's mesh from neuPrint as a `navis.Volume`.
# Here the right lobula, `LO(R)`, where these neurons have their dendrites, is
# drawn with one LC10a skeleton and its input synapses (`get_synapses`).

# %%
lobula = get_roi("LO(R)")
lobula.color = (0.6, 0.6, 0.6, 0.2)  # a Volume keeps its own colour
skeleton = get_skeleton(body_ids[0])
synapses = get_synapses(body_ids[0])
inputs = synapses[synapses.type == "post"]

fig, ax = navis.plot2d(lobula, method="2d", view=("x", "-y"), figsize=(6, 6))
navis.plot2d(skeleton, method="2d", view=("x", "-y"), color="C3", ax=ax)
ax.scatter(inputs.x, inputs.y, s=1, color="k", label=f"{len(inputs)} input synapses")
xs, ys = np.r_[lobula.vertices[:, 0], inputs.x], np.r_[lobula.vertices[:, 1], inputs.y]
ax.set_xlim(xs.min(), xs.max())
ax.set_ylim(ys.max(), ys.min())  # dorsal up
ax.set_aspect("equal", adjustable="box")
ax.grid(False)
ax.legend(loc="lower left")
ax.set_title(f"{cell_types[0]} {body_ids[0]} and LO(R)")
plt.show()

# %% [markdown]
# ## 5. Caching and saving
#
# Skeletons, synapse tables, ROIs and meshes fetched with `get_mesh` are fetched
# once and then read from `CACHE_DIR`, one folder per dataset. Pass
# `ignore_cache=True` to fetch again, or delete the files. `plot_3d_cns` does not
# cache its meshes, because meshes are large and often needed only once.

# %%
for kind in ["skeletons", "meshes", "synapses", "rois"]:
    folder = config.CACHE_DIR / kind / "malecns_v1.0"
    n_files = len(list(folder.glob("*"))) if folder.exists() else 0
    print(f"{kind:9s} {n_files:4d} files in {folder}")

# %% [markdown]
# `save_figure` saves matplotlib and plotly figures alike; the suffix picks the
# format. Plotly 3-D figures are rasterised even in a PDF, so use `plot_2d_cns`
# when you need vector output.

# %%
results_dir = Path("results")  # gitignored
out = save_figure(fig, results_dir / "lc10a_lobula.pdf")
print(f"saved {out}")

# %% [markdown]
# ## Summary
#
# - The brain outlines ship with the package (`plotting.roi_assets`): regions
#   `brain` and `cb`, views `xy`, `xz`, `zy`.
# - `plot_2d_cns` draws skeletons over the outline as vector graphics;
#   `plot_3d_cns` draws meshes interactively.
# - `get_skeleton`, `get_mesh`, `get_synapses` and `get_roi` fetch from neuPrint
#   once and cache under `CACHE_DIR`.
# - In the anterior view the fly's right side is on the left.
#
# **Try it:** plot all LC10a_R neurons (`neurons.bodyId[neurons.instance ==
# "LC10a_R"]`) with `plot_2d_cns`, or use `outline_region="cb"` to frame the
# central brain only.
#
# **Next:** tutorial `06_cross_dataset` draws the same cell type from the male
# CNS and FlyWire in one brain.
