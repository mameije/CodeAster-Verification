# Structural stability verification register

**Scientific lead and maintainer:** Mariano P. Ameijeiras  
**Code and documentation development:** Mariano P. Ameijeiras, with assistance from ChatGPT (OpenAI).  
**Institution:** Universidad Nacional de Córdoba, Argentina.  
**Last reviewed:** 29 November 2026.

This register identifies reference problems, independent analytical
benchmarks, available numerical evidence and the scope of verification.
Full Code_Aster solver outputs are generated and archived locally, not committed to Git.
The reviewed numerical/theoretical comparison index is tracked in
`registry/comparisons.csv`. The detailed mechanical assumptions of each
case are recorded in its README.

## Verification status definitions

- **Prepared:** the reference and model are defined, but no solver result
  has yet been confirmed for that case.
- **Benchmarked:** one or more numerical results have been compared with an
  independent analytical, numerical or experimental reference. Further
  documentation or acceptance tests may be required.
- **Verified:** the independent reference, specified boundary conditions,
  computed values, mesh-refinement evidence and a **case-specific acceptance
  decision by the scientific maintainer** are documented. The reported
  deviations are accepted as part of that decision, rather than being
  presented as universal numerical error bounds.

**C01 and C02 are Verified for their critical-value comparisons only**:
the reviewed M05-to-M04 numerical variations and the differences from
Brush and Almroth are given below. This does **not** establish agreement
of the numerical/theoretical eigenvectors or certification of Code_Aster
for other shells, loading cases or boundary conditions.

## Case index

| Case | Mechanical problem | Independent reference | Available evidence | Status |
| --- | --- | --- | --- | --- |
| [C01](Shells/C01_Radial_Pressure/README.md) | Cylindrical shell, uniform radial pressure, LA/LBA, COQUE_3D/QUAD9 | Brush and Almroth (1975), §5.5a | Five-mesh critical pressure comparison; M05 difference −0.211% | **Verified — critical value** |
| [C02](Shells/C02_Axial_Compression/README.md) | Cylindrical shell, uniform axial compression, LA/LBA, COQUE_3D/QUAD9 | Brush and Almroth (1975), §5.5b | Five-mesh critical stress comparison; M05 difference −3.367% | **Verified — critical value** |
| [C03](Shells/C03_Sabir_Lock_Wardle/README.md) | Hinged cylindrical roof, quarter/full, LBA-imperfection-GNIA/Riks, COQUE_3D/QUAD9 | Sze et al. (2004), Table 9d; Wardle (2006), asymmetric branch | M02 LBA and three GNIA-Riks trajectories; first limit points | **Benchmarked** |

## C01 — Uniform radial pressure

**Source:** Brush and Almroth, *Buckling of Bars, Plates, and Shells*
(1975), Chapter 5, §5.5a, Eq. (5.44).

The benchmark cylinder has $D=1.016$ m, $H=0.508$ m,
$t=0.00508$ m, $E=68,947.57293168$ MN/m² and $\nu=0.3$.
The discrete Brush equation, evaluated for the configured geometry and
searched wave numbers, gives **0.7306414266 MN/m²** at $m=1,\ n=8$.
The older rounded reference of approximately 0.73084 MN/m² is kept distinct.

**Archived comparison:** `C01-20261126T164332Z-b9740e`.
Each numerical value is the **smallest positive LBA eigenvalue** for
that mesh, converted to critical pressure. Differences are calculated
relative to the evaluated Brush Eq. (5.44), not the historical rounded value.

| Mesh | Nominal size (m) | QUAD9 | Code_Aster (MN/m²) | Brush (MN/m²) | Difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| M01 | 0.1500 | 63 | 0.815424 | 0.730641 | +11.604% |
| M02 | 0.1000 | 160 | 0.744616 | 0.730641 | +1.913% |
| M03 | 0.0500 | 640 | 0.729941 | 0.730641 | −0.096% |
| M04 | 0.0250 | 2560 | 0.729153 | 0.730641 | −0.204% |
| M05 | 0.0125 | 10455 | 0.729098 | 0.730641 | −0.211% |

The finest two meshes differ by approximately 0.000055 MN/m² in
critical pressure (about **0.0075% of M05**), while the M05 difference
from the evaluated Brush reference is **−0.211%**.
The scientific maintainer accepts this agreement and mesh-refinement
stability as a satisfactory **verification of the critical pressure** for
the specified benchmark.

**Historical mode check:** a different, earlier 240-QUAD9 mesh with
0.08 m nominal size gave 0.734883 MN/m² versus the approximately
0.73084 MN/m² rounded Brush reference (+0.553%). For that earlier run,
the observed buckling mode was $m=1,\ n=8$. It is *not* one of
the five meshes in the table, and its mode identification must not
be attributed automatically to M05.

