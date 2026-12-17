"""Core farm state factory, farming/market actions, scoring, leveling, and day advancement.

Pure Python stdlib only — never import pygame here.
All state-transition functions are pure and NEVER mutate the input `state` dict.
"""

from __future__ import annotations

import hashlib
import random
from typing import Any

from shawn.config import (
    CROP_CONFIG,
    CROPS,
    DAILY_ENERGY,
    DAYS_PER_SEASON,
    DRY_GROWTH_RATE_MULT,
    FERTILIZED_GROWTH_RATE_MULT,
    GRID_SIZE,
    MAX_WATER,
    PEST_ALERT_PROBS,
    PEST_OUTCOME_PROB_ALERT,
    PEST_OUTCOME_PROB_NORMAL,
    PLAYER_RANKS,
    REALTIME_DAY_SECONDS,
    SCORE_REWARDS,
    SEASON_PRICE_MULT,
    SEASONS,
    STARTING_GOLD,
    STARTING_SEEDS,
    STARTING_WATER,
    SUPPLY_CONFIG,
    UPGRADE_CONFIG,
    WATER_UNIT_COST,
    WEATHER_PROBS,
    XP_REWARDS,
    level_market_bonus_mult,
    level_stat_bonus,
    xp_for_next_level,
)
from shawn.quest import Action, action_energy_cost, is_valid

SCENARIOS: tuple[str, ...] = (
    "drought",
    "low_gold",
    "pest_outbreak",
    "price_spike",
    "end_of_season",
)


def _make_empty_plot(soil_health: float = 0.90) -> dict[str, Any]:
    return {
        "crop": None,
        "age": 0,
        "growth_progress": 0.0,
        "watered": False,
        "fertilized": False,
        "scarecrow": False,
        "sprinkler": False,
        "soil_health": round(soil_health, 3),
        "ready": False,
        "withered": False,
    }


def _clone_state(state: dict[str, Any]) -> dict[str, Any]:
    """Deep clone a farm state dict without relying on copy.deepcopy."""
    stats = state["stats"]
    return {
        "season": str(state["season"]),
        "day": int(state["day"]),
        "year": int(state["year"]),
        "weather_forecast": str(state["weather_forecast"]),
        "gold": int(state["gold"]),
        "water": int(state["water"]),
        "energy": int(state["energy"]),
        "pest_alert": bool(state["pest_alert"]),
        "prices": {k: int(v) for k, v in state["prices"].items()},
        "prev_prices": {k: int(v) for k, v in state["prev_prices"].items()},
        "market_news": str(state["market_news"]),
        "plots": {coord: dict(plot) for coord, plot in state["plots"].items()},
        "inventory": {k: int(v) for k, v in state["inventory"].items()},
        "seeds": {k: int(v) for k, v in state["seeds"].items()},
        "supplies": {k: int(v) for k, v in state["supplies"].items()},
        "upgrades": {k: int(v) for k, v in state["upgrades"].items()},
        "level": int(state["level"]),
        "xp": int(state["xp"]),
        "xp_to_next": int(state["xp_to_next"]),
        "farm_score": int(state["farm_score"]),
        "high_score": int(state["high_score"]),
        "max_energy": int(state["max_energy"]),
        "max_water": int(state["max_water"]),
        "unlocked_crops": list(state["unlocked_crops"]),
        "stats": {
            "planted": int(stats["planted"]),
            "harvested": int(stats["harvested"]),
            "sold": int(stats["sold"]),
            "gold_earned": int(stats["gold_earned"]),
            "days_played": int(stats["days_played"]),
            "harvest_by_crop": {k: int(v) for k, v in stats["harvest_by_crop"].items()},
        },
    }


def state_to_json_dict(state: dict[str, Any]) -> dict[str, Any]:
    """Convert a farm state dict into a JSON-serializable dict (stringifying plot coords)."""
    cloned = _clone_state(state)
    cloned["plots"] = {f"{r},{c}": plot for (r, c), plot in cloned["plots"].items()}
    return cloned


def state_from_json_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Restore a farm state dict from JSON-loaded data."""
    restored = dict(data)
    plots: dict[tuple[int, int], dict[str, Any]] = {}
    for key, plot in data["plots"].items():
        r_str, c_str = str(key).split(",")
        age = int(plot.get("age", 0))
        gp = float(plot.get("growth_progress", float(age)))
        plots[(int(r_str), int(c_str))] = {
            "crop": plot.get("crop"),
            "age": age,
            "growth_progress": round(gp, 3),
            "watered": bool(plot.get("watered", False)),
            "fertilized": bool(plot.get("fertilized", False)),
            "scarecrow": bool(plot.get("scarecrow", False)),
            "sprinkler": bool(plot.get("sprinkler", False)),
            "soil_health": round(float(plot.get("soil_health", 0.9)), 3),
            "ready": bool(plot.get("ready", False)),
            "withered": bool(plot.get("withered", False)),
        }
    restored["plots"] = plots
    return _clone_state(restored)


def _weighted_choice(rng: random.Random, items: list[tuple[str, float]]) -> str:
    u = rng.random()
    acc = 0.0
    for key, prob in items:
        acc += prob
        if u <= acc:
            return key
    return items[-1][0]


def _roll_prices(
    season: str,
    rng: random.Random,
    prev_prices: dict[str, int] | None = None,
) -> tuple[dict[str, int], str]:
    """Roll daily fluctuating market prices and generate a short market_news headline."""
    mults = SEASON_PRICE_MULT[season]
    prices: dict[str, int] = {}

    # Occasional daily market surge or dip on one crop
    event_crop: str | None = None
    event_mult: float = 1.0
    roll = rng.random()
    if roll < 0.18:
        event_crop = rng.choice(CROPS)
        event_mult = rng.uniform(1.28, 1.52)
    elif roll < 0.28:
        event_crop = rng.choice(CROPS)
        event_mult = rng.uniform(0.70, 0.84)

    for crop in CROPS:
        base = float(CROP_CONFIG[crop]["base_price"])
        jitter = rng.uniform(0.86, 1.16)
        mult = mults[crop] * jitter * (event_mult if crop == event_crop else 1.0)
        prices[crop] = max(6, int(round(base * mult)))

    # Pick the headline from the strongest movement vs base price (or prev_prices)
    best_crop = CROPS[0]
    best_pct = 0.0
    for crop in CROPS:
        ref = float(prev_prices[crop]) if prev_prices and prev_prices.get(crop, 0) > 0 else float(CROP_CONFIG[crop]["base_price"])
        pct = ((prices[crop] - ref) / max(1.0, ref)) * 100.0
        if abs(pct) > abs(best_pct):
            best_pct = pct
            best_crop = crop

    label = str(CROP_CONFIG[best_crop]["label"])
    pct_int = int(round(best_pct))
    if pct_int >= 18:
        news = f"{label} Surge! +{pct_int}%"
    elif pct_int <= -15:
        news = f"{label} Dip {pct_int}%"
    elif pct_int >= 8:
        news = f"{label} Up +{pct_int}%"
    elif pct_int <= -8:
        news = f"{label} Down {pct_int}%"
    else:
        news = f"Steady {season} Market"

    return prices, news


def compute_player_rank(state: dict[str, Any]) -> str:
    """Return the farmer's current rank title from level and farm_score."""
    level = int(state.get("level", 1))
    farm_score = int(state.get("farm_score", 0))
    rank = PLAYER_RANKS[0][2]
    for min_level, min_score, title in PLAYER_RANKS:
        if level >= min_level or farm_score >= min_score * 2:
            if farm_score >= min_score or level >= min_level:
                rank = title
    return rank


