"""Pytest suite for Sprout Energy core farm engine, progression, market, and Update 2 stubs.

Run from repository root:
    pytest shawn/test_core.py -s
"""

from __future__ import annotations

import ast
import copy
from pathlib import Path

import pytest

from shawn.config import (
    CROP_CONFIG,
    CROPS,
    DAYS_PER_SEASON,
    GRID_SIZE,
    SEASONS,
    SUPPLY_CONFIG,
    UPGRADE_CONFIG,
)
from shawn.quest import (
    action_energy_cost,
    canonical_key,
    explain_quest,
    is_valid,
    neighbors,
    random_quest,
    score,
)
from shawn.state import (
    SCENARIOS,
    advance_day,
    apply_quest_and_advance_day,
    compute_player_rank,
    make_initial_state,
    make_scenario_state,
    perform_action,
    state_from_json_dict,
    state_to_json_dict,
    tick_real_time_growth,
)


def test_farming_actions_and_market_mechanics() -> None:
    """Verify plant, water, refill, buy, snack, scarecrow, fertilize, sprinkler, harvest, sell."""
    s0 = make_initial_state(seed=42)
    snapshot = copy.deepcopy(s0)

    # Plant wheat on an empty plot
    s1, res = perform_action(s0, ("plant", (1, 0), "wheat"))
    assert res["ok"] is True
    assert s1["plots"][(1, 0)]["crop"] == "wheat"
    assert s1["seeds"]["wheat"] == s0["seeds"]["wheat"] - 1
    assert s1["energy"] == s0["energy"] - CROP_CONFIG["wheat"]["energy_plant"]
    assert res["xp_gained"] == CROP_CONFIG["wheat"]["xp_plant"]
    assert s0 == snapshot  # Input state was NOT mutated

    # Water newly planted plot
    s2, res = perform_action(s1, ("water", (1, 0), None))
    assert res["ok"] is True
    assert s2["plots"][(1, 0)]["watered"] is True
    assert s2["water"] == s1["water"] - 1

    # Refill water at the Well
    s3, res = perform_action(s2, ("refill_water", None, None))
    assert res["ok"] is True
    assert s3["water"] == s3["max_water"]

    # Place starter scarecrow
    s4, res = perform_action(s3, ("scarecrow", (1, 1), None))
    assert res["ok"] is True
    assert s4["plots"][(1, 1)]["scarecrow"] is True
    assert s4["supplies"]["scarecrow"] == 0

    # Eat starter snack to restore energy
    energy_before = s4["energy"]
    s5, res = perform_action(s4, ("eat_snack", None, None))
    assert res["ok"] is True
    assert s5["energy"] > energy_before
    assert s5["supplies"]["snack"] == 0

    # Buy seeds & supplies from Market
    s6, res = perform_action(s5, ("buy_seed", "wheat", 2))
    assert res["ok"] is True
    assert s6["seeds"]["wheat"] == s5["seeds"]["wheat"] + 2
    assert res["gold_delta"] == -2 * CROP_CONFIG["wheat"]["seed_cost"]

    s7, res = perform_action(s6, ("buy_supply", "snack", 1))
    assert res["ok"] is True
    assert s7["supplies"]["snack"] == 1

    # Locked Level-2 berry seed purchase fails at Level 1
    s_fail, res_fail = perform_action(s7, ("buy_seed", "berry", 1))
    assert res_fail["ok"] is False
    assert s_fail["gold"] == s7["gold"]

    # Sell 1 wheat from inventory
    s8, res = perform_action(s7, ("sell", None, "wheat"))
    assert res["ok"] is True
    assert s8["inventory"]["wheat"] == 0
    assert res["gold_delta"] > 0
    assert s8["stats"]["sold"] == 1
    assert s8["stats"]["gold_earned"] == res["gold_delta"]

    # Level 3 state: test fertilize, sprinkler, upgrade, harvest, clear, sell_all
    sc = make_scenario_state("price_spike", seed=12)
    sc["gold"] = 800
    sc, res = perform_action(sc, ("buy_supply", "fertilizer", 1))
    assert res["ok"] is True
    sc, res = perform_action(sc, ("fertilize", (0, 0), None))
    assert res["ok"] is True
    assert sc["plots"][(0, 0)]["fertilized"] is True

    sc, res = perform_action(sc, ("buy_supply", "sprinkler", 1))
    assert res["ok"] is True
    sc, res = perform_action(sc, ("sprinkler", (0, 0), None))
    assert res["ok"] is True
    assert sc["plots"][(0, 0)]["sprinkler"] is True
    assert sc["plots"][(0, 0)]["watered"] is True

    # Permanent upgrades
    max_w_before = sc["max_water"]
    sc, res = perform_action(sc, ("buy_upgrade", "upgrade_can", None))
    assert res["ok"] is True
    assert sc["upgrades"]["can_tier"] == 1
    assert sc["max_water"] == max_w_before + UPGRADE_CONFIG["upgrade_can"]["water_bonus"]

    max_e_before = sc["max_energy"]
    sc, res = perform_action(sc, ("buy_upgrade", "upgrade_energy", None))
    assert res["ok"] is True
    assert sc["upgrades"]["boots_tier"] == 1
    assert sc["max_energy"] == max_e_before + UPGRADE_CONFIG["upgrade_energy"]["energy_bonus"]

    # Harvest ready berry at (0, 2) in price_spike scenario
    inv_before = sc["inventory"]["berry"]
    sc, res = perform_action(sc, ("harvest", (0, 2), None))
    assert res["ok"] is True
    assert sc["inventory"]["berry"] > inv_before
    assert sc["plots"][(0, 2)]["crop"] is None

    # Sell all berries
    sc, res = perform_action(sc, ("sell_all", None, "berry"))
    assert res["ok"] is True
    assert sc["inventory"]["berry"] == 0
    assert res["gold_delta"] > 0

    # Clear an existing growing crop at (2, 0)
    sc, res = perform_action(sc, ("clear", (2, 0), None))
    assert res["ok"] is True
    assert sc["plots"][(2, 0)]["crop"] is None


