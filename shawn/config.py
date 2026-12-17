"""Game configuration, crop tables, action/supply/upgrade costs, leveling, and palette.

Pure Python stdlib only — never import pygame here.
"""

from __future__ import annotations

from typing import Any

# ---------------------------------------------------------------------------
# Core Farm & Search Constants
# ---------------------------------------------------------------------------
GRID_SIZE: int = 4  # 4x4 grid = 16 plots
DAILY_ENERGY: int = 20
MAX_WATER: int = 12
DEFAULT_BUDGET: int = 2000
SCORE_ROLLOUTS: int = 20
MAX_NEIGHBORS: int = 24
DAYS_PER_SEASON: int = 15
REALTIME_DAY_SECONDS: float = 10.0  # Real seconds per 1.0 hydrated growth day in live play
DRY_GROWTH_RATE_MULT: float = 0.25  # Passive sunlight growth multiplier when dry (non-Drought)
FERTILIZED_GROWTH_RATE_MULT: float = 1.25  # Extra live growth speed on fertilized plots

STARTING_GOLD: int = 120
STARTING_WATER: int = 10
STARTING_SEEDS: dict[str, int] = {"wheat": 4, "berry": 0, "pumpkin": 0}

# ---------------------------------------------------------------------------
# Crops (3 core crops with distinct growth, risk, XP, and seasonal profiles)
# ---------------------------------------------------------------------------
CROPS: tuple[str, ...] = ("wheat", "berry", "pumpkin")

CROP_CONFIG: dict[str, dict[str, Any]] = {
    "wheat": {
        "label": "Wheat",
        "seed_cost": 10,
        "base_price": 28,
        "growth_days": 2,
        "water_need": 1,
        "energy_plant": 2,
        "unlock_level": 1,
        "xp_plant": 6,
        "xp_harvest": 16,
        "score_harvest": 25,
        "drought_sensitivity": 0.30,
        "pest_sensitivity": 0.25,
        "soil_impact": -0.04,
        "seasonal_bonus": {
            "Spring": 1.12,
            "Summer": 1.00,
            "Autumn": 1.06,
            "Winter": 0.90,
        },
    },
    "berry": {
        "label": "Berry",
        "seed_cost": 24,
        "base_price": 70,
        "growth_days": 3,
        "water_need": 2,
        "energy_plant": 3,
        "unlock_level": 2,
        "xp_plant": 10,
        "xp_harvest": 30,
        "score_harvest": 55,
        "drought_sensitivity": 0.62,
        "pest_sensitivity": 0.58,
        "soil_impact": -0.07,
        "seasonal_bonus": {
            "Spring": 1.06,
            "Summer": 1.18,
            "Autumn": 1.00,
            "Winter": 0.85,
        },
    },
    "pumpkin": {
        "label": "Pumpkin",
        "seed_cost": 45,
        "base_price": 145,
        "growth_days": 4,
        "water_need": 3,
        "energy_plant": 4,
        "unlock_level": 3,
        "xp_plant": 16,
        "xp_harvest": 50,
        "score_harvest": 105,
        "drought_sensitivity": 0.85,
        "pest_sensitivity": 0.82,
        "soil_impact": -0.10,
        "seasonal_bonus": {
            "Spring": 0.95,
            "Summer": 1.05,
            "Autumn": 1.25,
            "Winter": 0.85,
        },
    },
}

# ---------------------------------------------------------------------------
# Action, Supply, and Upgrade Costs
# ---------------------------------------------------------------------------
WATER_ENERGY_COST: int = 2
WATER_UNIT_COST: int = 1
HARVEST_ENERGY_COST: int = 1
FERTILIZE_ENERGY_COST: int = 2
SCARECROW_ENERGY_COST: int = 3
SPRINKLER_ENERGY_COST: int = 3
CLEAR_ENERGY_COST: int = 1
REFILL_WATER_ENERGY_COST: int = 1
SELL_ENERGY_COST: int = 0
BUY_ENERGY_COST: int = 0
EAT_SNACK_ENERGY_COST: int = 0

