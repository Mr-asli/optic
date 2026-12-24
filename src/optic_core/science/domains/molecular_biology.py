"""Basic molecular-scale counting and concentration calculations (SI-compatible)."""
from __future__ import annotations
import math

AVOGADRO_CONSTANT_PER_MOL = 6.02214076e23


def molarity_mol_litre(amount_mol: float, volume_litre: float) -> float:
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (amount_mol, volume_litre)):
        raise ValueError("amount and volume must be finite")
    if amount_mol < 0 or volume_litre <= 0:
        raise ValueError("amount must be non-negative and volume positive")
    result = amount_mol / volume_litre
    if not math.isfinite(result):
        raise OverflowError("molarity exceeded floating-point range")
    return result


def molecule_count(amount_mol: float) -> float:
    if isinstance(amount_mol, bool) or not isinstance(amount_mol, (int, float)) or not math.isfinite(amount_mol) or amount_mol < 0:
        raise ValueError("amount must be non-negative and finite")
    result = amount_mol * AVOGADRO_CONSTANT_PER_MOL
    if not math.isfinite(result):
        raise OverflowError("molecule count exceeded floating-point range")
    return result


def amount_from_molecule_count(count: int) -> float:
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise ValueError("molecule count must be a non-negative integer")
    return count / AVOGADRO_CONSTANT_PER_MOL
