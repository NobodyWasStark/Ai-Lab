"""Shared action tuple rules, validation helpers, and Update 2 AI/Quest stubs.

Action tuple formats:
    ("plant", (r, c), crop)
    ("water", (r, c), None)
    ("harvest", (r, c), None)
    ("fertilize", (r, c), None)
    ("scarecrow", (r, c), None)
    ("sprinkler", (r, c), None)
    ("clear", (r, c), None)
    ("refill_water", None, None)
    ("buy_seed", crop, qty)
    ("buy_supply", item, qty)
    ("buy_upgrade", upgrade_name, None)
    ("eat_snack", None, None)
    ("sell", None, crop)
    ("sell_all", None, crop)

Pure Python stdlib only — never import pygame here.
"""

from __future__ import annotations

import random
from typing import Any

from shawn.config import (
    BUY_ENERGY_COST,
    CLEAR_ENERGY_COST,
    CROP_CONFIG,
    EAT_SNACK_ENERGY_COST,
    FERTILIZE_ENERGY_COST,
    GRID_SIZE,
    HARVEST_ENERGY_COST,
    MAX_NEIGHBORS,
    REFILL_WATER_ENERGY_COST,
    SCARECROW_ENERGY_COST,
    SCORE_ROLLOUTS,
    SELL_ENERGY_COST,
    SPRINKLER_ENERGY_COST,
    SUPPLY_CONFIG,
    UPGRADE_CONFIG,
    WATER_ENERGY_COST,
    WATER_UNIT_COST,
)

Action = tuple[str, Any, Any]
Quest = list[Action]


def _is_valid_coord(pos: Any) -> bool:
    """Return True iff `pos` is a valid `(r, c)` integer coordinate inside the grid."""
    if not isinstance(pos, tuple) or len(pos) != 2:
        return False
    r, c = pos
    if isinstance(r, bool) or isinstance(c, bool):
        return False
    if not isinstance(r, int) or not isinstance(c, int):
        return False
    return 0 <= r < GRID_SIZE and 0 <= c < GRID_SIZE


def _is_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _action_sort_key(action: Action) -> tuple[str, str, str]:
    """Total ordering key for any action tuple (safe across None, tuples, strs, ints)."""
    kind, arg1, arg2 = action
    if isinstance(arg1, tuple) and len(arg1) == 2:
        s1 = f"({arg1[0]:02d},{arg1[1]:02d})"
    elif arg1 is None:
        s1 = ""
    else:
        s1 = str(arg1)
    s2 = "" if arg2 is None else str(arg2)
    return (str(kind), s1, s2)


def canonical_key(quest: list[Action] | tuple[Action, ...]) -> tuple[Action, ...]:
    """Return an order-independent, hashable canonical tuple for a quest."""
    return tuple(sorted(quest, key=_action_sort_key))


def action_energy_cost(action: Action) -> int:
    """Return the energy cost of a single action tuple."""
    if not isinstance(action, tuple) or len(action) != 3:
        raise ValueError(f"Invalid action tuple: {action!r}")

    kind, _arg1, arg2 = action
    if kind == "plant":
        if arg2 not in CROP_CONFIG:
            raise ValueError(f"Unknown crop in plant action: {arg2!r}")
        return int(CROP_CONFIG[arg2]["energy_plant"])
    if kind == "water":
        return WATER_ENERGY_COST
    if kind == "harvest":
        return HARVEST_ENERGY_COST
    if kind == "fertilize":
        return FERTILIZE_ENERGY_COST
    if kind == "scarecrow":
        return SCARECROW_ENERGY_COST
    if kind == "sprinkler":
        return SPRINKLER_ENERGY_COST
    if kind == "clear":
        return CLEAR_ENERGY_COST
    if kind == "refill_water":
        return REFILL_WATER_ENERGY_COST
    if kind in ("buy_seed", "buy_supply", "buy_upgrade"):
        return BUY_ENERGY_COST
    if kind == "eat_snack":
        return EAT_SNACK_ENERGY_COST
    if kind in ("sell", "sell_all"):
        return SELL_ENERGY_COST

    raise ValueError(f"Unknown action kind: {kind!r}")


