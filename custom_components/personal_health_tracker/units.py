"""Unit conversion for readings that iPhone and Android report in different units.

Only conversions that are plain, exact factors are listed. A unit that is not listed is
left unchanged and the reading keeps its own unit, so nothing is guessed.
"""
from __future__ import annotations

# (from_unit, to_unit) -> multiplier
_FACTORS: dict[tuple[str, str], float] = {
    ("g", "kg"): 0.001,
    ("kg", "kg"): 1.0,
    ("m", "cm"): 100.0,
    ("km", "m"): 1000.0,
    ("m", "m"): 1.0,
    ("cm", "cm"): 1.0,
}


def convert(value: float, from_unit: str | None, to_unit: str) -> tuple[float, str]:
    """Return (value, unit). If no exact conversion is known, return the input unchanged."""
    if from_unit is None or from_unit == to_unit:
        return value, to_unit if from_unit == to_unit else (from_unit or to_unit)
    factor = _FACTORS.get((from_unit, to_unit))
    if factor is None:
        return value, from_unit
    return value * factor, to_unit
