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
# # 02 · Connectivity matrices
#
# Every analysis in this repository starts from two files per dataset: a table
# of neurons (`meta`) and a matrix of synapse counts between them (`prop`). This
# tutorial loads both for the male central nervous system (male CNS) and shows
# how to read them.
#
# You will learn:
#
# 1. what each column of `meta` means, and how a neuron's `idx` links it to the
#    matrices
# 2. the difference between a cell **type** and a cell **instance**
# 3. how to look up a neuron's inputs and outputs in `prop` (synapse counts)
# 4. why most analyses use `inprop` (input fractions) instead
# 5. how to summarise neuron-to-neuron connectivity as type-to-type connectivity
#
# **Needs:** the downloaded data (`pixi run fetch-data`). No neuPrint token, no
# network. Runs in under a minute.

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from flyem_analysis_starter import config, data

DATASET = "malecns_v1.0"
print(f"Reading {DATASET} from {config.DATA_DIR}")

# %% [markdown]
# ## 1. The neuron table: `meta`
#
# One row per neuron.

# %%
meta = data.load_meta(DATASET)
print(f"{len(meta):,} neurons")
meta.head()

# %% [markdown]
# | Column | Meaning |
# | --- | --- |
# | `bodyId` | the neuron's ID in neuPrint; use it to look the neuron up there |
# | `cell_type` | the cell type, e.g. `LC10a` |
# | `instance` | the type plus the side of the brain, e.g. `LC10a_R` (see section 2) |
# | `nt` | predicted neurotransmitter |
# | `sign` | `+1` excitatory (acetylcholine), `-1` inhibitory (GABA, glutamate), `0` unknown or modulatory |
# | `superclass`, `subclass`, `class` | coarser groupings, e.g. `ol_intrinsic`, `visual_projection` |
# | `dimorphism` | sex-specific annotation, where there is one |
# | `side` | `left`, `right` or `noside` (cell body side) |
# | `coords`, `coords2` | optic-lobe column of columnar neurons; empty otherwise (tutorial `04`) |
# | `idx` | the neuron's row **and** column in the connectivity matrices |
#
# `idx` is simply the row number, so `meta.loc[i]` is the neuron in matrix row
# and column `i`:

# %%
assert (meta.idx == np.arange(len(meta))).all()
meta.superclass.value_counts().head(10)

# %% [markdown]
# ## 2. Type and instance
#
# A **cell type** groups neurons with the same shape and connectivity. Most types
# exist on both sides of the brain, so the **instance** adds the side: `LC10a_R`
# and `LC10a_L` are the right and left LC10a neurons. Types are the unit of
# biology; instances are the unit most analyses group by, because the left and
# right copies of a type usually connect to different partners.

# %%
print(f"{meta.cell_type.nunique():,} cell types, {meta.instance.nunique():,} instances")
meta.loc[meta.cell_type == "LC10a"].groupby("instance").size()

# %% [markdown]
# ## 3. Synapse counts: `prop`
#
# `prop` is a square sparse matrix: entry `[i, j]` is the number of synapses
# from neuron `i` (presynaptic, **rows**) onto neuron `j` (postsynaptic,
# **columns**). It is stored column by column (CSC), so taking a column (all
# inputs of one neuron) is fast.

# %%
prop = data.load_prop(DATASET)
density = prop.nnz / (prop.shape[0] * prop.shape[1])
print(f"shape {prop.shape}, {prop.nnz:,} connected pairs, density {density:.1e}")
print(f"dtype {prop.dtype}, {prop.sum():,} synapses in total")

# %% [markdown]
# Take one right-side LC10a neuron and list its strongest inputs. Column `j` of
# `prop` holds its inputs; its non-zero rows are the partners.


# %%
def top_partners(column, meta, n=10):
    """Table of the strongest partners in one sparse column, with their instance."""
    column = column.tocsc()
    rows = column.indices
    out = meta.loc[rows, ["bodyId", "instance"]].assign(weight=column.data)
    return out.sort_values("weight", ascending=False).head(n)


