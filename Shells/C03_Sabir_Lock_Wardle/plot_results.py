# -*- coding: utf-8 -*-
"""C03 normalized equilibrium and tangent-inertia plots from existing CSVs.

No solver is invoked. The full perfect LBA of each mesh supplies the
common load reference for all three studies. CSV rows retain their
original continuation order (including snap-back and negative loads).
"""
import argparse
import csv
import json
import math
from pathlib import Path

# ---------------------------------------------------------------------
# Plot settings: edit these constants to customize the figures.
# Marker sizes and line widths are in points; figure sizes are in inches.
# ---------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
FONT_INCREASE_PT = 2
FONT_FAMILY = "Latin Modern Roman"  # Upright prose, labels and tick numbers.
MATH_FONTSET = "cm"  # Computer Modern math, matching Latin Modern typography.
CAPTION_FONT_SIZE_PT = 10
SVG_FONT_TYPE = "path"  # Vector glyphs prevent font substitution in SVG viewers.
POINT_SIZE_PT = 2.0
LINE_WIDTH_PT = 1.5
TRANSITION_POINT_SIZE_PT = 4.0
TRANSITION_LINE_WIDTH_PT = 1.0
TRANSITION_COLOR = "black"
FIGSIZE_COMPARISON = (7.2, 4.8)
FIGSIZE_INERTIA = (13.0, 5.0)
PNG_DPI = 300
OUTPUT_FORMATS = ("svg",)  # Add "png" to enable 300 dpi raster export.
# Distinct line styles keep overlapping perfect paths distinguishable.
STUDIES = (
    ("quarter/riks_perfect", "Quarter, symmetric", "#0072B2", "--"),
    ("full/riks_perfect", "Full, perfect", "#D55E00", "-"),
    ("full/riks_imperfect", "Full, imperfect", "#009E73", "-."),
)
# Fixed inertia colors, identical across meshes and panels.
INERTIA_COLORS = ("#009E73", "#E69F00", "#D55E00", "#CC79A7", "#0072B2")
VARIABLES = (
    ("wc_t", r"Central displacement $w_c/t$", "wc"),
    ("arc_length_over_t", r"Nominal arc-length parameter $s/t$", "arc"),
)


def read_csv(path):
    """Read archived states without sorting, resampling or interpolating."""
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def read_reference(index):
    """Use the first positive full-model LBA load, not a quarter-model load."""
    path = ROOT / "results" / "full" / f"M{index:02d}" / "lba" / "C03_LBA_modes.csv"
    if not path.is_file():
        raise FileNotFoundError(
            f"Missing full-model LBA reference: {path}. "
            f"Run --stage lba --model full --mesh-index {index} first."
        )
    modes = [(float(row["load_factor"]), float(row["linear_critical_force_MN"]))
             for row in read_csv(path)]
    positive = [(mu, force) for mu, force in modes
                if math.isfinite(mu) and mu > 0]
    if not positive:
        raise ValueError(f"No positive LBA load factor in {path}")
    mu, force = min(positive, key=lambda pair: pair[0])
    if not math.isfinite(force) or force <= 0:
        raise ValueError(f"Invalid critical force in {path}")
    return mu, force


def read_curves(mesh_index):
    """Load available Riks studies, retaining optional physical inertia."""
    curves = []
    for name, label, color, style in STUDIES:
        model, stage = name.split("/")
        path = (ROOT / "results" / model / f"M{mesh_index:02d}" /
                stage / "C03_Riks_trajectory.csv")
        if not path.is_file():
            continue
        data = read_csv(path)
        if not data:
            continue
        # Use the nondimensional displacements archived during each run,
        # rather than re-normalizing with the current parameters.json.
        values = {key: [float(row[key]) for row in data]
                  for key in ("wc_t", "arc_length_over_t", "P_MN")}
        if not all(math.isfinite(v) for col in values.values() for v in col):
            raise ValueError(f"Nonfinite trajectory data in {path}")
        # Old CSVs (or runs with pivot diagnostics disabled) may lack inertia.
        # Missing inertia is never interpreted as zero negative eigenvalues.
        counts = None
        if "negative_eigenvalues" in data[0]:
            counts = [int(row["negative_eigenvalues"]) for row in data]
            if any(n < 0 for n in counts):
                raise ValueError(f"Negative physical inertia count in {path}")
        else:
            print(f"Inertia unavailable: {path}")
        curves.append(dict(label=label, color=color, style=style,
                           values=values, counts=counts))
    if not curves:
        raise FileNotFoundError(f"M{mesh_index:02d} has no trajectory CSVs")
    return curves


