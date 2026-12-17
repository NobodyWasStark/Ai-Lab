# Sprout Energy — CSE 3812 AI Lab (Team Incognito)

**Sprout Energy** is a continuous, level-by-level pixelated farming simulation and AI search lab project built in Python 3.11+.

- **Current Milestone (v1 — Playable Farming Game):** Full core farming simulation (`shawn/`) and crisp pixelated Pygame farming game (`karishma/game.py`) featuring soil care, planting, watering, fertilizing, scarecrows, drip sprinklers, harvesting, live fluctuating market prices, shop upgrades, XP/levels, player score & rank tracking, weather/seasons, and save/continue (`savegame.json`).
- **Next Milestone (v2 — Quest & AI Integration):** All AI solvers (`Random`, `Greedy`, `Tabu`, `Local Beam`), quest scoring/neighborhood generation (`shawn/quest.py`), benchmarks (`sayeda/evaluate.py`), and plots (`jahrin/plots.py`) are cleanly scoped as starter stubs (`TODO`) so every member can build in their own folder without merge conflicts.

---

## 1. Repository Structure & Folder Ownership

| Member | Folder | Feature Branch | Current Milestone Status | Update 2 Responsibility |
| :--- | :--- | :--- | :--- | :--- |
| **Shawn** (Member 1) | `shawn/` | `feature/core-simulation` | **Complete** (`config.py`, `state.py`, `quest.py` validators, `test_core.py`) | Complete `quest.py` (`random_quest`, `neighbors`, `score`, `explain_quest`) & `baselines.py` (Random Search) |
| **Sayeda** (Member 2) | `sayeda/` | `feature/greedy-search` | **Starter Stubs** (`greedy.py`, `evaluate.py`) | Implement Greedy Search & 5-scenario x 30-seed benchmark runner |
| **Jahrin** (Member 3) | `jahrin/` | `feature/tabu-search` | **Starter Stubs** (`tabu.py`, `plots.py`) | Implement Tabu Search & Matplotlib convergence/comparison plots |
| **Karishma** (Member 4) | `karishma/` | `feature/beam-search-ui` | **Game Complete** (`game.py`), **Stub** (`beam.py`) | Implement Local Beam Search & plug Quest Board / AI Advisor into `game.py` |

> **Architecture Rule:** Zero `import pygame` outside `karishma/game.py`. All modules use package-root imports (e.g., `from shawn.state import make_initial_state, perform_action, advance_day`) and are launched from the repository root with `python -m <folder>.<module>`.

---

## 2. Quickstart Setup

```bash
# 1. Create and activate a Python 3.11+ virtual environment
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the core test suite
pytest shawn/test_core.py -s

# 4. Launch the pixelated farming game
python -m karishma.game
```

---

## 3. How to Play (`python -m karishma.game`)

### Controls
| Input | Action |
| :--- | :--- |
| **Left Click** on plot | Use active tool on that farm tile |
| **WASD / Arrow Keys** | Move plot selection cursor |
| **E / Enter** | Use active tool on cursor plot |
| **1 – 9** | Select hotbar tool (`1` Wheat, `2` Berry, `3` Pumpkin, `4` Water, `5` Harvest, `6` Fertilizer, `7` Scarecrow, `8` Sprinkler, `9` Clear/Shovel) |
| **F** or click **Water Well** | Refill watering can to `max_water` (1 Energy) |
| **Q** or click **Snack** | Eat an Energy Snack (`+8` Energy mid-day) |
| **M** or click **Market Stall** | Open Market & Supply Shop (Sell Crops / Buy Seeds, Supplies & Upgrades) |
| **Tab** or click **STAT** | Open Farm Ledger & Player Stats overlay |
| **Space** or click **END DAY** | Sleep / skip to the next morning (Morning Report); crops also grow dynamically in real time! |
| **F5 / Ctrl+S** and **F9 / Ctrl+L** | Save / Load farm (`savegame.json`) — also available via the Pause Menu (`R`/`Esc`) |
| **R** or **Esc** | Open Farm Menu & 5 Sandbox Scenarios (`1`–`5`) |

### Leveling, Unlocks & Farmer Ranks
- **Level 1 (`Sprout Novice`)**: `wheat` unlocked, starter gold & seeds, Scarecrows & Energy Snacks available in Market.
- **Level 2 (`Soil Keeper`)**: Unlocks `berry`, Fertilizer, Watering Can upgrade (`+4 max_water`), Farmer Boots upgrade (`+4 max_energy`), plus `+2 max_energy` & `+2 max_water`.
- **Level 3 (`Market Grower`)**: Unlocks `pumpkin` & Drip Sprinklers (auto-waters plot every morning), plus `+3 max_energy` & `+2 max_water`.
- **Level 4+ (`Harvest Master` -> `Grand Agronomist`)**: Continuous scaling with `+1 max_energy`, `+1 max_water`, bonus yield chance, and `+4%` market price bonus per level above 3.

