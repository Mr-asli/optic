# Scientific Domain Foundations

OPTIC 0.5.0 includes small, deterministic, unit-tested calculations for six domains. They establish typed numerical conventions and safe computational entry points. They are not comprehensive scientific simulators.

## Shared units

`optic_core.science.units` provides a small SI-oriented unit registry and dimension-checked conversion for length, mass, time, current, amount, frequency, force, energy, charge, voltage, capacitance and volume. Conversion rejects incompatible dimensions and non-finite quantities. It does not implement a general symbolic unit algebra.

## Domain modules

| Module | Implemented calculations or records | Scope caveat |
|---|---|---|
| `neuroscience` | `NeuralObservation` with explicit scale/provenance; firing rate and mean population rate | Descriptive recording measures, not a neural simulator or cognitive model |
| `fundamental_physics` | Lorentz factor, relativistic kinetic energy and Newtonian kinetic energy | Scalar idealized formulas with SI input; no field solver or many-body simulator |
| `mathematics` | Restricted arithmetic expression parser/evaluator and syntax validator | Does not provide a complete CAS or theorem prover |
| `electromagnetism` | Coulomb force, point-charge electric field and ideal capacitor energy | Vacuum electrostatic reference calculations only |
| `molecular_biology` | Molarity, molecule count and amount conversion using the defined Avogadro constant | Basic dimensional counting, not molecular dynamics or biochemical pathway simulation |
| `complexity` | Shannon entropy and simple directed-graph summary/weak components | No general complexity-class analysis or causal inference |

## Numerical policy

All scientific function parameters state their unit in the name or documentation (for example, `mass_kg`, `speed_m_s`, `separation_m`). Inputs must be finite and satisfy their mathematical domains. Where practical, invalid domains raise `ValueError`; incompatible dimensions are rejected instead of guessed. Overflow and extreme-value behavior must be tested before expanding any formula's intended range.

## How to extend a domain

Add a domain-specific model with assumptions, units, validity range and provenance; implement the smallest useful computation; create reference-value and boundary tests; compare against an independent source or trusted implementation; and register limitations. A module or class name alone does not count as a scientific capability. Large dependencies or full-resolution simulations require a concrete use case, performance budget and reproducible validation dataset.