def test_xp_level_ups_score_and_rank_progression() -> None:
    """Verify farm_score, high_score, XP accumulation, and Level 1 -> 2 -> 3+ unlocks."""
    state = make_initial_state(seed=7)
    assert state["level"] == 1
    assert state["unlocked_crops"] == ["wheat"]
    assert compute_player_rank(state) == "Sprout Novice"

    # Repeatedly harvest mature wheat & sell to accumulate XP organically across Level 1 -> 2 -> 3 -> 4
    reached_levels: set[int] = {1}
    prev_high = 0
    for step in range(40):
        # Ensure we have a ripe plot to harvest (plant & advance or stage a ripe crop)
        if state["energy"] < 4:
            state, _ = advance_day(state, seed=100 + step)

        # Pick best unlocked crop to plant & ripen via watered days
        crop = state["unlocked_crops"][-1]
        if state["seeds"][crop] == 0:
            if state["gold"] < CROP_CONFIG[crop]["seed_cost"]:
                for c in CROPS:
                    if state["inventory"][c] > 0:
                        state, _ = perform_action(state, ("sell_all", None, c))
            state, _ = perform_action(state, ("buy_seed", crop, 2))

        if state["plots"][(3, 3)]["crop"] is None and state["seeds"][crop] > 0:
            state, _ = perform_action(state, ("plant", (3, 3), crop))

        # Water and sleep until ripe
        while state["plots"][(3, 3)]["crop"] is not None and not state["plots"][(3, 3)]["ready"]:
            if state["plots"][(3, 3)]["withered"]:
                state, _ = perform_action(state, ("clear", (3, 3), None))
                break
            if not state["plots"][(3, 3)]["watered"]:
                if state["water"] == 0:
                    state, _ = perform_action(state, ("refill_water", None, None))
                state, _ = perform_action(state, ("water", (3, 3), None))
            state, _ = advance_day(state, seed=500 + step * 10 + state["day"])

        if state["plots"][(3, 3)]["ready"]:
            state, _ = perform_action(state, ("harvest", (3, 3), None))
            for c in CROPS:
                if state["inventory"][c] > 0:
                    state, _ = perform_action(state, ("sell_all", None, c))

        reached_levels.add(state["level"])
        assert state["high_score"] >= state["farm_score"]
        assert state["high_score"] >= prev_high
        prev_high = state["high_score"]
        if state["level"] >= 4:
            break

    assert 2 in reached_levels
    assert 3 in reached_levels
    assert state["level"] >= 3
    assert "berry" in state["unlocked_crops"]
    assert "pumpkin" in state["unlocked_crops"]
    assert state["max_energy"] > 20
    assert state["max_water"] > 12
    assert state["farm_score"] > 200
    assert compute_player_rank(state) != "Sprout Novice"


