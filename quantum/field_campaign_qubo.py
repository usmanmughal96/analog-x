#!/usr/bin/env python3
"""Build and exactly benchmark a QUBO for a small ANALOG-X field-site portfolio.

The input priorities, tags and cost units are scenario assumptions. They are not
scientific analog scores, measured travel costs or field-access approvals.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
from pathlib import Path
from typing import Any


def _add_term(terms: dict[tuple[int, int], float], i: int, j: int, value: float) -> None:
    key = (i, i) if i == j else (min(i, j), max(i, j))
    terms[key] = terms.get(key, 0.0) + float(value)


def _add_square(
    terms: dict[tuple[int, int], float],
    constant: float,
    coefficients: dict[int, int],
    target: int,
    penalty: float,
) -> float:
    """Add penalty * (sum(coeff[i] * x[i]) - target)^2 to a QUBO."""
    constant += penalty * target * target
    entries = sorted(coefficients.items())
    for i, weight in entries:
        _add_term(terms, i, i, penalty * (weight * weight - 2 * target * weight))
    for offset, (i, wi) in enumerate(entries):
        for j, wj in entries[offset + 1 :]:
            _add_term(terms, i, j, 2 * penalty * wi * wj)
    return constant


def portfolio_objective_coefficients(problem: dict[str, Any]) -> dict[str, Any]:
    """Return the unpenalized site-selection objective used by feasible QUBO states.

    The mixed-integer baseline uses hard cardinality and budget constraints, so it
    must optimize the mission objective without the QUBO's soft penalty terms.
    """
    sites = problem.get("sites", [])
    objective_weights = {
        str(key): float(value)
        for key, value in problem.get("mission_objectives", {}).items()
    }
    priority_weight = float(problem.get("priority_weight", 1.0))
    information_gain_weight = float(problem.get("information_gain_weight", 0.0))
    if not math.isfinite(information_gain_weight) or information_gain_weight < 0:
        raise ValueError("information_gain_weight must be finite and non-negative")
    complementarity_weight = float(problem.get("complementarity_weight", 0.35))
    redundancy_weight = float(problem.get("redundancy_weight", 0.45))
    same_family_penalty = float(problem.get("same_family_penalty", 0.75))

    linear = []
    for site in sites:
        tags = sorted({str(tag) for tag in site.get("objective_tags", [])})
        coverage_reward = math.fsum(objective_weights.get(tag, 0.0) for tag in tags)
        priority = float(site.get("planning_priority", 1.0))
        information_gain = float(site.get("expected_information_gain_nats", 0.0))
        if not math.isfinite(information_gain) or information_gain < 0:
            raise ValueError("expected_information_gain_nats must be finite and non-negative")
        linear.append(-(
            priority_weight * priority
            + coverage_reward
            + information_gain_weight * information_gain
        ))

    pairwise = []
    for i, left in enumerate(sites):
        left_tags = set(str(tag) for tag in left.get("objective_tags", []))
        for j in range(i + 1, len(sites)):
            right = sites[j]
            right_tags = set(str(tag) for tag in right.get("objective_tags", []))
            unique_weight = math.fsum(
                objective_weights.get(tag, 1.0) for tag in sorted(left_tags ^ right_tags)
            )
            shared_weight = math.fsum(
                objective_weights.get(tag, 1.0) for tag in sorted(left_tags & right_tags)
            )
            synergy = (
                complementarity_weight * unique_weight
                - redundancy_weight * shared_weight
            )
            if left.get("environment_family") == right.get("environment_family"):
                synergy -= same_family_penalty
            pairwise.append({"i": i, "j": j, "coefficient": -synergy})

    return {"linear": linear, "pairwise": pairwise}


def evaluate_portfolio_objective(
    problem: dict[str, Any], selected_indices: list[int] | tuple[int, ...]
) -> float:
    """Evaluate the same unpenalized minimization objective on a feasible site set."""
    coefficients = portfolio_objective_coefficients(problem)
    selected = set(selected_indices)
    value = sum(
        coefficient for index, coefficient in enumerate(coefficients["linear"])
        if index in selected
    )
    value += sum(
        float(term["coefficient"])
        for term in coefficients["pairwise"]
        if int(term["i"]) in selected and int(term["j"]) in selected
    )
    return float(value)


def build_model(problem: dict[str, Any]) -> dict[str, Any]:
    sites = problem.get("sites", [])
    objectives = problem.get("mission_objectives", {})
    selected_count = int(problem.get("selected_site_count", 0))
    budget = int(problem.get("budget_units", 0))
    if not sites:
        raise ValueError("At least one candidate site is required")
    if len({s.get("id") for s in sites}) != len(sites) or any(not s.get("id") for s in sites):
        raise ValueError("Candidate site IDs must be present and unique")
    if selected_count < 1 or selected_count > len(sites):
        raise ValueError("selected_site_count must be between 1 and the number of sites")
    if budget < 0:
        raise ValueError("budget_units cannot be negative")
    for site in sites:
        if int(site.get("cost_units", -1)) < 0:
            raise ValueError("Every site must have a non-negative integer cost_units")
        if not isinstance(site.get("objective_tags", []), list):
            raise ValueError("objective_tags must be a list")

    variable_order = [
        {"index": i, "name": "site:" + str(site["id"]), "kind": "site", "site_id": site["id"]}
        for i, site in enumerate(sites)
    ]
    slack_weights = [1 << bit for bit in range(budget.bit_length())]
    for weight in slack_weights:
        variable_order.append({
            "index": len(variable_order),
            "name": "budget_slack:" + str(weight),
            "kind": "budget_slack",
            "weight": weight,
        })

    terms: dict[tuple[int, int], float] = {}
    constant = 0.0
    objective_weights = {str(k): float(v) for k, v in objectives.items()}
    priority_weight = float(problem.get("priority_weight", 1.0))
    complementarity_weight = float(problem.get("complementarity_weight", 0.35))
    redundancy_weight = float(problem.get("redundancy_weight", 0.45))
    same_family_penalty = float(problem.get("same_family_penalty", 0.75))

    # Shared, unpenalized objective terms keep the QUBO and the hard-constrained
    # classical mixed-integer baseline aligned on every feasible portfolio.
    objective_coefficients = portfolio_objective_coefficients(problem)
    for i, coefficient in enumerate(objective_coefficients["linear"]):
        _add_term(terms, i, i, coefficient)
    for item in objective_coefficients["pairwise"]:
        _add_term(terms, int(item["i"]), int(item["j"]), float(item["coefficient"]))

    cardinality_penalty = float(problem.get("cardinality_penalty", 1000.0))
    budget_penalty = float(problem.get("budget_penalty", 1000.0))
    constant = _add_square(
        terms,
        constant,
        {i: 1 for i in range(len(sites))},
        selected_count,
        cardinality_penalty,
    )

    budget_coefficients = {
        i: int(site["cost_units"]) for i, site in enumerate(sites)
    }
    for offset, weight in enumerate(slack_weights):
        budget_coefficients[len(sites) + offset] = weight
    constant = _add_square(terms, constant, budget_coefficients, budget, budget_penalty)

    return {
        "schema_version": "1.0.0",
        "problem_name": str(problem.get("problem_name", "ANALOG-X field campaign site portfolio")),
        "sites": sites,
        "mission_objectives": objective_weights,
        "selected_site_count": selected_count,
        "budget_units": budget,
        "variable_order": variable_order,
        "qubo_constant": constant,
        "qubo_terms": [
            {"i": i, "j": j, "coefficient": value}
            for (i, j), value in sorted(terms.items())
            if abs(value) > 1e-12
        ],
        "assumptions": {
            "priority_weight": priority_weight,
            "information_gain_weight": float(problem.get("information_gain_weight", 0.0)),
            "information_gain_semantics": "Optional reward for independently validated expected information gain in nats. Zero by default; the weight is a human-declared planning preference, not learned suitability.",
            "complementarity_weight": complementarity_weight,
            "redundancy_weight": redundancy_weight,
            "same_family_penalty": same_family_penalty,
            "cardinality_penalty": cardinality_penalty,
            "budget_penalty": budget_penalty,
            "budget_encoding": "Integer slack bits encode budget minus selected site cost; a zero squared-penalty residual is required.",
            "interpretation": "Planning scenario only. Site tags and priorities are not independent validation labels, analog scores, field-access approvals or measured expedition costs.",
        },
    }


def evaluate_energy(model: dict[str, Any], bits: list[int]) -> float:
    if len(bits) != len(model["variable_order"]) or any(bit not in (0, 1) for bit in bits):
        raise ValueError("Assignment must contain one binary value per QUBO variable")
    value = float(model["qubo_constant"])
    for term in model["qubo_terms"]:
        value += term["coefficient"] * bits[term["i"]] * bits[term["j"]]
    return value


def assignment_for_sites(model: dict[str, Any], site_indices: tuple[int, ...]) -> list[int]:
    sites = model["sites"]
    chosen = set(site_indices)
    bits = [1 if i in chosen else 0 for i in range(len(sites))]
    remaining = model["budget_units"] - sum(int(sites[i]["cost_units"]) for i in chosen)
    if remaining < 0:
        raise ValueError("Selected sites exceed the campaign budget")
    for item in model["variable_order"][len(sites):]:
        weight = int(item["weight"])
        bit = 1 if remaining & weight else 0
        bits.append(bit)
    represented = sum(
        int(item["weight"]) * bits[item["index"]]
        for item in model["variable_order"][len(sites):]
    )
    if represented != remaining:
        raise ValueError("Budget slack could not be represented by the configured binary variables")
    return bits


def solve_exact(model: dict[str, Any]) -> dict[str, Any]:
    """Exact feasible-subset baseline for small research portfolios."""
    sites = model["sites"]
    k = model["selected_site_count"]
    budget = model["budget_units"]
    best: tuple[float, tuple[int, ...], list[int]] | None = None
    combinations_checked = 0
    feasible_count = 0
    for indices in itertools.combinations(range(len(sites)), k):
        combinations_checked += 1
        cost = sum(int(sites[i]["cost_units"]) for i in indices)
        if cost > budget:
            continue
        feasible_count += 1
        bits = assignment_for_sites(model, indices)
        energy = evaluate_energy(model, bits)
        if best is None or energy < best[0]:
            best = (energy, indices, bits)
    if best is None:
        raise ValueError("No site portfolio satisfies both selected_site_count and budget_units")
    energy, indices, bits = best
    chosen = [sites[i] for i in indices]
    total_cost = sum(int(site["cost_units"]) for site in chosen)
    covered = sorted({tag for site in chosen for tag in site.get("objective_tags", [])})
    required = set(model["mission_objectives"])
    return {
        "solver": "exact_classical_enumeration",
        "status": "optimal_for_this_finite_input",
        "selected_sites": [{"id": s["id"], "name": s.get("name", s["id"])} for s in chosen],
        "selected_site_count": len(chosen),
        "budget_units": budget,
        "selected_cost_units": total_cost,
        "budget_feasible": total_cost <= budget,
        "covered_objective_tags": covered,
        "required_objectives_covered": sorted(required & set(covered)),
        "uncovered_required_objectives": sorted(required - set(covered)),
        "qubo_energy": energy,
        "binary_assignment": bits,
        "combinations_checked": combinations_checked,
        "feasible_combinations": feasible_count,
        "interpretation": "Exact optimum only for the supplied candidate set, planning assumptions and QUBO coefficients. It is not a globally optimal field campaign or a scientific analog ranking.",
    }


def to_pauli_terms(model: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert QUBO x_i terms to the diagonal Z-basis Hamiltonian for Qiskit."""
    n = len(model["variable_order"])
    coefficients: dict[str, float] = {}

    def add(z_indices: tuple[int, ...], coefficient: float) -> None:
        chars = ["I"] * n
        for index in z_indices:
            chars[n - 1 - index] = "Z"
        label = "".join(chars)
        coefficients[label] = coefficients.get(label, 0.0) + float(coefficient)

    identity = "I" * n
    add((), float(model["qubo_constant"]))
    for term in model["qubo_terms"]:
        i, j, q = int(term["i"]), int(term["j"]), float(term["coefficient"])
        if i == j:
            add((), q / 2.0)
            add((i,), -q / 2.0)
        else:
            add((), q / 4.0)
            add((i,), -q / 4.0)
            add((j,), -q / 4.0)
            add((i, j), q / 4.0)
    return [
        {"pauli": label, "coefficient": value}
        for label, value in sorted(coefficients.items())
        if abs(value) > 1e-12
    ]


