# C03 — Sabir–Lock–Wardle cylindrical roof benchmark

**Status: Benchmarked (M02).** The first local load maxima of the
quarter/full perfect and full-imperfect GNIA-Riks paths have been
compared with Sze et al. (2004) and Wardle (2006); the full-model M02
LBA spectrum has also been recorded. This is a comparison of available
results, not a claim of convergence across all configured meshes.

This independent benchmark studies geometric nonlinear behavior and
asymmetric bifurcation in a hinged cylindrical roof. The symmetric
quarter-model equilibrium path is described by Sze, Liu, and Lo (2004);
Wardle (2006) explains why enforcing symmetry can conceal a lower-load
asymmetric bifurcation in the full roof.

**Sources**
- Sze, Liu, and Lo (2004), *Popular benchmark problems for geometric nonlinear
  analysis of shells*, Finite Elements in Analysis and Design 40, 1551–1569,
  §3.8, Figure 9, Table 9.
- Wardle (2006), *The Incorrect Benchmark Shell Buckling Solution*,
  AIAA 2006-2028, especially Section II.C and Figure 6.
- Original Sabir–Lock cylindrical-roof problem, as discussed in the sources.

## Units, geometry, material, and loading

All current case inputs and mechanical outputs use **MN–m–s**. In particular,
stress and Young's modulus are expressed in $\mathrm{MN/m^2}$.

| Quantity | Reference value |
| --- | ---: |
| Roof radius $R$ | $2.540\,\mathrm{m}$ |
| Full axial length $L$ | $0.508\,\mathrm{m}$ |
| Half-angle $\beta$ | $0.100\,\mathrm{rad}$ |
| Thickness $t$ | $0.00635\,\mathrm{m}$ |
| Young's modulus $E$ | $3102.75\,\mathrm{MN/m^2}$ |
| Poisson's ratio $\nu$ | $0.30$ |
| Reference central force $P_{\mathrm{ref}}$ | $0.001\,\mathrm{MN}$ |

The axial, transverse, and vertical Cartesian coordinates are $X$, $Y$, and $Z$.
The perfect midsurface is parametrized by the axial coordinate $X$ and
circumferential angle $\theta$:

$$
\begin{array}{rl}
Y&=R\sin\theta\\[3pt]
Z&=R(\cos\theta-\cos\beta)
\end{array}
$$

The roof crown elevation is approximately $0.0127\,\mathrm{m}$ above its straight
hinged edges. The force acts vertically downwards at the roof center.

The complete roof occupies

$$
X\in[-L/2,L/2],\qquad\theta\in[-\beta,\beta].
$$

The quarter roof occupies

$$
X\in[0,L/2],\qquad\theta\in[0,\beta].
$$
For the quarter model, the central nodal force is one quarter of the
reference full-roof force. Reported `P_MN` is always the equivalent
full-roof force:

$$
P=\lambda P_{\mathrm{ref}},
$$

where $\lambda$ is the load proportionality factor (`LPF`).

Straight circumferential-end edges (`HINGE`) have the constrained
degrees of freedom

$$
u_X=u_Y=u_Z=\varphi_Y=\varphi_Z=0,
$$

corresponding to `DX`, `DY`, `DZ`, `DRY`, `DRZ`, with axial rotation
$\varphi_X$ (`DRX`) free. The two curved free edges have no applied constraints.
The quarter model adds the appropriate reflection-symmetry conditions
at $X=0$ and $Y=0$. The boundary conditions and their interaction
with the shell formulation must be checked in the first solver runs.

## Mesh and the loaded center node

`generate_mesh.py` creates native Code_Aster ASCII QUAD9 meshes
for `COQUE_3D`. The nominal element sizes are set in
`mesh_sizes_m` inside `parameters.json`; the actual subdivisions
are rounded to fit the geometry. The full model uses an even number
of QUAD9 elements in each direction so that the geometric center
coincides with a **QUAD9 corner node** with active displacement DOFs.