def _unlocked_crops_for_level(level: int) -> list[str]:
    return [crop for crop in CROPS if int(CROP_CONFIG[crop]["unlock_level"]) <= level]


def _award_xp_and_score(
    state: dict[str, Any],
    xp_gain: int,
    score_gain: int,
) -> tuple[bool, int]:
    """Mutate an already-cloned `state` to add XP/score and process any level-ups.

    Returns `(leveled_up, total_score_gained)`.
    """
    leveled_up = False
    total_score_gain = int(score_gain)

    state["xp"] = int(state["xp"]) + int(xp_gain)
    while state["xp"] >= int(state["xp_to_next"]):
        state["xp"] -= int(state["xp_to_next"])
        state["level"] = int(state["level"]) + 1
        new_level = state["level"]
        state["xp_to_next"] = xp_for_next_level(new_level)

        d_energy, d_water = level_stat_bonus(new_level)
        state["max_energy"] = int(state["max_energy"]) + d_energy
        state["max_water"] = int(state["max_water"]) + d_water
        state["energy"] = min(state["max_energy"], int(state["energy"]) + d_energy + 2)
        state["water"] = min(state["max_water"], int(state["water"]) + d_water)
        state["unlocked_crops"] = _unlocked_crops_for_level(new_level)

        total_score_gain += SCORE_REWARDS["level_up"]
        leveled_up = True

    state["farm_score"] = max(0, int(state["farm_score"]) + total_score_gain)
    state["high_score"] = max(int(state["high_score"]), state["farm_score"])
    return leveled_up, total_score_gain


def make_initial_state(seed: int = 42) -> dict[str, Any]:
    """Create a fresh Year 1, Spring, Day 1, Level 1 farm state."""
    rng = random.Random(seed)
    plots: dict[tuple[int, int], dict[str, Any]] = {
        (r, c): _make_empty_plot(rng.uniform(0.84, 0.96))
        for r in range(GRID_SIZE)
        for c in range(GRID_SIZE)
    }

    # Starter wheat seedlings so Day 1 already invites watering & tending
    plots[(0, 0)]["crop"] = "wheat"
    plots[(0, 0)]["age"] = 1
    plots[(0, 0)]["growth_progress"] = 1.0
    plots[(0, 1)]["crop"] = "wheat"
    plots[(0, 1)]["age"] = 0
    plots[(0, 1)]["growth_progress"] = 0.0

    season = "Spring"
    prices, news = _roll_prices(season, rng)
    weather = _weighted_choice(rng, list(WEATHER_PROBS[season].items()))

    return {
        "season": season,
        "day": 1,
        "year": 1,
        "weather_forecast": weather,
        "gold": STARTING_GOLD,
        "water": STARTING_WATER,
        "energy": DAILY_ENERGY,
        "pest_alert": False,
        "prices": dict(prices),
        "prev_prices": dict(prices),
        "market_news": news,
        "plots": plots,
        "inventory": {"wheat": 1, "berry": 0, "pumpkin": 0},
        "seeds": dict(STARTING_SEEDS),
        "supplies": {"fertilizer": 0, "scarecrow": 1, "sprinkler": 0, "snack": 1},
        "upgrades": {"can_tier": 0, "boots_tier": 0},
        "level": 1,
        "xp": 0,
        "xp_to_next": xp_for_next_level(1),
        "farm_score": 0,
        "high_score": 0,
        "max_energy": DAILY_ENERGY,
        "max_water": MAX_WATER,
        "unlocked_crops": _unlocked_crops_for_level(1),
        "stats": {
            "planted": 0,
            "harvested": 0,
            "sold": 0,
            "gold_earned": 0,
            "days_played": 1,
            "harvest_by_crop": {"wheat": 0, "berry": 0, "pumpkin": 0},
        },
    }


