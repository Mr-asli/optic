"""Validated descriptive measures for neural recording data."""
from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum
import math


class NeuralScale(StrEnum):
    ATOMIC = "atomic"
    MOLECULAR = "molecular"
    SYNAPTIC = "synaptic"
    CELLULAR = "cellular"
    CIRCUIT = "circuit"
    SYSTEM = "system"
    COGNITIVE = "cognitive"
    INTELLIGENCE = "intelligence"


@dataclass(frozen=True, slots=True)
class NeuralObservation:
    scale: NeuralScale
    measure: str
    value: float
    unit: str
    sample_count: int
    provenance: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "scale", NeuralScale(self.scale))
        if not isinstance(self.measure, str) or not self.measure.strip() or len(self.measure) > 256:
            raise ValueError("measure must be bounded non-empty text")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)) or not math.isfinite(self.value):
            raise ValueError("observation value must be finite")
        if not isinstance(self.unit, str) or not self.unit.strip() or len(self.unit) > 64:
            raise ValueError("unit must be non-empty text")
        if isinstance(self.sample_count, bool) or not isinstance(self.sample_count, int) or self.sample_count < 1:
            raise ValueError("sample_count must be a positive integer")
        if not isinstance(self.provenance, str) or not self.provenance.strip():
            raise ValueError("provenance is required")


def firing_rate_hz(spike_count: int, duration_seconds: float) -> float:
    if isinstance(spike_count, bool) or not isinstance(spike_count, int) or spike_count < 0:
        raise ValueError("spike_count must be a non-negative integer")
    if isinstance(duration_seconds, bool) or not isinstance(duration_seconds, (int, float)) or not math.isfinite(duration_seconds) or duration_seconds <= 0:
        raise ValueError("duration_seconds must be positive and finite")
    result = spike_count / duration_seconds
    if not math.isfinite(result):
        raise OverflowError("firing rate exceeded floating-point range")
    return result


def mean_population_rate_hz(spike_counts: tuple[int, ...], duration_seconds: float) -> float:
    if not isinstance(spike_counts, (tuple, list)) or not spike_counts:
        raise ValueError("at least one neuron spike count is required")
    if any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in spike_counts):
        raise ValueError("spike counts must be non-negative integers")
    if isinstance(duration_seconds, bool) or not isinstance(duration_seconds, (int, float)) or not math.isfinite(duration_seconds) or duration_seconds <= 0:
        raise ValueError("duration_seconds must be positive and finite")
    result = sum(spike_counts) / (len(spike_counts) * duration_seconds)
    if not math.isfinite(result):
        raise OverflowError("population firing rate exceeded floating-point range")
    return result