The central node is in both `CENTER` and `PILOT_NODES`, so it can
receive the point load, provide the central displacement, and participate
in arc-length control. The internal ninth node of every QUAD9 is
excluded from `PILOT_NODES`, since it does not have the required
active pilotable DOFs. The quarter-model center is also a corner node.

A solver-independent mesh check is provided:

```bash
python3 check_mesh.py
```

It checks the full and quarter meshes for both default mesh sizes,
center-node location and group membership, element connectivity,
and exclusion of QUAD9 internal nodes. This is a geometry smoke test,
not a substitute for verifying the finite-element solution.

## Analysis stages

1. **LA/LBA (full model):** native `MECA_STATIQUE`, `RIGI_MECA`,
   `RIGI_GEOM`, `INFO_MODE`, and `CALC_MODES`. The CSV identifies
   positive buckling eigenvalues and the corresponding MED mode orders.
   These eigenmodes are potential imperfection patterns. An LBA eigenvalue
   on a linear prebuckling state is **not** the nonlinear bifurcation load.
2. **Modal imperfection (full model):** use the selected `mode_positive`
   and signed `amplitude_over_t` in the JSON configuration. The mode is
   scaled with its maximum *vector* translational norm so that
   $\max_i\lVert\delta\mathbf{x}_i\rVert=\lvert\alpha\rvert{}t$, where
   $\alpha$ is the signed amplitude-to-thickness ratio specified by `amplitude_over_t`.
   The resulting mesh and its measured maximum imperfection are saved
   for inspection.
3. **GNIA-Riks (full or quarter):** native `STAT_NON_LINE` using
   `ELAS`/`GROT_GDEP` and `LONG_ARC`. Both perfect and imperfect full
   models can be run. The quarter model is perfect and enforces the
   symmetric equilibrium path.
4. **Newton inertia diagnostic (default):** `riks.pivot_diagnostics=true`
   detects negative directions of the constrained tangent using the
   MUMPS factorization already performed during Newton iterations.
   The trajectory is postprocessed after the solver finishes, without
   an additional eigenproblem, mode extraction or instability cutoff.
   The separate LA/LBA eigenvalue calculation remains available.

No KC limits, automatic instability cutoffs, or external stability
supervisors are part of this benchmark.

## Arc-length control and stepping

`arc_length_control.nodes = "all"` selects every eligible active
shell node in `PILOT_NODES`. The central node is included.

- `include_rotations = false` (default): use `DX,DY,DZ`.
- `include_rotations = true`: also request `DRX,DRY,DRZ`.

**Dimensional qualification:** native Code_Aster `LONG_ARC` with
`NOM_CMP` does not provide separate per-DOF weighting through
`characteristic_length_m`. If rotations are enabled, they enter
with the solver's native rotational-DOF scaling. The
`characteristic_length_m` field is reserved for documentation
and future dimensional postprocessing; it does not currently change
the solver's arc-length metric. This option must be assessed before
relying on comparisons with translation-only control.

The two step modes are:

| `step_mode` | Behavior |
| --- | --- |
| `AUTO` | Automatic adaptation from `initial_arc_step_m`, between `min_arc_step_m` and `max_arc_step_m` |
| `FIXED` | Nominally equal steps; nonconvergent steps may be subdivided by Code_Aster |

### Parameters in `parameters.json`

This file is the single editable input for the case. The values below
describe the committed defaults, not necessarily the settings of
previous runs. `run.py` validates these inputs and generates a local
`case.json` and `.export` for each execution.

**Geometry, material, loading and discretization**

