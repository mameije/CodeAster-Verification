# CodeAster-Verification

**Reproducible structural-stability benchmarks with Code_Aster**

**Canonical mechanical units:** MN–m–s. All force, length, stress, pressure, and time values in current sources, figures, CSVs and reviewed comparison reports use this convention.

**Scientific lead and maintainer:** Mariano P. Ameijeiras  
**Code and documentation development:** Mariano P. Ameijeiras, with assistance from ChatGPT (OpenAI).  
**Institution:** Universidad Nacional de Córdoba, Argentina.

CodeAster-Verification is a collection of **self-contained numerical benchmarks**
for the study and verification of structural stability using
[Code_Aster](https://code-aster.org/). Its purpose is to make mechanical
assumptions, finite-element models, independent reference solutions,
numerical evidence and limitations **explicit and reproducible**.

The project is intended for researchers, instructors and graduate students.
It contains two **linear analysis / linear buckling analysis (LA/LBA)**
benchmarks for complete circular cylinders and a **geometrically nonlinear
shell benchmark** (C03, Sabir–Lock–Wardle) with quarter/full and
perfect/imperfect equilibrium paths. Columns and plates are reserved
for future cases.

## Available benchmarks

The three cases use native Code_Aster `COQUE_3D` shell modeling with
`QUAD9` elements. C01/C02 results are from the **finest mesh M05** in
five-mesh refinement studies. C03 results are **M02**, with the first
local maximum of each available converged GNIA-Riks trajectory.

| Case / quantity | Code_Aster | Independent reference | Difference | Review status |
| --- | ---: | ---: | ---: | --- |
| [C01 — Radial pressure, M05](Shells/C01_Radial_Pressure/README.md), critical pressure (MN/m²) | 0.729098 | 0.730641 (Brush and Almroth, Eq. 5.44) | **−0.211%** | **Verified — critical value** |
| [C02 — Axial compression, M05](Shells/C02_Axial_Compression/README.md), critical stress (MN/m²) | 403.303 | 417.354 (Brush and Almroth, Eq. 5.50) | **−3.367%** | **Verified — critical value** |
| [C03 — Quarter perfect, M02](Shells/C03_Sabir_Lock_Wardle/README.md), first load maximum (MN) | 0.000579047 | 0.000585900 (Sze et al., Table 9d) | **−1.170%** | **Benchmarked** |
| [C03 — Full perfect, M02](Shells/C03_Sabir_Lock_Wardle/README.md), first load maximum (MN) | 0.000582366 | 0.000585900 (Sze et al., symmetric path) | **−0.603%** | **Benchmarked** |
| [C03 — Full imperfect, M02](Shells/C03_Sabir_Lock_Wardle/README.md), first load maximum (MN) | 0.000508262 | ≈0.000520 (Wardle, asymmetric branch) | **≈−2.257%** | **Benchmarked** |

**Acceptance and scope.** The scientific maintainer accepts the
reported deviations for C01/C02 as satisfactory numerical verification
of the **critical values for the specified benchmark geometries,
materials, loads and restraints**. Successive M04/M05 critical values
differ by approximately 0.0075% (C01) and 0.0091% (C02).
This acceptance does not assert equality of numerical/theoretical
buckling modes, nor general certification of Code_Aster.

For C03, Sze et al. (2004), §3.8, Table 9d report 0.000585900 MN at
central displacement 0.012892 m for the isotropic 0.00635 m roof.
The full-perfect value is compared against the same **symmetric**
reference. The ≈0.000520 MN Wardle value characterizes the asymmetric
branch only approximately; a maximum of an **imperfect** model is not
identical to the bifurcation load of a **perfect** model.
C03's full-model M02 first LBA mode is reported as antisymmetric with
linear critical load 0.000664597 MN, distinct from GNIA-Riks limits.
The supplied M01/M02 load–central-displacement SVGs additionally show
**first local peak-load changes below 0.17%** across the two meshes:
−0.0852% (quarter perfect), −0.1621% (full perfect), and −0.0084%
(full imperfect). M01 values are approximate vector-SVG extractions;
the complete nonlinear displacement trajectories are not asserted to
have converged.

See [VERIFICATION_CASES.md](VERIFICATION_CASES.md) for the complete
C01/C02 five-mesh tables, C03 M02 trajectory peaks and LBA data,
run-specific parameters, reference definitions and the precise scope
of acceptance. C01/C02 numerical/theoretical comparisons and reviewed
run IDs are recorded in [registry/comparisons.csv](registry/comparisons.csv).
The supplied C03 M02 numerical evidence is documented in the register
but has not been added to that LA/LBA-only comparison CSV.

## Getting started

**Reference environment:** Code_Aster 18.1.8, Ubuntu 22.04.5 LTS
(WSL 2), Python 3.11.17, with Code_Aster available through a
Micromamba environment named `aster-mpi`.

For installation and environment checks, follow
[INSTALLATION.md](INSTALLATION.md). Other environments may work, but
have not been established as equivalent by this project.

Once the repository is publicly accessible, download it as a ZIP
from GitHub or clone it:

```bash
git clone https://github.com/mameije/CodeAster-Verification.git
cd CodeAster-Verification
```

With a compatible Code_Aster environment already installed, an
example run is:

```bash
micromamba activate aster-mpi
cd Shells/C01_Radial_Pressure
python3 run.py --stage lba
```

For axial compression, start from the repository root and use
`cd Shells/C02_Axial_Compression` instead. Each benchmark's README
describes its loads, restraints, configuration and execution options.

**Important:** C01/C02 replace their local `results/` when preparing or
running an analysis. C03 replaces only the requested **stage folder**,
leaving its other results intact. The C01/C02 `--plots-only` option
regenerates figures without invoking the solver.

## Repository structure

| Location | Content |
| --- | --- |
| [Shells/](Shells/README.md) | C01, C02 and prepared C03 shell benchmarks |
| [Columns/](Columns/README.md) | Reserved for future column stability benchmarks |
| [Plates/](Plates/README.md) | Reserved for future plate stability benchmarks |
| [VERIFICATION_CASES.md](VERIFICATION_CASES.md) | Scientific references, five-mesh comparisons, evidence and review status |
| [INSTALLATION.md](INSTALLATION.md) | Installation and reference software environment |
| [registry/](registry/README.md) | Separate administrative registry, comparison tools and local run archiving |

Each implemented case retains the native Code_Aster `.comm` input
and its `parameters.json` configuration together with small Python
scripts for mesh generation, execution and output organization.
Scientific calculations use **native Code_Aster commands**; the
administrative registry does not replace the finite-element solver.

Mechanical boundary conditions and loading assumptions follow each
reference problem and are documented within the corresponding case.

## Results and reproducibility

The repository tracks **source files, scientific documentation and
the compact comparison index**. Full solver outputs, meshes,
`.med` files and archived run snapshots are generated locally and
are **not included** in GitHub. To inspect the complete numerical
output, run the cases locally. The
[verification register](VERIFICATION_CASES.md) identifies the
reference equations, individual refinement meshes and archived run IDs.

The current analytical references are from W. O. Brush and B. O.
Almroth, *Buckling of Bars, Plates, and Shells* (1975), Chapter 5.
The referenced book and third-party software are **not distributed**
as part of this repository.

## License and project stewardship

The original project code and documentation are offered under the
[MIT License](LICENSE). You may download, run, adapt and redistribute
your own copies under its terms, including retaining the required
copyright and permission notices. Code_Aster and other third-party
dependencies retain their own licenses.

The **official repository is curated by its maintainer**. External
change proposals are not being solicited at this stage; users are
welcome to maintain independent forks. Permission to modify a copy
does **not** grant write access to the official repository.

**Scientific use:** these are research and teaching benchmarks,
provided without a warranty of accuracy or fitness for a particular
engineering design. Users must independently assess model
assumptions, numerical convergence and applicable design standards.

**Documentation updated:** 29 November 2026.
