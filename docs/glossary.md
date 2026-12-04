# Glossary

Terms used in the tutorials, the package and the data files. The tutorial in brackets
shows the term in use.

## Neurons and their names

**bodyId**
: A neuron's ID in neuPrint. Use it to look the neuron up on the neuPrint website or
with `NeuronCriteria(bodyId=...)`. IDs are specific to a dataset, except that male CNS
v1.0 and optic-lobe v1.1 share them. [`01`]

**Cell type** (`cell_type` in `meta`, `type` in neuPrint)
: Neurons with the same shape and connectivity, e.g. `LC10a`. Some types have one member
per column of the eye (columnar types, hundreds of neurons per side); others have a single
neuron per side. [`02`]

**Instance**
: The cell type plus the side of the brain the cell body is on, e.g. `LC10a_R` and
`LC10a_L`. Most analyses group neurons by instance, because the left and right copies of
a type connect to different partners. [`02`]

**Side** (`side` in `meta`)
: `left`, `right` or `noside`: the side of the cell body.

**Superclass, class, subclass**
: Coarser groupings from the dataset annotations, e.g. superclass `ol_intrinsic`
(optic-lobe interneurons), `visual_projection` (from the optic lobe to the central
brain), `visual_centrifugal` (back to the optic lobe).

**Neurotransmitter** (`nt`) **and sign** (`sign`)
: `nt` is the predicted neurotransmitter. `sign` in `meta` is `+1` for acetylcholine,
`-1` for GABA and glutamate, and `0` otherwise. The pathway tutorials override it (other
transmitters and L1 count as excitatory). [`03`]

**Visual inputs**
: The neurons that seed visual analyses: lamina neurons L1–L3, the inner photoreceptors
R7 and R8, their dorsal-rim variants R7d and R8d, and the Hofbauer-Buchner eyelet
(HBeyelet). [`03`]

## Data files

**`meta`**
: The neuron table, one row per neuron (`{dataset}_meta.csv`). Load it with
`data.load_meta()`. [`02`]

**`idx`**
: A neuron's row in `meta` and its row and column in the matrices. `meta.idx` equals the
row number. [`02`]

**`prop`**
: The connectivity matrix (`{dataset}_prop.npz`), sparse and stored column by column
(CSC). `prop[i, j]` is the number of synapses from neuron `i` (presynaptic, rows) onto
neuron `j` (postsynaptic, columns). It equals the neuPrint adjacencies summed over brain
regions. [`02`, `01`]

**`inprop`**
: The input-fraction matrix: `prop` with each column divided by its sum, so
`inprop[i, j]` is the fraction of neuron `j`'s input that comes from neuron `i`. It is
not stored; `data.load_inprop()` derives it from `prop`. Columns of neurons with no input
are all zero. [`02`]

**Flow layers, hitting time**
: For each neuron, the average number of steps a traversal model needs to reach it,
starting from one eye's visual inputs: a neuron is reached with a probability that grows
with the share of its input coming from neurons already reached (navis'
`BayesianTraversalModel`, after Schlegel et al. 2021, run by
`connectome_interpreter.find_instance_flow` with 20 steps and threshold 0.1). Low values
are close to the eye. Stored per neuron (`..._hit.csv`) and per instance
(`..._hit_per_group.csv`); load with `data.load_flow()`. See
`examples/paper_figs/visual_pathways_layers`.

**Dataset tag**
: The short name of a dataset in this package, e.g. `malecns_v1.0` (neuPrint
`male-cns:v1.0`) or `flywire-fafb-v783b` (neuPrint `flywire-fafb:v783b`). File names
start with it. `config.DATASETS` lists them.

**`DATA_DIR`, `CACHE_DIR`**
: Where downloaded data and rebuildable caches go: `cache/data/` and `cache/` in a clone,
per-user folders in an installed copy. Override with `FLYEM_DATA_DIR` and
`FLYEM_CACHE_DIR` in `.env`. [`00`]

## Connectivity

**Effective weight, effective connectivity**
: How much of a target's input comes from a source through intermediate neurons. A path
`a → b → c` carries `inprop[a, b] * inprop[b, c]`; the effective weight sums this over all
paths of a given length. The signed version follows the sign of each neuron along the
path, so an inhibitory neuron between two excitatory ones makes the path inhibitory.
[`03`]

**Grouping by instance**
: To turn neuron-to-neuron weights into instance-to-instance weights, sum over the
presynaptic neurons of an instance and average over the postsynaptic neurons
(`connectome_interpreter.group_paths(..., combining_method="mean")`). With `inprop`, the
inputs to one target instance then sum to 1. [`02`, `03`]

**Barcode plot**
: A stacked bar per target showing which visual inputs reach it and with what share of
the identified visual input. [`03`]

## The eye and the optic lobe

**Optic lobe neuropils**
: Medulla (ME), lobula (LO), lobula plate (LOP), accessory medulla (AME); `(R)` and
`(L)` give the side, e.g. `LO(R)`. The central brain (CB) is everything outside the
optic lobes.

**Column, columnar neuron**
: The eye's roughly 900 ommatidia map onto as many columns in the medulla. Columnar
neurons (photoreceptors, L1–L3, Mi1, T4, …) come one per column. [`04`]

**hex1, hex2**
: The two axes of the hexagonal column lattice used by the optic-lobe connectome (Nern
et al. 2025). Each column has a `(hex1, hex2)` pair. [`04`]

**`coords`**
: A columnar neuron's column, written `"x,y"` with `x = hex2 - hex1` and
`y = hex2 + hex1`, which places the hexagonal lattice on a square grid. Both optic lobes
use the same numbering, so left and right neurons in matching columns share `coords`.
Empty for non-columnar neurons. [`04`]

**`coords2`**
: Like `coords`, but with the eyes separated: the right eye at positive x, the left eye
mirrored to negative x, so both eyes fit in one plot. `eyemap.add_coords2()` adds it to a
table that lacks it. [`04`]

**Eye map**
: A table of the viewing direction of each medulla column (`params/eyemaps/`). It turns
lattice plots into plots in visual space. [`04`]

**Receptive field (anatomical)**
: Effective weights from columnar inputs onto one target, drawn on the column lattice
(`hex_heatmap`) or in visual space (`plot_mollweide_projection`, a Mollweide map of the
visual field). [`04`]

## Plotting

**Skeleton, mesh**
: A skeleton is a neuron's midline as a tree of points; a mesh is its surface. Both come
from neuPrint and are cached under `CACHE_DIR`. [`05`]

**ROI (region of interest)**
: A named brain region in neuPrint, such as `LO(R)` or `CentralBrain`. `fetch_neurons`
splits synapse counts by ROI; `get_roi` fetches an ROI's mesh. [`01`, `05`]

**Voxel units**
: neuPrint positions (skeletons, synapses, ROI meshes) for the male CNS are in 8 nm
voxels. FAFB-FlyWire skeletons are in nm. [`01`, `05`]

**Anterior, dorsal, lateral views**
: The stored brain outlines: `xy` (anterior, looking at the fly's face, so its right is on
the left of the plot), `xz` (dorsal, from above) and `zy` (lateral). [`05`]