**State:** **Verified — critical value.** Accepted numerical/analytical
deviation: **−0.211%** (M05); observed M04-to-M05 change: **0.0075%**.
This is a scoped acceptance of the critical value, not an assertion that
the first numerical eigenmode of M05 was classified as $m=1,n=8$.

## C02 — Uniform axial compression

**Source:** Brush and Almroth (1975), Chapter 5, §5.5b,
Eqs. (5.50) and (5.52), Figs. 5.8 and 5.9.

The same geometry and material are used. The classical Donnell critical
compressive-stress magnitude from Eq. (5.52) is approximately
**417.290 MN/m²**. Discrete minimization of Eq. (5.50) gives
**417.3543155 MN/m²** at theoretical wave counts $m=3,\ n=9$.

**Archived comparison:** `C02-20261126T155920Z-9e1d93`.
The table compares the **smallest positive numerical LBA eigenvalue**
for each mesh with the **minimum theoretical stress** from Eq. (5.50).

| Mesh | Nominal size (m) | QUAD9 | Code_Aster (MN/m²) | Brush (MN/m²) | Difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| M01 | 0.1500 | 63 | 419.913 | 417.354 | +0.613% |
| M02 | 0.1000 | 160 | 412.283 | 417.354 | −1.215% |
| M03 | 0.0500 | 640 | 403.953 | 417.354 | −3.211% |
| M04 | 0.0250 | 2560 | 403.340 | 417.354 | −3.358% |
| M05 | 0.0125 | 10455 | 403.303 | 417.354 | −3.367% |

The finest two meshes differ by approximately 0.037 MN/m² in
critical stress (about **0.0091% of M05**). The M05 numerical result
approaches 403.3 MN/m² and differs by **−3.367%** from the idealized
Brush minimum. The scientific maintainer accepts that deviation as a
satisfactory **verification of the critical stress** for the specified
benchmark, recognizing that the shell finite-element and analytical
Donnell models need not coincide exactly.

The $m=3,\ n=9$ values identify the **theoretical minimizer**;
they are *not* an automatic identification of the numerical first
eigenmode. Several axial-compression buckling eigenvalues are closely
spaced. Another C02 archive, `C02-20261126T161313Z-6e70da`,
contains the same five numerical comparison values; it is not counted
as a second independent convergence series here.

The finite-element model uses balanced non-follower end line forces
through native `FORCE_ARETE` and one reference-node axial restraint
to remove rigid translation. See the [C02 model description](Shells/C02_Axial_Compression/README.md).

**State:** **Verified — critical value.** Accepted numerical/analytical
deviation: **−3.367%** (M05); observed M04-to-M05 change: **0.0091%**.
The identification of the corresponding numerical eigenmode and a
detailed prestress/reaction audit remain separate from this
critical-value acceptance.

## Evidence scope and traceability

C01/C02 numerical values and evaluated theoretical references above
come from the version-controlled [comparison index](registry/comparisons.csv).
The C03 M02 numbers below are transcribed from the supplied Code_Aster
LBA and Riks CSV tables (they are not entries in that C01/C02 index).
The full solver artifacts and manifests remain under the **local**
`archive/` directory, excluded from Git; a comparison row is not by
itself proof of solver termination or verification approval. Both
tables report nominal target mesh size, not measured maximum element
size. For reproducibility and detailed checks, use the associated run
IDs to locate the original archived `.mess`, `.med`, mesh and CSV files.

---

New cases should be included only with a precise independent reference
and an explicit description of their verification status. A documented
numerical agreement for one loading or support configuration does not
extend automatically to other mechanical formulations.


## C03 — Sabir–Lock–Wardle: nonlinear cylindrical roof

**References:** Sze, Liu and Lo (2004), §3.8, Fig. 9 and **Table 9d**
(6.35 mm thick isotropic roof); Wardle (2006), discussion of the
lower-load asymmetric branch. The quarter model constrains symmetry;
the full model permits nonsymmetric modes, and a first antisymmetric
LBA eigenmode is used as the initial imperfection.

### Geometry, material, and run-specific parameters

M02 uses $R=2.54$ m, $L=0.508$ m, half-angle
$\beta=0.1$ rad, $t=0.00635$ m,
$E=3102.75$ MN/m², $\nu=0.3$ and
$P_{\mathrm{ref}}=0.001$ MN. Native `COQUE_3D`/`QUAD9`
elements and the `GROT_GDEP` elastic Riks formulation are used.
The quarter model applies a quarter of the central force but reports
**equivalent full-roof** `P_MN`.

