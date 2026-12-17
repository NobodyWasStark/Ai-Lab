"""Member 2 (Sayeda) — Greedy Search starter stub (Next Update).

Branch: feature/greedy-search
Run from repository root:
    python -m sayeda.greedy
"""

from __future__ import annotations

from typing import Any

from shawn.config import CROP_CONFIG, CROPS, DEFAULT_BUDGET, GRID_SIZE
from shawn.quest import Action, action_energy_cost, explain_quest, is_valid, score
from shawn.state import make_scenario_state


def solve(
    state: dict[str, Any],
    seed: int = 42,
    budget: int = DEFAULT_BUDGET,
) -> tuple[list[Action], float, list[float]]:
    """Greedy Search solver (STARTER STUB — Next Update).

    Contract:
        Returns `(best_quest, best_score, history)` where `history` tracks the
        best score seen after each `score()` call and `len(history) <= budget`.

    TODO [Next Update - AI & Quest Integration] (Member 2 — Sayeda):
        1. Start with `current_quest: list[Action] = []` and evaluate
           `current_score = score(current_quest, state)` (1 budget call),
           initializing `best_quest = current_quest`, `best_score = current_score`,
           and `history = [best_score]`.
        2. While `len(history) < budget`:
           a. Enumerate all valid single candidate actions that pass
              `is_valid(current_quest + [action], state)`.
           b. For each candidate action (stopping if `len(history) >= budget`):
              - Evaluate `cand_score = score(current_quest + [action], state)`.
              - Update `best_score` / `best_quest` and append `best_score` to `history`.
              - Compute `gain = cand_score - current_score`.
              - Compute energy efficiency `ratio = gain / max(1, action_energy_cost(action))`.
           c. Select the candidate action with maximum `ratio` where `gain > 0`.
           d. Stop early if no candidate improves `current_score`.
           e. Append the winning action to `current_quest` and update `current_score`.
        3. Return `(best_quest, float(best_score), history)`.
    """
    _ = (state, seed, budget, CROP_CONFIG, CROPS, GRID_SIZE, action_energy_cost, is_valid, score)
    return [], 0.0, []


if __name__ == "__main__":
    print("=== Member 2 (Sayeda) Greedy Search Starter Stub (Update 2) ===")
    s = make_scenario_state("drought", seed=42)
    q, sc, hist = solve(s, seed=42, budget=DEFAULT_BUDGET)
    info = explain_quest(q, s)
    print(f"[Stub] actions={q} | score={sc:.2f} | calls={len(hist)} | status={info['status']}")
    print("TODO [Next Update]: Implement Greedy Search in sayeda/greedy.py.")