### Live Market & Weather Mechanics
- Daily crop prices fluctuate by season and market events, tracked via `prev_prices` and a daily `market_news` headline (e.g., `Berry Surge! +35%`).
- **Rainy** days auto-water all crops; **Drip Sprinklers** auto-water their plot every morning.
- **Drought** days dry out and risk withering unwatered crops.
- **Pest Alerts** warn of overnight raids; **Scarecrows** protect every crop in their 3x3 neighborhood.

---

## 4. Shared State Schema & Action Contract

### `state` Dictionary Schema (`shawn/state.py`)
```python
{
    # Core AI-lab keys
    "season": "Spring",               # "Spring" | "Summer" | "Autumn" | "Winter"
    "day": 1,                         # 1..15 per season
    "weather_forecast": "Sunny",      # "Sunny" | "Rainy" | "Drought" | "Storm"
    "gold": 120,
    "water": 10,
    "energy": 20,
    "pest_alert": False,
    "prices": {"wheat": 28, "berry": 70, "pumpkin": 145},
    "plots": {
        (r, c): {                     # 0 <= r < 4, 0 <= c < 4
            "crop": None,             # "wheat" | "berry" | "pumpkin" | None
            "age": 0,
            "watered": False,
            "fertilized": False,
            "scarecrow": False,
            "sprinkler": False,
            "soil_health": 0.90,
            "ready": False,
            "withered": False,
        }
    },
    "inventory": {"wheat": 1, "berry": 0, "pumpkin": 0},

    # Continuous farming, progression, market & player score keys
    "year": 1,
    "level": 1,
    "xp": 0,
    "xp_to_next": 60,
    "farm_score": 0,
    "high_score": 0,
    "max_energy": 20,
    "max_water": 12,
    "seeds": {"wheat": 4, "berry": 0, "pumpkin": 0},
    "supplies": {"fertilizer": 0, "scarecrow": 1, "sprinkler": 0, "snack": 1},
    "upgrades": {"can_tier": 0, "boots_tier": 0},
    "unlocked_crops": ["wheat"],
    "prev_prices": {"wheat": 28, "berry": 70, "pumpkin": 145},
    "market_news": "Steady Spring Market",
    "stats": {
        "planted": 0, "harvested": 0, "sold": 0,
        "gold_earned": 0, "days_played": 1,
        "harvest_by_crop": {"wheat": 0, "berry": 0, "pumpkin": 0},
    },
}
```

### Action Tuple Formats (`shawn/quest.py` & `shawn/state.py`)
- Farming: `("plant", (r, c), crop)`, `("water", (r, c), None)`, `("harvest", (r, c), None)`, `("fertilize", (r, c), None)`, `("scarecrow", (r, c), None)`, `("sprinkler", (r, c), None)`, `("clear", (r, c), None)`, `("refill_water", None, None)`
- Market & Supplies: `("buy_seed", crop, qty)`, `("buy_supply", item, qty)`, `("buy_upgrade", upgrade_name, None)`, `("eat_snack", None, None)`, `("sell", None, crop)`, `("sell_all", None, crop)`

### Reserved AI Solver Contract (Update 2)
Every solver (`shawn.baselines`, `sayeda.greedy`, `jahrin.tabu`, `karishma.beam`) implements:
```python
def solve(state: dict, seed: int = 42, budget: int = 2000) -> tuple[list, float, list[float]]:
    """Return (best_quest, best_score, history) with len(history) <= budget."""
```

---

## 5. Next Update Roadmap (Update 2 — AI & Quest Integration)

1. **`shawn/quest.py` & `shawn/baselines.py`**: Implement `random_quest`, `neighbors`, deterministic Monte Carlo `score`, `explain_quest`, and the Random Search baseline.
2. **`sayeda/greedy.py` & `sayeda/evaluate.py`**: Implement energy-efficiency Greedy Search and the 5 scenarios x 30 seeds benchmark exporting `outputs/results.csv` and `outputs/histories.json`.
3. **`jahrin/tabu.py` & `jahrin/plots.py`**: Implement Tabu Search (`deque` tabu tenure + aspiration) and Matplotlib convergence + scenario comparison charts.
4. **`karishma/beam.py` & `karishma/game.py`**: Implement Local Beam Search (`beam_width=5` + stagnation restarts) and activate the reserved `_open_quest_ai_advisor_stub()` hook in `karishma/game.py` to display the Daily Quest Board & AI Advisor.

---

## 6. Git Workflow Rules

1. Always start from an up-to-date `main` branch:
   ```bash
   git checkout main
   git pull origin main
   ```
2. Work on your assigned feature branch (`feature/core-simulation`, `feature/greedy-search`, `feature/tabu-search`, or `feature/beam-search-ui`).
3. **Edit only files inside your own package folder** (`shawn/`, `sayeda/`, `jahrin/`, or `karishma/`) to avoid merge conflicts.
4. Run `pytest shawn/test_core.py -s` before opening a Pull Request into `main`.