def is_valid(quest: list[Action] | tuple[Action, ...], state: dict[str, Any]) -> bool:
    """Return True iff `quest` satisfies all resource, unlock, coordinate, and plot rules.

    Validates all 14 farming & market action types without mutating `state`.
    Supports order-independent `plant` + `water` pairing on the same plot.
    """
    if not isinstance(quest, (list, tuple)):
        return False

    plots_orig = state.get("plots", {})
    plots = {coord: dict(p) for coord, p in plots_orig.items()}
    inventory = dict(state.get("inventory", {}))
    seeds = dict(state.get("seeds", {}))
    supplies = dict(state.get("supplies", {}))
    upgrades = dict(state.get("upgrades", {}))
    prices = dict(state.get("prices", {}))
    unlocked_crops = set(state.get("unlocked_crops", ("wheat",)))

    level = int(state.get("level", 1))
    gold = int(state.get("gold", 0))
    water = int(state.get("water", 0))
    energy = int(state.get("energy", 0))
    max_water = int(state.get("max_water", 12))
    max_energy = int(state.get("max_energy", 20))

    # Track per-plot actions so duplicate plot actions are rejected
    seen_plot_actions: set[tuple[str, tuple[int, int]]] = set()
    planted_in_quest: set[tuple[int, int]] = set()
    deferred_water_checks: list[tuple[int, int]] = []

    for action in quest:
        if not isinstance(action, tuple) or len(action) != 3:
            return False

        kind, arg1, arg2 = action

        try:
            e_cost = action_energy_cost(action)
        except ValueError:
            return False

        if energy < e_cost:
            return False

        if kind == "plant":
            pos, crop = arg1, arg2
            if not _is_valid_coord(pos) or crop not in CROP_CONFIG:
                return False
            if crop not in unlocked_crops or level < int(CROP_CONFIG[crop]["unlock_level"]):
                return False
            if seeds.get(crop, 0) <= 0:
                return False
            plot = plots.get(pos)
            if plot is None or plot["crop"] is not None or plot.get("withered", False):
                return False
            if ("plant", pos) in seen_plot_actions:
                return False
            seen_plot_actions.add(("plant", pos))
            planted_in_quest.add(pos)
            seeds[crop] -= 1
            plot["crop"] = crop
            plot["age"] = 0
            plot["ready"] = False
            plot["withered"] = False
            energy -= e_cost

        elif kind == "water":
            pos = arg1
            if arg2 is not None or not _is_valid_coord(pos):
                return False
            plot = plots.get(pos)
            if plot is None or plot.get("withered", False):
                return False
            if plot.get("watered", False) or ("water", pos) in seen_plot_actions:
                return False
            if water < WATER_UNIT_COST:
                return False
            seen_plot_actions.add(("water", pos))
            deferred_water_checks.append(pos)
            plot["watered"] = True
            water -= WATER_UNIT_COST
            energy -= e_cost

        elif kind == "harvest":
            pos = arg1
            if arg2 is not None or not _is_valid_coord(pos):
                return False
            plot = plots.get(pos)
            if plot is None or plot["crop"] is None or plot.get("withered", False):
                return False
            crop = plot["crop"]
            gdays = int(CROP_CONFIG[crop]["growth_days"])
            gp = float(plot.get("growth_progress", float(plot.get("age", 0))))
            if not (plot.get("ready", False) or int(plot.get("age", 0)) >= gdays or gp >= float(gdays)):
                return False
            if ("harvest", pos) in seen_plot_actions:
                return False
            seen_plot_actions.add(("harvest", pos))
            inventory[crop] = int(inventory.get(crop, 0)) + 1
            plot["crop"] = None
            plot["age"] = 0
            plot["growth_progress"] = 0.0
            plot["ready"] = False
            plot["watered"] = False
            plot["fertilized"] = False
            energy -= e_cost

        elif kind == "fertilize":
            pos = arg1
            if arg2 is not None or not _is_valid_coord(pos):
                return False
            plot = plots.get(pos)
            if plot is None or plot.get("fertilized", False) or plot.get("withered", False):
                return False
            if supplies.get("fertilizer", 0) <= 0:
                return False
            if ("fertilize", pos) in seen_plot_actions:
                return False
            seen_plot_actions.add(("fertilize", pos))
            supplies["fertilizer"] -= 1
            plot["fertilized"] = True
            energy -= e_cost

        elif kind == "scarecrow":
            pos = arg1
            if arg2 is not None or not _is_valid_coord(pos):
                return False
            plot = plots.get(pos)
            if plot is None or plot.get("scarecrow", False):
                return False
            if supplies.get("scarecrow", 0) <= 0:
                return False
            if ("scarecrow", pos) in seen_plot_actions:
                return False
            seen_plot_actions.add(("scarecrow", pos))
            supplies["scarecrow"] -= 1
            plot["scarecrow"] = True
            energy -= e_cost

        elif kind == "sprinkler":
            pos = arg1
            if arg2 is not None or not _is_valid_coord(pos):
                return False
            plot = plots.get(pos)
            if plot is None or plot.get("sprinkler", False):
                return False
            if supplies.get("sprinkler", 0) <= 0:
                return False
            if ("sprinkler", pos) in seen_plot_actions:
                return False
            seen_plot_actions.add(("sprinkler", pos))
            supplies["sprinkler"] -= 1
            plot["sprinkler"] = True
            energy -= e_cost

        elif kind == "clear":
            pos = arg1
            if arg2 is not None or not _is_valid_coord(pos):
                return False
            plot = plots.get(pos)
            if plot is None or (plot["crop"] is None and not plot.get("withered", False)):
                return False
            if ("clear", pos) in seen_plot_actions:
                return False
            seen_plot_actions.add(("clear", pos))
            plot["crop"] = None
            plot["age"] = 0
            plot["ready"] = False
            plot["withered"] = False
            plot["watered"] = False
            plot["fertilized"] = False
            energy -= e_cost

        elif kind == "refill_water":
            if arg1 is not None or arg2 is not None:
                return False
            if water >= max_water:
                return False
            water = max_water
            energy -= e_cost

        elif kind == "buy_seed":
            crop, qty = arg1, arg2
            if crop not in CROP_CONFIG or not _is_positive_int(qty):
                return False
            if crop not in unlocked_crops or level < int(CROP_CONFIG[crop]["unlock_level"]):
                return False
            cost = int(CROP_CONFIG[crop]["seed_cost"]) * qty
            if gold < cost:
                return False
            gold -= cost
            seeds[crop] = int(seeds.get(crop, 0)) + qty

        elif kind == "buy_supply":
            item, qty = arg1, arg2
            if item not in SUPPLY_CONFIG or not _is_positive_int(qty):
                return False
            spec = SUPPLY_CONFIG[item]
            if level < int(spec["unlock_level"]):
                return False
            cost = int(spec["cost"]) * qty
            if gold < cost:
                return False
            gold -= cost
            supplies[item] = int(supplies.get(item, 0)) + qty

        elif kind == "buy_upgrade":
            upgrade_name = arg1
            if arg2 is not None or upgrade_name not in UPGRADE_CONFIG:
                return False
            spec = UPGRADE_CONFIG[upgrade_name]
            if level < int(spec["unlock_level"]):
                return False
            tier_key = str(spec["state_key"])
            cur_tier = int(upgrades.get(tier_key, 0))
            if cur_tier >= int(spec["max_tier"]):
                return False
            cost = int(spec["costs"][cur_tier])
            if gold < cost:
                return False
            gold -= cost
            upgrades[tier_key] = cur_tier + 1
            max_water += int(spec["water_bonus"])
            max_energy += int(spec["energy_bonus"])

        elif kind == "eat_snack":
            if arg1 is not None or arg2 is not None:
                return False
            if supplies.get("snack", 0) <= 0:
                return False
            if energy >= max_energy:
                return False
            supplies["snack"] -= 1
            restore = int(SUPPLY_CONFIG["snack"]["energy_restore"])
            energy = min(max_energy, energy + restore)

        elif kind == "sell":
            crop = arg2
            if arg1 is not None or crop not in CROP_CONFIG:
                return False
            if inventory.get(crop, 0) <= 0:
                return False
            inventory[crop] -= 1
            gold += int(prices.get(crop, CROP_CONFIG[crop]["base_price"]))

        elif kind == "sell_all":
            crop = arg2
            if arg1 is not None or crop not in CROP_CONFIG:
                return False
            qty = int(inventory.get(crop, 0))
            if qty <= 0:
                return False
            inventory[crop] = 0
            gold += qty * int(prices.get(crop, CROP_CONFIG[crop]["base_price"]))

        else:
            return False

    # Deferred check: every watered plot must have a live crop (existing or planted in quest)
    for pos in deferred_water_checks:
        plot = plots[pos]
        if plot["crop"] is None and pos not in planted_in_quest:
            return False

    return True


