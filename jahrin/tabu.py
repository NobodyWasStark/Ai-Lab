"""Member 3 (Jahrin) — Tabu Search starter stub (Next Update).

Branch: feature/tabu-search
Run from repository root:
    python -m jahrin.tabu
"""

from __future__ import annotations

from collections import deque
import random
from typing import Any

from shawn.config import DEFAULT_BUDGET
from shawn.quest import (
    Action,
    canonical_key,
    explain_quest,
    is_valid,
    neighbors,
    random_quest,
    score,
)
from shawn.state import make_scenario_state


def solve(
    state: dict[str, Any],
    seed: int = 42,
    budget: int = DEFAULT_BUDGET,
) -> tuple[list[Action], float, list[float]]:
    """Tabu Search solver (STARTER STUB — Next Update).

    Contract:
        Returns `(best_quest, best_score, history)` where `history` tracks the
        best score seen after each `score()` call and `len(history) <= budget`.

    TODO [Next Update - AI & Quest Integration] (Member 3 — Jahrin):
        1. Create `rng = random.Random(seed)`.
        2. Initialize `current = random_quest(state, rng=rng)`, evaluate
           `current_score = score(current, state)`, and set `best_quest = current`,
           `best_score = current_score`, `history = [best_score]`.
        3. Maintain a bounded tabu memory `tabu_list = deque(maxlen=20)` storing
           `canonical_key(quest)` to prevent cycling.
        4. Loop while `len(history) < budget`:
           a. Expand `cand_list = neighbors(current, state, rng=rng)`.
              Restart from `random_quest(state, rng=rng)` if `cand_list` is empty.
           b. Score candidates while `len(history) < budget`, updating global
              `best_quest`, `best_score`, and `history`.
           c. Move `current` to the best neighbor that is either not in `tabu_list`
              OR satisfies the aspiration criterion (`cand_score > best_score`).
           d. Append `canonical_key(current)` to `tabu_list`.
        5. Return `(best_quest, float(best_score), history)`.
    """
    _ = (state, seed, budget, deque, random, canonical_key, is_valid, neighbors, random_quest, score)
    return [], 0.0, []


if __name__ == "__main__":
    print("=== Member 3 (Jahrin) Tabu Search Starter Stub (Update 2) ===")
    s = make_scenario_state("pest_outbreak", seed=42)
    q, sc, hist = solve(s, seed=42, budget=DEFAULT_BUDGET)
    info = explain_quest(q, s)
    print(f"[Stub] actions={q} | score={sc:.2f} | calls={len(hist)} | status={info['status']}")
    print("TODO [Next Update]: Implement Tabu Search in jahrin/tabu.py.")
