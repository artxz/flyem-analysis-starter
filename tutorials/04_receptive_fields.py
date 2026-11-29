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
# # 04 · Receptive fields on the eye's hex lattice
#
# The fly eye is a hexagonal array of about 900 ommatidia, and each one maps to
# one column of the medulla. Columnar neurons (photoreceptors, L1–L3, Mi1, T4,
# ...) come one per column, so their effective weights onto a downstream neuron
# can be drawn on that lattice: an **anatomical receptive field**.
#
# You will learn:
#
# 1. how `coords` places a columnar neuron in its medulla column
# 2. how to choose how many hops to include
# 3. how to map effective weights from one eye onto the hex lattice and into
#    visual space
# 4. how `coords2` puts both eyes into one plot
#
# **Needs:** the downloaded data (`pixi run fetch-data`). The male CNS eye map
# ships with the package. No neuPrint token. Runs in a few minutes.

# %%
import connectome_interpreter as ci
import numpy as np
import pandas as pd
import plotly.express as px

from flyem_analysis_starter import data
from flyem_analysis_starter.eyemap import eyemap_dir as find_eyemap_dir

DATASET = "malecns_v1.0"

# Eye map folder (right.xlsx, left.xlsx): where each medulla column points in
# visual space. The plot functions pick the file from `which_eye`.
eyemap_dir = find_eyemap_dir("eyemap_mcns_f20240701")

# %% [markdown]
# ## 1. Data, signs and column coordinates
#
# Signs follow the same convention as tutorial `03`: GABA and glutamate
# inhibitory, everything else excitatory, and L1 excitatory.

# %%
meta = data.load_meta(DATASET)
inprop = data.load_inprop(DATASET)

meta["sign"] = meta["nt"].map({"glutamate": -1, "gaba": -1}).fillna(1).astype(int)
meta.loc[meta.cell_type == "L1", "sign"] = 1

idx_to_type = dict(zip(meta.idx, meta.cell_type))
idx_to_root = dict(zip(meta.idx, meta.bodyId))
idx_to_sign = dict(zip(meta.idx, meta.sign))

# %% [markdown]
# `coords` is the medulla column of a columnar neuron, written `"x,y"`, where
# `x = hex2 - hex1` and `y = hex2 + hex1` in the hex1/hex2 column numbering of
# the optic-lobe connectome. Both optic lobes use the same numbering, so a left
# and a right neuron in matching columns have the same `coords`. Neurons that are
# not columnar have none.

# %%
columnar = meta[meta.coords.notna()]
print(f"{len(columnar):,} neurons in {columnar.cell_type.nunique()} types have coords")
columnar.loc[columnar.instance == "Mi1_R", ["bodyId", "instance", "coords"]].head()

# %%
mi1_right = columnar[columnar.instance == "Mi1_R"]
print(f"{len(mi1_right)} right Mi1 neurons in {mi1_right.coords.nunique()} columns")

# %% [markdown]
# ## 2. Inputs, target and number of hops
#
# The inputs are the visual input types (as in tutorial `03`, without the
# Hofbauer-Buchner eyelet, which has no column). The target is ER4d, a
# central-complex ring neuron that is several hops away from the eye.
#
# - `nr_hops_max`: the longest paths to include; above 4 the search gets slow
# - `direct_thre`: minimum `inprop` of every edge on a path
# - `signed`: subtract inhibitory from excitatory effective weight

# %%
input_types = ["L1", "L2", "L3", "R8", "R8d", "R7", "R7d"]
output_types = ["ER4d"]

nr_hops_max = 4
direct_thre = 0.00001
signed = True

inidx = meta.idx[meta.cell_type.isin(input_types) & (meta.side == "right")]
outidx = meta.idx[meta.cell_type.isin(output_types) & (meta.side == "right")]
print(f"{len(inidx)} right input neurons, {len(outidx)} right {output_types} neurons")

# %% [markdown]
# Every effective weight in this notebook comes from the same recipe as in
# tutorial `03`, wrapped in one function. `pre_groups` and `post_groups` say how
# to label the sources and targets: by cell type, by column, or by body ID.


# %%
def effective_weights(inidx, outidx, n_hops, pre_groups, post_groups):
    """Signed (or unsigned) effective weights for paths of exactly `n_hops` hops.

    Returns a table with one row per source group and one column per target
    group, or None if there are no paths.
    """
    paths = ci.find_paths_of_length(inprop, inidx, outidx, n_hops)
    if paths is None or paths.empty:
        return None
    paths = ci.filter_paths(paths, direct_thre)
    if paths is None or paths.empty:
        return None

    def wide(weights):
        grouped = ci.group_paths(
            weights, pre_groups, post_groups, combining_method="mean"
        )
        return grouped.pivot(index="pre", columns="post", values="weight").fillna(0)

    if not signed:
        return wide(ci.effective_conn_from_paths(paths, wide=False))
    exc, inh = ci.signed_effective_conn_from_paths(
        paths, wide=False, idx_to_nt=idx_to_sign
    )
    return wide(exc).sub(wide(inh), fill_value=0)


# %% [markdown]
# How much does each path length add? If the curve is still rising at
# `nr_hops_max`, longer paths matter too.

