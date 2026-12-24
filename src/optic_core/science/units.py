"""Minimal dimensional unit registry; no implicit dimensional conversions."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping
import math


@dataclass(frozen=True, slots=True)
class Unit:
    symbol: str
    dimension: tuple[int, int, int, int, int]  # length, mass, time, current, amount
    scale_to_si: float

    def __post_init__(self) -> None:
        if not self.symbol or not math.isfinite(self.scale_to_si) or self.scale_to_si <= 0:
            raise ValueError("unit requires a symbol and positive finite scale")
        if not isinstance(self.dimension, (tuple, list)) or len(self.dimension) != 5 or any(not isinstance(x, int) or isinstance(x, bool) for x in self.dimension):
            raise ValueError("unit dimension must be five integer exponents")
        object.__setattr__(self, "dimension", tuple(self.dimension))


_UNIT_VALUES: dict[str, Unit] = {
    "1": Unit("1", (0, 0, 0, 0, 0), 1.0),
    "m": Unit("m", (1, 0, 0, 0, 0), 1.0),
    "km": Unit("km", (1, 0, 0, 0, 0), 1_000.0),
    "cm": Unit("cm", (1, 0, 0, 0, 0), 0.01),
    "s": Unit("s", (0, 0, 1, 0, 0), 1.0),
    "ms": Unit("ms", (0, 0, 1, 0, 0), 0.001),
    "kg": Unit("kg", (0, 1, 0, 0, 0), 1.0),
    "g": Unit("g", (0, 1, 0, 0, 0), 0.001),
    "A": Unit("A", (0, 0, 0, 1, 0), 1.0),
    "mol": Unit("mol", (0, 0, 0, 0, 1), 1.0),
    "Hz": Unit("Hz", (0, 0, -1, 0, 0), 1.0),
    "N": Unit("N", (1, 1, -2, 0, 0), 1.0),
    "J": Unit("J", (2, 1, -2, 0, 0), 1.0),
    "C": Unit("C", (0, 0, 1, 1, 0), 1.0),
    "V": Unit("V", (2, 1, -3, -1, 0), 1.0),
    "F": Unit("F", (-2, -1, 4, 2, 0), 1.0),
    "L": Unit("L", (3, 0, 0, 0, 0), 0.001),
    "mL": Unit("mL", (3, 0, 0, 0, 0), 1e-6),
}
UNITS: Mapping[str, Unit] = MappingProxyType(_UNIT_VALUES)


@dataclass(frozen=True, slots=True)
class Quantity:
    value: float
    unit: str

    def __post_init__(self) -> None:
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)) or not math.isfinite(self.value):
            raise ValueError("quantity value must be finite")
        if self.unit not in UNITS:
            raise ValueError(f"unknown unit: {self.unit}")

    @property
    def si_value(self) -> float:
        result = float(self.value) * UNITS[self.unit].scale_to_si
        if not math.isfinite(result):
            raise OverflowError("unit conversion to SI produced a non-finite result")
        return result

    @property
    def dimension(self) -> tuple[int, int, int, int, int]:
        return UNITS[self.unit].dimension


def convert(quantity: Quantity, target_unit: str) -> Quantity:
    if not isinstance(quantity, Quantity):
        raise TypeError("quantity must be a Quantity")
    target = UNITS.get(target_unit)
    if target is None:
        raise ValueError(f"unknown target unit: {target_unit}")
    if quantity.dimension != target.dimension:
        raise ValueError(f"incompatible dimensions: {quantity.unit} and {target_unit}")
    converted = quantity.si_value / target.scale_to_si
    if not math.isfinite(converted):
        raise OverflowError("unit conversion produced a non-finite result")
    return Quantity(converted, target_unit)