def test_multi_day_advance_seasons_weather_sprinkler_scarecrow_and_prices() -> None:
    """Verify 25+ continuous days, season transitions, immutability, rain/sprinkler, drought, pests."""
    state = make_initial_state(seed=10)
    seasons_seen: set[str] = {state["season"]}
    observed_prices: set[tuple[int, int, int]] = {
        (state["prices"]["wheat"], state["prices"]["berry"], state["prices"]["pumpkin"])
    }

    # Simulate 32 days (covers at least 2 full seasons of 15 days each)
    for d in range(32):
        prev_copy = copy.deepcopy(state)
        next_s, summary = advance_day(state, seed=1000 + d)
        assert state == prev_copy  # Pure / non-mutating check
        assert next_s["prev_prices"] == state["prices"]
        assert next_s["energy"] == next_s["max_energy"]
        assert isinstance(next_s["market_news"], str) and len(next_s["market_news"]) > 0
        seasons_seen.add(next_s["season"])
        observed_prices.add(
            (next_s["prices"]["wheat"], next_s["prices"]["berry"], next_s["prices"]["pumpkin"])
        )
        state = next_s

    assert len(seasons_seen) >= 3  # Spring -> Summer -> Autumn
    assert len(observed_prices) >= 10
    assert state["stats"]["days_played"] >= 33

    # Rainy day auto-waters unwatered crop and advances growth
    rain_state = make_initial_state(seed=3)
    rain_state["weather_forecast"] = "Rainy"
    rain_state["pest_alert"] = False
    rain_state["plots"][(0, 1)]["watered"] = False
    age_before = rain_state["plots"][(0, 1)]["age"]
    rain_next, rain_sum = advance_day(rain_state, seed=99)
    assert rain_sum["rain_watered"] >= 1
    assert rain_next["plots"][(0, 1)]["age"] > age_before

    # Sprinkler auto-waters plot even on Sunny/Drought days
    sprk_state = make_initial_state(seed=4)
    sprk_state["weather_forecast"] = "Drought"
    sprk_state["pest_alert"] = False
    sprk_state["plots"][(0, 1)]["sprinkler"] = True
    sprk_state["plots"][(0, 1)]["watered"] = False
    sprk_next, sprk_sum = advance_day(sprk_state, seed=99)
    assert sprk_sum["sprinkler_watered"] >= 1
    assert sprk_next["plots"][(0, 1)]["age"] >= 1
    assert sprk_next["plots"][(0, 1)]["watered"] is True  # Morning auto-water
    assert sprk_next["plots"][(0, 1)]["withered"] is False

    # Drought stresses unwatered fragile crops (pumpkin) across seeds
    wither_seen = False
    for sd in range(30):
        dr = make_scenario_state("drought", seed=sd)
        dr["pest_alert"] = False
        dr_next, dr_sum = advance_day(dr, seed=sd)
        if dr_sum["withered"] > 0:
            wither_seen = True
            break
    assert wither_seen, "Unwatered crops in Drought should experience withering risk."

    # Scarecrow 3x3 significantly lowers pest losses compared to unprotected field
    protected_losses = 0
    unprotected_losses = 0
    for sd in range(60):
        unprot = make_scenario_state("pest_outbreak", seed=42)
        unprot["weather_forecast"] = "Sunny"
        for coord in ((1, 1), (1, 2), (2, 1), (2, 2)):
            unprot["plots"][coord]["watered"] = True
        prot = copy.deepcopy(unprot)
        prot["plots"][(1, 1)]["scarecrow"] = True

        _, sum_u = advance_day(unprot, seed=200 + sd)
        _, sum_p = advance_day(prot, seed=200 + sd)
        unprotected_losses += sum_u["pest_losses"]
        protected_losses += sum_p["pest_losses"]

    assert protected_losses < unprotected_losses

    # Compatibility wrapper apply_quest_and_advance_day works cleanly
    wrap_state = make_initial_state(seed=42)
    q = [("plant", (2, 2), "wheat"), ("water", (2, 2), None)]
    w_next, w_sum = apply_quest_and_advance_day(wrap_state, q, seed=42)
    assert w_sum["actions_executed"] == 2
    assert w_next["day"] == 2


