"""Member 3 (Jahrin) — Matplotlib plotting starter stub (Next Update).

Branch: feature/tabu-search
Run from repository root:
    python -m jahrin.plots
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

OUTPUT_DIR = Path("outputs")


def plot_convergence(histories_path: Path = OUTPUT_DIR / "histories.json") -> None:
    """Plot best score vs score() calls per algorithm (STARTER STUB — Next Update).

    TODO [Next Update - AI & Quest Integration] (Member 3 — Jahrin):
        1. Load `outputs/histories.json` written by `sayeda/evaluate.py`.
        2. For each scenario, compute mean +/- std convergence curves across seeds
           for `random`, `greedy`, `tabu`, and `beam`.
        3. Plot x = score() calls (1..budget), y = best score so far, with shaded
           error bands and clear legend.
        4. Save figures to `outputs/convergence_<scenario>.png`.
    """
    _ = (json, plt)
    print(f"[Starter Stub] Convergence plot will read: {histories_path}")


def plot_scenario_bars(results_path: Path = OUTPUT_DIR / "results.csv") -> None:
    """Plot grouped bar charts of final score by scenario & algorithm (STARTER STUB).

    TODO [Next Update - AI & Quest Integration] (Member 3 — Jahrin):
        1. Load `outputs/results.csv` with `pd.read_csv(results_path)`.
        2. Group by `(scenario, algo)` to calculate mean and std of `best_score`.
        3. Render grouped bar chart with error bars across all 5 scenarios.
        4. Save figure to `outputs/scenario_comparison.png`.
    """
    _ = (pd, plt)
    print(f"[Starter Stub] Scenario bar chart will read: {results_path}")


if __name__ == "__main__":
    print("=== Member 3 (Jahrin) Plots Starter Stub (Update 2) ===")
    if not OUTPUT_DIR.exists():
        print(f"No '{OUTPUT_DIR}/' directory yet — run `python -m sayeda.evaluate` in Update 2.")
    plot_convergence()
    plot_scenario_bars()