| JSON field | Default | Meaning |
| --- | ---: | --- |
| `description` | C03 benchmark label | Descriptive metadata |
| `units` | `MN-m-s` | Required units convention |
| `geometry.radius_m` | 2.54 | Midsurface radius (m) |
| `geometry.length_m` | 0.508 | Full axial length (m) |
| `geometry.half_angle_rad` | 0.1 | Circumferential half-angle (rad) |
| `geometry.thickness_m` | 0.00635 | Shell thickness (m) |
| `material.E_MN_m2` | 3102.75 | Young's modulus (MN/m²) |
| `material.nu` | 0.3 | Poisson's ratio |
| `reference_force_MN` | 0.001 | Reference full-roof central force $P_{\mathrm{ref}}$ (MN); equivalent force $P=\lambda P_{\mathrm{ref}}$ |
| `mesh_sizes_m` | [0.05, 0.025] | Nominal element sizes (m); list position defines M01, M02, etc. |
| `lba_num_modes` | 8 | Target minimum number of positive LBA modes for the search band; the band can contain more modes |
| `imperfection.mode_positive` | 1 | Index in ascending positive LBA load factors; not the MED order |
| `imperfection.amplitude_over_t` | 0.01 | Signed amplitude-to-thickness ratio $\alpha$; $\lvert\alpha\rvert=0.01$ means 1% of thickness |

**Riks continuation** (all fields below belong to `riks`)

| Field | Default | Meaning |
| --- | ---: | --- |
| `step_mode` | `AUTO` | Adaptive increments, or nominal equal increments with `FIXED` |
| `total_arc_length_m` | 0.025 | Target total nominal arc-length parameter $s_{\mathrm{tot}}$ (m) |
| `initial_arc_step_m` | 0.0005 | Initial AUTO increment $\Delta s_0$ (m) |
| `fixed_arc_step_m` | 0.002 | Target FIXED increment $\Delta s_{\mathrm{fix}}$ (m); divide the interval into $\lceil s_{\mathrm{tot}}/\Delta s_{\mathrm{fix}}\rceil$ equal increments |
| `min_arc_step_m` | 0.00001 | Minimum AUTO increment $\Delta s_{\min}$ (m) |
| `max_arc_step_m` | 0.001 | Maximum AUTO increment $\Delta s_{\max}$ (m) |
| `max_steps` | 200 | AUTO increment-count limit (`NB_PAS_MAXI`); also checked against the nominal FIXED count, not a Newton iteration limit |
| `arc_scale_factor` | 1 | `COEF_MULT`; scales the native pseudo-time interval and increments consistently |
| `fast_newton_iterations` | 4 | AUTO adaptation threshold for Newton iterations |
| `step_increase_percent` | 25 | Requested AUTO step increase (%) after two consecutive increments satisfying the fast-iteration criterion; bounded by the configured step limits |
| `max_newton_iterations` | 20 | Newton iteration limit per attempted increment (`ITER_GLOB_MAXI`) |
| `relative_residual_tolerance` | $10^{-6}$ | Relative global equilibrium residual tolerance (`RESI_GLOB_RELA`) |
| `failure_subdivision_count` | 2 | Number of subincrements per failed-increment subdivision |
| `failure_subdivision_levels` | 5 | Maximum nested subdivision levels |
| `arc_length_control.nodes` | `all` | All eligible nodes in `PILOT_NODES`; only `all` is supported |
| `arc_length_control.include_rotations` | false | Include rotational DOFs in the native pilot metric only if true |
| `arc_length_control.characteristic_length_m` | null | Optional documented length scale; does not weight rotations in the current implementation |
| `pivot_diagnostics` | true | Enable symmetric MUMPS factorization and extract its inertia after the run |

The runner currently validates both AUTO and FIXED step settings even
when only one mode is selected: all arc lengths and steps must be
positive, and

$$
0<\Delta s_{\min}\leq\Delta s_0\leq\Delta s_{\max}<s_{\mathrm{tot}},
\qquad 0<\Delta s_{\mathrm{fix}}<s_{\mathrm{tot}}.
$$

The nominal FIXED step count cannot exceed `max_steps`. In FIXED mode the
`max_steps` check applies to the planned grid, not an explicit
runtime cap on extra subdivided steps. Both modes retain the error
subdivision policy. For finer sampling of the first bifurcation,
for example, use AUTO with initial and maximum steps of 0.0001 m
and total arc 0.010 m; retain a compatible minimum, fixed step and
increment-count limit. This example is not a change to the defaults.

