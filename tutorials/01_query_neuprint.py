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
# # 01 · Querying neuPrint
#
# The downloaded files (tutorial `02`) hold the neurons and their connections.
# Everything else, such as synapse positions, which brain region a synapse sits
# in, and the full list of annotations, lives in **neuPrint**, the connectome
# database at <https://neuprint.janelia.org>. This tutorial queries it with
# [neuprint-python](https://connectome-neuprint.github.io/neuprint-python/docs/).
#
# You will learn:
#
# 1. how to connect, and where the token and dataset come from
# 2. how to find neurons with `NeuronCriteria` and `fetch_neurons`
# 3. how to fetch connections with `fetch_adjacencies`, and how they relate to
#    the downloaded `prop` matrix
# 4. how to fetch synapse positions with `fetch_synapses`
# 5. how to write your own Cypher query with `fetch_custom`
#
# **Needs:** a neuPrint token in `.env` (copy `.env.example` to `.env` and paste
# the token from your neuPrint account page), and the downloaded data for
# section 3. Runs in under a minute.

# %%
import matplotlib.pyplot as plt
from neuprint import (
    NeuronCriteria as NC,
)
from neuprint import (
    SynapseCriteria as SC,
)
from neuprint import (
    fetch_adjacencies,
    fetch_custom,
    fetch_neurons,
    fetch_synapses,
    merge_neuron_properties,
)

from flyem_analysis_starter import data
from flyem_analysis_starter.neuprint_client import connect

# %% [markdown]
# ## 1. Connect
#
# `connect()` reads the token from `NEUPRINT_APPLICATION_CREDENTIALS` in `.env`.
# Without arguments it opens the male CNS (`male-cns:v1.0` on
# `neuprint.janelia.org`); pass a dataset tag or name to open another one, for
# example `connect(dataset="flywire-fafb-v783b")`. The connection becomes the
# default client, so the `fetch_*` functions below need no `client=` argument.
#
# If the token is missing or wrong, `connect()` raises `NeuprintConnectionError`
# with instructions.

# %%
client = connect()
print(client.server, client.dataset)

# %% [markdown]
# The same token opens every dataset on the server:

# %%
sorted(client.fetch_datasets())

# %% [markdown]
# ## 2. Find neurons
#
# `NeuronCriteria` (here `NC`) describes which neurons you want; `fetch_neurons`
# returns two tables: one row per neuron, and one row per neuron and brain
# region (ROI) with its synapse counts there.

# %%
neurons, roi_counts = fetch_neurons(NC(instance="LC10a_R"))
print(f"{len(neurons)} neurons, {neurons.shape[1]} columns")
neurons[
    ["bodyId", "type", "instance", "pre", "post", "consensusNt", "superclass"]
].head()

# %% [markdown]
# `pre` and `post` count the neuron's presynaptic sites (outputs) and
# postsynaptic sites (inputs). The second table splits them by ROI:

# %%
roi_counts[roi_counts.bodyId == neurons.bodyId.iloc[0]]

# %% [markdown]
# Criteria can use regular expressions, ROIs and most neuron properties. One
# trap: `bodyId`, `type` and `instance` are combined with **OR**, not AND, so
# `NC(type="LC10a", instance="LC10a_R")` returns both sides. To restrict a type
# to one side, use another property such as `somaSide`:

# %%
lc10, _ = fetch_neurons(NC(type="LC10.*", regex=True))
print(lc10.groupby("type").size())

both, _ = fetch_neurons(NC(type="LC10a", instance="LC10a_R"))
right, _ = fetch_neurons(NC(type="LC10a", somaSide="R"))
print(f"type OR instance: {len(both)} neurons; type AND somaSide: {len(right)}")

# %% [markdown]
# ## 3. Connections
#
# `fetch_adjacencies(sources, targets)` returns the synapse counts between two
# sets of neurons, split by ROI. `None` means "any neuron". Here: every input of
# one LC10a_R neuron.

# %%
body_id = int(neurons.bodyId.iloc[0])
partners, conn = fetch_adjacencies(None, NC(bodyId=body_id))
conn = merge_neuron_properties(partners, conn, ["type", "instance"])
conn.sort_values("weight", ascending=False).head()

# %% [markdown]
# Summed over ROIs and grouped by partner, these are the same numbers as the
# neuron's column in the downloaded `prop` matrix, which was built from the same
# query for every neuron:

# %%
meta = data.load_meta("malecns_v1.0")
prop = data.load_prop("malecns_v1.0")

j = int(meta.idx[meta.bodyId == body_id].iloc[0])
per_partner = conn.groupby("bodyId_pre").weight.sum()
print(f"neuPrint: {len(per_partner)} partners, {per_partner.sum()} synapses")
print(f"prop:     {prop[:, j].nnz} partners, {prop[:, j].sum()} synapses")

# %% [markdown]
# For whole-connectome questions, use `prop` (no network, no rate limits). Query
# neuPrint when you need what the matrix leaves out: the ROI of each
# connection, synapse positions, or neurons from another dataset.
#
# ## 4. Synapses
#
# `fetch_synapses` returns one row per synapse, with its position (in 8 nm
# voxels), ROI and detection confidence. `SynapseCriteria` (here `SC`) filters
# them; `type="post"` keeps the neuron's input sites.

# %%
syn = fetch_synapses(NC(bodyId=body_id), SC(type="post", primary_only=True))
print(f"{len(syn)} input synapses")
syn.roi.value_counts()

# %% [markdown]
# An anterior view of the input sites, coloured by ROI: the dendrite in the
# lobula (LO) and the axon terminal in the anterior optic tubercle (AOTU).

# %%
fig, ax = plt.subplots(figsize=(6, 4))
for roi, group in syn.groupby("roi"):
    ax.scatter(group.x, group.y, s=2, label=f"{roi} ({len(group)})")
ax.invert_yaxis()  # neuPrint y points ventral; flip so dorsal is up
ax.set_aspect("equal")
ax.set_xlabel("x (8 nm voxels)")
ax.set_ylabel("y (8 nm voxels)")
ax.legend(markerscale=4, fontsize=8)
ax.set_title(f"Input synapses of LC10a_R {body_id}")
plt.show()

# %% [markdown]
# ## 5. Your own Cypher query
#
# Every `fetch_*` function writes a query in Cypher, neuPrint's query language.
# `fetch_custom` sends your own and returns a table. The neuPrint website shows
# the Cypher behind each of its searches, which is a good starting point.

# %%
query = """
MATCH (n:Neuron)
WHERE n.type STARTS WITH 'LC10'
RETURN n.type AS type, count(*) AS neurons, sum(n.post) AS input_synapses
ORDER BY type
"""
fetch_custom(query)

# %% [markdown]
# ## Summary
#
# - `connect()` reads the token from `.env` and picks the male CNS unless told
#   otherwise.
# - `fetch_neurons(NC(...))` finds neurons; `bodyId`, `type` and `instance` are
#   OR'd together.
# - `fetch_adjacencies` gives connections by ROI; summed, they equal the
#   downloaded `prop`.
# - `fetch_synapses` gives synapse positions; `fetch_custom` runs any Cypher
#   query.
#
# **Try it:** fetch the outputs instead (`fetch_adjacencies(NC(bodyId=body_id),
# None)`), or connect to `dataset="flywire-fafb-v783b"` and look up LC10a there.
#
# **Next:** tutorial `02_connectivity_matrices` works with the downloaded
# matrices, and `05_plot_neurons` draws neurons from neuPrint.
