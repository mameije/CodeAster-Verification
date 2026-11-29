# -*- coding: utf-8 -*-
"""CSV/JSON output utilities. Structural computations use native Code_Aster commands."""
import csv
import json


def write_csv(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                    encoding="utf-8")