The recorded arc-length parameter $s_i$ is reconstructed from the
native pseudo-time $\tau_i$ (`INST`) and the scale factor $C$
(`COEF_MULT`):

$$
\begin{array}{rl}
s_i&=(\tau_i-\tau_0)/C\\[3pt]
\Delta s_i&=(\tau_i-\tau_{i-1})/C
\end{array}
$$

This is consistent with the existing native `LONG_ARC` convention. It is **not** the physical
displacement of a particular node, nor the arc length of the
load–central-displacement curve. Its scale can depend on the mesh
and on the chosen pilotable DOFs. All available converged states
are retained, including those generated by step subdivisions.
Current arc values are preliminary and must be calibrated.

## Running the example

Use Code_Aster 18.1.8 in an environment with `run_aster`
available. Commands are executed from this case's own directory:

```bash
# Geometry-only checks.
python3 check_mesh.py

# Symmetric quarter model.
python3 run.py --model quarter --stage riks --mesh-index 1

# Full-model linear buckling analysis.
python3 run.py --model full --stage lba --mesh-index 1

# Imperfection from a selected full-model LBA mode.
python3 run.py --model full --stage imperfection --mesh-index 1

# Full-model perfect and imperfect Riks runs.
python3 run.py --model full --stage riks --mesh-index 1
python3 run.py --model full --stage riks --imperfect --mesh-index 1

# Execute the full pipeline (LBA, imperfection, both Riks cases).
python3 run.py --model full --stage all --mesh-index 1

# Prepare LA/LBA inputs without invoking the solver.
python3 run.py --model full --stage lba --mesh-index 2 --prepare-only
```

The `parameters.json` file contains geometry, material, loading,
mesh sizes, LBA mode count, imperfection settings, Riks parameters,
and Code_Aster resources. No program files from C01, C02, Viento,
or any other case are needed. Each case is self-contained.

### MPI and OpenMP resources

| Field in `resources` | Default | Meaning |
| --- | ---: | --- |
| `mpi_nbcpu` | 4 | Number of MPI ranks |
| `ncpus` | 2 | Number of OpenMP threads per MPI rank |
| `memory_limit_MB` | 4096 | Memory limit passed as `P memory_limit` in the export file (MB) |
| `time_limit_s` | 3600 | Time limit passed as `P time_limit` (s) |

The current defaults request four MPI ranks with two OpenMP threads
per rank. All four resource inputs are independently configurable
positive integers. M01 and M02 full-perfect pivot diagnostics have
been run with this MPI/thread configuration. Other combinations and
analysis stages should be checked using the solver logs and results.


## Stability from Newton pivots

With `riks.pivot_diagnostics=true`, the Riks command requests
`MATR_RIGI_SYME="OUI"`, `METHODE="MUMPS"`, `TYPE_RESOL="SYMGEN"`,
`ELIM_LAGR="NON"`, `NPREC=8`, `INFO=2` and `INFO_DBG="FACTOR"`.
With false, the runner retains the nonsymmetric Newton/MUMPS
configuration and does not append inertia columns.

For a real symmetric tangent $\mathbf{K}^{\star}$, including the
Lagrange multiplier equations, the symmetric indefinite factorization is

$$
\mathbf{P}^{T}\mathbf{K}^{\star}\mathbf{P}
=\mathbf{L}\mathbf{D}\mathbf{L}^{T}.
$$

Here $\mathbf{P}$ is a permutation matrix, $\mathbf{L}$ is a nonsingular
lower triangular factor, and $\mathbf{D}$ is block diagonal. Sylvester's
law of inertia states that congruent real symmetric matrices have
the same inertia $(n_+,n_-,n_0)$, i.e. the same numbers of positive,
negative and zero eigenvalues. Consequently,

$$
n_-(\mathbf{K}^{\star})=n_-(\mathbf{D}).
$$

