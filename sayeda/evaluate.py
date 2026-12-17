"""Member 2 (Sayeda) — Benchmark evaluation CLI starter stub (Next Update).

Branch: feature/greedy-search
Run from repository root:
    python -m sayeda.evaluate --quick
    python -m sayeda.evaluate --milestone35
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable

from jahrin.tabu import solve as tabu_solve
from karishma.beam import solve as beam_solve
from sayeda.greedy import solve as greedy_solve
from shawn.baselines import solve as random_solve
from shawn.config import DEFAULT_BUDGET
from shawn.state import SCENARIOS, make_scenario_state

SolverFn = Callable[[dict[str, Any], int, int], tuple[list[Any], float, list[float]]]

SOLVERS: dict[str, SolverFn] = {
    "random": random_solve,
    "greedy": greedy_solve,
    "tabu": tabu_solve,
    "beam": beam_solve,
}

OUTPUT_DIR = Path("outputs")


def run_evaluation(
    scenarios: tuple[str, ...],
    seeds: list[int],
    budget: int = DEFAULT_BUDGET,
) -> None:
    """Run benchmark suite across scenarios and seeds (STARTER STUB — Next Update).

    TODO [Next Update - AI & Quest Integration] (Member 2 — Sayeda):
        1. Create `outputs/` directory (`OUTPUT_DIR.mkdir(parents=True, exist_ok=True)`).
        2. Loop over 5 scenarios x 30 seeds (or CLI subset):
           a. Build `state = make_scenario_state(scenario, seed=seed)`.
           b. Run each `(algo_name, solver_fn)` in `SOLVERS.items()` with `(state, seed, budget)`.
           c. Record scenario, seed, algo, best_score, energy_used, runtime_ms, calls.
           d. Collect per-call convergence `history` lists for `jahrin/plots.py`.
        3. Export results to `outputs/results.csv` (pandas) and `outputs/histories.json` (json).
        4. Print a clean scenario x algorithm mean +/- std summary table.
    """
    _ = (json, OUTPUT_DIR, make_scenario_state)
    print(
        f"[Starter Stub] Update 2 benchmark will evaluate {list(SOLVERS.keys())} on "
        f"{len(scenarios)} scenario(s) x {len(seeds)} seed(s) (budget={budget})."
    )
    print("TODO [Next Update]: Implement full 5 scenarios x 30 seeds evaluation and CSV/JSON export.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sprout Energy AI benchmark evaluator (Update 2).")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Quick smoke benchmark (2 scenarios x 3 seeds, budget=300).",
    )
    parser.add_argument(
        "--milestone35",
        action="store_true",
        help="Milestone evaluation (all 5 scenarios x 10 seeds, budget=2000).",
    )
    parser.add_argument(
        "--budget",
        type=int,
        default=DEFAULT_BUDGET,
        help="Maximum score() calls per solver run (default: 2000).",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.quick:
        run_evaluation(scenarios=("drought", "pest_outbreak"), seeds=[1, 2, 3], budget=300)
    elif args.milestone35:
        run_evaluation(scenarios=SCENARIOS, seeds=list(range(1, 11)), budget=args.budget)
    else:
        run_evaluation(scenarios=SCENARIOS, seeds=list(range(1, 31)), budget=args.budget)
