"""Canonical MN-m-s output units for current and legacy archive records.

Archived manifests and solver CSV files are immutable evidence.  Conversion
occurs only when reading them to build new, uniformly dimensioned reports.
"""
from __future__ import annotations

import math


STRESS_UNIT = "MN/m2"
_TO_MN_M2 = {"MN/m2": 1.0, "MPa": 1.0, "kPa": 0.001}


def stress_mn_m2(value, unit):
    """Convert a pressure, stress or Young's modulus value to MN/m^2."""
    if unit not in _TO_MN_M2:
        raise ValueError(f"Unknown pressure/stress unit: {unit!r}")
    result = float(value) * _TO_MN_M2[unit]
    if not math.isfinite(result):
        raise ValueError("Non-finite pressure/stress value")
    return result


def canonical_stress_record(record):
    """Make a normalized copy of an archive record; never edit its source."""
    result = dict(record)
    previous_unit = result["unit"]
    for key in ("critical_value", "reference_value"):
        if key in result and result[key] not in (None, ""):
            result[key] = stress_mn_m2(result[key], previous_unit)
    result["unit"] = STRESS_UNIT
    return result