The matrix $\mathbf{D}$ may have $1\times1$ and $2\times2$ pivot
blocks; the global MUMPS negative count is used, not a count of
arbitrary diagonal entries or local per-rank counts. In parallel,
check that the MUMPS configuration provides the full inertia
(in particular, `ICNTL(13)=1`).

With the independent double-dualized constraints retained in C03,
each of the $m$ linear constraints contributes two negative
eigenvalues to the augmented system. Let $\mathbf{K}_r$ be the
physical tangent restricted to admissible displacements, and let
$n_{\mathrm{Lagrange}}=2m$ be the total number of retained Lagrange
multiplier DOFs. The corrected count is therefore:

$$
\boxed{n_-(\mathbf{K}_r)=n_-(\mathbf{K}^{\star})-n_{\mathrm{Lagrange}}}
$$

In terms of the CSV columns:

```text
negative_eigenvalues = negative_pivots - lagrange_dofs
```

The baseline is read from the actual assembled system reported in the
message file: $n_{\mathrm{Lagrange}}=500$ for the tested full M01 mesh
and $n_{\mathrm{Lagrange}}=900$ for full M02.
It is not a hard-coded mesh constant. The assumptions are a symmetric
tangent and independent double Lagrange constraints. A zero corrected
count does not rule out a singular tangent. No critical mode or
individual eigenvalue magnitude is obtained from this diagnostic.

For the full perfect M01 run with $\Delta s=0.1\,\mathrm{mm}$ and
$s_{\mathrm{tot}}=10\,\mathrm{mm}$, the first negative physical direction appeared at step 33:

| Step | $s$ (mm) | $\lambda$ (LPF) | $n_-(\mathbf{K}^{\star})$ | $n_{\mathrm{Lagrange}}$ | $n_-(\mathbf{K}_r)$ |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | 3.2 | 0.522079 | 500 | 500 | 0 |
| 33 | 3.3 | 0.528750 | 501 | 500 | 1 |
| 49 | 4.9 | 0.583671 | 501 | 500 | 1 |
| 50 | 5.0 | 0.583527 | 502 | 500 | 2 |
| 66 | 6.6 | 0.519268 | 503 | 500 | 3 |

The first detection brackets the bifurcation on the increasing
fundamental branch, approximately

$$
0.522079\leq\lambda_{\mathrm{bif}}\leq0.528750.
$$

The previous converged step gives the conservative estimate
$\lambda_{\mathrm{bif,inf}}=0.522079$; the negative count stays
attached to the step where it was detected.
The second negative direction appears near the first load maximum.
These results refer to the supplied M01 trajectory, not the default
step settings above. The diagnostic alone does not identify the type
of critical point or the mode shape.

## Output files

Outputs are kept under the local, Git-ignored `results/` directory:

```text
results/
  quarter/M01/riks_perfect/
  full/M01/lba/
  full/M01/imperfection/
  full/M01/riks_perfect/
  full/M01/riks_imperfect/
  plots/
```

Re-running a stage replaces only that particular stage directory,
not results belonging to other stages.

- `C03_LBA_modes.csv`: positive-mode index, MED mode order,
  reference load, and linear buckling load factor.
- `C03_LBA.med`: LBA mode shapes for visualization.
- `C03_Imperfect.mail`, `C03_Imperfect.med`, and
  `C03_Imperfection.json`: imperfect geometry and measured amplitude.