def test_quest_validation_energy_and_canonical_key_edge_cases() -> None:
    """Verify is_valid, action_energy_cost, and canonical_key edge cases."""
    state = make_initial_state(seed=42)

    # Energy costs for all valid action types
    assert action_energy_cost(("plant", (1, 0), "wheat")) == 2
    assert action_energy_cost(("plant", (1, 0), "berry")) == 3
    assert action_energy_cost(("plant", (1, 0), "pumpkin")) == 4
    assert action_energy_cost(("water", (0, 0), None)) == 2
    assert action_energy_cost(("harvest", (0, 0), None)) == 1
    assert action_energy_cost(("fertilize", (0, 0), None)) == 2
    assert action_energy_cost(("scarecrow", (0, 0), None)) == 3
    assert action_energy_cost(("sprinkler", (0, 0), None)) == 3
    assert action_energy_cost(("clear", (0, 0), None)) == 1
    assert action_energy_cost(("refill_water", None, None)) == 1
    assert action_energy_cost(("sell", None, "wheat")) == 0
    assert action_energy_cost(("sell_all", None, "wheat")) == 0
    assert action_energy_cost(("buy_seed", "wheat", 2)) == 0
    assert action_energy_cost(("eat_snack", None, None)) == 0

    with pytest.raises(ValueError):
        action_energy_cost(("fly_to_moon", None, None))

    # Order-independent canonical_key
    q1 = [("water", (1, 0), None), ("plant", (1, 0), "wheat"), ("sell", None, "wheat")]
    q2 = [("sell", None, "wheat"), ("plant", (1, 0), "wheat"), ("water", (1, 0), None)]
    assert canonical_key(q1) == canonical_key(q2)
    assert is_valid(q1, state) is True
    assert is_valid(q2, state) is True

    # Edge cases that MUST be invalid
    assert is_valid([("plant", (0, 0), "wheat")], state) is False  # Occupied plot
    assert is_valid([("plant", (1, 0), "berry")], state) is False  # Locked at Lv 1
    assert is_valid([("plant", (GRID_SIZE, 0), "wheat")], state) is False  # Out of bounds
    assert is_valid([("plant", (True, 0), "wheat")], state) is False  # Bool coord rejected
    assert is_valid([("water", (2, 2), None)], state) is False  # Empty plot
    assert is_valid([("harvest", (0, 0), None)], state) is False  # Not ready yet
    assert is_valid([("sell", None, "pumpkin")], state) is False  # 0 in inventory
    assert is_valid([("buy_seed", "wheat", 0)], state) is False  # Non-positive qty
    assert is_valid([("buy_seed", "wheat", 999)], state) is False  # Over gold budget
    assert is_valid([("buy_supply", "sprinkler", 1)], state) is False  # Locked at Lv 1
    assert is_valid([("buy_upgrade", "upgrade_can", None)], state) is False  # Locked at Lv 1

    # Save/load JSON serialization round-trip preserves schema cleanly
    serialized = state_to_json_dict(state)
    restored = state_from_json_dict(serialized)
    assert restored == state


