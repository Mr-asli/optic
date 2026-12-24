from __future__ import annotations

import pytest

from optic_core.science import Quantity, convert
from optic_core.science.domains import complexity, electromagnetism, fundamental_physics, mathematics, molecular_biology, neuroscience


def test_quantity_conversion_checks_dimensions():
    assert convert(Quantity(1, "km"), "m").value == 1000
    assert convert(Quantity(1, "L"), "mL").value == pytest.approx(1000)
    with pytest.raises(ValueError, match="incompatible"):
        convert(Quantity(1, "m"), "s")


def test_math_evaluator_is_bounded_and_rejects_code_execution():
    assert mathematics.evaluate_expression("sqrt(x**2) + 2", {"x": -3}) == 5
    with pytest.raises(ValueError, match="unsupported"):
        mathematics.evaluate_expression("__import__('os').system('echo nope')")
    with pytest.raises(ValueError):
        mathematics.evaluate_expression("1 / 0")


def test_relativistic_calculations_match_reference_limits():
    assert fundamental_physics.lorentz_factor(0) == 1
    assert fundamental_physics.relativistic_kinetic_energy(1, 0) == 0
    with pytest.raises(ValueError):
        fundamental_physics.lorentz_factor(fundamental_physics.SPEED_OF_LIGHT_M_S)


def test_electrostatic_calculations():
    force = electromagnetism.coulomb_force_n(1e-6, 1e-6, 1)
    assert force == pytest.approx(8.9875517923e-3)
    assert electromagnetism.capacitor_energy_j(2, 3) == 9
    with pytest.raises(ValueError):
        electromagnetism.electric_field_n_c(1, 0)


def test_molecular_counts_and_concentration():
    assert molecular_biology.molarity_mol_litre(0.5, 1.0) == 0.5
    assert molecular_biology.molecule_count(1) == molecular_biology.AVOGADRO_CONSTANT_PER_MOL
    assert molecular_biology.amount_from_molecule_count(0) == 0
    with pytest.raises(ValueError):
        molecular_biology.molarity_mol_litre(1, 0)


def test_neuroscience_rate_measures_and_observation():
    assert neuroscience.firing_rate_hz(20, 2) == 10
    assert neuroscience.mean_population_rate_hz((10, 20), 2) == 7.5
    observation = neuroscience.NeuralObservation(neuroscience.NeuralScale.CIRCUIT, "rate", 12.0, "Hz", 3, "dataset:abc")
    assert observation.scale == neuroscience.NeuralScale.CIRCUIT
    with pytest.raises(ValueError):
        neuroscience.firing_rate_hz(4, 0)


def test_complexity_entropy_and_graph_summary():
    assert complexity.shannon_entropy((0.5, 0.5)) == pytest.approx(1.0)
    summary = complexity.graph_summary(("a", "b", "c"), (("a", "b"),))
    assert summary["weak_components"] == 2
    assert summary["directed_density"] == pytest.approx(1 / 6)
    with pytest.raises(ValueError):
        complexity.shannon_entropy((0.4, 0.4))