SCARECROW_GOLD_COST: int = 35  # Market price for 1 scarecrow supply

ACTION_COSTS: dict[str, dict[str, int | None]] = {
    "plant": {"energy": None, "water": 0, "gold": 0},  # energy depends on crop; uses 1 seed
    "water": {"energy": WATER_ENERGY_COST, "water": WATER_UNIT_COST, "gold": 0},
    "harvest": {"energy": HARVEST_ENERGY_COST, "water": 0, "gold": 0},
    "fertilize": {"energy": FERTILIZE_ENERGY_COST, "water": 0, "gold": 0},
    "scarecrow": {"energy": SCARECROW_ENERGY_COST, "water": 0, "gold": 0},
    "sprinkler": {"energy": SPRINKLER_ENERGY_COST, "water": 0, "gold": 0},
    "clear": {"energy": CLEAR_ENERGY_COST, "water": 0, "gold": 0},
    "refill_water": {"energy": REFILL_WATER_ENERGY_COST, "water": 0, "gold": 0},
    "buy_seed": {"energy": BUY_ENERGY_COST, "water": 0, "gold": None},
    "buy_supply": {"energy": BUY_ENERGY_COST, "water": 0, "gold": None},
    "buy_upgrade": {"energy": BUY_ENERGY_COST, "water": 0, "gold": None},
    "eat_snack": {"energy": EAT_SNACK_ENERGY_COST, "water": 0, "gold": 0},
    "sell": {"energy": SELL_ENERGY_COST, "water": 0, "gold": 0},
    "sell_all": {"energy": SELL_ENERGY_COST, "water": 0, "gold": 0},
}

SUPPLIES: tuple[str, ...] = ("fertilizer", "scarecrow", "sprinkler", "snack")

SUPPLY_CONFIG: dict[str, dict[str, Any]] = {
    "fertilizer": {
        "label": "Fertilizer",
        "cost": 18,
        "unlock_level": 2,
        "soil_boost": 0.20,
        "bonus_yield_chance": 0.45,
        "desc": "+Soil & bonus harvest chance",
    },
    "scarecrow": {
        "label": "Scarecrow",
        "cost": SCARECROW_GOLD_COST,
        "unlock_level": 1,
        "radius": 1,  # 3x3 neighborhood
        "desc": "Protects 3x3 plots from pests",
    },
    "sprinkler": {
        "label": "Drip Sprinkler",
        "cost": 75,
        "unlock_level": 3,
        "desc": "Auto-waters plot every morning",
    },
    "snack": {
        "label": "Energy Snack",
        "cost": 20,
        "unlock_level": 1,
        "energy_restore": 8,
        "desc": "Restores +8 Energy mid-day",
    },
}

UPGRADES: tuple[str, ...] = ("upgrade_can", "upgrade_energy")

UPGRADE_CONFIG: dict[str, dict[str, Any]] = {
    "upgrade_can": {
        "label": "Watering Can",
        "state_key": "can_tier",
        "unlock_level": 2,
        "max_tier": 3,
        "costs": (90, 180, 320),
        "water_bonus": 4,
        "energy_bonus": 0,
        "desc": "+4 Max Water per tier",
    },
    "upgrade_energy": {
        "label": "Farmer Boots",
        "state_key": "boots_tier",
        "unlock_level": 2,
        "max_tier": 3,
        "costs": (110, 220, 380),
        "water_bonus": 0,
        "energy_bonus": 4,
        "desc": "+4 Max Energy per tier",
    },
}

# ---------------------------------------------------------------------------
# Leveling, XP, and Player Rank Progression
# ---------------------------------------------------------------------------
# XP required to advance FROM level -> level + 1
LEVEL_THRESHOLDS: dict[int, int] = {
    1: 60,
    2: 130,
    3: 220,
    4: 330,
    5: 460,
    6: 610,
}

