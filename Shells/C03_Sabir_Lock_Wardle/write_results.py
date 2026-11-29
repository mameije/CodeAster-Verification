# -*- coding: utf-8 -*-
"""Escritura de CSV/JSON. Los calculos estructurales son nativos Code_Aster."""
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
