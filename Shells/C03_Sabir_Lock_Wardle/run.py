# -*- coding: utf-8 -*-
"""Self-contained C03 runner (MN-m-s). No KC supervisors or Viento dependencies.

Examples:
  python3 run.py --stage lba                   # All configured meshes
  python3 run.py --stage lba --mesh-index 2    # Only M02
  python3 run.py --stage figures --mesh-index 2
  python3 run.py --model quarter --stage riks --mesh-index 1
  python3 run.py --model full --stage riks --imperfect --mesh-index 1
  python3 run.py --model full --stage all --mesh-index 1
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
from pathlib import Path
from generate_mesh import generate_mesh

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
STAGES = ("lba", "imperfection", "riks", "figures")


def valid_number(x, name, *, allow_zero=False):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError(f"{name}: a numeric value is required")
    if not math.isfinite(x) or (x < 0 if allow_zero else x <= 0):
        raise ValueError(f"{name}: value is outside the valid range")
    return float(x)


def read_parameters():
    p = json.loads((ROOT/"parameters.json").read_text(encoding="utf-8"))
    if p["units"] != "MN-m-s":
        raise ValueError("Unsupported units convention")
    g, m, r = p["geometry"], p["material"], p["riks"]
    for key in ("radius_m", "length_m", "half_angle_rad", "thickness_m"):
        valid_number(g[key], key)
    if g["half_angle_rad"] >= math.pi/2 or g["thickness_m"] >= g["radius_m"]:
        raise ValueError("Invalid roof geometry")
    valid_number(m["E_MN_m2"],"E_MN_m2")
    if not -1 < m["nu"] < 0.5:
        raise ValueError("Invalid Poisson ratio")
    valid_number(p["reference_force_MN"],"reference_force_MN")
    if type(p["lba_num_modes"]) is not int or not 1 <= p["lba_num_modes"] <= 12:
        raise ValueError("lba_num_modes must be between 1 and 12")
    sizes = p["mesh_sizes_m"]
    if not sizes or len(sizes)!=len(set(sizes)):
        raise ValueError("Mesh sizes must be nonempty and distinct")
    for size in sizes:
        valid_number(size,"mesh_sizes_m")
    imp = p["imperfection"]
    if type(imp["mode_positive"]) is not int or not 1<=imp["mode_positive"]<=p["lba_num_modes"]:
        raise ValueError("The selected mode exceeds the requested LBA mode count")
    alpha = imp["amplitude_over_t"]
    if isinstance(alpha,bool) or not isinstance(alpha,(float,int)) or not math.isfinite(alpha) or alpha==0:
        raise ValueError("amplitude_over_t must be a finite, nonzero real number")
    if r["step_mode"] not in ("AUTO","FIXED"):
        raise ValueError("step_mode must be AUTO or FIXED")
    for key in ("total_arc_length_m","initial_arc_step_m","fixed_arc_step_m",
                "min_arc_step_m","max_arc_step_m","arc_scale_factor","relative_residual_tolerance"):
        valid_number(r[key],key)
    valid_number(r["step_increase_percent"],"step_increase_percent",allow_zero=True)
    if not r["min_arc_step_m"]<=r["initial_arc_step_m"]<=r["max_arc_step_m"]<r["total_arc_length_m"]:
        raise ValueError("Adaptive stepping requires min <= initial <= max < total")
    if r["fixed_arc_step_m"]>=r["total_arc_length_m"]:
        raise ValueError("fixed_arc_step_m must be smaller than total_arc_length_m")
    for key in ("max_steps","fast_newton_iterations","max_newton_iterations","failure_subdivision_count","failure_subdivision_levels"):
        if type(r[key]) is not int or r[key]<1:
            raise ValueError(f"{key} must be a positive integer")
    if math.ceil(r["total_arc_length_m"]/r["fixed_arc_step_m"])>r["max_steps"]:
        raise ValueError("max_steps is smaller than the number of fixed steps")
    pil = r["arc_length_control"]
    if pil["nodes"] != "all" or type(pil["include_rotations"]) is not bool:
        raise ValueError("Arc-length control requires nodes='all' and a boolean include_rotations")
    # The characteristic length documents the rotational normalization scale.
    # Native LONG_ARC NOM_CMP does not support component-specific weights.
    lc = pil.get("characteristic_length_m")
    if lc is not None:
        valid_number(lc,"characteristic_length_m")
    spec = r["eigenvalues"]
    if type(spec["enabled"]) is not bool or type(spec["interval"]) is not int or spec["interval"]<1:
        raise ValueError("Invalid eigenvalue spectrum configuration")
    if type(spec["geometric_stiffness"]) is not bool or type(spec["subspace_coefficient"]) is not int or spec["subspace_coefficient"]<2:
        raise ValueError("Invalid CRIT_STAB parameters")
    pivots = r.get("pivot_diagnostics", False)
    if type(pivots) is not bool:
        raise ValueError("pivot_diagnostics must be a boolean")
    if pivots and spec["enabled"]:
        raise ValueError("Disable CRIT_STAB when diagnosing Newton pivots")
    for k in ("ncpus","mpi_nbcpu","memory_limit_MB","time_limit_s"):
        if type(p["resources"][k]) is not int or p["resources"][k]<1:
            raise ValueError(f"Invalid resource: {k}")
    return p


def expected_mesh(p, model, index, path):
    return generate_mesh(path, p["geometry"],p["mesh_sizes_m"][index-1],model)


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def base_case(p, model, index):
    return {
      "id":f"C03_{model}_M{index:02d}",
      "model":model,
      **p["geometry"], **p["material"],
      "reference_force_MN":p["reference_force_MN"],
      "lba_num_modes":p["lba_num_modes"],
      "riks":p["riks"]
    }


def stage_folder(model,index,stage):
    return RESULTS/model/f"M{index:02d}"/stage


def prepare(p,model,index,stage,imperfect):
    stage_name = "riks_imperfect" if stage=="riks" and imperfect else (
                 "riks_perfect" if stage=="riks" else stage)
    folder=stage_folder(model,index,stage_name)
    if folder.is_symlink():
        raise RuntimeError("Refusing to modify a symbolic-link directory")
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True,exist_ok=True)
    case = base_case(p,model,index)
    mesh = folder/"shell.mail"
    stats=expected_mesh(p,model,index,mesh)
    case["mesh_statistics"] = stats
    case["mesh_sha256"] = checksum(mesh)

    if stage=="lba":
        if model!="full":
            raise ValueError("LBA is available for the full model only")
        command="C03_LBA"
        if not (folder/"shell.mail").exists():
            raise RuntimeError("Missing LBA mesh")
    elif stage=="imperfection":
        if model!="full":
            raise ValueError("Imperfections are available for the full model only")
        command="C03_Imperfection"
        lba_folder=stage_folder(model,index,"lba")
        modes_csv=lba_folder/"C03_LBA_modes.csv"
        med=lba_folder/"C03_LBA.med"
        if not (med.is_file() and modes_csv.is_file()
                and (lba_folder/"shell.mail").is_file()):
            raise FileNotFoundError(
                f"M{index:02d}: missing LBA results; run "
                f"python3 run.py --stage lba --model full --mesh-index {index}")
        if checksum(mesh)!=checksum(lba_folder/"shell.mail"):
            raise ValueError("The perfect mesh is incompatible with LBA")
        provenance = json.loads((lba_folder/"case.json").read_text(encoding="utf-8"))
        for key in ("radius_m","length_m","half_angle_rad","thickness_m",
                    "E_MN_m2","nu","reference_force_MN"):
            if provenance[key] != case[key]:
                raise ValueError(f"LBA is incompatible with parameter {key}")
        with modes_csv.open(newline="",encoding="utf-8") as stream:
            modes={int(row["positive_mode"]):row for row in csv.DictReader(stream)}
        chosen=int(p["imperfection"]["mode_positive"])
        if chosen not in modes:
            raise ValueError(f"LBA mode {chosen} not available")
        case.update(positive_mode=chosen,
            lba_order=int(modes[chosen]["mode_order"]),
            lba_med=os.path.relpath(med,folder).replace("\\","/"),
            amplitude_over_t=float(p["imperfection"]["amplitude_over_t"]))
    elif stage=="riks":
        command="C03_Riks"
        if imperfect:
            if model!="full":
                raise ValueError("The quarter model cannot represent an asymmetric imperfection")
            source=stage_folder(model,index,"imperfection")
            meddata=source/"C03_Imperfection.json"
            source_mesh=source/"C03_Imperfect.mail"
            if not source_mesh.is_file() or not meddata.is_file():
                raise FileNotFoundError(
                    f"M{index:02d}: missing imperfect geometry; run "
                    f"python3 run.py --stage imperfection --model full "
                    f"--mesh-index {index} (requires the preceding LBA)")
            metadata=json.loads(meddata.read_text(encoding="utf-8"))
            if metadata["lba_positive_mode"] != p["imperfection"]["mode_positive"] or not math.isclose(
               metadata["alpha_signed"],p["imperfection"]["amplitude_over_t"],rel_tol=0,abs_tol=1e-12):
                raise ValueError("Existing imperfection is incompatible with the JSON")
            previous=json.loads((source/"case.json").read_text(encoding="utf-8"))
            if previous["mesh_sha256"] != checksum(mesh):
                raise ValueError("The imperfection belongs to a different mesh")
            for key in ("radius_m","length_m","half_angle_rad","thickness_m",
                        "E_MN_m2","nu","reference_force_MN"):
                if previous[key]!=case[key]:
                    raise ValueError(f"Imperfection is incompatible with {key}")
            shutil.copyfile(source_mesh,mesh)
            case["mesh_sha256"]=checksum(mesh)
            case["imperfection"]=metadata
    else:
        raise ValueError(f"Unknown stage: {stage}")

    (folder/"case.json").write_text(
        json.dumps(case,indent=2,ensure_ascii=False),encoding="utf-8")
    for name in (command+".comm","write_results.py"):
        shutil.copyfile(ROOT/name,folder/name)
    resources=p["resources"]
    export = (
      f"P time_limit {resources['time_limit_s']}\n"
      f"P memory_limit {resources['memory_limit_MB']}\n"
      f"P ncpus {resources['ncpus']}\n"
      f"P mpi_nbcpu {resources['mpi_nbcpu']}\n"
      f"F comm {command}.comm D 1\n"
      f"F mess {command}.mess R 6\n"
    )
    if stage=="lba":
        export += "F rmed C03_LA.med R 80\nF rmed C03_LBA.med R 81\n"
    elif stage=="riks":
        export += "F rmed C03_Riks.med R 80\n"
    (folder/(command+".export")).write_text(export,encoding="utf-8")
    return folder,command


def execute(folder,command,solver):
    program=shutil.which(solver) or (solver if Path(solver).is_file() else None)
    if program is None:
        raise FileNotFoundError(f"Cannot find {solver}; activate aster-mpi")
    log=folder/(command+".log")
    with log.open("w",encoding="utf-8") as stream:
        result=subprocess.run([program,command+".export"],cwd=folder,
            stdout=stream,stderr=subprocess.STDOUT,check=False)
    if result.returncode:
        raise RuntimeError(f"{command}: error {result.returncode}; inspect {log}")
    needed={
      "C03_LBA":"C03_LBA_modes.csv",
      "C03_Imperfection":"C03_Imperfect.mail",
      "C03_Riks":"C03_Riks_trajectory.csv"
    }[command]
    if not (folder/needed).is_file():
        raise RuntimeError(f"Run finished without producing {needed}; inspect {log}")
    if command=="C03_Riks":
        case = json.loads((folder/"case.json").read_text(encoding="utf-8"))
        if case["riks"].get("pivot_diagnostics", False):
            from pivot_diagnostics import add_pivot_columns
            add_pivot_columns(folder)
    print(f"FINISHED: {folder}")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model",choices=("full","quarter"),default="full")
    parser.add_argument("--mesh-index",type=int,default=None,
                        help="One mesh index; omitted means all configured meshes")
    parser.add_argument("--stage",choices=("lba","imperfection","riks","figures","all"),
                        default="all")
    parser.add_argument("--imperfect",action="store_true",
                        help="Only with stage=riks: use the existing imperfection")
    parser.add_argument("--prepare-only",action="store_true")
    parser.add_argument("--aster",default="run_aster")
    args=parser.parse_args()
    # Mesh selection is common to every stage: an omitted index means all.
    mesh_sizes=json.loads((ROOT/"parameters.json").read_text(encoding="utf-8"))["mesh_sizes_m"]
    indices=(list(range(1,len(mesh_sizes)+1)) if args.mesh_index is None
             else [args.mesh_index])
    if not indices or any(not 1<=index<=len(mesh_sizes) for index in indices):
        parser.error("mesh-index is out of range")
    # Figures are pure postprocessing; missing meshes are skipped only
    # when plotting all configured meshes, not when explicitly requested.
    if args.stage=="figures":
        if args.prepare_only or args.imperfect:
            parser.error("--stage figures cannot use --prepare-only or --imperfect")
        from plot_results import draw_selected
        draw_selected(indices,explicit=args.mesh_index is not None)
        return
    p=read_parameters()
    if args.imperfect and (args.stage!="riks" or args.model!="full"):
        parser.error("--imperfect requires --stage riks --model full")
    if args.stage=="all" and args.prepare_only:
        parser.error("--prepare-only cannot be combined with --stage all")
    if args.model=="quarter" and args.stage in ("lba","imperfection"):
        parser.error("The quarter model supports Riks only")
    if not args.prepare_only:
        if not (shutil.which(args.aster) or Path(args.aster).is_file()):
            parser.error("run_aster is unavailable; activate the aster-mpi environment")
    if args.stage=="all":
        plan = (("lba",False),("imperfection",False),
                ("riks",False),("riks",True)) if args.model=="full" else (("riks",False),)
    else:
        plan=((args.stage,args.imperfect),)
    for index in indices:
        for stage,imperfect in plan:
            folder,command=prepare(p,args.model,index,stage,imperfect)
            print(f"PREPARED: {folder} | {command}",flush=True)
            if not args.prepare_only:
                execute(folder,command,args.aster)


if __name__=="__main__":
    main()
