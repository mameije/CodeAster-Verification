# -*- coding: utf-8 -*-
"""C03 comparison plots. Reads existing CSV files; never runs Code_Aster.

Output: results/plots/Mxx_P_vs_wc.svg and Mxx_P_vs_arc.svg.
Force and displacement are expressed in MN and m.
"""
import argparse
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
FONT_INCREASE_PT=2
POINT_SIZE_PT=4
STUDIES=(("quarter/riks_perfect","Quarter, symmetric"),
         ("full/riks_perfect","Full, perfect"),
         ("full/riks_imperfect","Full, imperfect"))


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
                      [float(row["arc_length_m"]) for row in data],
                      [float(row["P_MN"]) for row in data]))
    if not curves:
        raise FileNotFoundError("No trajectory CSV files found for the selected mesh index")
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
    # Increase every displayed text size by 2 pt relative to Matplotlib defaults.
    font_keys=("font.size","axes.titlesize","axes.labelsize",
               "xtick.labelsize","ytick.labelsize","legend.fontsize")
    plt.rcParams.update({key:font_manager.FontProperties(
        size=plt.rcParamsDefault[key]).get_size_in_points()+FONT_INCREASE_PT
        for key in font_keys})
    dest=ROOT/"results"/"plots"
    dest.mkdir(parents=True,exist_ok=True)
    for variable,xlabel,filename in (
            (1,"Central displacement wc (m)","P_vs_wc.svg"),
            (2,"Nominal arc-length parameter s (m)","P_vs_arc.svg")):
        fig,ax=plt.subplots(figsize=(7.2,4.8))
        for label,w,arc,loads in curves:
            ax.plot((w if variable==1 else arc),loads,label=label,
                    marker="o",markersize=POINT_SIZE_PT)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Equivalent full-roof force P (MN)")
        ax.set_title(f"C03 | M{index:02d} | Sabir-Lock-Wardle")
        ax.grid(True)
        ax.legend()
        fig.tight_layout()
        target=dest/f"M{index:02d}_{filename}"
        fig.savefig(target)
        plt.close(fig)
        print(f"Plot: {target}")


def draw_selected(indices, explicit=False):
    """Draw every available requested mesh; an explicit missing mesh is an error."""
    created=0
    for index in indices:
        try:
            curves=read_curves(index)
        except FileNotFoundError:
            if explicit:
                raise
            print(f"SKIPPED: M{index:02d} has no trajectory CSVs",flush=True)
            continue
        draw(curves,index)
        created+=1
    if not created:
        raise FileNotFoundError("No trajectory CSVs found for any configured mesh")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mesh-index",type=int,default=None,
                        help="One mesh index; omitted means all configured meshes")
    options=parser.parse_args()
    sizes=json.loads((ROOT/"parameters.json").read_text(encoding="utf-8"))["mesh_sizes_m"]
    indices=(list(range(1,len(sizes)+1)) if options.mesh_index is None
             else [options.mesh_index])
    if not indices or any(not 1<=index<=len(sizes) for index in indices):
        parser.error("mesh-index is out of range")
    draw_selected(indices,explicit=options.mesh_index is not None)
