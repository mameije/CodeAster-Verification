# -*- coding: utf-8 -*-
"""Ejecutor autocontenido C03 (MN-m). Sin supervisores KC ni dependencias de Viento.

Ejemplos:
  python3 run.py --model full --stage all --mesh-index 1
  python3 run.py --model quarter --stage riks --mesh-index 1
  python3 run.py --model full --stage riks --imperfect --mesh-index 1
  python3 run.py --model full --stage lba --mesh-index 2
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
STAGES = ("lba", "imperfection", "riks")


def valid_number(x, name, *, allow_zero=False):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError(f"{name}: se requiere un numero")
    if not math.isfinite(x) or (x < 0 if allow_zero else x <= 0):
        raise ValueError(f"{name}: valor fuera de rango")
    return float(x)


def read_parameters():
    p = json.loads((ROOT/"parameters.json").read_text(encoding="utf-8"))
    if p["units"] != "MN-m (1 MN/m2 = 1 MPa)":
        raise ValueError("Convencion de unidades incompatible")
    g, m, r = p["geometry"], p["material"], p["riks"]
    for key in ("radius_m", "length_m", "half_angle_rad", "thickness_m"):
        valid_number(g[key], key)
    if g["half_angle_rad"] >= math.pi/2 or g["thickness_m"] >= g["radius_m"]:
        raise ValueError("Geometria de cubierta invalida")
    valid_number(m["E_MN_m2"],"E_MN_m2")
    if not -1 < m["nu"] < 0.5:
        raise ValueError("Coeficiente de Poisson invalido")
    valid_number(p["reference_force_MN"],"reference_force_MN")
    if type(p["lba_num_modes"]) is not int or not 1 <= p["lba_num_modes"] <= 12:
        raise ValueError("lba_num_modes: requiere 1..12")
    sizes = p["mesh_sizes_m"]
    if not sizes or len(sizes)!=len(set(sizes)):
        raise ValueError("Tamaños de malla vacios o repetidos")
    for size in sizes:
        valid_number(size,"mesh_sizes_m")
    imp = p["imperfection"]
    if type(imp["mode_positive"]) is not int or not 1<=imp["mode_positive"]<=p["lba_num_modes"]:
        raise ValueError("Modo modal fuera del numero solicitado")
    alpha = imp["amplitude_over_t"]
    if isinstance(alpha,bool) or not isinstance(alpha,(float,int)) or not math.isfinite(alpha) or alpha==0:
        raise ValueError("amplitude_over_t debe ser real no nulo")
    if r["step_mode"] not in ("AUTO","FIXED"):
        raise ValueError("step_mode requiere AUTO o FIXED")
    for key in ("arco_total_m","paso_inicial_m","paso_fijo_m",
                "paso_min_m","paso_max_m","coef_mult","resi_glob_rela"):
        valid_number(r[key],key)
    valid_number(r["aumento_pct"],"aumento_pct",allow_zero=True)
    if not r["paso_min_m"]<=r["paso_inicial_m"]<=r["paso_max_m"]<r["arco_total_m"]:
        raise ValueError("Pasos adaptativos: minimo <= inicial <= maximo < total")
    if r["paso_fijo_m"]>=r["arco_total_m"]:
        raise ValueError("paso_fijo_m debe ser menor que arco_total_m")
    for key in ("pasos_max","iter_rapida","iter_glob_maxi","subd_pas","subd_niveau"):
        if type(r[key]) is not int or r[key]<1:
            raise ValueError(f"{key} debe ser un entero positivo")
    if math.ceil(r["arco_total_m"]/r["paso_fijo_m"])>r["pasos_max"]:
        raise ValueError("pasos_max menor que numero de pasos fijos")
    pil = r["pilotage"]
    if pil["nodes"] != "all" or type(pil["include_rotations"]) is not bool:
        raise ValueError("Pilotaje: nodes=all e include_rotations booleano")
    # La longitud caracteristica se documenta para interpretar la norma.
    # LONG_ARC no admite un peso individual de rotaciones en NOM_CMP.
    lc = pil.get("characteristic_length_m")
    if lc is not None:
        valid_number(lc,"characteristic_length_m")
    spec = r["eigenvalues"]
    if type(spec["enabled"]) is not bool or type(spec["interval"]) is not int or spec["interval"]<1:
        raise ValueError("Configuracion de espectro invalida")
    if spec["rigi_geom"] not in ("NON","OUI") or type(spec["coef_dim_espace"]) is not int or spec["coef_dim_espace"]<2:
        raise ValueError("Parametros CRIT_STAB invalidos")
    for k in ("ncpus","mpi_nbcpu","memory_limit_MB","time_limit_s"):
        if type(p["resources"][k]) is not int or p["resources"][k]<1:
            raise ValueError(f"Recurso invalido: {k}")
    if p["resources"]["mpi_nbcpu"]!=1:
        raise ValueError("Primera version C03: mpi_nbcpu=1 para una salida reproducible")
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
        raise RuntimeError("No se modifica un directorio simbolico")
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
            raise ValueError("LBA solo disponible para modelo full")
        command="C03_LBA"
        if not (folder/"shell.mail").exists():
            raise RuntimeError("Sin malla de LBA")
    elif stage=="imperfection":
        if model!="full":
            raise ValueError("Imperfecciones solo para modelo full")
        command="C03_Imperfection"
        lba_folder=stage_folder(model,index,"lba")
        modes_csv=lba_folder/"C03_LBA_modes.csv"
        med=lba_folder/"C03_LBA.med"
        if not (med.is_file() and modes_csv.is_file()
                and (lba_folder/"shell.mail").is_file()):
            raise FileNotFoundError("Ejecutar primero LA/LBA de la misma malla")
        if checksum(mesh)!=checksum(lba_folder/"shell.mail"):
            raise ValueError("Malla perfecta incompatible con el LBA")
        provenance = json.loads((lba_folder/"case.json").read_text(encoding="utf-8"))
        for key in ("radius_m","length_m","half_angle_rad","thickness_m",
                    "E_MN_m2","nu","reference_force_MN"):
            if provenance[key] != case[key]:
                raise ValueError(f"LBA incompatible con parametro {key}")
        with modes_csv.open(newline="",encoding="utf-8") as stream:
            modes={int(row["positive_mode"]):row for row in csv.DictReader(stream)}
        chosen=int(p["imperfection"]["mode_positive"])
        if chosen not in modes:
            raise ValueError(f"Modo LBA {chosen} no disponible")
        case.update(positive_mode=chosen,
            lba_order=int(modes[chosen]["NUME_ORDRE"]),
            lba_med=os.path.relpath(med,folder).replace("\\","/"),
            amplitude_over_t=float(p["imperfection"]["amplitude_over_t"]))
    elif stage=="riks":
        command="C03_Riks"
        if imperfect:
            if model!="full":
                raise ValueError("Modelo quarter no admite imperfeccion asimetrica")
            source=stage_folder(model,index,"imperfection")
            meddata=source/"C03_Imperfection.json"
            source_mesh=source/"C03_Imperfect.mail"
            if not source_mesh.is_file() or not meddata.is_file():
                raise FileNotFoundError("Ejecutar primero la etapa imperfection")
            metadata=json.loads(meddata.read_text(encoding="utf-8"))
            if metadata["lba_positive_mode"] != p["imperfection"]["mode_positive"] or not math.isclose(
               metadata["alpha_signed"],p["imperfection"]["amplitude_over_t"],rel_tol=0,abs_tol=1e-12):
                raise ValueError("Imperfeccion existente incompatible con el JSON")
            previous=json.loads((source/"case.json").read_text(encoding="utf-8"))
            if previous["mesh_sha256"] != checksum(mesh):
                raise ValueError("La imperfeccion pertenece a otra malla")
            for key in ("radius_m","length_m","half_angle_rad","thickness_m",
                        "E_MN_m2","nu","reference_force_MN"):
                if previous[key]!=case[key]:
                    raise ValueError(f"Imperfeccion incompatible con {key}")
            shutil.copyfile(source_mesh,mesh)
            case["mesh_sha256"]=checksum(mesh)
            case["imperfection"]=metadata
    else:
        raise ValueError(f"Etapa desconocida: {stage}")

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
        raise FileNotFoundError(f"No se encuentra {solver}; activar aster-mpi")
    log=folder/(command+".log")
    with log.open("w",encoding="utf-8") as stream:
        result=subprocess.run([program,command+".export"],cwd=folder,
            stdout=stream,stderr=subprocess.STDOUT,check=False)
    if result.returncode:
        raise RuntimeError(f"{command}: error {result.returncode}; revisar {log}")
    needed={
      "C03_LBA":"C03_LBA_modes.csv",
      "C03_Imperfection":"C03_Imperfect.mail",
      "C03_Riks":"C03_Riks_trajectory.csv"
    }[command]
    if not (folder/needed).is_file():
        raise RuntimeError(f"Termino sin producir {needed}; revisar {log}")
    print(f"FINALIZADO: {folder}")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model",choices=("full","quarter"),default="full")
    parser.add_argument("--mesh-index",type=int,default=1)
    parser.add_argument("--stage",choices=("lba","imperfection","riks","all"),
                        default="all")
    parser.add_argument("--imperfect",action="store_true",
                        help="Solo con stage=riks: usar la imperfeccion existente")
    parser.add_argument("--prepare-only",action="store_true")
    parser.add_argument("--aster",default="run_aster")
    args=parser.parse_args()
    p=read_parameters()
    if not 1<=args.mesh_index<=len(p["mesh_sizes_m"]):
        parser.error("mesh-index fuera de rango")
    if args.imperfect and (args.stage!="riks" or args.model!="full"):
        parser.error("--imperfect exige --stage riks y --model full")
    if args.stage=="all" and args.prepare_only:
        parser.error("--prepare-only no se combina con --stage all")
    if args.model=="quarter" and args.stage in ("lba","imperfection"):
        parser.error("quarter solo requiere Riks")
    if not args.prepare_only:
        if not (shutil.which(args.aster) or Path(args.aster).is_file()):
            parser.error("Falta run_aster: activar entorno aster-mpi")
    if args.stage=="all":
        plan = (("lba",False),("imperfection",False),
                ("riks",False),("riks",True)) if args.model=="full" else (("riks",False),)
    else:
        plan=((args.stage,args.imperfect),)
    for stage,imperfect in plan:
        folder,command=prepare(p,args.model,args.mesh_index,stage,imperfect)
        print(f"PREPARADO: {folder} | {command}",flush=True)
        if not args.prepare_only:
            execute(folder,command,args.aster)


if __name__=="__main__":
    main()
