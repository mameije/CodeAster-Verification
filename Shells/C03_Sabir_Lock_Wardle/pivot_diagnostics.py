# -*- coding: utf-8 -*-
"""Add the MUMPS inertia diagnostic to the archived Riks trajectory.

Run after run_aster has closed the message file. The last successful
Newton factorization of each archived step supplies the count; the first
factorization supplies the unloaded initial state. Double Lagrange
multipliers contribute two negative eigenvalues per independent constraint.
"""
import argparse
import csv
import math
import re
from pathlib import Path

COLUMNS = ("negative_pivots", "lagrange_dofs", "negative_eigenvalues")
NUMBER = r"[-+]?\d+(?:\.\d*)?(?:[EeDd][-+]?\d+)?"
STEP = re.compile(r"^\s*Instant de calcul:\s*(" + NUMBER + r")", re.M)
ARCHIVE = re.compile(r"Champ stocké <DEPL> à l'instant\s+(" + NUMBER +
                     r")\s+pour le numéro d'ordre\s+(\d+)")
FACTOR = re.compile(r"Nombre de pivots négatifs\s*:\s*(\d+)\s*"
                    r"Code arrêt\s*:\s*-?\d+\s*Code retour\s*:\s*(-?\d+)")
LAGRANGE = re.compile(r"(\d+)\s+sont les couples de paramètres de Lagrange associés\s+"
                      r"aux\s+(\d+)\s+relations linéaires dualisées")


def real(value):
    return float(value.replace("D", "E").replace("d", "e"))


def read_pivots(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    match = LAGRANGE.search(text)
    if match is None:
        raise ValueError("Missing Lagrange DOF count in solver output")
    lagrange, constraints = map(int, match.groups())
    if lagrange != 2*constraints:
        raise ValueError("Expected double Lagrange multipliers")
    steps = list(STEP.finditer(text))
    if not steps:
        raise ValueError("Missing Riks increments in solver output")
    initial = ARCHIVE.search(text[:steps[0].start()])
    if initial is None or int(initial[2]) != 0:
        raise ValueError("Missing archived initial state")
    states = {}
    for i, step in enumerate(steps):
        end = steps[i+1].start() if i+1 < len(steps) else len(text)
        block = text[step.end():end]
        archive = ARCHIVE.search(block)
        if archive is None:
            continue  # Failed attempts are not archived equilibrium states.
        if not math.isclose(real(step[1]), real(archive[1]), rel_tol=1e-10, abs_tol=1e-12):
            raise ValueError("Calculation instant differs from archived instant")
        factors = FACTOR.findall(block[:archive.start()])
        if not factors or int(factors[-1][1]) != 0:
            raise ValueError(f"Missing successful final factorization at step {archive[2]}")
        if i == 0 and int(factors[0][1]) == 0:
            states[0] = (real(initial[1]), int(factors[0][0]))
        order = int(archive[2])
        if order in states:
            raise ValueError(f"Duplicate archived step {order}")
        states[order] = (real(archive[1]), int(factors[-1][0]))
    # The first attempt can fail; its first factorization is still at the
    # initial configuration, provided that factorization succeeded.
    if 0 not in states:
        end = steps[1].start() if len(steps)>1 else len(text)
        first = FACTOR.search(text[steps[0].end():end])
        if first is None or int(first[2]) != 0:
            raise ValueError("Missing successful initial factorization")
        states[0] = (real(initial[1]), int(first[1]))
    return lagrange, states


def add_pivot_columns(folder):
    folder = Path(folder)
    trajectory = folder/"C03_Riks_trajectory.csv"
    with trajectory.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        columns = list(reader.fieldnames or ())
        rows = list(reader)
    if not rows or not {"step_order", "pseudo_time"}.issubset(columns):
        raise ValueError(f"Invalid trajectory: {trajectory}")
    orders = [int(row["step_order"]) for row in rows]
    if len(orders) != len(set(orders)):
        raise ValueError("Duplicate trajectory step orders")
    errors = []
    for name in ("C03_Riks.mess", "C03_Riks.log"):
        try:
            lagrange, states = read_pivots(folder/name)
            if set(states) != set(orders):
                raise ValueError("Archived steps and trajectory steps differ")
            for row, order in zip(rows, orders):
                instant, negative = states[order]
                if not math.isclose(float(row["pseudo_time"]), instant,
                                    rel_tol=1e-10, abs_tol=1e-12):
                    raise ValueError(f"Instant mismatch at step {order}")
                if negative < lagrange:
                    raise ValueError(f"Negative count below Lagrange baseline at step {order}")
            break
        except (OSError, ValueError) as exc:
            errors.append(f"{name}: {exc}")
    else:
        raise RuntimeError("Cannot match pivot diagnostics: " + "; ".join(errors))
    for row, order in zip(rows, orders):
        negative = states[order][1]
        row.update(negative_pivots=negative, lagrange_dofs=lagrange,
                   negative_eigenvalues=negative-lagrange)
    columns = [column for column in columns if column not in COLUMNS] + list(COLUMNS)
    # Replace only after the complete matching and writing have succeeded.
    temporary = trajectory.with_suffix(".csv.tmp")
    with temporary.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(trajectory)
    print(f"PIVOTS: {trajectory} | {len(rows)} states | Lagrange baseline={lagrange}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path, help="Existing Riks result directories")
    for folder in parser.parse_args().folders:
        add_pivot_columns(folder)