def make_scenario_state(scenario: str, seed: int = 42) -> dict[str, Any]:
    """Create one of the 5 standardized benchmark/sandbox farm scenarios."""
    if scenario not in SCENARIOS:
        raise ValueError(f"Unknown scenario {scenario!r}. Choose from {SCENARIOS}.")

    rng = random.Random(seed)
    base = make_initial_state(seed=seed)

    # Clear starter plots before populating scenario-specific field
    for coord in base["plots"]:
        base["plots"][coord] = _make_empty_plot(rng.uniform(0.82, 0.96))

    if scenario == "drought":
        base["season"] = "Summer"
        base["day"] = 6
        base["weather_forecast"] = "Drought"
        base["gold"] = 155
        base["water"] = 5
        base["max_water"] = 14
        base["max_energy"] = 25
        base["energy"] = 25
        base["level"] = 3
        base["xp_to_next"] = xp_for_next_level(3)
        base["unlocked_crops"] = _unlocked_crops_for_level(3)
        base["seeds"] = {"wheat": 3, "berry": 2, "pumpkin": 2}
        base["supplies"] = {"fertilizer": 2, "scarecrow": 1, "sprinkler": 1, "snack": 1}
        base["inventory"] = {"wheat": 1, "berry": 1, "pumpkin": 0}
        prices, news = _roll_prices("Summer", rng)
        base["prices"] = dict(prices)
        base["prev_prices"] = dict(prices)
        base["market_news"] = f"Dry Heat! {news}"
        base["plots"][(0, 1)]["crop"] = "pumpkin"
        base["plots"][(0, 1)]["age"] = 2
        base["plots"][(0, 1)]["growth_progress"] = 2.0
        base["plots"][(1, 1)]["crop"] = "berry"
        base["plots"][(1, 1)]["age"] = 1
        base["plots"][(1, 1)]["growth_progress"] = 1.0
        base["plots"][(2, 2)]["crop"] = "pumpkin"
        base["plots"][(2, 2)]["age"] = 1
        base["plots"][(2, 2)]["growth_progress"] = 1.0
        base["plots"][(3, 0)]["crop"] = "wheat"
        base["plots"][(3, 0)]["age"] = 1
        base["plots"][(3, 0)]["growth_progress"] = 1.0
        return base

    if scenario == "low_gold":
        base["season"] = "Spring"
        base["day"] = 4
        base["weather_forecast"] = "Sunny"
        base["gold"] = 25
        base["water"] = 10
        base["level"] = 2
        base["xp_to_next"] = xp_for_next_level(2)
        base["max_energy"] = 22
        base["energy"] = 22
        base["max_water"] = 14
        base["unlocked_crops"] = _unlocked_crops_for_level(2)
        base["seeds"] = {"wheat": 2, "berry": 1, "pumpkin": 0}
        base["supplies"] = {"fertilizer": 1, "scarecrow": 0, "sprinkler": 0, "snack": 0}
        base["inventory"] = {"wheat": 2, "berry": 1, "pumpkin": 0}
        prices, news = _roll_prices("Spring", rng)
        base["prices"] = dict(prices)
        base["prev_prices"] = dict(prices)
        base["market_news"] = news
        base["plots"][(0, 0)]["crop"] = "wheat"
        base["plots"][(0, 0)]["age"] = 2
        base["plots"][(0, 0)]["growth_progress"] = 2.0
        base["plots"][(0, 0)]["ready"] = True
        base["plots"][(1, 2)]["crop"] = "berry"
        base["plots"][(1, 2)]["age"] = 2
        base["plots"][(1, 2)]["growth_progress"] = 2.0
        return base

    if scenario == "pest_outbreak":
        base["season"] = "Autumn"
        base["day"] = 8
        base["weather_forecast"] = "Sunny"
        base["pest_alert"] = True
        base["gold"] = 145
        base["water"] = 10
        base["level"] = 3
        base["xp_to_next"] = xp_for_next_level(3)
        base["max_energy"] = 25
        base["energy"] = 25
        base["max_water"] = 16
        base["unlocked_crops"] = _unlocked_crops_for_level(3)
        base["seeds"] = {"wheat": 2, "berry": 2, "pumpkin": 2}
        base["supplies"] = {"fertilizer": 1, "scarecrow": 2, "sprinkler": 0, "snack": 1}
        base["inventory"] = {"wheat": 1, "berry": 0, "pumpkin": 0}
        prices, news = _roll_prices("Autumn", rng)
        base["prices"] = dict(prices)
        base["prev_prices"] = dict(prices)
        base["market_news"] = f"Pest Swarm! {news}"
        base["plots"][(1, 1)]["crop"] = "pumpkin"
        base["plots"][(1, 1)]["age"] = 2
        base["plots"][(1, 1)]["growth_progress"] = 2.0
        base["plots"][(1, 2)]["crop"] = "berry"
        base["plots"][(1, 2)]["age"] = 1
        base["plots"][(1, 2)]["growth_progress"] = 1.0
        base["plots"][(2, 1)]["crop"] = "pumpkin"
        base["plots"][(2, 1)]["age"] = 1
        base["plots"][(2, 1)]["growth_progress"] = 1.0
        base["plots"][(2, 2)]["crop"] = "berry"
        base["plots"][(2, 2)]["age"] = 2
        base["plots"][(2, 2)]["growth_progress"] = 2.0
        return base

    if scenario == "price_spike":
        base["season"] = "Summer"
        base["day"] = 9
        base["weather_forecast"] = "Sunny"
        base["gold"] = 110
        base["water"] = 10
        base["level"] = 3
        base["xp_to_next"] = xp_for_next_level(3)
        base["max_energy"] = 25
        base["energy"] = 25
        base["max_water"] = 16
        base["unlocked_crops"] = _unlocked_crops_for_level(3)
        base["seeds"] = {"wheat": 2, "berry": 2, "pumpkin": 2}
        base["supplies"] = {"fertilizer": 2, "scarecrow": 1, "sprinkler": 1, "snack": 1}
        base["inventory"] = {"wheat": 2, "berry": 3, "pumpkin": 2}
        normal_prices, _ = _roll_prices("Summer", rng)
        spiked = {
            "wheat": int(round(normal_prices["wheat"] * 1.30)),
            "berry": int(round(normal_prices["berry"] * 1.50)),
            "pumpkin": int(round(normal_prices["pumpkin"] * 1.60)),
        }
        base["prev_prices"] = dict(normal_prices)
        base["prices"] = spiked
        base["market_news"] = "Pumpkin Surge! +60%"
        base["plots"][(0, 2)]["crop"] = "berry"
        base["plots"][(0, 2)]["age"] = 3
        base["plots"][(0, 2)]["growth_progress"] = 3.0
        base["plots"][(0, 2)]["ready"] = True
        base["plots"][(2, 0)]["crop"] = "pumpkin"
        base["plots"][(2, 0)]["age"] = 3
        base["plots"][(2, 0)]["growth_progress"] = 3.0
        return base

    # scenario == "end_of_season"
    base["season"] = "Autumn"
    base["day"] = DAYS_PER_SEASON - 1
    base["weather_forecast"] = "Sunny"
    base["gold"] = 130
    base["water"] = 9
    base["level"] = 3
    base["xp_to_next"] = xp_for_next_level(3)
    base["max_energy"] = 25
    base["energy"] = 25
    base["max_water"] = 16
    base["unlocked_crops"] = _unlocked_crops_for_level(3)
    base["seeds"] = {"wheat": 4, "berry": 2, "pumpkin": 1}
    base["supplies"] = {"fertilizer": 2, "scarecrow": 1, "sprinkler": 0, "snack": 1}
    base["inventory"] = {"wheat": 2, "berry": 2, "pumpkin": 1}
    prices, news = _roll_prices("Autumn", rng)
    base["prices"] = dict(prices)
    base["prev_prices"] = dict(prices)
    base["market_news"] = f"Winter Looms! {news}"
    base["plots"][(0, 0)]["crop"] = "wheat"
    base["plots"][(0, 0)]["age"] = 1
    base["plots"][(0, 0)]["growth_progress"] = 1.0
    base["plots"][(1, 0)]["crop"] = "berry"
    base["plots"][(1, 0)]["age"] = 2
    base["plots"][(1, 0)]["growth_progress"] = 2.0
    base["plots"][(2, 3)]["crop"] = "pumpkin"
    base["plots"][(2, 3)]["age"] = 4
    base["plots"][(2, 3)]["growth_progress"] = 4.0
    base["plots"][(2, 3)]["ready"] = True
    return base


