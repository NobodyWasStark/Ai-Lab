"""Member 1 (Shawn) — AI Random Baseline starter stub (Next Update).

Branch: feature/core-simulation
Run from repository root:
    python -m shawn.baselines
"""

from __future__ import annotations

import random
from typing import Any

from shawn.config import DEFAULT_BUDGET
from shawn.quest import Action, explain_quest, random_quest, score
from shawn.state import make_scenario_state


def solve(
    state: dict[str, Any],
    seed: int = 42,
    budget: int = DEFAULT_BUDGET,
) -> tuple[list[Action], float, list[float]]:
    """Random Search baseline solver (STARTER STUB — Next Update).

    Contract:
        Returns `(best_quest, best_score, history)` where `history` tracks the
        best score seen after each `score()` call and `len(history) <= budget`.

    TODO [Next Update - AI & Quest Integration]:
        1. Create `rng = random.Random(seed)`.
        2. Loop `budget` times:
           - Sample a valid candidate via `cand = random_quest(state, rng=rng)`.
           - Evaluate `cand_score = score(cand, state)`.
           - Track global `best_quest` and `best_score` and append `best_score` to `history`.
        3. Return `(best_quest, float(best_score), history)`.
    """
    _ = (state, seed, budget, random, random_quest, score)
    return [], 0.0, []


if __name__ == "__main__":
    print("=== Member 1 (Shawn) Random Baseline Starter Stub (Update 2) ===")
    s = make_scenario_state("drought", seed=42)
    q, sc, hist = solve(s, seed=42, budget=DEFAULT_BUDGET)
    info = explain_quest(q, s)
    print(f"[Stub] actions={q} | score={sc:.2f} | calls={len(hist)} | status={info['status']}")
    print("TODO [Next Update]: Implement Random Search baseline after shawn/quest.py scoring is live.")
