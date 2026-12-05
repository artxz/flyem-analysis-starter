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
# # 03 · Pathways and effective connectivity
#
# Tutorial `02` looked at direct connections. Most neurons, though, are reached
# from the eye or another input only through several intermediate neurons. This
# tutorial follows those multi-hop pathways from the visual inputs (photoreceptors
# and lamina neurons) to a visual projection neuron, LC10a.
#
# You will learn:
#
# 1. how neurotransmitter predictions become excitatory and inhibitory signs
# 2. what an **effective weight** is: the input share a target gets from a source
#    along all paths of a given length
# 3. how to draw a "barcode" of which visual inputs reach a target, and how
#    strongly
# 4. how to find and draw the strongest pathways for each number of hops
#
# **Needs:** the downloaded data (`pixi run fetch-data`). No neuPrint token.
# Runs in about a minute.

# %%
import connectome_interpreter as ci
import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px

from flyem_analysis_starter import data

DATASET = "malecns_v1.0"

# %% [markdown]
# ## 1. Data and signs
#
# `inprop[i, j]` is the fraction of neuron `j`'s input that comes from neuron `i`
# (tutorial `02`).

# %%
meta = data.load_meta(DATASET)
inprop = data.load_inprop(DATASET)

# %% [markdown]
# `meta.sign` comes straight from the neurotransmitter prediction: acetylcholine
# `+1`, GABA and glutamate `-1`, anything else `0`. Pathway analyses need every
# neuron to have a sign, so this notebook uses the convention of the
# visual-pathways analysis it comes from:
#
# - neurotransmitters other than acetylcholine, GABA and glutamate (histamine,
#   dopamine, octopamine, serotonin, unclear) count as excitatory
# - L1 counts as excitatory, although it is glutamatergic
#
# The colours are used for the pathway graphs below.

# %%
meta["nt"] = meta["nt"].replace(
    ["histamine", "dopamine", "octopamine", "serotonin"], "other"
)
nt_to_color = {
    "acetylcholine": "#EE672D",
    "glutamate": "#09A64D",
    "gaba": "#1F4695",
    "other": "#979DA5",
    "unclear": "#979DA5",
}
meta["sign"] = meta["nt"].map({"glutamate": -1, "gaba": -1}).fillna(1).astype(int)
meta.loc[meta.cell_type == "L1", "sign"] = 1

idx_to_instance = dict(zip(meta.idx, meta.instance))
idx_to_sign = dict(zip(meta.idx, meta.sign))
type_to_nt = dict(zip(meta.cell_type, meta.nt))
meta.groupby("nt").sign.first()

# %% [markdown]
# ## 2. Sources and target
#
# Pick the input types (the visual inputs: lamina neurons L1–L3, the inner
# photoreceptors R7 and R8, their dorsal-rim variants, and the Hofbauer-Buchner
# eyelet) and the output type. Both are limited to the right side of the brain,
# so the pathways stay within the right optic lobe.

# %%
input_types = ["L1", "L2", "L3", "R8", "R8d", "R7", "R7d", "HBeyelet"]
output_types = ["LC10a"]

inidx = meta.idx[meta.cell_type.isin(input_types) & (meta.side == "right")]
outidx = meta.idx[meta.cell_type.isin(output_types) & (meta.side == "right")]
print(f"{len(inidx)} input neurons of types {input_types}")
print(f"{len(outidx)} output neurons of types {output_types}")

# %% [markdown]
# ## 3. Effective weights
#
# A two-hop path `a → b → c` carries `inprop[a, b] * inprop[b, c]`: the share of
# `c`'s input that `b` provides, times the share of `b`'s input that `a`
# provides. The **effective weight** from a source to a target is that
# product summed over all paths of a given length. `connectome_interpreter`
# finds the paths and does the sums:
#
# - `find_paths_of_length(inprop, inidx, outidx, n)`: every path with exactly
#   `n` hops, as a table of edges
# - `filter_paths(paths, threshold)`: drop paths with any edge weaker than
#   `threshold`
# - `effective_conn_from_paths(paths)`: the effective weight of each
#   source–target pair. `signed_effective_conn_from_paths` splits it into an
#   excitatory and an inhibitory part, following the signs along each path
# - `group_paths(..., combining_method="mean")`: group neurons into instances,
#   summing over sources and averaging over targets (as in tutorial `02`)
#
# The loop adds up the effective weights for paths of 1 to `nr_hops_max` hops.

# %%
nr_hops_max = 3  # add up paths of 1..nr_hops_max hops
direct_thre = 0.0  # minimum inprop of every edge on a path (0: keep all paths)
signed = False  # split into excitatory and inhibitory parts

out_labels = [f"{t}_R" for t in output_types]
in_labels = [f"{t}_R" for t in input_types]


def by_instance(weights):
    """Group neuron-level effective weights into an output × input instance table."""
    grouped = ci.group_paths(
        weights, idx_to_instance, idx_to_instance, combining_method="mean"
    )
    wide = grouped.pivot(index="post", columns="pre", values="weight")
    return wide.reindex(index=out_labels, columns=in_labels).fillna(0)


feat_exc = pd.DataFrame(0.0, index=out_labels, columns=in_labels)
feat_inh = pd.DataFrame(0.0, index=out_labels, columns=in_labels)

for n_hop in range(1, nr_hops_max + 1):
    paths = ci.find_paths_of_length(inprop, inidx, outidx, n_hop)
    if paths is None or paths.empty:
        continue
    paths = ci.filter_paths(paths, direct_thre)
    if paths is None or paths.empty:
        continue

    if signed:
        exc, inh = ci.signed_effective_conn_from_paths(
            paths, wide=False, idx_to_nt=idx_to_sign
        )
    else:
        exc = ci.effective_conn_from_paths(paths, wide=False)
        inh = exc.assign(weight=0.0)

    feat_exc = feat_exc + by_instance(exc)
    feat_inh = feat_inh + by_instance(inh)

