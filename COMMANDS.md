# Common command-line interface for shell benchmarks

Run the following commands from the corresponding case directory:
`Shells/C01_Radial_Pressure`, `Shells/C02_Axial_Compression`, or
`Shells/C03_Sabir_Lock_Wardle`.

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
In C03, `--mesh-index` selects the figure's mesh and the script overlays
all available quarter/full perfect/imperfect trajectories for that mesh.

**Existing cleanup semantics are retained:** a C01/C02 LA/LBA run clears their
case-wide `results/` folder before preparing results. Thus, running one new
mesh in C01/C02 removes earlier mesh outputs from that local results folder;
regenerate existing plots **before** running a new solver case if the
comparison data matter. C03 replaces only the selected stage directory.
This is intentionally unchanged in the command-interface-only update.

## Modifiers

| Option | Scope | Meaning |
| --- | --- | --- |
| `--mesh-index N` | C01, C02, C03 | 1-based index into `mesh_sizes_m` |
| `--prepare-only` | C01, C02, C03 | Prepare solver input but do not solve; only solver stages |
| `--aster CMD` | C01, C02, C03 | Solver command (default: `run_aster`) |
| `--convergence` | C01, C02 | Run all configured meshes (LA/LBA), instead of one index |
| `--model full|quarter` | C03 only | Choose full or quarter roof for eligible solver stages |
| `--imperfect` | C03 Riks only | Use the previously prepared imperfect full-roof mesh |

C03-only stages:

```bash
python3 run.py --stage imperfection --mesh-index 2
python3 run.py --stage riks --model quarter --mesh-index 2
python3 run.py --stage riks --model full --mesh-index 2
python3 run.py --stage riks --model full --imperfect --mesh-index 2
```

C03's `--stage all` requires a solver; it cannot be combined with
`--prepare-only` because later stages consume outputs from earlier stages.
For the quarter model, `--stage all` runs the quarter perfect Riks only.

## Backward compatibility

- C01/C02: `python3 run.py --mesh-index N`, `--convergence` and
  `--plots-only` retain their existing behavior.
- C03: `python3 plot_results.py --mesh-index N` remains available.
- No `.comm`, JSON input, mesh generator, scientific formula, load,
  support condition, or solver numerical option is changed by this update.

Case-definition PDF/TikZ diagrams will be added separately after their
mechanical drawings have been reviewed. The intended future common stage is
`--stage case-figure`; it is **not yet available**.
