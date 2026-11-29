# Common command-line interface for shell benchmarks

Run the following commands from the corresponding case directory:
`Shells/C01_Radial_Pressure`, `Shells/C02_Axial_Compression`, or
`Shells/C03_Sabir_Lock_Wardle`.

## Default mesh selection

**For every stage, omitting `--mesh-index` selects every mesh listed in
`parameters.json`.** Passing `--mesh-index N` selects only MN.
In C01/C02, the legacy `--convergence` switch is still accepted, but
is no longer needed to request all meshes.

Examples (from each case directory):

```bash
python3 run.py --stage lba                    # All configured meshes
python3 run.py --stage lba --mesh-index 2     # Only M02
python3 run.py --stage figures                # Plots for available data
```

## Common stages

| Command | C01: radial pressure | C02: axial compression | C03: hinged roof |
| --- | --- | --- | --- |
| `python3 run.py --stage lba --mesh-index 1` | LA + LBA | LA + LBA | Full-roof LA + LBA |
| `python3 run.py --stage figures --mesh-index 1` | Convergence SVGs from existing CSV | Convergence SVGs from existing CSV | Existing load-displacement and load-arc SVGs for M01 |
| `python3 run.py --stage lba --mesh-index 1 --prepare-only` | Prepare LA/LBA input | Prepare LA/LBA input | Prepare LA/LBA input |
| `python3 run.py --stage all --mesh-index 1` | LA/LBA + usual postprocessing | LA/LBA + usual postprocessing | Full-roof LBA, imperfection, perfect Riks, imperfect Riks |

`--stage figures` never invokes Code_Aster and does not remove numerical
results. C01/C02 convergence plots require at least two completed meshes and
necessarily use **all** points in `results/convergence.csv`; `--mesh-index`
is accepted for interface consistency but does not filter these curves.
In C03, omitting `--mesh-index` regenerates the two SVG plots for each
configured mesh that already has trajectories (skipping meshes without CSVs).
When `--mesh-index N` is supplied, C03 plots only MN and reports an error
if it has no available trajectories. Every plot overlays the available
quarter/full perfect/imperfect trajectories for its selected mesh.

**Existing cleanup semantics are retained:** a C01/C02 LA/LBA run clears their
case-wide `results/` folder before preparing results. Thus, running one new
mesh in C01/C02 removes earlier mesh outputs from that local results folder;
regenerate existing plots **before** running a new solver case if the
comparison data matter. C03 replaces only the selected stage directory.
This is intentionally unchanged in the command-interface-only update.

## Modifiers

| Option | Scope | Meaning |
| --- | --- | --- |
| `--mesh-index N` | C01, C02, C03 | Select one 1-based index in `mesh_sizes_m`; omitted means all |
| `--prepare-only` | C01, C02, C03 | Prepare solver input but do not solve; only solver stages |
| `--aster CMD` | C01, C02, C03 | Solver command (default: `run_aster`) |
| `--convergence` | C01, C02 | Legacy synonym for all meshes in LA/LBA |
| `--model full|quarter` | C03 only | Choose full or quarter roof for eligible solver stages |
| `--imperfect` | C03 Riks only | Use the previously prepared imperfect full-roof mesh |

C03-only stages (the examples select M02; omit `--mesh-index` to run
the stage on **all** configured meshes):


```bash
python3 run.py --stage imperfection --mesh-index 2
python3 run.py --stage riks --model quarter --mesh-index 2
python3 run.py --stage riks --model full --mesh-index 2
python3 run.py --stage riks --model full --imperfect --mesh-index 2
```

**C03 prerequisites:** each full-roof imperfection run requires completed
LBA results for **that same mesh**. Each `--stage riks --model full --imperfect`
run requires the previously generated imperfect mesh from `--stage imperfection`
for the same mesh and matching JSON configuration. These individual stages
do **not** create missing prerequisites automatically; they stop with a
helpful error. To calculate every dependency in order, use
`python3 run.py --model full --stage all` (or add `--mesh-index N`).

C03's `--stage all` requires a solver; it cannot be combined with
`--prepare-only` because later stages consume outputs from earlier stages.
For the quarter model, `--stage all` runs the quarter perfect Riks only.

## Backward compatibility

- C01/C02: `python3 run.py --mesh-index N`, `--convergence` and
  `--plots-only` remain supported. Invoking the runner without a mesh index
  now means **all meshes**, rather than implicitly choosing M01.
- C03: `python3 plot_results.py` also plots all available configured meshes
  by default; `--mesh-index N` restricts it to MN.
- No `.comm`, JSON input, mesh generator, scientific formula, load,
  support condition, or solver numerical option is changed by this update.

Case-definition PDF/TikZ diagrams will be added separately after their
mechanical drawings have been reviewed. The intended future common stage is
`--stage case-figure`; it is **not yet available**.
