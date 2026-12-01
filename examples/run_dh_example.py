"""Run the standalone 48-hour district-heating dispatch demonstration.

Usage from the repository root, after installation:
    python examples/run_dh_example.py

All quantities and prices are synthetic; this is a functional demonstration,
not a calibrated model of an actual district-heating network.
"""
from pathlib import Path
import sys

# Editable installation (`python -m pip install -e .`) makes this package importable.
from dispatch_priority.benchmark import run_case

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "benchmark.json"
OUTPUT = ROOT / "outputs" / "dh_example"


def main():
    for case in ("calculated", "mixed"):
        result = run_case(CONFIG, case, OUTPUT)
        print(f"\n{case.upper()} scenario")
        print(f"  Heat delivered: {result['demand_mwh']:.2f} MWh")
        for name, energy in result["heat_mwh"].items():
            selection = result["priority_levels"][name]
            rank = result["priority_ranks"][name]
            description = "unranked" if rank is None else f"rank {rank}"
            print(f"  {name:8s}: {energy:8.2f} MWh | {selection} ({description})")
        print(f"  Economic optimum: EUR {result['original_economic_optimum_eur']:.2f}")
        print(f"  Final actual cost: EUR {result['final_actual_operating_cost_eur']:.2f}")
        print(f"  Cost increase:     EUR {result['priority_cost_increase_eur']:.2f}")
        print(f"  Economic cap residual: EUR {result['economic_cost_cap_residual_eur']:.6f}")
    print(f"\nResults saved in: {OUTPUT}")


if __name__ == "__main__":
    main()