# %%
path_lengths = list(range(1, nr_hops_max + 1))
summed = []
for n in path_lengths:
    w = effective_weights(inidx, outidx, n, idx_to_type, idx_to_type)
    summed.append(0 if w is None else np.abs(w.values).sum())

fig = px.line(x=path_lengths, y=summed, markers=True, width=450, height=350)
fig.update_xaxes(title="number of hops", dtick=1)
fig.update_yaxes(title="summed |effective weight|")
fig.show()

# %% [markdown]
# ## 3. One eye
#
# Label each source by its column (`coords`) and each target by its body ID, and
# add up the weights over all path lengths. The result has one row per column
# and one column per target neuron; we take one ER4d neuron from each side. The
# inputs come from the right eye only, so `which_eye="right"`.
#
# `hex_heatmap` draws the weights on the medulla lattice;
# `plot_mollweide_projection` uses the eye map to draw them in visual space. With
# several target neurons, a slider switches between them.
#
# Both functions warn that a few percent of the columns are not on the eye map
# (about 46 of 892 here). Those are rim columns that exist in the connectome but
# have no measured viewing direction; the warning only matters if *most* columns
# are missing, which means the wrong coordinate column was used.
#
# The weights are small (around 1e-5): four hops of input fractions multiply
# down quickly. The left ER4d neuron gets almost nothing from the right eye.

# %%
rfidx = pd.concat(
    [
        meta.idx[meta.cell_type.isin(output_types) & (meta.side == "right")][:1],
        meta.idx[meta.cell_type.isin(output_types) & (meta.side == "left")][:1],
    ]
)
print("target body IDs:", [idx_to_root[i] for i in rfidx])


def receptive_fields(inidx, column_of):
    """Effective weights from each column onto each target in `rfidx`, 1..nr_hops_max hops."""
    columns = pd.Series(column_of).dropna().unique()
    rf = pd.DataFrame(0.0, index=columns, columns=[idx_to_root[i] for i in rfidx])
    for n in range(1, nr_hops_max + 1):
        w = effective_weights(inidx, rfidx, n, column_of, idx_to_root)
        if w is None:
            continue
        w = w[w.index.notna() & (w.index != "nan")]  # drop inputs with no column
        w.columns = w.columns.astype(int)  # body IDs, matching rf's columns
        rf.loc[w.index, w.columns] += w
    return rf


idx_to_coords = dict(zip(meta.idx, meta.coords))
rf_right = receptive_fields(inidx, idx_to_coords)
vmax = np.abs(rf_right.values).max()
rf_right.describe().loc[["min", "max"]]

# %%
ci.hex_heatmap(
    rf_right, eyemap_dir=eyemap_dir, which_eye="right",
    custom_colorscale="RdBu_r", global_min=-vmax, global_max=vmax,
).show()  # fmt: skip

# %%
ci.plot_mollweide_projection(
    rf_right, eyemap_dir=eyemap_dir, which_eye="right",
    custom_colorscale="RdBu_r", global_min=-vmax, global_max=vmax,
).show()  # fmt: skip

# %% [markdown]
# ## 4. Both eyes
#
# Because both eyes share one numbering, `coords` cannot tell a left column from
# a right one. `coords2` moves each eye into its own block (the right eye to
# positive x, the left eye mirrored to negative x), so the inputs from both eyes
# can go into one table and one plot with `which_eye="both"`.
#
# The packaged male CNS table already has `coords2`. For a table without it, add
# it with:
#
# ```python
# from flyem_analysis_starter.eyemap import add_coords2
# meta = add_coords2(meta)
# ```

# %%
print(
    meta.loc[
        meta.instance.isin(["Mi1_R", "Mi1_L"]), ["instance", "coords", "coords2"]
    ].head(4)
)

inidx_both = meta.idx[
    meta.cell_type.isin(input_types) & meta.side.isin(["right", "left"])
]
print(f"{len(inidx_both)} input neurons from both eyes ({len(inidx)} on the right)")

idx_to_coords2 = dict(zip(meta.idx, meta.coords2))
rf_both = receptive_fields(inidx_both, idx_to_coords2)
vmax = np.abs(rf_both.values).max()

# %%
ci.hex_heatmap(
    rf_both, eyemap_dir=eyemap_dir, which_eye="both", title="both eyes",
    custom_colorscale="RdBu_r", global_min=-vmax, global_max=vmax,
).show()  # fmt: skip

# %%
ci.plot_mollweide_projection(
    rf_both, eyemap_dir=eyemap_dir, which_eye="both",
    custom_colorscale="RdBu_r", global_min=-vmax, global_max=vmax,
).show()  # fmt: skip

# %% [markdown]
# ## Summary
#
# - `coords` is a columnar neuron's medulla column (`x = hex2 - hex1`,
#   `y = hex2 + hex1`), shared by both eyes; `coords2` separates the eyes.
# - Grouping sources by column turns effective weights into an anatomical
#   receptive field, drawn with `hex_heatmap` (lattice) or
#   `plot_mollweide_projection` (visual space, via the eye map).
#
# **Try it:** set `output_types = ["LC10a"]` (tutorial `03`'s target) or
# `["T4a"]`, or `signed = False`.
#
# **Next:** tutorial `05_plot_neurons` draws the neurons themselves.