def configure_matplotlib():
    """Configure text and math fonts independently for consistent export."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib import font_manager
    # Register regular, italic, bold and bold-italic Latin Modern faces.
    font_dir = Path("/usr/share/texmf/fonts/opentype/public/lm")
    for face in ("regular", "italic", "bold", "bolditalic"):
        font = font_dir / f"lmroman10-{face}.otf"
        if font.is_file():
            font_manager.fontManager.addfont(str(font))
    try:
        font_manager.findfont(FONT_FAMILY, fallback_to_default=False)
    except ValueError:
        raise RuntimeError(
            f"Font {FONT_FAMILY!r} not found; install fonts-lmodern "
            "or change FONT_FAMILY in the plot settings."
        ) from None
    plt.rcParams["font.family"] = "serif"
    plt.rcParams["font.serif"] = [FONT_FAMILY]
    plt.rcParams["font.style"] = "normal"
    plt.rcParams["text.usetex"] = False
    plt.rcParams["mathtext.fontset"] = MATH_FONTSET
    plt.rcParams["mathtext.default"] = "it"  # Italic mathematical variables.
    plt.rcParams["axes.unicode_minus"] = True
    plt.rcParams["svg.fonttype"] = SVG_FONT_TYPE
    font_keys = ("font.size", "axes.titlesize", "axes.labelsize",
                 "xtick.labelsize", "ytick.labelsize", "legend.fontsize")
    plt.rcParams.update({key: font_manager.FontProperties(
        size=plt.rcParamsDefault[key]).get_size_in_points()+FONT_INCREASE_PT
        for key in font_keys})
    return plt


def save_figure(plt, fig, stem):
    """Export the configured formats (SVG by default; PNG optional)."""
    dest = ROOT / "results" / "plots"
    dest.mkdir(parents=True, exist_ok=True)
    for extension in OUTPUT_FORMATS:
        target = dest / f"{stem}.{extension}"
        fig.savefig(target, dpi=PNG_DPI, bbox_inches="tight")
        print(f"Plot: {target}")
    plt.close(fig)


def format_axes(ax, xlabel):
    """Common axes and LBA reference line for both plot types."""
    ax.set_xlabel(xlabel)
    ax.axhline(0, color="0.65", linewidth=0.7)
    ax.axhline(1, color="0.35", linestyle=":", linewidth=1.0)
    ax.grid(True, alpha=0.25)
    ax.set_axisbelow(True)


def draw(curves, index, reference, mesh_size_mm):
    """Generate comparison and inertia figures for both abscissas."""
    from matplotlib.lines import Line2D
    plt = configure_matplotlib()
    mu, pcr = reference
    # P_MN is the equivalent full-roof force, including for the quarter.
    for curve in curves:
        curve["loads"] = [p/pcr for p in curve["values"]["P_MN"]]
    # Explicit upright numerals prevent Computer Modern italic digit glyphs.
    ref_text = (rf"Full perfect LBA: $\mu_{{\mathrm{{1}}}}=\mathrm{{{mu:.6f}}}$; "
                rf"$P_{{cr,\mathrm{{LBA}}}}=\mathrm{{{pcr*1e6:.3f}}}\,\mathrm{{N}}$")
    ylabel = r"Load $P/P_{cr,\mathrm{LBA}}$"
    for key, xlabel, suffix in VARIABLES:
        # Figure 1: all studies in one plot, with the same reference load.
        fig, ax = plt.subplots(figsize=FIGSIZE_COMPARISON)
        for curve in curves:
            ax.plot(curve["values"][key], curve["loads"],
                    label=curve["label"], color=curve["color"],
                    linestyle=curve["style"], linewidth=LINE_WIDTH_PT,
                    marker="o", markersize=POINT_SIZE_PT,
                    zorder=3 if curve["label"].startswith("Quarter") else 2)
        format_axes(ax, xlabel)
        ax.set_ylabel(ylabel)
        ax.set_title(f"Sabir-Lock-Wardle | Mesh Size = {mesh_size_mm:g} mm")
        ax.legend()
        fig.text(0.5, 0.02, ref_text, ha="center", fontsize=CAPTION_FONT_SIZE_PT)
        fig.tight_layout(rect=(0, 0.05, 1, 1))
        save_figure(plt, fig, f"M{index:02d}_P_vs_{suffix}")

        # Figure 2: one panel per available study, identical axis limits.
        # Color only intervals whose two archived endpoint counts agree.
        # A thin black segment and two filled black circles bracket a change in inertia;
        # no exact bifurcation position is inferred within that interval.
        known = [c for c in curves if c["counts"] is not None]
        if not known:
            continue
        counts = sorted({n for c in known for n in c["counts"]})
        cmap = plt.get_cmap("tab20")
        colors = {n: INERTIA_COLORS[n] if n < len(INERTIA_COLORS)
                  else cmap((n-len(INERTIA_COLORS)) % cmap.N) for n in counts}
        fig, axes = plt.subplots(1, len(curves), sharex=True, sharey=True,
                                squeeze=False, figsize=FIGSIZE_INERTIA)
        for ax, curve in zip(axes[0], curves):
            x, y, ns = curve["values"][key], curve["loads"], curve["counts"]
            if ns is None:
                ax.plot(x, y, color="0.55", linewidth=LINE_WIDTH_PT)
                ax.text(0.5, 0.95, "Inertia unavailable",
                        transform=ax.transAxes, ha="center", va="top")
            else:
                for i in range(1, len(x)):
                    if ns[i-1] == ns[i]:
                        ax.plot(x[i-1:i+1], y[i-1:i+1],
                                color=colors[ns[i]], linestyle="-",
                                linewidth=LINE_WIDTH_PT)
                # Plot the actual archived points; do not add interpolated ones.
                for n in sorted(set(ns)):
                    ids = [i for i, v in enumerate(ns) if v == n]
                    ax.plot([x[i] for i in ids], [y[i] for i in ids],
                            linestyle="none", marker="o", color=colors[n],
                            markersize=POINT_SIZE_PT)
                for i in range(1, len(ns)):
                    if ns[i-1] != ns[i]:
                        # Highlight both actual converged endpoints, not an
                        # interpolated critical state. Use the legend's style.
                        ax.plot(x[i-1:i+1], y[i-1:i+1],
                                color=TRANSITION_COLOR, linestyle="-",
                                linewidth=TRANSITION_LINE_WIDTH_PT,
                                marker="o", markersize=TRANSITION_POINT_SIZE_PT,
                                markerfacecolor=TRANSITION_COLOR,
                                markeredgecolor=TRANSITION_COLOR, zorder=5)
            format_axes(ax, xlabel)
            ax.set_title(curve["label"])
        axes[0][0].set_ylabel(ylabel)
        handles = [Line2D([0], [0], color=colors[n], linewidth=2,
                          label=rf"$n_{{\mathrm{{-}}}}=\mathrm{{{n}}}$") for n in counts]
        handles.append(Line2D([0, 1], [0, 0], color=TRANSITION_COLOR,
                              linestyle="-", linewidth=TRANSITION_LINE_WIDTH_PT,
                              marker="o", markersize=TRANSITION_POINT_SIZE_PT,
                              markerfacecolor=TRANSITION_COLOR,
                              markeredgecolor=TRANSITION_COLOR,
                              label="Transition interval"))
        fig.suptitle(f"Sabir-Lock-Wardle | Tangent stiffness inertia | Mesh Size = {mesh_size_mm:g} mm")
        fig.legend(handles=handles, loc="lower center",
                   bbox_to_anchor=(0.5, 0.075), ncol=min(len(handles), 6),
                   numpoints=2)
        fig.text(0.5, 0.025, ref_text + " | Black circles bracket changes in tangent stiffness inertia.",
                 ha="center", fontsize=CAPTION_FONT_SIZE_PT)
        fig.tight_layout(rect=(0, 0.19, 1, 0.94))
        save_figure(plt, fig, f"M{index:02d}_inertia_vs_{suffix}")


def draw_selected(indices, explicit=False):
    """Draw available meshes; each must have its own full-model LBA CSV."""
    # Report the nominal mesh size configured for the selected mesh index.
    sizes = json.loads((ROOT/"parameters.json").read_text(encoding="utf-8"))["mesh_sizes_m"]
    created = 0
    for index in indices:
        if not 1 <= index <= len(sizes):
            raise ValueError(f"Mesh index out of range: {index}")
        try:
            curves = read_curves(index)
            reference = read_reference(index)
        except FileNotFoundError as exc:
            if explicit:
                raise
            print(f"SKIPPED: {exc}", flush=True)
            continue
        draw(curves, index, reference, 1000.0*sizes[index-1])
        created += 1
    if not created:
        raise FileNotFoundError("No configured mesh has trajectories and a full LBA reference")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mesh-index", type=int, default=None,
                        help="One mesh index; omitted means all configured meshes")
    options = parser.parse_args()
    sizes = json.loads((ROOT/"parameters.json").read_text(encoding="utf-8"))["mesh_sizes_m"]
    indices = (list(range(1, len(sizes)+1)) if options.mesh_index is None
               else [options.mesh_index])
    if not indices or any(not 1 <= index <= len(sizes) for index in indices):
        parser.error("mesh-index is out of range")
    draw_selected(indices, explicit=options.mesh_index is not None)