def test_dynamic_realtime_growth_and_harvest_retention() -> None:
    """Verify crops grow dynamically over real time, ripen without END DAY, and retain harvests."""
    s0 = make_initial_state(seed=42)
    s0["weather_forecast"] = "Sunny"
    s0["plots"][(0, 1)]["crop"] = "berry"
    s0["plots"][(0, 1)]["age"] = 1
    s0["plots"][(0, 1)]["growth_progress"] = 1.0
    s0["plots"][(0, 1)]["watered"] = False
    snapshot = copy.deepcopy(s0)

    # Dry berry on Sunny day grows dynamically (slow passive 1x rate) without needing END DAY
    s_dry, _ = tick_real_time_growth(s0, dt_seconds=8.0)
    assert s0 == snapshot  # Non-mutating check
    assert s_dry["plots"][(0, 1)]["growth_progress"] > 1.0

    # Watering gives 4x faster dynamic growth and ripens berry smoothly without END DAY
    s_wet, res_w = perform_action(s_dry, ("water", (0, 1), None))
    assert res_w["ok"] is True
    gp_after_water = s_wet["plots"][(0, 1)]["growth_progress"]
    s_mid, _ = tick_real_time_growth(s_wet, dt_seconds=8.0)
    assert (s_mid["plots"][(0, 1)]["growth_progress"] - gp_after_water) > (
        s_dry["plots"][(0, 1)]["growth_progress"] - 1.0
    )

    # Continue ticking live until ripe
    cur = s_mid
    ripe_seen = False
    for _ in range(30):
        cur, events = tick_real_time_growth(cur, dt_seconds=1.0)
        if ((0, 1), "ripe") in events:
            ripe_seen = True
            break
    assert ripe_seen is True
    assert cur["plots"][(0, 1)]["ready"] is True
    assert cur["plots"][(0, 1)]["age"] == CROP_CONFIG["berry"]["growth_days"]

    # Harvest ripe berry -> lands safely in inventory ("Barn Stock") and persists across days & save/load
    inv_before = cur["inventory"]["berry"]
    s_harv, res_h = perform_action(cur, ("harvest", (0, 1), None))
    assert res_h["ok"] is True
    assert res_h["crop"] == "berry"
    assert s_harv["inventory"]["berry"] == inv_before + res_h["yield_qty"]
    assert s_harv["stats"]["harvest_by_crop"]["berry"] >= 1

    # Persists through advance_day and JSON save/load without loss
    s_next_day, _ = advance_day(s_harv, seed=77)
    assert s_next_day["inventory"]["berry"] == s_harv["inventory"]["berry"]
    restored = state_from_json_dict(state_to_json_dict(s_next_day))
    assert restored["inventory"]["berry"] == s_harv["inventory"]["berry"]

    # Dry crop during Drought pauses dynamic growth until watered
    dr = make_scenario_state("drought", seed=42)
    gp_before = dr["plots"][(0, 1)]["growth_progress"]
    dr_after, _ = tick_real_time_growth(dr, dt_seconds=10.0)
    assert dr_after["plots"][(0, 1)]["growth_progress"] == gp_before


def test_scenarios_and_update2_stubs_import_cleanly() -> None:
    """Verify all 5 scenarios build cleanly and Update 2 AI/Quest stubs import without error."""
    assert len(SCENARIOS) == 5
    required_keys = {
        "season",
        "day",
        "year",
        "weather_forecast",
        "gold",
        "water",
        "energy",
        "pest_alert",
        "prices",
        "prev_prices",
        "market_news",
        "plots",
        "inventory",
        "seeds",
        "supplies",
        "upgrades",
        "level",
        "xp",
        "xp_to_next",
        "farm_score",
        "high_score",
        "max_energy",
        "max_water",
        "unlocked_crops",
        "stats",
    }

    for name in SCENARIOS:
        s = make_scenario_state(name, seed=42)
        assert required_keys.issubset(s.keys())
        assert len(s["plots"]) == GRID_SIZE * GRID_SIZE
        assert s["season"] in SEASONS
        assert 1 <= s["day"] <= DAYS_PER_SEASON
        assert all(c in s["prices"] and c in s["inventory"] and c in s["seeds"] for c in CROPS)
        assert all(k in s["supplies"] for k in SUPPLY_CONFIG)

    # Verify Update 2 stubs are clean no-op placeholders (no active AI/quest logic yet)
    s0 = make_initial_state(seed=42)
    assert random_quest(s0) == []
    assert neighbors([], s0) == []
    assert score([], s0) == 0.0
    exp = explain_quest([], s0)
    assert "Update 2" in exp["reason"]

    # Import all teammate solver/script stubs
    from jahrin.tabu import solve as tabu_solve
    from karishma.beam import solve as beam_solve
    from sayeda.greedy import solve as greedy_solve
    from shawn.baselines import solve as random_solve

    for solver in (random_solve, greedy_solve, tabu_solve, beam_solve):
        q, sc, hist = solver(s0, seed=42, budget=100)
        assert q == []
        assert sc == 0.0
        assert hist == []

    # Verify zero `import pygame` outside karishma/game.py (using AST inspection)
    repo_root = Path(__file__).resolve().parent.parent
    for py_file in repo_root.rglob("*.py"):
        rel = py_file.relative_to(repo_root)
        if ".venv" in rel.parts or rel == Path("karishma/game.py"):
            continue
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(rel))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert all(alias.name != "pygame" for alias in node.names), f"pygame import in {rel}"
            elif isinstance(node, ast.ImportFrom):
                assert node.module != "pygame", f"pygame import in {rel}"