lc10a = meta.loc[meta.instance == "LC10a_R"].iloc[0]
j = lc10a.idx
print(f"LC10a_R neuron {lc10a.bodyId} is idx {j}")
print(f"{prop[:, j].nnz} input partners, {prop[:, j].sum()} input synapses")
top_partners(prop[:, j], meta)

# %% [markdown]
# Its outputs are row `j`. Rows are slower to slice in CSC, which is fine for
# one neuron; convert with `prop.tocsr()` if you need many rows.

# %%
top_partners(prop[j, :].T, meta)

# %% [markdown]
# ## 4. Input fractions: `inprop`
#
# Synapse counts are hard to compare between neurons: 20 synapses are most of
# the input of a small neuron but a sliver of a large one. `inprop` divides each
# column by its sum, so entry `[i, j]` is the **fraction of neuron `j`'s input**
# that comes from neuron `i`. It is not stored on disk: `load_inprop()` derives
# it from `prop` (a few seconds).

# %%
inprop = data.load_inprop(DATASET)
colsum = np.asarray(inprop.sum(axis=0)).ravel()
has_input = np.asarray(prop.sum(axis=0)).ravel() > 0
print(f"dtype {inprop.dtype}")
print(f"columns with input sum to 1: {np.allclose(colsum[has_input], 1, atol=1e-5)}")
print(f"{(~has_input).sum():,} neurons have no input synapses (mostly sensory neurons)")

# %% [markdown]
# The same LC10a neuron, now with both measures side by side:

# %%
counts = top_partners(prop[:, j], meta, n=prop[:, j].nnz)
fractions = top_partners(inprop[:, j], meta, n=prop[:, j].nnz)
counts.assign(fraction=fractions.weight).head(10)

# %% [markdown]
# The ranking is the same within one neuron; the fractions matter once you
# combine neurons or chain connections. Effective connectivity (tutorial `03`)
# multiplies `inprop` entries along a path, so a path's weight is the share of
# the target's input it carries.
#
# ## 5. From neurons to types
#
# To ask "which instances provide input to LC10a_R?", group both sides of the
# matrix. The convention used throughout this repository (and by
# `connectome_interpreter.group_paths(..., combining_method="mean")`):
#
# - **sum** over the presynaptic neurons of an instance: the input a target gets
#   from all L3 neurons together
# - **average** over the postsynaptic neurons of an instance: what a typical
#   LC10a_R neuron receives
#
# With `inprop`, the result for one target instance sums to 1.


# %%
def input_instances(matrix, meta, target):
    """Inputs to one target instance, summed over pre and averaged over post."""
    post = meta.idx[meta.instance == target].to_numpy()
    per_pre = np.asarray(matrix[:, post].mean(axis=1)).ravel()  # mean over post
    weights = pd.Series(per_pre, index=meta.instance)
    return weights.groupby(level=0).sum().sort_values(ascending=False)  # sum over pre


lc10a_inputs = input_instances(inprop, meta, "LC10a_R")
print(f"total input fraction: {lc10a_inputs.sum():.3f}")
lc10a_inputs.head(10)

# %%
top = lc10a_inputs.head(15)[::-1]
fig, ax = plt.subplots(figsize=(5, 5))
ax.barh(top.index, top.values, color="#1F4695")
ax.set_xlabel("fraction of LC10a_R input")
ax.set_title("Strongest input instances to LC10a_R")
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.show()

# %% [markdown]
# ## Summary
#
# - `meta` lists the neurons; `idx` is each neuron's row and column in the
#   matrices.
# - `prop[i, j]` counts synapses from `i` onto `j`; `inprop[i, j]` is the
#   fraction of `j`'s input from `i`.
# - Group by instance by summing over presynaptic neurons and averaging over
#   postsynaptic ones.
#
# **Try it:** change `"LC10a_R"` to another instance, or group by `cell_type`
# instead of `instance` in `input_instances`.
#
# **Next:** tutorial `03_pathways` follows these connections over several hops.