# Stat increases granted upon reaching each level
LEVEL_REWARDS: dict[int, dict[str, int]] = {
    2: {"max_energy": 2, "max_water": 2},
    3: {"max_energy": 3, "max_water": 2},
}


def xp_for_next_level(level: int) -> int:
    """Return XP required to advance from `level` to `level + 1`."""
    if level in LEVEL_THRESHOLDS:
        return LEVEL_THRESHOLDS[level]
    if level < 1:
        return LEVEL_THRESHOLDS[1]
    return LEVEL_THRESHOLDS[6] + (level - 6) * 160


def level_stat_bonus(new_level: int) -> tuple[int, int]:
    """Return `(delta_max_energy, delta_max_water)` gained when reaching `new_level`."""
    if new_level in LEVEL_REWARDS:
        rew = LEVEL_REWARDS[new_level]
        return rew["max_energy"], rew["max_water"]
    if new_level >= 4:
        return 1, 1
    return 0, 0


def level_market_bonus_mult(level: int) -> float:
    """Continuous yield/market bonus multiplier for Level 4+."""
    if level <= 3:
        return 1.0
    return 1.0 + 0.04 * (level - 3)


# Ordered lowest -> highest: (min_level, min_score_for_rank, rank_title)
PLAYER_RANKS: tuple[tuple[int, int, str], ...] = (
    (1, 0, "Sprout Novice"),
    (2, 180, "Soil Keeper"),
    (3, 500, "Market Grower"),
    (4, 1200, "Harvest Master"),
    (6, 2500, "Grand Agronomist"),
)

# Action XP & Player Score rewards
XP_REWARDS: dict[str, int] = {
    "water": 2,
    "fertilize": 6,
    "scarecrow": 8,
    "sprinkler": 12,
    "clear": 2,
    "refill_water": 1,
    "sell_unit": 3,
    "upgrade": 20,
    "day_survived": 5,
}

SCORE_REWARDS: dict[str, int] = {
    "plant": 5,
    "water": 3,
    "fertilize": 10,
    "scarecrow": 18,
    "sprinkler": 25,
    "clear": 3,
    "upgrade": 60,
    "level_up": 100,
    "day_stewardship_base": 12,
}

# ---------------------------------------------------------------------------
# Seasons, Weather, and Pest Probabilities
# ---------------------------------------------------------------------------
SEASONS: tuple[str, ...] = ("Spring", "Summer", "Autumn", "Winter")
WEATHERS: tuple[str, ...] = ("Sunny", "Rainy", "Drought", "Storm")

WEATHER_PROBS: dict[str, dict[str, float]] = {
    "Spring": {"Sunny": 0.45, "Rainy": 0.35, "Drought": 0.10, "Storm": 0.10},
    "Summer": {"Sunny": 0.35, "Rainy": 0.15, "Drought": 0.40, "Storm": 0.10},
    "Autumn": {"Sunny": 0.40, "Rainy": 0.25, "Drought": 0.15, "Storm": 0.20},
    "Winter": {"Sunny": 0.25, "Rainy": 0.25, "Drought": 0.15, "Storm": 0.35},
}

FORECAST_OUTCOME_PROBS: dict[str, tuple[tuple[str, float], ...]] = {
    "Sunny": (("Sunny", 0.72), ("Rainy", 0.12), ("Drought", 0.10), ("Storm", 0.06)),
    "Rainy": (("Rainy", 0.74), ("Sunny", 0.14), ("Storm", 0.10), ("Drought", 0.02)),
    "Drought": (("Drought", 0.78), ("Sunny", 0.14), ("Storm", 0.05), ("Rainy", 0.03)),
    "Storm": (("Storm", 0.70), ("Rainy", 0.18), ("Sunny", 0.08), ("Drought", 0.04)),
}

PEST_ALERT_PROBS: dict[str, float] = {
    "Spring": 0.16,
    "Summer": 0.26,
    "Autumn": 0.30,
    "Winter": 0.08,
}