The supplied M02 trajectories were calculated with
`step_mode=AUTO`, `total_arc_length_m=0.025`,
`initial_arc_step_m=0.0005`, `min_arc_step_m=0.00001`,
`max_arc_step_m=0.001`, `max_steps=200`,
`arc_scale_factor=1`, and `eigenvalues.enabled=false`.
The supplied imperfect-model configuration selects positive LBA mode 1
and nominal amplitude $\delta_0/t=0.01$. The separate measured
`C03_Imperfection.json` metadata have not been reviewed here.
These values describe **the supplied runs**; a subsequent default
`parameters.json` may have a different `total_arc_length_m`.

### Full-model M02 linear buckling

The first positive mode was identified as **antisymmetric** in the
supplied LBA output. Its load factor is
$\mu_{1}=0.664596999245$ and
$P_{\mathrm{cr,LBA}}=0.000664596999245$ MN, using the reference
force 0.001 MN. The nine positive values returned by the LBA search
are:

| Positive mode | Load factor | Linear critical load (MN) |
| ---: | ---: | ---: |
| 1 | 0.664596999 | 0.000664597 |
| 2 | 1.213138302 | 0.001213138 |
| 3 | 1.977554687 | 0.001977555 |
| 4 | 2.277872481 | 0.002277872 |
| 5 | 2.784633258 | 0.002784633 |
| 6 | 2.894739817 | 0.002894740 |
| 7 | 3.175894540 | 0.003175895 |
| 8 | 3.847321924 | 0.003847322 |
| 9 | 3.920861397 | 0.003920861 |

These **linear bifurcation estimates** are not the nonlinear limit
loads of the Riks equilibrium paths.

### M02 GNIA-Riks: first local load maxima

The following points are the **first local maxima among the saved
converged states** (not interpolated peaks), with central displacement
$w_c$ positive in the load direction. Subsequent snap-back and load
recovery are visible in the supplied trajectories, so these are not
global maxima over the entire recorded path.

| Model | Step order | First local maximum (MN) | $w_c$ (m) | Published comparison (MN) | Relative difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| Quarter, perfect | 7 | 0.000579047247 | 0.012443495 | 0.000585900 (Sze) | **−1.170%** |
| Full, perfect | 7 | 0.000582366169 | 0.012830814 | 0.000585900 (Sze, symmetric response) | **−0.603%** |
| Full, imperfect, $\delta_0/t=0.01$ | 8 | 0.000508262465 | 0.010553414 | ≈0.000520 (Wardle, asymmetric branch) | **≈−2.257%** |

Sze et al., Table 9d, report $P/P_{\max}=0.1953$ with
$P_{\max}=0.003$ MN, giving **0.000585900 MN** at
$w_c=0.012892$ m. The quarter and full-perfect M02 central
displacements at their recorded maxima are respectively **−3.479%**
and **−0.475%** below this published displacement.

For the imperfect full model, the first local maximum is **12.725%**
below that of the perfect full model. This captures the qualitative
effect of asymmetric sensitivity. The cited ≈0.000520 MN refers to
the approximate maximum of the published **asymmetric solution**;
our imperfect-path limit must not be presented as the exact
bifurcation load of the perfect roof.

All three supplied M02 trajectories reach the prescribed nominal
arc parameter 0.025 m. The stored quarter and perfect-full histories
include steps 0–28; the imperfect-full history includes steps 0–31.
The recorded `arc_length_m` is a nominal Riks control parameter,
**not** the physical displacement of a specific point.

### M01–M02 nonlinear mesh refinement: first load maxima

The following M01 values were recovered from the **vector coordinates
of the supplied `M01_P_vs_wc.svg`**; they are approximate graphical
extractions rather than independently reviewed M01 trajectory CSV
records. The M02 values are from the supplied numerical CSV.
Relative changes use the M01 peak as denominator.

| Model | M01 first local peak (MN, SVG-derived) | M02 first local peak (MN, CSV) | Change M01 → M02 |
| --- | ---: | ---: | ---: |
| Quarter, perfect | ≈0.000579541 | 0.000579047 | **−0.0852%** |
| Full, perfect | ≈0.000583312 | 0.000582366 | **−0.1621%** |
| Full, imperfect, $\delta_0/t=0.01$ | ≈0.000508305 | 0.000508262 | **−0.0084%** |

The first local load peaks change by less than **0.17%** across these
two meshes for all three responses. Both M01 and M02 curves display
the first peak, descending branch and subsequent load recovery.
This is favorable **mesh-refinement evidence for the first peak
load**, not convergence of the complete nonlinear trajectory:
for the quarter-model peak, the central displacement changes from
approximately 0.013835 m (M01, SVG) to 0.012443 m (M02, CSV),
a change of approximately **−10.06%**. Exact M01 CSV values should
replace the SVG-derived approximations if incorporated into a
machine-readable comparison register.

**State: Benchmarked.** The M02 LBA and three nonlinear paths have
been compared with published results, and the M01–M02 **first peak
loads** show little variation. Tangent-stability eigenvalues and the
mesh dependence of the entire equilibrium paths remain outside the
present numerical comparison.
