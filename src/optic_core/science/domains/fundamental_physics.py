"""Classical and special-relativistic scalar reference calculations in SI."""
from __future__ import annotations
import math

SPEED_OF_LIGHT_M_S = 299_792_458.0


def lorentz_factor(speed_m_s: float) -> float:
    if isinstance(speed_m_s, bool) or not isinstance(speed_m_s, (int, float)) or not math.isfinite(speed_m_s):
        raise ValueError("speed must be finite")
    if speed_m_s < 0 or speed_m_s >= SPEED_OF_LIGHT_M_S:
        raise ValueError("speed must be non-negative and strictly below the speed of light")
    beta = speed_m_s / SPEED_OF_LIGHT_M_S
    return 1.0 / math.sqrt(1.0 - beta * beta)


def relativistic_kinetic_energy(mass_kg: float, speed_m_s: float) -> float:
    if isinstance(mass_kg, bool) or not isinstance(mass_kg, (int, float)) or not math.isfinite(mass_kg) or mass_kg <= 0:
        raise ValueError("mass must be positive and finite")
    gamma = lorentz_factor(speed_m_s)
    result = (gamma - 1.0) * mass_kg * SPEED_OF_LIGHT_M_S**2
    if not math.isfinite(result):
        raise OverflowError("relativistic kinetic energy exceeded floating-point range")
    return result


def newtonian_kinetic_energy(mass_kg: float, speed_m_s: float) -> float:
    if isinstance(mass_kg, bool) or not isinstance(mass_kg, (int, float)) or not math.isfinite(mass_kg) or mass_kg <= 0:
        raise ValueError("mass must be positive and finite")
    if isinstance(speed_m_s, bool) or not isinstance(speed_m_s, (int, float)) or not math.isfinite(speed_m_s) or speed_m_s < 0:
        raise ValueError("speed must be non-negative and finite")
    result = 0.5 * mass_kg * speed_m_s**2
    if not math.isfinite(result):
        raise OverflowError("Newtonian kinetic energy exceeded floating-point range")
    return result
