"""Vacuum electrostatics reference calculations in SI units."""
from __future__ import annotations
import math

COULOMB_CONSTANT_N_M2_C2 = 8.9875517923e9
VACUUM_PERMITTIVITY_F_M = 8.8541878128e-12


def coulomb_force_n(charge_1_c: float, charge_2_c: float, separation_m: float) -> float:
    values = (charge_1_c, charge_2_c, separation_m)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
        raise ValueError("charges and separation must be finite")
    if separation_m <= 0:
        raise ValueError("separation must be positive")
    result = COULOMB_CONSTANT_N_M2_C2 * charge_1_c * charge_2_c / (separation_m**2)
    if not math.isfinite(result):
        raise OverflowError("Coulomb force exceeded floating-point range")
    return result


def electric_field_n_c(charge_c: float, separation_m: float) -> float:
    if isinstance(charge_c, bool) or not isinstance(charge_c, (int, float)) or not math.isfinite(charge_c):
        raise ValueError("charge must be finite")
    if isinstance(separation_m, bool) or not isinstance(separation_m, (int, float)) or not math.isfinite(separation_m) or separation_m <= 0:
        raise ValueError("separation must be positive and finite")
    result = COULOMB_CONSTANT_N_M2_C2 * charge_c / separation_m**2
    if not math.isfinite(result):
        raise OverflowError("electric field exceeded floating-point range")
    return result


def capacitor_energy_j(capacitance_f: float, voltage_v: float) -> float:
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (capacitance_f, voltage_v)):
        raise ValueError("capacitance and voltage must be finite")
    if capacitance_f < 0:
        raise ValueError("capacitance cannot be negative")
    result = 0.5 * capacitance_f * voltage_v**2
    if not math.isfinite(result):
        raise OverflowError("capacitor energy exceeded floating-point range")
    return result