def _fail(state: dict[str, Any], message: str) -> tuple[dict[str, Any], dict[str, Any]]:
    return _clone_state(state), {
        "ok": False,
        "message": message,
        "xp_gained": 0,
        "score_gained": 0,
        "leveled_up": False,
        "gold_delta": 0,
    }


def _deterministic_roll(state: dict[str, Any], tag: str) -> float:
    """Pure deterministic [0, 1) float derived from state fields for bonus rolls."""
    payload = (
        f"{state['year']}|{state['season']}|{state['day']}|"
        f"{state['stats']['harvested']}|{state['farm_score']}|{tag}"
    ).encode("utf-8")
    digest = hashlib.blake2b(payload, digest_size=8).digest()
    return int.from_bytes(digest, "little") / float(1 << 64)


def perform_action(
    state: dict[str, Any],
    action: Action,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Execute one immediate player action without mutating `state`.

    Returns `(next_state, result_info)` with:
        {"ok": bool, "message": str, "xp_gained": int, "score_gained": int,
         "leveled_up": bool, "gold_delta": int}
    """
    if not isinstance(action, tuple) or len(action) != 3:
        return _fail(state, "Invalid action format.")

    kind, arg1, arg2 = action
    try:
        e_cost = action_energy_cost(action)
    except ValueError as exc:
        return _fail(state, str(exc))

    if int(state["energy"]) < e_cost:
        return _fail(state, f"Not enough energy (need {e_cost}).")

    next_state = _clone_state(state)
    plots = next_state["plots"]
    level = int(next_state["level"])
    xp_gained = 0
    score_gained = 0
    gold_delta = 0
    extra: dict[str, Any] = {}
    message = ""

    if kind == "plant":
        pos, crop = arg1, arg2
        if crop not in CROP_CONFIG:
            return _fail(state, f"Unknown crop: {crop}")
        spec = CROP_CONFIG[crop]
        if crop not in next_state["unlocked_crops"] or level < int(spec["unlock_level"]):
            return _fail(state, f"{spec['label']} unlocks at Level {spec['unlock_level']}.")
        if next_state["seeds"].get(crop, 0) <= 0:
            return _fail(state, f"No {spec['label']} seeds! Buy some in Market.")
        if pos not in plots:
            return _fail(state, "Invalid plot coordinate.")
        plot = plots[pos]
        if plot["withered"]:
            return _fail(state, "Clear withered crop first.")
        if plot["crop"] is not None:
            return _fail(state, "Plot already has a crop.")

        next_state["energy"] -= e_cost
        next_state["seeds"][crop] -= 1
        plot["crop"] = crop
        plot["age"] = 0
        plot["growth_progress"] = 0.0
        plot["ready"] = False
        plot["withered"] = False
        if plot["sprinkler"]:
            plot["watered"] = True
        next_state["stats"]["planted"] += 1

        xp_gained = int(spec["xp_plant"])
        score_gained = SCORE_REWARDS["plant"]
        message = f"Planted {spec['label']}!"

    elif kind == "water":
        pos = arg1
        if arg2 is not None or pos not in plots:
            return _fail(state, "Select a valid plot to water.")
        plot = plots[pos]
        if plot["crop"] is None or plot["withered"]:
            return _fail(state, "No live crop to water here.")
        if plot["watered"]:
            return _fail(state, "Plot is already watered.")
        if int(next_state["water"]) < WATER_UNIT_COST:
            return _fail(state, "Out of water! Refill at the Well.")

        next_state["energy"] -= e_cost
        next_state["water"] -= WATER_UNIT_COST
        plot["watered"] = True
        plot["soil_health"] = round(min(1.0, float(plot["soil_health"]) + 0.02), 3)

        xp_gained = XP_REWARDS["water"]
        score_gained = SCORE_REWARDS["water"]
        message = "Watered crop!"

    elif kind == "harvest":
        pos = arg1
        if arg2 is not None or pos not in plots:
            return _fail(state, "Select a valid plot to harvest.")
        plot = plots[pos]
        crop = plot["crop"]
        if crop is None or plot["withered"]:
            return _fail(state, "Nothing ready to harvest here.")
        spec = CROP_CONFIG[crop]
        gdays = int(spec["growth_days"])
        gp = float(plot.get("growth_progress", float(plot["age"])))
        is_ready = bool(plot["ready"]) or int(plot["age"]) >= gdays or gp >= float(gdays)
        if not is_ready:
            return _fail(
                state,
                f"{spec['label']} still growing ({gp:.1f}/{gdays}d).",
            )

        next_state["energy"] -= e_cost

        # Compute harvest yield (base 1 + bonus yield chance from fertilizer / Level 4+)
        yield_qty = 1
        bonus_chance = 0.0
        if plot["fertilized"]:
            bonus_chance += float(SUPPLY_CONFIG["fertilizer"]["bonus_yield_chance"])
        if float(plot["soil_health"]) >= 0.92:
            bonus_chance += 0.15
        if level >= 4:
            bonus_chance += min(0.30, 0.08 * (level - 3))
        if bonus_chance > 0.0 and _deterministic_roll(state, f"harvest:{pos}") < bonus_chance:
            yield_qty += 1

        next_state["inventory"][crop] = int(next_state["inventory"].get(crop, 0)) + yield_qty
        next_state["stats"]["harvested"] += yield_qty
        next_state["stats"]["harvest_by_crop"][crop] = (
            int(next_state["stats"]["harvest_by_crop"].get(crop, 0)) + yield_qty
        )

        # Apply soil depletion and clear plot crop
        plot["soil_health"] = round(
            max(0.25, min(1.0, float(plot["soil_health"]) + float(spec["soil_impact"]))),
            3,
        )
        plot["crop"] = None
        plot["age"] = 0
        plot["growth_progress"] = 0.0
        plot["ready"] = False
        plot["withered"] = False
        plot["fertilized"] = False
        plot["watered"] = bool(plot["sprinkler"])

        season_mult = float(spec["seasonal_bonus"].get(next_state["season"], 1.0))
        xp_gained = int(spec["xp_harvest"]) * yield_qty
        score_gained = int(round(int(spec["score_harvest"]) * yield_qty * season_mult))
        extra["crop"] = crop
        extra["yield_qty"] = yield_qty
        bonus_txt = " (Bonus x2!)" if yield_qty > 1 else ""
        message = f"Harvested {yield_qty} {spec['label']} -> Barn!{bonus_txt}"

    elif kind == "fertilize":
        pos = arg1
        if arg2 is not None or pos not in plots:
            return _fail(state, "Select a valid plot to fertilize.")
        if next_state["supplies"].get("fertilizer", 0) <= 0:
            return _fail(state, "No Fertilizer left! Buy in Market (Lv 2+).")
        plot = plots[pos]
        if plot["withered"]:
            return _fail(state, "Clear withered crop first.")
        if plot["fertilized"]:
            return _fail(state, "Plot is already fertilized.")

        next_state["energy"] -= e_cost
        next_state["supplies"]["fertilizer"] -= 1
        plot["fertilized"] = True
        boost = float(SUPPLY_CONFIG["fertilizer"]["soil_boost"])
        plot["soil_health"] = round(min(1.0, float(plot["soil_health"]) + boost), 3)

        xp_gained = XP_REWARDS["fertilize"]
        score_gained = SCORE_REWARDS["fertilize"]
        message = "Fertilized soil!"

    elif kind == "scarecrow":
        pos = arg1
        if arg2 is not None or pos not in plots:
            return _fail(state, "Select a valid plot for Scarecrow.")
        if next_state["supplies"].get("scarecrow", 0) <= 0:
            return _fail(state, "No Scarecrow in stock! Buy in Market.")
        plot = plots[pos]
        if plot["scarecrow"]:
            return _fail(state, "Scarecrow already placed here.")

        next_state["energy"] -= e_cost
        next_state["supplies"]["scarecrow"] -= 1
        plot["scarecrow"] = True

        xp_gained = XP_REWARDS["scarecrow"]
        score_gained = SCORE_REWARDS["scarecrow"]
        message = "Placed Scarecrow (3x3 shield)!"

    elif kind == "sprinkler":
        pos = arg1
        if arg2 is not None or pos not in plots:
            return _fail(state, "Select a valid plot for Sprinkler.")
        if next_state["supplies"].get("sprinkler", 0) <= 0:
            return _fail(state, "No Sprinkler in stock! Buy in Market (Lv 3+).")
        plot = plots[pos]
        if plot["sprinkler"]:
            return _fail(state, "Sprinkler already installed here.")

        next_state["energy"] -= e_cost
        next_state["supplies"]["sprinkler"] -= 1
        plot["sprinkler"] = True
        plot["watered"] = True

        xp_gained = XP_REWARDS["sprinkler"]
        score_gained = SCORE_REWARDS["sprinkler"]
        message = "Installed Drip Sprinkler!"

    elif kind == "clear":
        pos = arg1
        if arg2 is not None or pos not in plots:
            return _fail(state, "Select a valid plot to clear.")
        plot = plots[pos]
        if plot["crop"] is None and not plot["withered"]:
            return _fail(state, "Plot is already clear.")

        next_state["energy"] -= e_cost
        was_withered = bool(plot["withered"])
        plot["crop"] = None
        plot["age"] = 0
        plot["growth_progress"] = 0.0
        plot["ready"] = False
        plot["withered"] = False
        plot["fertilized"] = False
        plot["watered"] = bool(plot["sprinkler"])
        plot["soil_health"] = round(min(1.0, float(plot["soil_health"]) + 0.08), 3)

        xp_gained = XP_REWARDS["clear"]
        score_gained = SCORE_REWARDS["clear"]
        message = "Cleared withered plot (+soil)!" if was_withered else "Cleared plot (+soil)!"

    elif kind == "refill_water":
        if arg1 is not None or arg2 is not None:
            return _fail(state, "Invalid refill_water action.")
        if int(next_state["water"]) >= int(next_state["max_water"]):
            return _fail(state, "Watering can is already full!")

        next_state["energy"] -= e_cost
        next_state["water"] = int(next_state["max_water"])
        xp_gained = XP_REWARDS["refill_water"]
        message = f"Refilled water ({next_state['water']}/{next_state['max_water']})!"

    elif kind == "buy_seed":
        crop, qty = arg1, arg2
        if crop not in CROP_CONFIG or not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            return _fail(state, "Invalid seed purchase.")
        spec = CROP_CONFIG[crop]
        if crop not in next_state["unlocked_crops"] or level < int(spec["unlock_level"]):
            return _fail(state, f"{spec['label']} seeds unlock at Level {spec['unlock_level']}.")
        cost = int(spec["seed_cost"]) * qty
        if int(next_state["gold"]) < cost:
            return _fail(state, f"Need {cost}g (have {next_state['gold']}g).")

        next_state["gold"] -= cost
        gold_delta = -cost
        next_state["seeds"][crop] = int(next_state["seeds"].get(crop, 0)) + qty
        message = f"Bought {qty} {spec['label']} seed(s) (-{cost}g)."

    elif kind == "buy_supply":
        item, qty = arg1, arg2
        if item not in SUPPLY_CONFIG or not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            return _fail(state, "Invalid supply purchase.")
        spec = SUPPLY_CONFIG[item]
        if level < int(spec["unlock_level"]):
            return _fail(state, f"{spec['label']} unlocks at Level {spec['unlock_level']}.")
        cost = int(spec["cost"]) * qty
        if int(next_state["gold"]) < cost:
            return _fail(state, f"Need {cost}g (have {next_state['gold']}g).")

        next_state["gold"] -= cost
        gold_delta = -cost
        next_state["supplies"][item] = int(next_state["supplies"].get(item, 0)) + qty
        message = f"Bought {qty} {spec['label']} (-{cost}g)."

    elif kind == "buy_upgrade":
        upgrade_name = arg1
        if arg2 is not None or upgrade_name not in UPGRADE_CONFIG:
            return _fail(state, "Invalid upgrade.")
        spec = UPGRADE_CONFIG[upgrade_name]
        if level < int(spec["unlock_level"]):
            return _fail(state, f"{spec['label']} upgrade unlocks at Level {spec['unlock_level']}.")
        tier_key = str(spec["state_key"])
        cur_tier = int(next_state["upgrades"].get(tier_key, 0))
        if cur_tier >= int(spec["max_tier"]):
            return _fail(state, f"{spec['label']} is already max tier!")
        cost = int(spec["costs"][cur_tier])
        if int(next_state["gold"]) < cost:
            return _fail(state, f"Need {cost}g for Tier {cur_tier + 1}.")

        next_state["gold"] -= cost
        gold_delta = -cost
        next_state["upgrades"][tier_key] = cur_tier + 1
        w_bonus = int(spec["water_bonus"])
        e_bonus = int(spec["energy_bonus"])
        next_state["max_water"] += w_bonus
        next_state["water"] = min(next_state["max_water"], next_state["water"] + w_bonus)
        next_state["max_energy"] += e_bonus
        next_state["energy"] = min(next_state["max_energy"], next_state["energy"] + e_bonus)

        xp_gained = XP_REWARDS["upgrade"]
        score_gained = SCORE_REWARDS["upgrade"]
        message = f"Upgraded {spec['label']} to Tier {cur_tier + 1}!"

    elif kind == "eat_snack":
        if arg1 is not None or arg2 is not None:
            return _fail(state, "Invalid snack action.")
        if next_state["supplies"].get("snack", 0) <= 0:
            return _fail(state, "No Energy Snacks! Buy one in Market.")
        if int(next_state["energy"]) >= int(next_state["max_energy"]):
            return _fail(state, "Energy is already full!")

        restore = int(SUPPLY_CONFIG["snack"]["energy_restore"])
        before = int(next_state["energy"])
        next_state["supplies"]["snack"] -= 1
        next_state["energy"] = min(int(next_state["max_energy"]), before + restore)
        gained = next_state["energy"] - before
        message = f"Ate Energy Snack (+{gained} Energy)!"

    elif kind in ("sell", "sell_all"):
        crop = arg2
        if arg1 is not None or crop not in CROP_CONFIG:
            return _fail(state, "Invalid crop to sell.")
        owned = int(next_state["inventory"].get(crop, 0))
        if owned <= 0:
            return _fail(state, f"No harvested {CROP_CONFIG[crop]['label']} to sell.")

        qty = 1 if kind == "sell" else owned
        unit_price = int(round(int(next_state["prices"][crop]) * level_market_bonus_mult(level)))
        revenue = qty * unit_price

        next_state["inventory"][crop] = owned - qty
        next_state["gold"] += revenue
        gold_delta = revenue
        next_state["stats"]["sold"] += qty
        next_state["stats"]["gold_earned"] += revenue

        xp_gained = XP_REWARDS["sell_unit"] * qty
        score_gained = max(5 * qty, revenue // 4)
        message = f"Sold {qty} {CROP_CONFIG[crop]['label']} (+{revenue}g)!"

    else:
        return _fail(state, f"Unknown action: {kind!r}")

    leveled_up, final_score_gain = _award_xp_and_score(next_state, xp_gained, score_gained)
    if leveled_up:
        extra["new_level"] = next_state["level"]
        message = f"{message} LEVEL UP -> Lv {next_state['level']}!"

    result: dict[str, Any] = {
        "ok": True,
        "message": message,
        "xp_gained": xp_gained,
        "score_gained": final_score_gain,
        "leveled_up": leveled_up,
        "gold_delta": gold_delta,
    }
    result.update(extra)
    return next_state, result


def tick_real_time_growth(
    state: dict[str, Any],
    dt_seconds: float,
) -> tuple[dict[str, Any], list[tuple[tuple[int, int], str]]]:
    """Advance live dynamic crop growth smoothly over real time without mutating `state`.

    - Hydrated crops (watered, sprinkler, or Rainy weather) grow at full speed
      (`1.0` growth-day per `REALTIME_DAY_SECONDS`, boosted by fertilizer & season).
    - Dry crops on non-Drought days grow slowly (`DRY_GROWTH_RATE_MULT`) so they
      still progress visibly while clearly rewarding watering with 4x speed.
    - Dry crops during `Drought` pause growth until watered.

    Returns `(next_state, events)` where each event is `(coord, "ripe" | "stage")`.
    """
    if dt_seconds <= 0.0:
        return _clone_state(state), []

    next_state = _clone_state(state)
    plots = next_state["plots"]
    weather = str(next_state["weather_forecast"])
    season = str(next_state["season"])
    events: list[tuple[tuple[int, int], str]] = []

    for coord, plot in plots.items():
        crop = plot["crop"]
        if crop is None or plot["withered"] or plot["ready"]:
            continue

        spec = CROP_CONFIG[crop]
        gdays = int(spec["growth_days"])
        hydrated = bool(plot["watered"]) or bool(plot["sprinkler"]) or weather == "Rainy"

        if hydrated:
            rate = 1.0
        elif weather == "Drought":
            rate = 0.0
        else:
            rate = DRY_GROWTH_RATE_MULT

        if rate <= 0.0:
            continue

        if plot["fertilized"]:
            rate *= FERTILIZED_GROWTH_RATE_MULT
        season_mult = float(spec["seasonal_bonus"].get(season, 1.0))
        rate *= max(0.85, min(1.25, season_mult))

        old_age = int(plot["age"])
        cur_gp = float(plot.get("growth_progress", float(old_age)))
        new_gp = min(float(gdays), cur_gp + (dt_seconds / REALTIME_DAY_SECONDS) * rate)
        plot["growth_progress"] = round(new_gp, 4)
        new_age = min(gdays, int(new_gp))
        plot["age"] = new_age

        if new_gp >= float(gdays) - 1e-6:
            plot["growth_progress"] = float(gdays)
            plot["age"] = gdays
            plot["ready"] = True
            events.append((coord, "ripe"))
        elif new_age > old_age:
            events.append((coord, "stage"))

    return next_state, events


def advance_day(
    state: dict[str, Any],
    seed: int | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Sleep / end the current day without mutating `state`.

    Handles rain & sprinkler auto-watering, crop growth & maturity, drought withering,
    3x3 scarecrow pest protection, soil recovery, energy refill, daily price fluctuation,
    weather/pest forecast rolls, Day -> Season -> Year progression, and stewardship score.
    """
    rng = random.Random(seed)
    next_state = _clone_state(state)
    plots = next_state["plots"]
    season = next_state["season"]
    actual_weather = str(state["weather_forecast"])

    pest_prob = PEST_OUTCOME_PROB_ALERT if bool(state["pest_alert"]) else PEST_OUTCOME_PROB_NORMAL
    pest_occurred = rng.random() < pest_prob

    scarecrow_coords = [coord for coord, p in plots.items() if p["scarecrow"]]

    rain_watered = 0
    sprinkler_watered = 0
    grown_count = 0
    matured_count = 0
    withered_count = 0
    pest_losses = 0
    soil_sum = 0.0
    healthy_crops = 0

    for coord, plot in plots.items():
        crop = plot["crop"]

        if crop is None:
            plot["soil_health"] = round(min(1.0, float(plot["soil_health"]) + 0.03), 3)
            plot["growth_progress"] = 0.0
            plot["ready"] = False
            plot["withered"] = False
            plot["watered"] = bool(plot["sprinkler"])
            soil_sum += float(plot["soil_health"])
            continue

        if plot["withered"]:
            plot["soil_health"] = round(max(0.25, float(plot["soil_health"]) - 0.02), 3)
            plot["watered"] = bool(plot["sprinkler"])
            soil_sum += float(plot["soil_health"])
            continue

        spec = CROP_CONFIG[crop]
        used_sprinkler = bool(plot["sprinkler"])
        used_rain = actual_weather == "Rainy" and not used_sprinkler
        is_hydrated = bool(plot["watered"]) or used_rain or used_sprinkler

        if used_sprinkler:
            sprinkler_watered += 1
        elif used_rain:
            rain_watered += 1

        # Growth / Drought check
        gdays = int(spec["growth_days"])
        cur_gp = float(plot.get("growth_progress", float(plot["age"])))
        if is_hydrated:
            if not plot["ready"]:
                growth_step = 1
                season_bonus = float(spec["seasonal_bonus"].get(season, 1.0))
                if plot["fertilized"] and float(plot["soil_health"]) >= 0.85:
                    bonus_prob = 0.35 if season_bonus >= 1.05 else 0.20
                    if rng.random() < bonus_prob:
                        growth_step = 2
                new_gp = min(float(gdays), cur_gp + float(growth_step))
                plot["growth_progress"] = round(new_gp, 4)
                plot["age"] = min(gdays, int(new_gp))
                grown_count += 1
                if new_gp >= float(gdays) - 1e-6 or plot["age"] >= gdays:
                    plot["growth_progress"] = float(gdays)
                    plot["age"] = gdays
                    plot["ready"] = True
                    matured_count += 1
        else:
            if actual_weather == "Drought":
                plot["soil_health"] = round(max(0.25, float(plot["soil_health"]) - 0.06), 3)
                wither_prob = min(0.92, float(spec["drought_sensitivity"]) * 0.75 + 0.15)
                if plot["fertilized"]:
                    wither_prob *= 0.55
                if not plot["ready"] and rng.random() < wither_prob:
                    plot["withered"] = True
                    plot["ready"] = False
                    withered_count += 1
                    plot["watered"] = bool(plot["sprinkler"])
                    soil_sum += float(plot["soil_health"])
                    continue
            else:
                plot["soil_health"] = round(max(0.25, float(plot["soil_health"]) - 0.01), 3)

        # Pest check (3x3 scarecrow shield; already-ripe crops only threatened during active pest_alert)
        if pest_occurred and not plot["withered"] and (not plot["ready"] or bool(state["pest_alert"])):
            r, c = coord
            protected = any(abs(r - sr) <= 1 and abs(c - sc) <= 1 for sr, sc in scarecrow_coords)
            loss_prob = float(spec["pest_sensitivity"]) * (0.08 if protected else 0.62)
            if rng.random() < loss_prob:
                pest_losses += 1
                plot["withered"] = True
                plot["ready"] = False
                plot["watered"] = bool(plot["sprinkler"])
                soil_sum += float(plot["soil_health"])
                continue

        healthy_crops += 1
        # Reset watering flag for the new morning; sprinklers auto-water every morning
        plot["watered"] = bool(plot["sprinkler"])
        soil_sum += float(plot["soil_health"])

    # Advance calendar continuously: Day -> Season -> Year
    next_day = int(state["day"]) + 1
    next_season = season
    next_year = int(state["year"])
    season_changed = False
    year_changed = False

    if next_day > DAYS_PER_SEASON:
        next_day = 1
        season_idx = (SEASONS.index(season) + 1) % len(SEASONS)
        next_season = SEASONS[season_idx]
        season_changed = True
        if season_idx == 0:
            next_year += 1
            year_changed = True

    next_state["day"] = next_day
    next_state["season"] = next_season
    next_state["year"] = next_year
    next_state["stats"]["days_played"] = int(next_state["stats"]["days_played"]) + 1

    # Refill energy & passive morning water recovery
    next_state["energy"] = int(next_state["max_energy"])
    water_gain = 6 if actual_weather == "Rainy" else (2 if actual_weather == "Drought" else 4)
    next_state["water"] = min(int(next_state["max_water"]), int(next_state["water"]) + water_gain)

    # Fluctuate market prices & save prev_prices
    prev_prices = dict(state["prices"])
    new_prices, market_news = _roll_prices(next_season, rng, prev_prices=prev_prices)
    next_state["prev_prices"] = prev_prices
    next_state["prices"] = new_prices
    next_state["market_news"] = market_news

    # Roll next day's weather & pest alert
    next_state["weather_forecast"] = _weighted_choice(
        rng, list(WEATHER_PROBS[next_season].items())
    )
    next_state["pest_alert"] = rng.random() < PEST_ALERT_PROBS[next_season]

    # Award daily stewardship XP & player score
    avg_soil = soil_sum / float(GRID_SIZE * GRID_SIZE)
    stewardship_score = max(
        0,
        SCORE_REWARDS["day_stewardship_base"]
        + int(round(avg_soil * 10))
        + healthy_crops * 2
        - pest_losses * 5
        - withered_count * 4,
    )
    xp_gained = XP_REWARDS["day_survived"]
    leveled_up, final_score_gain = _award_xp_and_score(next_state, xp_gained, stewardship_score)

    day_summary: dict[str, Any] = {
        "prev_day": int(state["day"]),
        "prev_season": season,
        "prev_year": int(state["year"]),
        "new_day": next_day,
        "new_season": next_season,
        "new_year": next_year,
        "season_changed": season_changed,
        "year_changed": year_changed,
        "actual_weather": actual_weather,
        "next_weather": next_state["weather_forecast"],
        "pest_occurred": pest_occurred,
        "pest_alert_tomorrow": next_state["pest_alert"],
        "rain_watered": rain_watered,
        "sprinkler_watered": sprinkler_watered,
        "grown": grown_count,
        "matured": matured_count,
        "withered": withered_count,
        "pest_losses": pest_losses,
        "market_news": market_news,
        "xp_gained": xp_gained,
        "score_gained": final_score_gain,
        "leveled_up": leveled_up,
    }
    return next_state, day_summary


def apply_quest_and_advance_day(
    state: dict[str, Any],
    quest: list[Action],
    seed: int = 42,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Compatibility wrapper reserved for Update 2's batch quest/AI solver evaluation.

    Validates `quest`, executes each action via `perform_action`, and advances 1 day.
    """
    if not is_valid(quest, state):
        raise ValueError(f"Quest is not valid for the given state: {quest!r}")

    cur = _clone_state(state)
    # Apply planting before watering if both target the same plot in a batch quest
    ordered = sorted(
        quest,
        key=lambda a: (0 if a[0] in ("buy_seed", "buy_supply", "buy_upgrade", "sell", "sell_all") else
                       1 if a[0] in ("harvest", "clear", "refill_water", "eat_snack") else
                       2 if a[0] in ("plant", "fertilize", "scarecrow", "sprinkler") else 3),
    )

    action_results: list[dict[str, Any]] = []
    for act in ordered:
        cur, res = perform_action(cur, act)
        if not res["ok"]:
            raise ValueError(f"Failed executing action {act!r}: {res['message']}")
        action_results.append(res)

    next_state, day_summary = advance_day(cur, seed=seed)
    day_summary["actions_executed"] = len(action_results)
    return next_state, day_summary