PEST_OUTCOME_PROB_ALERT: float = 0.75
PEST_OUTCOME_PROB_NORMAL: float = 0.10

SEASON_PRICE_MULT: dict[str, dict[str, float]] = {
    "Spring": {"wheat": 1.04, "berry": 1.05, "pumpkin": 0.95},
    "Summer": {"wheat": 0.96, "berry": 1.18, "pumpkin": 1.05},
    "Autumn": {"wheat": 1.05, "berry": 1.00, "pumpkin": 1.26},
    "Winter": {"wheat": 1.16, "berry": 1.20, "pumpkin": 1.12},
}

# ---------------------------------------------------------------------------
# Cozy Pixel-Art Color Palette (RGB tuples, zero pygame dependency)
# ---------------------------------------------------------------------------
PIXEL_PALETTE: dict[str, tuple[int, int, int]] = {
    "bg_grass_1": (88, 152, 72),
    "bg_grass_2": (76, 138, 62),
    "bg_grass_3": (104, 168, 82),
    "bg_autumn_1": (152, 124, 62),
    "bg_autumn_2": (134, 106, 52),
    "bg_winter_1": (182, 206, 218),
    "bg_winter_2": (164, 190, 204),
    "bg_summer_1": (102, 164, 68),
    "bg_summer_2": (88, 148, 56),
    "dirt_path": (176, 134, 88),
    "dirt_path_dark": (146, 106, 66),
    "fence_light": (174, 118, 66),
    "fence_dark": (118, 74, 38),
    "soil_dry": (148, 102, 64),
    "soil_dry_dark": (122, 80, 48),
    "soil_wet": (84, 54, 34),
    "soil_wet_dark": (66, 42, 26),
    "soil_crack": (92, 62, 38),
    "fert_fleck_1": (146, 218, 92),
    "fert_fleck_2": (244, 212, 86),
    "ui_wood_dark": (48, 30, 22),
    "ui_wood_mid": (86, 54, 36),
    "ui_wood_light": (138, 92, 58),
    "ui_panel": (36, 26, 24),
    "ui_panel_alt": (52, 38, 34),
    "ui_cream": (244, 232, 198),
    "ui_muted": (176, 160, 136),
    "ui_gold": (248, 206, 64),
    "ui_water": (76, 178, 242),
    "ui_energy": (250, 152, 56),
    "ui_xp": (124, 228, 114),
    "ui_danger": (232, 76, 76),
    "ui_purple": (184, 116, 232),
    "ui_select": (252, 234, 112),
    "white": (255, 255, 255),
    "black": (20, 16, 16),
    "stone_light": (168, 174, 182),
    "stone_mid": (120, 126, 136),
    "stone_dark": (78, 82, 92),
    "wheat_1": (236, 198, 76),
    "wheat_2": (196, 152, 46),
    "berry_1": (214, 52, 96),
    "berry_2": (158, 32, 68),
    "pumpkin_1": (236, 126, 36),
    "pumpkin_2": (188, 88, 22),
    "leaf_1": (96, 186, 72),
    "leaf_2": (56, 132, 48),
    "wither_1": (122, 96, 68),
    "wither_2": (86, 66, 46),
}

# ---------------------------------------------------------------------------
# Reserved AI Scoring Weights for Update 2 (Quest & AI Integration)
# ---------------------------------------------------------------------------
# TODO [Next Update - AI & Quest Integration]: Tune weights when implementing shawn/quest.py score().
SCORING_WEIGHTS: dict[str, float] = {
    "profit": 1.00,
    "soil_health": 18.0,
    "risk": 1.25,
    "water_cost": 4.0,
    "drought_water_bonus": 16.0,
    "drought_unwatered_penalty": 1.15,
    "scarecrow_pest_reduction": 0.85,
    "scarecrow_synergy_per_crop": 7.5,
    "diversity_2_crops": 8.0,
    "diversity_3_crops": 18.0,
    "end_of_season_sell_bonus": 0.12,
    "end_of_season_frost_penalty": 0.65,
}
