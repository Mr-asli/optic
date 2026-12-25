from __future__ import annotations

import math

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
    assert electromagnetism.capacitor_energy_j(2, 3) == pytest.approx(9.0, rel=1e-15)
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


def test_scientific_calculators_avoid_intermediate_overflow_and_underflow():
    # The exact result is representable even though the direct intermediate
    # products/squares (q1*q2 and distance**2) underflow to zero.
    recovered_force = electromagnetism.coulomb_force_n(1e-200, 1e-200, 1e-323)
    assert recovered_force > 0.0
    expected_force = math.exp(math.log(electromagnetism.COULOMB_CONSTANT_N_M2_C2) + 2 * math.log(1e-200) - 2 * math.log(1e-323))
    assert recovered_force == pytest.approx(expected_force, rel=1e-12)

    # A tiny capacitance paired with a large voltage has a finite energy even
    # though voltage**2 alone is outside the float range.
    assert electromagnetism.capacitor_energy_j(1e-308, 1e308) == pytest.approx(5e307, rel=1e-12)
    assert fundamental_physics.newtonian_kinetic_energy(1e-308, 1e308) == pytest.approx(5e307, rel=1e-12)

    # gamma - 1 loses precision for low speeds in the direct formula.
    low_speed_energy = fundamental_physics.relativistic_kinetic_energy(1.0, 1e-9)
    assert low_speed_energy == pytest.approx(0.5e-18, rel=1e-12)


def test_scientific_calculators_raise_overflow_for_unrepresentable_results():
    with pytest.raises(OverflowError, match="Coulomb force"):
        electromagnetism.coulomb_force_n(1e308, 1e308, 1.0)
    with pytest.raises(OverflowError, match="Newtonian kinetic energy"):
        fundamental_physics.newtonian_kinetic_energy(1e308, 1e308)


def test_scientific_calculators_reject_unrepresentable_integer_inputs_cleanly():
    huge_integer = 10 ** 400
    with pytest.raises(ValueError, match="finite real number"):
        electromagnetism.coulomb_force_n(huge_integer, 1, 1)
    with pytest.raises(ValueError, match="finite real number"):
        fundamental_physics.lorentz_factor(huge_integer)


def test_scaled_scientific_product_preserves_signed_zero():
    from optic_core.science.domains._numeric import scaled_product_ratio

    negative_zero = scaled_product_ratio((-0.0, 3.0), operation="signed zero")
    assert negative_zero == 0.0
    assert math.copysign(1.0, negative_zero) == -1.0


def test_math_expression_validation_and_numeric_guards():
    assert mathematics.evaluate_expression("sin(pi/2)", {"pi": math.pi}) == pytest.approx(1.0)
    assert mathematics.evaluate_expression("-2 + +3") == 1
    assert mathematics.validate_expression("sqrt(x) + abs(y)") == ("x", "y")
    with pytest.raises(ValueError, match="variables"):
        mathematics.evaluate_expression("x", {str(i): i for i in range(101)})
    for expression in ("", "x" * 2_001, "1 ** 101", "True", "x", "sqrt()", "sqrt(x, y)", "1e309", "2 ** 1000"):
        with pytest.raises(ValueError):
            mathematics.evaluate_expression(expression)
    for variables in ({"bad-name": 1}, {"x": True}, {"x": float("inf")}, {"x": "1"}):
        with pytest.raises(ValueError):
            mathematics.evaluate_expression("x", variables)
    for expression in ("", "1 +", "__import__('os')", "sqrt(x, y)", "True", "1e309"):
        with pytest.raises(ValueError):
            mathematics.validate_expression(expression)


def test_complexity_metrics_reject_invalid_probabilities_and_graphs():
    for probabilities in ((), (0.5,), (True, 0), (-0.1, 1.1), (float("nan"), 0), (0.5, 0.6)):
        with pytest.raises(ValueError):
            complexity.shannon_entropy(probabilities)
    with pytest.raises(ValueError):
        complexity.shannon_entropy((1.0,), base=1)
    assert complexity.shannon_entropy((1.0, 0.0)) == 0
    assert complexity.graph_summary([], []) == {
        "nodes": 0, "edges": 0, "weak_components": 0,
        "mean_out_degree": 0.0, "directed_density": 0.0,
    }
    for nodes, edges in (([1, 1], []), ([[1]], []), ([1], [(1, 1)]), ([1], [(1, 2)]), ([1], [(None, 1)]), ([1], [(1,)])):
        with pytest.raises(ValueError):
            complexity.graph_summary(nodes, edges)
    assert complexity.graph_summary((1, 2), ((1, 2), (1, 2)))["edges"] == 1


def test_neuroscience_validation_edges():
    with pytest.raises(ValueError):
        neuroscience.NeuralObservation("invalid", "rate", 1, "Hz", 1, "source")
    for kwargs in (
        {"measure": "", "value": 1, "unit": "Hz", "sample_count": 1, "provenance": "src"},
        {"measure": "rate", "value": True, "unit": "Hz", "sample_count": 1, "provenance": "src"},
        {"measure": "rate", "value": float("inf"), "unit": "Hz", "sample_count": 1, "provenance": "src"},
        {"measure": "rate", "value": 1, "unit": "", "sample_count": 1, "provenance": "src"},
        {"measure": "rate", "value": 1, "unit": "Hz", "sample_count": True, "provenance": "src"},
        {"measure": "rate", "value": 1, "unit": "Hz", "sample_count": 1, "provenance": ""},
    ):
        with pytest.raises(ValueError):
            neuroscience.NeuralObservation(scale="cellular", **kwargs)
    for args in ((True, 1), (-1, 1), (1, True), (1, float("nan")), (1, 0)):
        with pytest.raises(ValueError):
            neuroscience.firing_rate_hz(*args)
    for counts in ((), (True,), (-1,), (1, 2.0)):
        with pytest.raises(ValueError):
            neuroscience.mean_population_rate_hz(counts, 1)


def test_molecular_and_unit_validation_edges():
    for args in ((True, 1), (1, False), (float("nan"), 1), (-1, 1), (1, 0)):
        with pytest.raises(ValueError):
            molecular_biology.molarity_mol_litre(*args)
    for amount in (True, -1, float("inf"), "1"):
        with pytest.raises(ValueError):
            molecular_biology.molecule_count(amount)
    for count in (True, -1, 1.5):
        with pytest.raises(ValueError):
            molecular_biology.amount_from_molecule_count(count)
    from optic_core.science.units import Unit, Quantity, convert
    for symbol, dim, scale in (("", (1, 0, 0, 0, 0), 1), ("x", (1, 2), 1), ("x", (1, 0, 0, 0, 0), 0), ("x", (True, 0, 0, 0, 0), 1)):
        with pytest.raises(ValueError):
            Unit(symbol, dim, scale)
    with pytest.raises(ValueError):
        Quantity(True, "m")
    with pytest.raises(ValueError):
        Quantity(1, "unknown")
    with pytest.raises(TypeError):
        convert("1m", "m")
    with pytest.raises(ValueError):
        convert(Quantity(1, "m"), "unknown")
