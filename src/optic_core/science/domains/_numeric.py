"""Numerically stable scalar helpers shared by bounded SI calculators."""
from __future__ import annotations

import math
from collections.abc import Sequence


def finite_float(value: object, *, name: str) -> float:
    """Convert a real scalar to a finite float or raise a stable ValueError."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite real number")
    try:
        converted = float(value)
    except (OverflowError, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite real number") from exc
    if not math.isfinite(converted):
        raise ValueError(f"{name} must be a finite real number")
    return converted


def scaled_product_ratio(
    numerator: Sequence[float],
    denominator: Sequence[float] = (),
    *,
    operation: str,
) -> float:
    """Evaluate a product/ratio without overflowing intermediate products.

    Each factor is decomposed with :func:`math.frexp`. The mantissa is kept in
    a bounded range after every operation while the binary exponent is tracked
    separately, avoiding both intermediate overflow and the extra rounding
    introduced by summing logarithms.
    """
    if not numerator:
        raise ValueError("at least one numerator factor is required")
    numerator_values = tuple(finite_float(value, name=operation) for value in numerator)
    denominator_values = tuple(finite_float(value, name=operation) for value in denominator)
    if any(value == 0.0 for value in denominator_values):
        raise ZeroDivisionError(f"{operation} denominator is zero")

    factors = (*numerator_values, *denominator_values)
    negative_factors = sum(math.copysign(1.0, value) < 0 for value in factors)
    sign = -1.0 if negative_factors % 2 else 1.0
    if any(value == 0.0 for value in numerator_values):
        return math.copysign(0.0, sign)

    mantissa = 1.0
    exponent = 0
    for value in numerator_values:
        part, power = math.frexp(abs(value))
        mantissa *= part
        exponent += power
        mantissa, adjustment = math.frexp(mantissa)
        exponent += adjustment
    for value in denominator_values:
        part, power = math.frexp(abs(value))
        mantissa /= part
        exponent -= power
        mantissa, adjustment = math.frexp(mantissa)
        exponent += adjustment

    try:
        result = math.ldexp(mantissa, exponent)
    except OverflowError as exc:
        raise OverflowError(f"{operation} exceeded floating-point range") from exc
    if not math.isfinite(result):
        raise OverflowError(f"{operation} exceeded floating-point range")
    return math.copysign(result, sign)
