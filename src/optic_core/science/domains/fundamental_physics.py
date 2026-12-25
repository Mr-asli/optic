"""Classical and special-relativistic scalar reference calculations in SI."""
from __future__ import annotations
import math

from ._numeric import finite_float, scaled_product_ratio

SPEED_OF_LIGHT_M_S = 299_792_458.0


def _validated_speed(speed_m_s: float) -> float:
    speed_m_s = finite_float(speed_m_s, name="speed_m_s")
    if speed_m_s < 0 or speed_m_s >= SPEED_OF_LIGHT_M_S:
        raise ValueError("speed must be non-negative and strictly below the speed of light")
    return speed_m_s


def lorentz_factor(speed_m_s: float) -> float:
    speed_m_s = _validated_speed(speed_m_s)
    beta = speed_m_s / SPEED_OF_LIGHT_M_S
    return 1.0 / math.sqrt(1.0 - beta * beta)


def relativistic_kinetic_energy(mass_kg: float, speed_m_s: float) -> float:
    mass_kg = finite_float(mass_kg, name="mass_kg")
    if mass_kg <= 0:
        raise ValueError("mass must be positive and finite")
    speed_m_s = _validated_speed(speed_m_s)
    # gamma - 1 is evaluated through an algebraically equivalent expression
    # to avoid catastrophic cancellation at speeds far below c.
    beta = speed_m_s / SPEED_OF_LIGHT_M_S
    root = math.sqrt((1.0 - beta) * (1.0 + beta))
    return scaled_product_ratio(
        (mass_kg, SPEED_OF_LIGHT_M_S, SPEED_OF_LIGHT_M_S, beta, beta),
        (root, 1.0 + root),
        operation="relativistic kinetic energy",
    )


def newtonian_kinetic_energy(mass_kg: float, speed_m_s: float) -> float:
    mass_kg = finite_float(mass_kg, name="mass_kg")
    speed_m_s = finite_float(speed_m_s, name="speed_m_s")
    if mass_kg <= 0:
        raise ValueError("mass must be positive and finite")
    if speed_m_s < 0:
        raise ValueError("speed must be non-negative and finite")
    return scaled_product_ratio(
        (0.5, mass_kg, speed_m_s, speed_m_s),
        operation="Newtonian kinetic energy",
    )
