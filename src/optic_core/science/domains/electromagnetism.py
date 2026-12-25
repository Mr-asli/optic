"""Vacuum electrostatics reference calculations in SI units."""
from __future__ import annotations
from ._numeric import finite_float, scaled_product_ratio

COULOMB_CONSTANT_N_M2_C2 = 8.9875517923e9
VACUUM_PERMITTIVITY_F_M = 8.8541878128e-12


def coulomb_force_n(charge_1_c: float, charge_2_c: float, separation_m: float) -> float:
    charge_1_c = finite_float(charge_1_c, name="charge_1_c")
    charge_2_c = finite_float(charge_2_c, name="charge_2_c")
    separation_m = finite_float(separation_m, name="separation_m")
    if separation_m <= 0:
        raise ValueError("separation must be positive")
    return scaled_product_ratio(
        (COULOMB_CONSTANT_N_M2_C2, charge_1_c, charge_2_c),
        (separation_m, separation_m),
        operation="Coulomb force",
    )


def electric_field_n_c(charge_c: float, separation_m: float) -> float:
    charge_c = finite_float(charge_c, name="charge_c")
    separation_m = finite_float(separation_m, name="separation_m")
    if separation_m <= 0:
        raise ValueError("separation must be positive and finite")
    return scaled_product_ratio(
        (COULOMB_CONSTANT_N_M2_C2, charge_c),
        (separation_m, separation_m),
        operation="electric field",
    )


def capacitor_energy_j(capacitance_f: float, voltage_v: float) -> float:
    capacitance_f = finite_float(capacitance_f, name="capacitance_f")
    voltage_v = finite_float(voltage_v, name="voltage_v")
    if capacitance_f < 0:
        raise ValueError("capacitance cannot be negative")
    return scaled_product_ratio(
        (0.5, capacitance_f, voltage_v, voltage_v),
        operation="capacitor energy",
    )
