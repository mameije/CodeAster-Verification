# -*- coding: utf-8 -*-
"""Curvas comparativas C03. Solo lee CSV existentes; no invoca Code_Aster.

Salida: results/plots/Mxx_P_vs_wc.svg y Mxx_P_vs_arc.svg.
Las magnitudes se mantienen en MN y m.
"""
import argparse
import csv
from pathlib import Path

ROOT=Path(__file__).resolve().parent
STUDIES=(("quarter/riks_perfect","Cuarto, simetrico"),
         ("full/riks_perfect","Completa, perfecta"),
         ("full/riks_imperfect","Completa, imperfecta"))


def read_curves(mesh_index):
    curves=[]
    for name,label in STUDIES:
        parts=name.split("/")
        file=ROOT/"results"/parts[0]/f"M{mesh_index:02d}"/parts[1]/"C03_Riks_trajectory.csv"
        if not file.is_file():
            continue
        with file.open(newline="",encoding="utf-8") as stream:
            data=list(csv.DictReader(stream))
        if not data:
            continue
        curves.append((label,[float(row["wc_m"]) for row in data],
                      [float(row["Arco_m"]) for row in data],
                      [float(row["P_MN"]) for row in data]))
    if not curves:
        raise FileNotFoundError("No se encontraron trayectorias CSV del mesh-index solicitado")
    return curves


def draw(curves,index):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib import font_manager
    font=Path("/usr/share/texmf/fonts/opentype/public/lm/lmroman10-regular.otf")
    if font.is_file():
        try:
            font_manager.fontManager.addfont(str(font))
        except (OSError,RuntimeError):
            pass
    plt.rcParams["font.family"]="serif"
    plt.rcParams["font.serif"]=["Latin Modern Roman","DejaVu Serif"]
    plt.rcParams["svg.fonttype"]="none"
    dest=ROOT/"results"/"plots"
    dest.mkdir(parents=True,exist_ok=True)
    for variable,xlabel,filename in (
            (1,"Desplazamiento central wc (m)","P_vs_wc.svg"),
            (2,"Recorrido nominal del arco s (m)","P_vs_arco.svg")):
        fig,ax=plt.subplots(figsize=(7.2,4.8))
        for label,w,arc,loads in curves:
            ax.plot((w if variable==1 else arc),loads,label=label)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Carga total equivalente P (MN)")
        ax.set_title(f"C03 | M{index:02d} | Sabir-Lock-Wardle")
        ax.grid(True)
        ax.legend()
        fig.tight_layout()
        target=dest/f"M{index:02d}_{filename}"
        fig.savefig(target)
        plt.close(fig)
        print(f"Grafico: {target}")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mesh-index",type=int,default=1)
    options=parser.parse_args()
    draw(read_curves(options.mesh_index),options.mesh_index)
