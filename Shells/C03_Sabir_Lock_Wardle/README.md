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
stress and Young's modulus are expressed in MN/m².

| Quantity | Reference value |
| --- | ---: |
| Roof radius R | 2.540 m |
| Full axial length L | 0.508 m |
| Half-angle beta | 0.100 rad |
| Thickness t | 0.00635 m |
| Young's modulus E | 3102.75 MN/m² |
| Poisson's ratio | 0.30 |
| Reference central force | 0.001 MN |

The axial, circumferential, and vertical coordinates are X, Y, and Z.
The perfect midsurface is

```text
Y = R*sin(theta)
Z = R*(cos(theta) - cos(beta))
```

The roof crown elevation is approximately 0.0127 m above its straight
hinged edges. The force acts vertically downwards at the roof center.

The complete roof occupies `X in [-L/2,L/2]` and
`theta in [-beta,beta]`. The quarter roof occupies
`X in [0,L/2]` and `theta in [0,beta]`.
For the quarter model, the central nodal force is one quarter of the
reference full-roof force. Reported `P_MN` is always the equivalent
full-roof force.

Straight circumferential-end edges (`HINGE`) have the constrained
degrees of freedom `DX=DY=DZ=DRY=DRZ=0` with axial rotation
`DRX` free. The two curved free edges have no applied constraints.
The quarter model adds the appropriate reflection-symmetry conditions
at `X=0` and `Y=0`. The boundary conditions and their interaction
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
   `max_i ||delta x_i|| = abs(amplitude_over_t)*t`. The resulting mesh
   and its measured maximum imperfection are saved for inspection.
3. **GNIA-Riks (full or quarter):** native `STAT_NON_LINE` using
   `ELAS`/`GROT_GDEP` and `LONG_ARC`. Both perfect and imperfect full
   models can be run. The quarter model is perfect and enforces the
   symmetric equilibrium path.
4. **Optional stability spectrum:** `CRIT_STAB` can run at a
   configurable step interval. It records results without requesting
   an `INSTABILITE/ARRET` event. When enabled, a symmetric tangent
   matrix is requested.

5. **Newton inertia diagnostic (default):** `riks.pivot_diagnostics=true`
   requests a symmetric tangent and MUMPS `SYMGEN`, with
   `ELIM_LAGR=NON`, `NPREC=8`, `INFO=2` and `INFO_DBG=FACTOR`.
   No additional eigenproblem is solved. This option is mutually
   exclusive with `riks.eigenvalues.enabled=true`.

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

The configuration also exposes `total_arc_length_m`,
`fixed_arc_step_m`, `max_steps`, Newton convergence controls,
failure subdivisions, and `arc_scale_factor`.

The recorded arc-length parameter is reconstructed as
`s = (INST - INST_initial)/COEF_MULT`, consistent with the
existing native `LONG_ARC` convention. It is **not** the physical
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

The `resources` settings `mpi_nbcpu` and `ncpus` are independently
configurable positive integers; no single-MPI-process restriction applies.
For instance, `mpi_nbcpu=4` and `ncpus=1` request four MPI processes
with one OpenMP thread each. The runner writes these values to the generated
Code_Aster `.export` file. MPI execution has not yet been validated for all
C03 stages. Inspect the Code_Aster logs and numerical results when testing
new process/thread configurations.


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
  central displacement `wc_m`/`wc_t` and free-edge midpoint
  displacement `wb_m`/`wb_t`. Positive displacements point in the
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
- `C03_Riks_eigenvalues.csv`: optional `CRIT_STAB` output.

The runner adds the pivot columns automatically after a successful
Riks run, once the message file is closed. Existing diagnostic runs
can be postprocessed without rerunning the solver:

```bash
python3 pivot_diagnostics.py results/full/M01/riks_perfect results/full/M02/riks_perfect
```

The postprocessor uses the saved `.mess` or `.log` containing the
French factorization and archive diagnostics emitted by Code_Aster
18.1.8. Repeating the command does not duplicate columns. If the
diagnostics cannot be matched, the original CSV is left intact.

Once trajectory CSV files exist, plots can be generated without
running Code_Aster:

```bash
python3 plot_results.py --mesh-index 1
```

The SVG files compare available full/quarter equilibrium paths
as force versus central displacement and force versus nominal
arc-length parameter. No curve interpolation is performed.

## Reference comparison and verification status

The **first local load maxima** among the saved converged M02 Riks
states, compared with the published reference values, are:

| Model | First local maximum (MN) | Central displacement (m) | Published reference (MN) | Difference |
| --- | ---: | ---: | ---: | ---: |
| Quarter perfect | 0.000579047247 | 0.012443495 | **0.000585900** (Sze et al., Table 9d) | **−1.170%** |
| Full perfect | 0.000582366169 | 0.012830814 | 0.000585900 (symmetric path) | **−0.603%** |
| Full imperfect, $\delta_0/t=0.01$ | 0.000508262465 | 0.010553414 | ≈0.000520 (Wardle's asymmetric branch) | **≈−2.257%** |

Sze et al. (2004), Table 9d, give the isotropic 6.35 mm roof's
first maximum as $P/P_{\max}=0.1953$ with $P_{\max}=0.003$ MN,
at $w_c=0.012892$ m. The model with a 1% nominal modal imperfection
exhibits a first maximum approximately **12.725% lower** than the
perfect full model. The comparison to the approximate Wardle maximum
is indicative of the lower asymmetric path: an imperfect-model limit
is **not** the perfect model's exact bifurcation load.

For full-model M02 LBA, the first positive eigenvalue is
$\mu_1=0.664596999245$; its linear critical force is
$0.000664596999245$ MN. The supplied first mode was identified as
**antisymmetric** and was used as the imperfection shape
(`mode_positive=1`, nominal `amplitude_over_t=0.01`).
This linear load is not a nonlinear limit-point prediction.
The complete nine-value LBA spectrum is tabulated in
[VERIFICATION_CASES.md](../../VERIFICATION_CASES.md).

The supplied Riks histories used `total_arc_length_m=0.025` and
`max_arc_step_m=0.001`, with 200 maximum steps and automatic
step adaptation; all three ended at 0.025 m. These parameters
describe those **specific runs** and need not match later defaults
in `parameters.json`. The measured imperfection amplitude from
`C03_Imperfection.json` has not been independently audited.

**State: Benchmarked.** M02 agreement with the published symmetric
and asymmetric responses is documented. The remaining M01–M02
nonlinear mesh comparison and optional tangent-eigenvalue study are
separate tasks and do not invalidate these M02 comparisons.

## Standard command interface

**Mesh selection:** omitting `--mesh-index` runs the selected stage
for **every** mesh configured in `parameters.json` (M01 and M02
in the current configuration). Specify `--mesh-index N` to select
one mesh. For figures, omitting the index regenerates plots for each
mesh that has available trajectory CSVs; no solver is invoked.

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
