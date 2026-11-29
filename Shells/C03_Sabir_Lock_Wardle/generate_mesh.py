# -*- coding: utf-8 -*-
"""Native Code_Aster ASCII COQUE_3D/QUAD9 mesh for the Sabir-Lock-Wardle roof.

Coordinates: X axial, Y circumferential, Z vertical.
FULL: X in [-L/2,L/2], theta in [-beta,beta];
QUARTER: X in [0,L/2], theta in [0,beta].
The roof crown is at Z = R*(1-cos(beta)).
QUAD9 internal nodes (node 9) are excluded from PILOT_NODES.
"""
from __future__ import annotations
import math
from pathlib import Path


def generate_mesh(path: Path, geometry: dict, nominal_size_m: float,
                  model: str) -> dict:
    if model not in ("full", "quarter"):
        raise ValueError("model must be 'full' or 'quarter'")
    R, L, beta = (float(geometry[k]) for k in
                  ("radius_m", "length_m", "half_angle_rad"))
    if not all(math.isfinite(v) and v > 0 for v in (R, L, beta, nominal_size_m)):
        raise ValueError("Geometry and mesh size must be positive and finite")
    if beta >= math.pi / 2:
        raise ValueError("The roof half-angle must be smaller than pi/2")
    axial_length = L if model == "full" else L / 2
    angular_length = 2 * R * beta if model == "full" else R * beta
    nx = max(4 if model == "full" else 2,
             math.ceil(axial_length / nominal_size_m))
    nt = max(4 if model == "full" else 2,
             math.ceil(angular_length / nominal_size_m))
    # On the full roof, the center coincides with a QUAD9 corner node.
    # This active-DOF node carries the point load and reports wc.
    if model == "full":
        nx += nx % 2
        nt += nt % 2
    na, nb = 2 * nx, 2 * nt
    x0 = -L / 2 if model == "full" else 0.0
    t0 = -beta if model == "full" else 0.0

    def node(i, j):
        return f"N{j * (na + 1) + i + 1}"

    def group(out, name, members):
        items = list(dict.fromkeys(members))
        if not items:
            raise ValueError(f"Empty node group: {name}")
        out.write(f"GROUP_NO NOM={name}\n")
        for k in range(0, len(items), 8):
            out.write(" " + " ".join(items[k:k+8]) + "\n")
        out.write("FINSF\n")

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="ascii", newline="\n") as out:
        out.write("TITRE\n C03 SABIR LOCK WARDLE\nFINSF\nCOOR_3D\n")
        for j in range(nb + 1):
            angle = t0 + (j / nb) * (beta - t0)
            for i in range(na + 1):
                x = x0 + (i / na) * (x0 * -1 + L / 2)
                y = R * math.sin(angle)
                z = R * (math.cos(angle) - math.cos(beta))
                out.write(f"{node(i,j)} {x:.16g} {y:.16g} {z:.16g}\n")
        out.write("FINSF\nQUAD9\n")
        for jt in range(nt):
            for ix in range(nx):
                a, b = 2 * ix, 2 * jt
                nn = [node(a,b), node(a+2,b), node(a+2,b+2),
                      node(a,b+2), node(a+1,b), node(a+2,b+1),
                      node(a+1,b+2), node(a,b+1), node(a+1,b+1)]
                out.write(f"Q{jt*nx+ix+1} " + " ".join(nn[:4]) +
                          "\n " + " ".join(nn[4:]) + "\n")
        out.write("FINSF\nGROUP_MA NOM=SHELL\n")
        all_elements = [f"Q{q}" for q in range(1, nx * nt + 1)]
        for k in range(0, len(all_elements), 8):
            out.write(" " + " ".join(all_elements[k:k+8]) + "\n")
        out.write("FINSF\n")
        hinge = [node(i, nb) for i in range(na+1)]
        if model == "full":
            hinge += [node(i, 0) for i in range(na+1)]
        group(out, "HINGE", hinge)
        group(out, "CENTER", [node(na//2 if model == "full" else 0,
                                   nb//2 if model == "full" else 0)])
        group(out, "FREE_EDGE_MID",
              [node(na, nb//2 if model == "full" else 0)])
        if model == "quarter":
            group(out, "SYM_AXIAL", [node(0,j) for j in range(nb+1)])
            group(out, "SYM_CIRC", [node(i,0) for i in range(na+1)])
        pilot = [node(i,j) for j in range(nb+1) for i in range(na+1)
                 if not (i % 2 and j % 2)]
        group(out, "PILOT_NODES", pilot)
        out.write("FIN\n")
    return {"model": model, "QUAD9": nx * nt, "nodes": (na+1)*(nb+1),
            "pilot_nodes": len(pilot), "axial_elements": nx,
            "circumferential_elements": nt,
            "actual_axial_size_m": axial_length / nx,
            "actual_circumferential_size_m": angular_length / nt,
            "center_node": node(na//2 if model == "full" else 0,
                                nb//2 if model == "full" else 0)}