def evaluate_pauli_basis(pauli_terms: list[dict[str, Any]], bits: list[int]) -> float:
    n = len(bits)
    total = 0.0
    for term in pauli_terms:
        product = float(term["coefficient"])
        label = term["pauli"]
        if len(label) != n:
            raise ValueError("Pauli label width does not match assignment")
        for position, symbol in enumerate(label):
            if symbol == "Z":
                qubit_index = n - 1 - position
                product *= 1.0 - 2.0 * bits[qubit_index]
        total += product
    return total


def build_report(problem: dict[str, Any]) -> dict[str, Any]:
    model = build_model(problem)
    exact = solve_exact(model)
    return {
        "schema_version": "1.0.0",
        "problem_name": model["problem_name"],
        "status": "classical_baseline_completed_quantum_hardware_not_run",
        "quantum_speedup_claimed": False,
        "model": model,
        "pauli_terms_for_qiskit": to_pauli_terms(model),
        "classical_exact_baseline": exact,
        "next_quantum_step": "Run the same Hamiltonian with QAOA, validate sampled bitstrings against the hard constraints, and compare feasibility, objective quality, runtime, circuit depth and sampling variability with this exact baseline.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="quantum/examples/pakistan_field_campaign.json")
    parser.add_argument("--output", default="quantum/field_campaign_qubo_report.json")
    args = parser.parse_args()
    problem = json.loads(Path(args.input).read_text(encoding="utf-8"))
    report = build_report(problem)
    Path(args.output).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["classical_exact_baseline"], indent=2))


if __name__ == "__main__":
    main()