- `C03_Riks_trajectory.csv`: every archived converged step,
  `pseudo_time`, `arc_increment_m`, `arc_length_m`,
  `arc_length_over_t`, load factor `LPF`, equivalent force `P_MN`,
  central displacement $w_c$ and $w_c/t$ (`wc_m`/`wc_t`) and
  free-edge midpoint displacement $w_b$ and $w_b/t$ (`wb_m`/`wb_t`). Positive displacements point in the
  downward load direction.
  When pivot diagnostics are enabled, three integer columns are
  appended to the same trajectory:

  | Column | Meaning |
  | --- | --- |
  | `negative_pivots` | Global MUMPS negative-pivot count |
  | `lagrange_dofs` | Number of double Lagrange multiplier DOFs, read from the solver |
  | `negative_eigenvalues` | Physical negative-eigenvalue count estimated as the difference of the two preceding columns |

  The initial row uses the first factorization. Each subsequent row
  uses the last successful Newton factorization before that state is
  archived (not an additional factorization at exact equilibrium).
  Failed increment attempts are excluded. Step order and pseudo-time
  are checked against the existing trajectory before replacing the CSV.
  The correction assumes independent, double-dualized constraints and
  the symmetric tangent. Zero corrected negative eigenvalues indicates
  no negative directions; it does not by itself exclude a singular state.
  The original columns and their values are preserved.

- `C03_Riks.med`: complete archived displacement field history.

The runner adds the pivot columns automatically after a successful
Riks run, once the native Code_Aster message file (`C03_Riks.mess`)
is closed. The separate `C03_Riks.log` captures the standard output
and errors of the launcher (`run_aster`). The inertia extraction
uses only the native message file, with the diagnostics emitted by
Code_Aster 18.1.8. If the diagnostics cannot be matched, the original
trajectory CSV is left intact.

Once trajectory CSV files exist, plots can be generated without
running Code_Aster:

```bash
python3 plot_results.py --mesh-index 1
```

Plots are exported as self-contained vector SVG in `results/plots/` by
default. Set `OUTPUT_FORMATS = ("svg", "png")` in `plot_results.py` to
also export 300 dpi PNG. Existing PNG files are not deleted. The figure
titles report the nominal mesh size in mm from `mesh_sizes_m` in
`parameters.json`; keep that configuration consistent with the archived runs. For each mesh, the full perfect model's first positive
LBA load factor and its corresponding full-roof critical force are read
from the full-model `C03_LBA_modes.csv`. This is a common reference for
the quarter, full perfect and full imperfect Riks trajectories:

$
\bar P=\frac{P}{P_{\mathrm{cr,LBA}}},\qquad
\bar w_c=\frac{w_c}{t},\qquad \bar s=\frac{s}{t}.
$

The figures report the LBA eigenvalue and dimensional critical force
(in N), with a horizontal reference line at $\bar P=1$. The
displacement and nominal arc-length ratios are read directly from each
trajectory CSV, not recomputed from the current geometry parameters.

| Output stem | Contents |
| --- | --- |
| `Mxx_P_vs_wc` | Normalized equilibrium paths versus central displacement |
| `Mxx_P_vs_arc` | Normalized equilibrium paths versus nominal arc-length parameter |
| `Mxx_inertia_vs_wc` | Physical negative-eigenvalue count along each path versus central displacement |
| `Mxx_inertia_vs_arc` | Physical negative-eigenvalue count along each path versus nominal arc length |

The comparison plots retain their previous filenames but now use
dimensionless axes. All archived states remain in continuation order;
no curve interpolation, smoothing or sorting by displacement is performed.
In the inertia plots, colors identify equal endpoint counts. A thin black
segment with filled black circles at both converged endpoints brackets
each change in the count, matching the transition-interval legend. These intervals
do not determine the exact singular state or its mode shape. A missing
inertia column is not interpreted as zero; a panel without diagnostics is
shown in gray, and inertia figures are omitted when no study has diagnostics.

A full-model LBA CSV for the same mesh is required for normalization.
An explicitly selected mesh without it raises an error; the all-mesh
command reports and skips incomplete meshes. Marker sizes, line widths,
font sizes, figure dimensions, colors and output formats are documented
at the top of `plot_results.py`. Text uses Latin Modern Roman (install `fonts-lmodern` on Ubuntu if needed),
with Computer Modern math, italic variables and subscripts c and cr,
upright numerals, units and the LBA acronym. SVG glyphs are exported as
vector paths by default to avoid font substitution in external viewers;
they are not directly editable as text. The font family, math fontset,
caption size and SVG font mode are configurable at the top of the script.
The default archived-state markers
are 2 pt instead of 4 pt; this changes only the presentation, not the
continuation increments or numerical results.

