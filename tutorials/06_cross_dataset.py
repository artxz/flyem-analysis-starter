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
# # 06 · One cell type in two connectomes
#
# Many cell types are named in both the male CNS and FAFB-FlyWire, a female
# brain. This tutorial puts the same type from both datasets into one figure.
# The two datasets use different coordinates: each was imaged from a different
# fly and comes in its own units. To compare them you move neurons from one
# template brain to the other with a transform.
#
# You will learn:
#
# 1. how to find the matching type in another dataset (`flywireType`)
# 2. how to fetch skeletons from two neuPrint datasets in one session
# 3. how to move neurons between template brains with flybrains and
#    `navis.xform_brain`
#
# **Needs:** a neuPrint token in `.env` (see tutorial `01`). The same token
# opens FAFB-FlyWire. The first run takes about half a minute.

# %%
import flybrains  # noqa: F401  (registers template brains and transforms with navis)
import matplotlib.pyplot as plt
import navis
import navis.interfaces.neuprint as neu
from matplotlib.patches import Polygon
from neuprint import NeuronCriteria as NC
from neuprint import fetch_neurons

from flyem_analysis_starter.neuprint_client import connect
from flyem_analysis_starter.plotting import roi_assets

# %% [markdown]
# ## 1. The matching type
#
# The male CNS annotates each neuron with its type in other connectomes:
# `flywireType`, `hemibrainType` and `mancType`. `DP1m_adPN` is an olfactory
# projection neuron with one cell per side in both brains.
#
# `connect` opens one connection per dataset. neuprint-python treats the most
# recently opened connection as the default, so every query below passes
# `client=` explicitly.

# %%
mcns = connect()  # male-cns:v1.0
flywire = connect(dataset="flywire-fafb-v783b")

cell_type = "DP1m_adPN"
male_df, _ = fetch_neurons(NC(type=cell_type), client=mcns)
male_df[["bodyId", "instance", "flywireType"]]

# %%
fw_types = male_df.flywireType.dropna().unique().tolist()
female_df, _ = fetch_neurons(NC(type=fw_types), client=flywire)
female_df[["bodyId", "type", "side"]]

# %% [markdown]
# ## 2. Skeletons from both datasets
#
# Male CNS skeletons come from `navis.interfaces.neuprint.fetch_skeletons`.
# That function cannot read FlyWire's skeleton table, so the FlyWire skeletons
# are fetched as plain tables and turned into navis skeletons by hand.

# %%
male = neu.fetch_skeletons(NC(bodyId=male_df.bodyId.tolist()), client=mcns, heal=True)
female = navis.NeuronList(
    [
        navis.Skeleton(flywire.fetch_skeleton(b, format="pandas"), id=b, units="nm")
        for b in female_df.bodyId
    ]
)
print(f"male CNS: {len(male)} neurons in units of {male.units[0]}")
print(f"FlyWire:  {len(female)} neurons in units of {female.units[0]}")

# %% [markdown]
# The male CNS is in 8-nm voxels and FlyWire in nanometres. Converting units
# is not enough, though: the two brains have different shapes and sit
# differently in their image volumes.
#
# ## 3. From FlyWire to the male CNS
#
# flybrains names each template brain and registers the transforms between
# them with navis. `FLYWIRE` is the FlyWire space (nm). `JRCFIB2022M` is the
# male CNS in nm, and `JRCFIB2022Mraw` the same space in 8-nm voxels, which is
# what neuPrint returns. The transform from FlyWire to the male CNS ships with
# flybrains, so it needs no download. navis finds the chain of transforms
# between two spaces itself.

# %%
female_in_mcns = navis.xform_brain(female, source="FLYWIRE", target="JRCFIB2022Mraw")

# %% [markdown]
# Now both sets of neurons share the male CNS voxel space, the same as the brain
# outline that ships with the package (tutorial `05`). The fly's right side is
# on the left of the plot.

# %%
fig, ax = plt.subplots(figsize=(9, 5))
for i, ring in enumerate(roi_assets.get_outline_rings("brain", "xy")):
    ax.add_patch(
        Polygon(ring[:, :2], fill=False, lw=1, color="k" if i == 0 else "grey")
    )
navis.plot2d(male, method="2d", view=("x", "-y"), color="#1b7f3b", ax=ax)
navis.plot2d(female_in_mcns, method="2d", view=("x", "-y"), color="#c51b7d", ax=ax)
ax.autoscale()
# neuPrint y points ventral. plot2d's "-y" view has already inverted the axis, so
# set the limits outright (a second invert_yaxis would turn the brain upside down).
y_lo, y_hi = sorted(ax.get_ylim())
ax.set_ylim(y_hi, y_lo)  # dorsal up
ax.set_aspect("equal")
ax.axis("off")
ax.set_title(f"{cell_type}: male CNS (green), FlyWire in male CNS space (magenta)")
plt.show()

# %% [markdown]
# ## Summary
#
# - The male CNS fields `flywireType`, `hemibrainType` and `mancType` give each
#   neuron's type in the other connectomes.
# - Open one connection per dataset with `connect(dataset=...)` and pass
#   `client=` to every query.
# - `navis.xform_brain(..., source=, target=)` moves neurons between the
#   template brains flybrains registers. FlyWire to male CNS works out of the
#   box.
#
# **Try it:** draw `male` in FlyWire space instead
# (`source="JRCFIB2022Mraw", target="FLYWIRE"`) over FlyWire's own brain mesh,
# `flybrains.FLYWIRE.mesh`. Hemibrain (`JRCFIB2018Fraw`) and the ventral nerve
# cord dataset MANC (`MANCraw`) need larger transform files first:
# `flybrains.download_jrc_transforms()` and
# `flybrains.download_jrc_vnc_transforms()`, several hundred MB each.