feat_exc

# %% [markdown]
# ### Barcode plot
#
# Each output instance gets one stacked bar. A segment's height is that input
# type's share of the **identified** visual input (the bar sums to 1), not of
# the neuron's total input. The colours are the visual-input palette of the
# connectome papers.
#
# With `signed = True` above, `plot_signed` draws excitatory parts above zero
# and inhibitory parts below.

# %%
row_total = (feat_exc + feat_inh).sum(axis=1)
row_total = row_total.where(row_total > 0, 1)


def to_long(frame, sign_label):
    """One row per (output type, input type), with the side suffix removed."""
    out = frame.div(row_total, axis=0).rename(columns=lambda c: c.split("_")[0])
    out.index = [s.split("_")[0] for s in out.index]
    long = out.rename_axis("instance").reset_index()
    long = long.melt(id_vars="instance", var_name="VI", value_name="fraction")
    return long.assign(sign=sign_label)


feat_norm_long = pd.concat(
    [to_long(feat_exc, "excitatory"), to_long(feat_inh, "inhibitory")],
    ignore_index=True,
)

# %%
plot_signed = signed

vi_colors = {
    "L1": "#b4e5cb", "L2": "#029356", "L3": "#8fce0a",
    "R7": "#8e56f5", "R7d": "#4220B4",
    "R8": "#51bfc7", "R8d": "#099C9C",
    "HBeyelet": "#151515",
}  # fmt: skip
vi_order = [v for v in vi_colors if v in input_types]

if plot_signed:
    plot_df = feat_norm_long.copy()
    plot_df["fraction"] *= plot_df["sign"].map({"excitatory": 1, "inhibitory": -1})
    title = "Visual input to each output type (signed)"
else:
    plot_df = feat_norm_long.groupby(["instance", "VI"], as_index=False)[
        "fraction"
    ].sum()
    title = "Visual input to each output type"

fig = px.bar(
    plot_df, x="instance", y="fraction", color="VI", text="VI",
    color_discrete_map=vi_colors, category_orders={"VI": vi_order},
)  # fmt: skip
fig.update_traces(textposition="inside", insidetextanchor="middle")
fig.add_hline(y=0, line_color="black", line_width=1)
if not plot_signed:
    fig.add_hline(y=1, line_color="black", line_width=1)
    fig.update_yaxes(range=[-0.01, 1.01])
fig.update_layout(
    bargap=0.3, plot_bgcolor="white", paper_bgcolor="white",
    font=dict(family="arial", size=14), title=title, width=500,
)  # fmt: skip
fig.update_xaxes(showgrid=False, title_text="output type")
fig.update_yaxes(showgrid=False, title_text="share of identified visual input")
fig.show()

# %% [markdown]
# ## 4. The strongest pathways
#
# The barcode says *how much* reaches LC10a; a pathway graph shows *through
# which* neurons. For each number of hops, group the paths by instance and keep
# only paths whose every edge is above a threshold. Longer paths involve many
# more neurons, so they need a *higher* threshold for the graph to stay
# readable: at 3 hops, 0.0001 would keep about 8,800 edges between 365
# instances, while 0.02 keeps about 50.
#
# Nodes are instances, edge widths scale with the weight, and edges take the
# colour of the presynaptic neurotransmitter (orange acetylcholine, blue GABA,
# green glutamate, grey other). Set `interactive=True` to get an HTML graph whose
# nodes you can drag.

# %%
nr_hops = [1, 2, 3]
weight_thre = [0.05, 0.001, 0.02]  # one inprop threshold per number of hops

# %%
for nr_hop, thre_layer in zip(nr_hops, weight_thre):
    paths = ci.find_paths_of_length(inprop, inidx, outidx, nr_hop)
    if paths is None or paths.empty:
        print(f"No paths with {nr_hop} hops")
        continue

    paths = ci.group_paths(
        paths, idx_to_instance, idx_to_instance, combining_method="mean"
    )
    paths = ci.filter_paths(paths, threshold=thre_layer)
    if paths is None or paths.empty:
        print(f"No paths with {nr_hop} hops above {thre_layer}")
        continue

    # drop the _R suffix so node labels match type_to_nt
    paths["pre"] = [s.split("_")[0] for s in paths["pre"]]
    paths["post"] = [s.split("_")[0] for s in paths["post"]]

    ci.plot_paths(
        paths, interactive=False, node_size=800, edge_width_scale=10,
        neuron_to_sign=type_to_nt, sign_color_map=nt_to_color,
        edge_text=True, weight_decimals=2, figsize=(4 + nr_hop * 3, 7),
        show=False,  # so the title can be added afterwards
    )  # fmt: skip
    plt.title(f"{nr_hop} hops, threshold {thre_layer:g}", fontstyle="italic")
    plt.show()

# %% [markdown]
# ## Summary
#
# - An effective weight multiplies `inprop` along a path and sums over paths; it
#   is the share of the target's input carried by those paths.
# - `find_paths_of_length` → `filter_paths` → `effective_conn_from_paths` →
#   `group_paths` is the basic recipe; the signed variant tracks excitation and
#   inhibition.
#
# **Try it:** set `output_types = ["T4a", "T4b", "T4c", "T4d"]` for the motion
# detectors, or `signed = True` to see which inputs act through inhibitory
# neurons.
#
# **Next:** tutorial `04_receptive_fields` places these effective weights on the
# eye's hexagonal lattice. To order neurons by distance from the eye, load the
# information-flow layers with `data.load_flow()` (see the glossary).