## Reference comparison and verification status

The **first local load maxima** among the saved converged M02 Riks
states, compared with the published reference values, are:

| Model | First local maximum $P$ (MN) | Central displacement $w_c$ (m) | Published reference (MN) | Difference |
| --- | ---: | ---: | ---: | ---: |
| Quarter perfect | 0.000579047247 | 0.012443495 | **0.000585900** (Sze et al., Table 9d) | **−1.170%** |
| Full perfect | 0.000582366169 | 0.012830814 | 0.000585900 (symmetric path) | **−0.603%** |
| Full imperfect, $\delta_0/t=0.01$ | 0.000508262465 | 0.010553414 | ≈0.000520 (Wardle's asymmetric branch) | **≈−2.257%** |

Sze et al. (2004), Table 9d, give the isotropic 6.35 mm roof's
first maximum as $P/P_{\max}=0.1953$ with $P_{\max}=0.003\,\mathrm{MN}$,
at $w_c=0.012892\,\mathrm{m}$. The model with a 1% nominal modal imperfection
exhibits a first maximum approximately **12.725% lower** than the
perfect full model. The comparison to the approximate Wardle maximum
is indicative of the lower asymmetric path: an imperfect-model limit
is **not** the perfect model's exact bifurcation load.

For full-model M02 LBA, the first positive eigenvalue is
$\mu_1=0.664596999245$; its linear critical force is

$$
P_{\mathrm{cr,LBA}}=\mu_1P_{\mathrm{ref}}
=0.000664596999245\,\mathrm{MN}.
$$
 The supplied first mode was identified as
**antisymmetric** and was used as the imperfection shape
(`mode_positive=1`, nominal `amplitude_over_t=0.01`).
This linear load is not a nonlinear limit-point prediction.
The complete nine-value LBA spectrum is tabulated in
[VERIFICATION_CASES.md](../../VERIFICATION_CASES.md).

The supplied Riks histories used `total_arc_length_m=0.025` and
`max_arc_step_m=0.001`, with 200 maximum steps and automatic
step adaptation; all three ended at $s_{\mathrm{tot}}=0.025\,\mathrm{m}$. These parameters
describe those **specific runs** and need not match later defaults
in `parameters.json`. The measured imperfection amplitude from
`C03_Imperfection.json` has not been independently audited.

**State: Benchmarked.** M02 agreement with the published symmetric
and asymmetric responses is documented. The remaining M01–M02
nonlinear mesh comparison and refinement of the inertia-based
bifurcation interval are separate tasks and do not invalidate these
M02 comparisons.

## Standard command interface

**Mesh selection:** omitting `--mesh-index` runs the selected stage
for **every** mesh configured in `parameters.json` (M01 and M02
in the current configuration). Specify `--mesh-index N` to select
one mesh. For figures, omitting the index regenerates plots for each
mesh that has available trajectory CSVs and a full-model LBA reference;
no solver is invoked.

The standalone `python3 plot_results.py` command follows the same
all-mesh default and accepts `--mesh-index N` to select one mesh.

**Required order for imperfect Riks:** `lba` → `imperfection` →
`riks --imperfect`, all for the **same mesh**. The imperfection stage
requires existing full-roof LBA results, and imperfect Riks requires
the imperfect geometry already generated for that mesh. These stages
do **not** launch missing prerequisites automatically; they report
an error and the prerequisite command. `--stage all --model full`
executes this pipeline in order for each selected mesh. The quarter
model only runs the symmetric (perfect) Riks path.


This case uses the common `run.py --stage ...` interface described in
[COMMANDS.md](../../COMMANDS.md). In particular, the following command is
equivalent to running the existing standalone plotting utility:

```bash
python3 run.py --stage figures --mesh-index 2
```

It reuses existing trajectory CSV files; no solver is run and no numerical
results are deleted. The `plot_results.py` command remains supported.