# ---------------------------------------------------------------------------
# TODO [Next Update - AI & Quest Integration]
# Keep all AI/quest generation, neighborhood search, and rollout scoring as
# clean starter stubs for Update 2. Do NOT activate in this farming milestone.
# ---------------------------------------------------------------------------


def random_quest(state: dict[str, Any], rng: random.Random | None = None) -> list[Action]:
    """Generate a valid random quest for the given state.

    TODO [Next Update - AI & Quest Integration]:
        Implement valid random daily quest sampling across farming & market actions
        using `is_valid(quest, state)` and `rng`.
    """
    _ = (state, rng)
    return []


def neighbors(
    quest: list[Action],
    state: dict[str, Any],
    rng: random.Random | None = None,
    max_neighbors: int = MAX_NEIGHBORS,
) -> list[list[Action]]:
    """Generate unique valid neighboring quests via add, remove, and swap moves.

    TODO [Next Update - AI & Quest Integration]:
        Implement add / remove / crop-swap / action-swap neighborhood operators
        deduplicated with `canonical_key` and capped at `max_neighbors`.
    """
    _ = (quest, state, rng, max_neighbors)
    return []


def score(
    quest: list[Action],
    state: dict[str, Any],
    n_sims: int = SCORE_ROLLOUTS,
) -> float:
    """Evaluate expected multi-objective quest score over `n_sims` rollouts.

    TODO [Next Update - AI & Quest Integration]:
        Implement deterministic Monte Carlo weather/pest rollout scoring combining
        profit, soil health, drought/pest risk, water cost, and synergy terms from
        `SCORING_WEIGHTS` in `shawn.config`.
    """
    _ = (quest, state, n_sims)
    return 0.0


def explain_quest(quest: list[Action], state: dict[str, Any]) -> dict[str, Any]:
    """Return a structured human-readable breakdown of a quest for UI & logs.

    TODO [Next Update - AI & Quest Integration]:
        Populate expected_profit, soil_delta, risk, water_cost, and natural-language
        explanation once `score()` is implemented in Update 2.
    """
    _ = state
    energy_used = 0
    for act in quest:
        try:
            energy_used += action_energy_cost(act)
        except ValueError:
            pass
    return {
        "status": "TODO [Next Update - AI & Quest Integration]",
        "score": 0.0,
        "energy_used": energy_used,
        "expected_profit": 0.0,
        "risk": 0.0,
        "reason": "Quest scoring & AI advisor explanations will be added in Update 2.",
    }
