"""Member 4 (Karishma) — Continuous, level-by-level pixelated Pygame farming game.

Branch: feature/beam-search-ui
Run from repository root:
    python -m karishma.game

Note: This is the ONLY file in the repository that imports pygame.
Quests and AI solvers are NOT active yet; hooks are reserved under
`# TODO [Next Update - Quest & AI Integration]` for Update 2.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import random
from typing import Any

import pygame

from shawn.config import (
    CROP_CONFIG,
    CROPS,
    GRID_SIZE,
    PIXEL_PALETTE as PAL,
    SUPPLY_CONFIG,
    UPGRADE_CONFIG,
    level_market_bonus_mult,
)
from shawn.state import (
    SCENARIOS,
    advance_day,
    compute_player_rank,
    make_initial_state,
    make_scenario_state,
    perform_action,
    state_from_json_dict,
    state_to_json_dict,
    tick_real_time_growth,
)

# ---------------------------------------------------------------------------
# Display & Layout Constants (384x240 logical pixel art scaled 3x -> 1152x720)
# ---------------------------------------------------------------------------
LOGICAL_W = 384
LOGICAL_H = 240
SCALE = 3
WINDOW_W = LOGICAL_W * SCALE
WINDOW_H = LOGICAL_H * SCALE
FPS = 30

SAVE_PATH = Path("savegame.json")

GRID_X = 114
GRID_Y = 44
TILE_SIZE = 32
TILE_GAP = 4

# Tool hotbar definitions (keys 1..9)
TOOLS: tuple[dict[str, Any], ...] = (
    {"key": "1", "id": "plant_wheat", "label": "WHEAT", "kind": "plant", "crop": "wheat"},
    {"key": "2", "id": "plant_berry", "label": "BERRY", "kind": "plant", "crop": "berry"},
    {"key": "3", "id": "plant_pumpkin", "label": "PMPKN", "kind": "plant", "crop": "pumpkin"},
    {"key": "4", "id": "water", "label": "WATER", "kind": "water", "crop": None},
    {"key": "5", "id": "harvest", "label": "HARV", "kind": "harvest", "crop": None},
    {"key": "6", "id": "fertilize", "label": "FERT", "kind": "fertilize", "crop": None},
    {"key": "7", "id": "scarecrow", "label": "CROW", "kind": "scarecrow", "crop": None},
    {"key": "8", "id": "sprinkler", "label": "SPRK", "kind": "sprinkler", "crop": None},
    {"key": "9", "id": "clear", "label": "CLEAR", "kind": "clear", "crop": None},
)

# ---------------------------------------------------------------------------
# Crisp 4x5 Built-in Pixel Bitmap Font (zero external font dependency)
# ---------------------------------------------------------------------------
_FONT_4X5: dict[str, tuple[str, ...]] = {
    "A": (".##.", "#..#", "####", "#..#", "#..#"),
    "B": ("###.", "#..#", "###.", "#..#", "###."),
    "C": (".###", "#...", "#...", "#...", ".###"),
    "D": ("###.", "#..#", "#..#", "#..#", "###."),
    "E": ("####", "#...", "###.", "#...", "####"),
    "F": ("####", "#...", "###.", "#...", "#..."),
    "G": (".###", "#...", "#.##", "#..#", ".###"),
    "H": ("#..#", "#..#", "####", "#..#", "#..#"),
    "I": ("###.", ".#..", ".#..", ".#..", "###."),
    "J": ("..##", "...#", "...#", "#..#", ".##."),
    "K": ("#..#", "#.#.", "##..", "#.#.", "#..#"),
    "L": ("#...", "#...", "#...", "#...", "####"),
    "M": ("#..#", "####", "####", "#..#", "#..#"),
    "N": ("#..#", "##.#", "#.##", "#..#", "#..#"),
    "O": (".##.", "#..#", "#..#", "#..#", ".##."),
    "P": ("###.", "#..#", "###.", "#...", "#..."),
    "Q": (".##.", "#..#", "#..#", "#.##", ".###"),
    "R": ("###.", "#..#", "###.", "#.#.", "#..#"),
    "S": (".###", "#...", ".##.", "...#", "###."),
    "T": ("####", ".#..", ".#..", ".#..", ".#.."),
    "U": ("#..#", "#..#", "#..#", "#..#", ".##."),
    "V": ("#..#", "#..#", "#..#", ".##.", ".##."),
    "W": ("#..#", "#..#", "####", "####", "#..#"),
    "X": ("#..#", ".##.", ".##.", ".##.", "#..#"),
    "Y": ("#..#", "#..#", ".##.", ".#..", ".#.."),
    "Z": ("####", "..#.", ".#..", "#...", "####"),
    "0": (".##.", "#.##", "##.#", "#..#", ".##."),
    "1": (".#..", "##..", ".#..", ".#..", "###."),
    "2": ("###.", "...#", ".##.", "#...", "####"),
    "3": ("###.", "...#", ".##.", "...#", "###."),
    "4": ("#..#", "#..#", "####", "...#", "...#"),
    "5": ("####", "#...", "###.", "...#", "###."),
    "6": (".###", "#...", "###.", "#..#", ".##."),
    "7": ("####", "...#", "..#.", ".#..", ".#.."),
    "8": (".##.", "#..#", ".##.", "#..#", ".##."),
    "9": (".##.", "#..#", ".###", "...#", "###."),
    " ": ("....", "....", "....", "....", "...."),
    ":": ("....", ".#..", "....", ".#..", "...."),
    "/": ("...#", "..#.", ".#..", "#...", "...."),
    ".": ("....", "....", "....", "....", ".#.."),
    ",": ("....", "....", "....", ".#..", "#..."),
    "!": (".#..", ".#..", ".#..", "....", ".#.."),
    "?": ("###.", "...#", ".##.", "....", ".#.."),
    "+": ("....", ".#..", "###.", ".#..", "...."),
    "-": ("....", "....", "###.", "....", "...."),
    "%": ("#..#", "..#.", ".#..", "#..#", "...."),
    "(": ("..#.", ".#..", ".#..", ".#..", "..#."),
    ")": (".#..", "..#.", "..#.", "..#.", ".#.."),
    "[": (".##.", ".#..", ".#..", ".#..", ".##."),
    "]": (".##.", "..#.", "..#.", "..#.", ".##."),
    "^": (".#..", "#.#.", "....", "....", "...."),
    "v": ("....", "....", "....", "#.#.", ".#.."),
    "*": ("#.#.", ".#..", "###.", ".#..", "#.#."),
    "=": ("....", "####", "....", "####", "...."),
    "'": (".#..", ".#..", "....", "....", "...."),
    "_": ("....", "....", "....", "....", "####"),
    "#": ("#.#.", "####", "#.#.", "####", "#.#."),
    ">": (".#..", "..#.", "...#", "..#.", ".#.."),
    "<": ("..#.", ".#..", "#...", ".#..", "..#."),
    "&": (".##.", "#.#.", ".##.", "#.#.", ".###"),
    "|": (".#..", ".#..", ".#..", ".#..", ".#.."),
}


class PixelFont:
    """Fast cached 4x5 pixel bitmap font renderer."""

    def __init__(self) -> None:
        self._cache: dict[tuple[str, tuple[int, int, int], bool], pygame.Surface] = {}

    def render(
        self,
        text: str,
        color: tuple[int, int, int],
        shadow: bool = True,
    ) -> pygame.Surface:
        upper = text.upper()
        key = (upper, color, shadow)
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        w = max(1, len(upper) * 5 + (1 if shadow else 0))
        h = 6 if shadow else 5
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        shadow_col = (18, 12, 12)

        for idx, ch in enumerate(upper):
            glyph = _FONT_4X5.get(ch, _FONT_4X5["?"])
            ox = idx * 5
            for gy, row in enumerate(glyph):
                for gx, pixel in enumerate(row):
                    if pixel == "#":
                        if shadow:
                            surf.set_at((ox + gx + 1, gy + 1), shadow_col)
                        surf.set_at((ox + gx, gy), color)

        if len(self._cache) > 1500:
            self._cache.clear()
        self._cache[key] = surf
        return surf

    def draw(
        self,
        target: pygame.Surface,
        text: str,
        x: int,
        y: int,
        color: tuple[int, int, int],
        shadow: bool = True,
        align: str = "left",
    ) -> None:
        surf = self.render(text, color, shadow=shadow)
        if align == "center":
            x -= surf.get_width() // 2
        elif align == "right":
            x -= surf.get_width()
        target.blit(surf, (x, y))


# ---------------------------------------------------------------------------
# Procedural Pixel-Art Sprite Builder (zero external image files)
# ---------------------------------------------------------------------------
def _surface_from_matrix(
    rows: tuple[str, ...],
    cmap: dict[str, tuple[int, int, int]],
    pixel_scale: int = 1,
) -> pygame.Surface:
    h = len(rows)
    w = len(rows[0])
    surf = pygame.Surface((w * pixel_scale, h * pixel_scale), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            col = cmap.get(ch)
            if col is not None:
                if pixel_scale == 1:
                    surf.set_at((x, y), col)
                else:
                    pygame.draw.rect(
                        surf, col, (x * pixel_scale, y * pixel_scale, pixel_scale, pixel_scale)
                    )
    return surf


def build_sprites() -> dict[str, pygame.Surface]:
    """Procedurally generate all pixel-art sprites for crops, props, tools, and HUD icons."""
    s: dict[str, pygame.Surface] = {}

    # Shared icon colormap
    ic_map = {
        "Y": PAL["ui_gold"],
        "y": (196, 148, 34),
        "W": PAL["white"],
        "B": PAL["ui_water"],
        "b": (42, 118, 188),
        "O": PAL["ui_energy"],
        "o": (198, 96, 26),
        "R": PAL["ui_danger"],
        "r": (152, 34, 38),
        "G": PAL["leaf_1"],
        "g": PAL["leaf_2"],
        "P": PAL["ui_purple"],
        "K": PAL["black"],
        "S": PAL["stone_light"],
        "s": PAL["stone_dark"],
        "D": PAL["ui_wood_light"],
        "d": PAL["ui_wood_dark"],
        "C": PAL["ui_cream"],
    }

    # 8x8 HUD Icons
    s["icon_gold"] = _surface_from_matrix(
        (
            "..YYYY..",
            ".YWWWWY.",
            "YWYYYYyY",
            "YWYyyYyY",
            "YWYyyYyY",
            "YYyyyyyY",
            ".YyyyyY.",
            "..yyyy..",
        ),
        ic_map,
    )
    s["icon_water"] = _surface_from_matrix(
        (
            "...BB...",
            "..BBBB..",
            "..BWBB..",
            ".BWWBBB.",
            ".BWBBbB.",
            ".BBbbbB.",
            "..BbbB..",
            "...bb...",
        ),
        ic_map,
    )
    s["icon_energy"] = _surface_from_matrix(
        (
            "...YYY..",
            "..YYW...",
            ".YYYO...",
            "YYYYOO..",
            "...OOo..",
            "..OOo...",
            ".OOo....",
            ".oo.....",
        ),
        ic_map,
    )
    s["icon_xp"] = _surface_from_matrix(
        (
            "...GG...",
            "...GG...",
            ".GGGGGG.",
            "GGWWWWGG",
            ".GGGGGG.",
            "..GggG..",
            ".Gg..gG.",
            "........",
        ),
        ic_map,
    )
    s["icon_trophy"] = _surface_from_matrix(
        (
            ".YYYYYY.",
            "YYWWWWYY",
            "YYYYYYYY",
            ".YYYYYY.",
            "..YYYY..",
            "...yy...",
            "..yyyy..",
            ".YYYYYY.",
        ),
        ic_map,
    )
    s["icon_pest"] = _surface_from_matrix(
        (
            ".K....K.",
            "..RKKR..",
            ".RRRRRR.",
            "KRRKKRRK",
            ".RRKKRR.",
            "KRRRRRRK",
            "..r..r..",
            "........",
        ),
        ic_map,
    )
    s["icon_lock"] = _surface_from_matrix(
        (
            "..SSSS..",
            ".S....S.",
            ".S....S.",
            "YYYYYYYY",
            "YYYKKYYY",
            "YYYKKYYY",
            "YyyyyyyY",
            ".yyyyyy.",
        ),
        ic_map,
    )
    s["weather_Sunny"] = _surface_from_matrix(
        (
            "...Y....",
            ".Y.Y..Y.",
            "..YYYY..",
            "YYWWWWYY",
            "..YYYY..",
            ".Y.Y..Y.",
            "...Y....",
            "........",
        ),
        ic_map,
    )
    s["weather_Rainy"] = _surface_from_matrix(
        (
            "..SSSS..",
            ".SWWWWS.",
            "SSSSSSSS",
            ".ssssss.",
            ".B..B...",
            "B..B..B.",
            "..B..B..",
            "........",
        ),
        ic_map,
    )
    s["weather_Drought"] = _surface_from_matrix(
        (
            "..O..O..",
            ".OYYYYO.",
            "OYYWWYYO",
            "OYYYYYYO",
            ".OYYYYO.",
            "..O..O..",
            "RR.RR.RR",
            "........",
        ),
        ic_map,
    )
    s["weather_Storm"] = _surface_from_matrix(
        (
            "..ssss..",
            ".sSSSSs.",
            "ssssssss",
            "..YY....",
            ".YYB..B.",
            "..Y..B..",
            ".Y..B...",
            "........",
        ),
        ic_map,
    )

    # Crop sprites (12x12 pixel matrices scaled 2x -> 24x24 crisp sprites!)
    crop_cmap = {
        "g": PAL["leaf_2"],
        "G": PAL["leaf_1"],
        "l": (146, 224, 102),
        "W": PAL["wheat_1"],
        "w": PAL["wheat_2"],
        "B": PAL["berry_1"],
        "b": PAL["berry_2"],
        "P": PAL["pumpkin_1"],
        "p": PAL["pumpkin_2"],
        "D": (106, 72, 42),
        "d": (74, 48, 28),
        "T": PAL["wither_1"],
        "t": PAL["wither_2"],
        "Y": PAL["ui_gold"],
        "C": PAL["white"],
    }

    # Stage 0: Seeds (shared subtle variant per crop)
    for crop, seed_ch in (("wheat", "W"), ("berry", "B"), ("pumpkin", "P")):
        s[f"{crop}_0"] = _surface_from_matrix(
            (
                "............",
                "............",
                "............",
                "............",
                "............",
                "............",
                "...d....d...",
                "..d" + seed_ch + "d..d" + seed_ch + "d..",
                ".....d......",
                "....d" + seed_ch + "d.....",
                "............",
                "............",
            ),
            crop_cmap,
            pixel_scale=2,
        )

    # Stage 1: Sprout
    s["wheat_1"] = _surface_from_matrix(
        (
            "............",
            "............",
            "............",
            "............",
            ".....l......",
            "....lG.l....",
            "....GgG.....",
            ".....g......",
            "....gg......",
            ".....g......",
            "............",
            "............",
        ),
        crop_cmap,
        pixel_scale=2,
    )
    s["berry_1"] = _surface_from_matrix(
        (
            "............",
            "............",
            "............",
            "............",
            "....l..l....",
            "...lG..Gl...",
            "....GGGG....",
            ".....gg.....",
            ".....gg.....",
            "....dggd....",
            "............",
            "............",
        ),
        crop_cmap,
        pixel_scale=2,
    )
    s["pumpkin_1"] = _surface_from_matrix(
        (
            "............",
            "............",
            "............",
            "............",
            "............",
            "...lG..Gl...",
            "..lGGggGGl..",
            "....gGGg....",
            ".....gg.....",
            "...gggggg...",
            "............",
            "............",
        ),
        crop_cmap,
        pixel_scale=2,
    )

    # Stage 2: Growing
    s["wheat_2"] = _surface_from_matrix(
        (
            "............",
            "....l..l....",
            "...lG..Gl...",
            "...G.lG.G...",
            "...GgGGgG...",
            "....gGGg....",
            "...GgGGgG...",
            "....gGGg....",
            "....gggg....",
            "....gggg....",
            "............",
            "............",
        ),
        crop_cmap,
        pixel_scale=2,
    )
    s["berry_2"] = _surface_from_matrix(
        (
            "............",
            "............",
            "...lGGGG....",
            "..lGGGGGl...",
            ".GGGGbGGGG..",
            ".GGgGGGgGG..",
            ".gGGGGGGgg..",
            "..gGggGGg...",
            "...ggggg....",
            "....ddd.....",
            "............",
            "............",
        ),
        crop_cmap,
        pixel_scale=2,
    )
    s["pumpkin_2"] = _surface_from_matrix(
        (
            "............",
            "............",
            "............",
            "..lGG..GGl..",
            ".GGGGggGGGG.",
            ".GGgppppgGG.",
            ".gGgpPPpgGg.",
            "..ggppppgg..",
            "..gggggggg..",
            "............",
            "............",
            "............",
        ),
        crop_cmap,
        pixel_scale=2,
    )

    # Stage 3: Ripe / Ready to Harvest!
    s["wheat_3"] = _surface_from_matrix(
        (
            "...Y....Y...",
            "..YWw..wWY..",
            "..WWw..wWW..",
            "..wWWYYWWw..",
            "..wWWwWWw...",
            "...wWWWWw...",
            "...GWWWWG...",
            "...GgWWgG...",
            "....gwwg....",
            "...gwwwwg...",
            "............",
            "............",
        ),
        crop_cmap,
        pixel_scale=2,
    )
    s["berry_3"] = _surface_from_matrix(
        (
            "............",
            "...lGGGG....",
            "..lGGBBGl...",
            ".GGBBCBGbG..",
            ".GGBbGGGBBG.",
            ".gGGGGBBBbg.",
            ".gGBBGGGgbg.",
            "..gBbGGgGg..",
            "...gggggg...",
            "....dddd....",
            "............",
            "............",
        ),
        crop_cmap,
        pixel_scale=2,
    )
    s["pumpkin_3"] = _surface_from_matrix(
        (
            "............",
            ".....gG.....",
            ".....gg.....",
            "..ppPPPPpp..",
            ".pPPCPPPpPp.",
            ".pPPpPPpPPp.",
            ".pPPpPPpPPp.",
            ".pPPpPPpPPp.",
            "..ppPPPPpp..",
            "..gppppppg..",
            "............",
            "............",
        ),
        crop_cmap,
        pixel_scale=2,
    )

    # Withered crop
    s["withered"] = _surface_from_matrix(
        (
            "............",
            "............",
            "............",
            "....Tt......",
            "...T.t..T...",
            "....tTtT....",
            "..T..tt..t..",
            "...Tt.tTt...",
            "....ttt.....",
            "...ttttt....",
            "............",
            "............",
        ),
        crop_cmap,
        pixel_scale=2,
    )

    # Scarecrow sprite (12x14)
    crow_map = {
        "H": (224, 182, 78),
        "h": (166, 124, 46),
        "C": (240, 224, 178),
        "K": PAL["black"],
        "B": (68, 122, 198),
        "b": (44, 82, 146),
        "R": (204, 62, 62),
        "D": (132, 86, 46),
        "d": (86, 52, 28),
    }
    s["scarecrow"] = _surface_from_matrix(
        (
            "....HHHH....",
            "...HHHHHH...",
            ".hhhhhhhhhh.",
            "....CCCC....",
            "....CKKC....",
            "....RRRR....",
            "DDDBBBBBBBB.",
            ".ddBBBBBBdd.",
            "...BBBBBB...",
            "...bbbbbb...",
            ".....Dd.....",
            ".....Dd.....",
            ".....Dd.....",
            "....dDDd....",
        ),
        crow_map,
    )

    # Sprinkler sprite (8x8)
    s["sprinkler"] = _surface_from_matrix(
        (
            "..B..B..",
            ".B.SS.B.",
            "...SS...",
            "..sSSs..",
            "..sSSs..",
            ".sSSSSs.",
            ".ssssss.",
            "........",
        ),
        ic_map,
    )

    # Tool icons (10x10) for bottom hotbar
    s["tool_water"] = _surface_from_matrix(
        (
            "..........",
            "....BBBB..",
            "...B....B.",
            "B..BBBBBB.",
            "BB.BWWWWB.",
            ".BBBBBBBB.",
            "..BBBBbbB.",
            "..BbbbbbB.",
            "...bbbbb..",
            "..........",
        ),
        ic_map,
    )
    s["tool_harvest"] = _surface_from_matrix(
        (
            "....SSSS..",
            "..SSWWWW..",
            ".SSs...S..",
            ".Ss.......",
            ".s..DD....",
            "...DDd....",
            "..DDd.....",
            ".DDd......",
            ".dd.......",
            "..........",
        ),
        ic_map,
    )
    s["tool_fertilize"] = _surface_from_matrix(
        (
            "...DDDD...",
            "..DddddD..",
            "..DYYYYD..",
            ".DDGGGGDD.",
            ".DDgGGgDD.",
            ".DDGGGGDD.",
            ".DDdGGdDD.",
            "..DDDDDD..",
            "...dddd...",
            "..........",
        ),
        ic_map,
    )
    s["tool_clear"] = _surface_from_matrix(
        (
            "......DD..",
            ".....DDd..",
            "....DDd...",
            "...DDd....",
            "..SSd.....",
            ".SWSS.....",
            ".SSSS.....",
            ".sSSs.....",
            "..ss......",
            "..........",
        ),
        ic_map,
    )

    # Stone Water Well (36x36)
    well = pygame.Surface((36, 36), pygame.SRCALPHA)
    # Wooden posts & roof
    pygame.draw.rect(well, PAL["fence_dark"], (5, 9, 3, 14))
    pygame.draw.rect(well, PAL["fence_dark"], (28, 9, 3, 14))
    pygame.draw.rect(well, PAL["fence_light"], (6, 9, 1, 14))
    pygame.draw.rect(well, PAL["fence_light"], (29, 9, 1, 14))
    # Roof shingles
    for i in range(6):
        col = (158, 72, 54) if i % 2 == 0 else (126, 52, 38)
        pygame.draw.rect(well, col, (2 + i * 2, 10 - i, 32 - i * 4, 2))
    pygame.draw.rect(well, PAL["fence_dark"], (8, 12, 20, 2))
    # Rope & hanging bucket
    pygame.draw.line(well, PAL["ui_cream"], (18, 13), (18, 18))
    pygame.draw.rect(well, PAL["fence_light"], (15, 17, 6, 4))
    pygame.draw.rect(well, PAL["stone_dark"], (15, 17, 6, 1))
    # Stone well base
    pygame.draw.rect(well, PAL["stone_dark"], (4, 21, 28, 13))
    pygame.draw.rect(well, PAL["stone_mid"], (5, 22, 26, 11))
    pygame.draw.rect(well, PAL["stone_light"], (5, 21, 26, 2))
    # Water inside well rim
    pygame.draw.rect(well, (34, 98, 166), (8, 22, 20, 4))
    pygame.draw.rect(well, PAL["ui_water"], (9, 23, 18, 2))
    pygame.draw.rect(well, PAL["white"], (11, 23, 5, 1))
    # Brick lines
    for bx in (10, 17, 24):
        pygame.draw.line(well, PAL["stone_dark"], (bx, 26), (bx, 32))
    pygame.draw.line(well, PAL["stone_dark"], (5, 29), (30, 29))
    s["well"] = well

    # Market Stall (36x34)
    stall = pygame.Surface((36, 34), pygame.SRCALPHA)
    pygame.draw.rect(stall, PAL["fence_dark"], (4, 10, 3, 21))
    pygame.draw.rect(stall, PAL["fence_dark"], (29, 10, 3, 21))
    # Striped awning
    for idx in range(6):
        col = (206, 62, 62) if idx % 2 == 0 else PAL["ui_cream"]
        pygame.draw.rect(stall, col, (2 + idx * 5, 3, 5, 9))
        pygame.draw.rect(stall, (148, 38, 38) if idx % 2 == 0 else (206, 192, 158), (2 + idx * 5, 11, 5, 2))
    # Wooden counter
    pygame.draw.rect(stall, PAL["ui_wood_dark"], (3, 19, 30, 13))
    pygame.draw.rect(stall, PAL["fence_light"], (4, 20, 28, 10))
    pygame.draw.rect(stall, PAL["ui_wood_light"], (2, 18, 32, 3))
    # Produce baskets on counter
    pygame.draw.rect(stall, PAL["wheat_1"], (7, 15, 6, 3))
    pygame.draw.rect(stall, PAL["berry_1"], (15, 15, 6, 3))
    pygame.draw.rect(stall, PAL["pumpkin_1"], (23, 15, 6, 3))
    # Gold coin badge on front
    pygame.draw.rect(stall, PAL["ui_gold"], (15, 23, 6, 5))
    pygame.draw.rect(stall, PAL["ui_wood_dark"], (16, 24, 4, 3))
    pygame.draw.rect(stall, PAL["ui_gold"], (17, 24, 2, 3))
    s["stall"] = stall

    return s


# ---------------------------------------------------------------------------
# Floating Pixel Text & Weather Particle Helpers
# ---------------------------------------------------------------------------
class FloatingText:
    def __init__(self, text: str, x: float, y: float, color: tuple[int, int, int], ttl: float = 1.25) -> None:
        self.text = text
        self.x = x
        self.y = y
        self.color = color
        self.ttl = ttl
        self.age = 0.0

    def update(self, dt: float) -> bool:
        self.age += dt
        self.y -= 14.0 * dt
        return self.age < self.ttl


class SproutEnergyGame:
    """Self-contained playable pixelated Pygame farming game (no AI/quests active yet)."""

    def __init__(self, seed: int = 42, headless: bool = False) -> None:
        pygame.init()
        pygame.display.set_caption("Sprout Energy — Pixel Farming (Team Incognito)")
        flags = 0
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H), flags)
        self.canvas = pygame.Surface((LOGICAL_W, LOGICAL_H))
        self.clock = pygame.time.Clock()
        self.headless = headless

        self.font = PixelFont()
        self.sprites = build_sprites()

        self.state: dict[str, Any] = make_initial_state(seed=seed)
        self.selected_tool_idx: int = 0
        self.cursor: tuple[int, int] = (0, 0)
        self.hovered_plot: tuple[int, int] | None = (0, 0)

        # Active overlay: None | "market" | "stats" | "morning" | "menu"
        self.modal: str | None = None
        self.market_tab: str = "sell"  # "sell" | "buy"
        self.morning_report: dict[str, Any] | None = None

        self.floating_texts: list[FloatingText] = []
        self.barn_flash: dict[str, float] = {}
        self.toast_text: str = "PLANT, WATER & SELL!"
        self.toast_color: tuple[int, int, int] = PAL["ui_cream"]
        self.toast_timer: float = 4.0

        self.tick_time: float = 0.0
        self.running: bool = True

        # Weather particles (logical coords)
        self._rng = random.Random(seed + 101)
        self.particles: list[list[float]] = [
            [self._rng.uniform(0, LOGICAL_W), self._rng.uniform(34, 198), self._rng.uniform(0.6, 1.4)]
            for _ in range(42)
        ]

        # Dynamic clickable rects updated each render frame (in logical coords)
        self._click_targets: list[tuple[pygame.Rect, str, Any]] = []

        # Fixed farmyard interactive rects (logical coords)
        self.well_rect = pygame.Rect(16, 46, 86, 44)
        self.stall_rect = pygame.Rect(16, 98, 86, 44)
        self.upd2_rect = pygame.Rect(16, 150, 86, 36)

    # -----------------------------------------------------------------------
    # Reserved Update 2 Hook (Inactive Stub — Do NOT run AI/Quests yet)
    # -----------------------------------------------------------------------
    def _open_quest_ai_advisor_stub(self) -> None:
        """TODO [Next Update - Quest & AI Integration]:
        Connect `shawn.quest` (score/explain_quest) and AI solvers
        (`shawn.baselines`, `sayeda.greedy`, `jahrin.tabu`, `karishma.beam`)
        here to render the Daily Quest Board & AI Advisor modal.
        """
        self._set_toast("QUESTS & AI ADVISOR COMING IN UPDATE 2!", PAL["ui_purple"])
        self._spawn_float("NEXT UPDATE", 58, 152, PAL["ui_purple"])

    # -----------------------------------------------------------------------
    # Feedback & Persistence Helpers
    # -----------------------------------------------------------------------
    def _set_toast(self, msg: str, color: tuple[int, int, int] = PAL["ui_cream"]) -> None:
        self.toast_text = msg[:58]
        self.toast_color = color
        self.toast_timer = 3.2

    def _spawn_float(self, text: str, x: float, y: float, color: tuple[int, int, int]) -> None:
        self.floating_texts.append(FloatingText(text, x, y, color))

    def _plot_rect(self, r: int, c: int) -> pygame.Rect:
        return pygame.Rect(
            GRID_X + c * (TILE_SIZE + TILE_GAP),
            GRID_Y + r * (TILE_SIZE + TILE_GAP),
            TILE_SIZE,
            TILE_SIZE,
        )

    def save_game(self, path: Path = SAVE_PATH) -> bool:
        try:
            payload = state_to_json_dict(self.state)
            path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            self._set_toast(f"SAVED FARM TO {path.name}!", PAL["ui_xp"])
            self._spawn_float("SAVED!", 320, 178, PAL["ui_xp"])
            return True
        except OSError as exc:
            self._set_toast(f"SAVE FAILED: {exc}", PAL["ui_danger"])
            return False

    def load_game(self, path: Path = SAVE_PATH) -> bool:
        if not path.exists():
            self._set_toast("NO SAVEGAME.JSON FOUND YET.", PAL["ui_energy"])
            return False
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            loaded = state_from_json_dict(data)
            # Keep best high_score across sessions
            loaded["high_score"] = max(int(loaded["high_score"]), int(self.state["high_score"]))
            self.state = loaded
            self.modal = None
            self._set_toast(
                f"LOADED Y{loaded['year']} {loaded['season']} D{loaded['day']}!",
                PAL["ui_xp"],
            )
            return True
        except (OSError, ValueError, KeyError) as exc:
            self._set_toast(f"LOAD FAILED: {exc}", PAL["ui_danger"])
            return False

    def reset_farm(self, scenario: str | None = None, seed: int | None = None) -> None:
        prev_best = int(self.state.get("high_score", 0))
        use_seed = seed if seed is not None else self._rng.randint(1, 99999)
        if scenario is None:
            fresh = make_initial_state(seed=use_seed)
            msg = "STARTED NEW DAY-1 FARM!"
        else:
            fresh = make_scenario_state(scenario, seed=use_seed)
            msg = f"LOADED SCENARIO: {scenario.upper()}"
        fresh["high_score"] = max(prev_best, int(fresh["high_score"]))
        self.state = fresh
        self.modal = None
        self.morning_report = None
        self._set_toast(msg, PAL["ui_gold"])

    # -----------------------------------------------------------------------
    # Core Gameplay Action Dispatch
    # -----------------------------------------------------------------------
    def execute_action(
        self,
        action: tuple[str, Any, Any],
        fx_pos: tuple[float, float] | None = None,
    ) -> dict[str, Any]:
        """Run `perform_action` against `self.state` and trigger pixel feedback."""
        next_state, info = perform_action(self.state, action)
        self.state = next_state

        x, y = fx_pos if fx_pos is not None else (GRID_X + 70.0, GRID_Y + 20.0)
        if info["ok"]:
            self._set_toast(info["message"], PAL["ui_xp"] if info["leveled_up"] else PAL["ui_cream"])
            dy = 0
            if action[0] == "harvest" and info.get("crop"):
                crop_name = str(info["crop"])
                qty = int(info.get("yield_qty", 1))
                short_c = "PMPKN" if crop_name == "pumpkin" else crop_name.upper()
                self._spawn_float(f"+{qty} {short_c} BARN", x, y + dy, PAL["ui_gold"])
                self.barn_flash[crop_name] = 2.0
                dy -= 8
            if info["gold_delta"] > 0:
                self._spawn_float(f"+{info['gold_delta']}G", x, y + dy, PAL["ui_gold"])
                dy -= 8
            elif info["gold_delta"] < 0:
                self._spawn_float(f"{info['gold_delta']}G", x, y + dy, PAL["ui_energy"])
                dy -= 8
            if info["xp_gained"] > 0:
                self._spawn_float(f"+{info['xp_gained']}XP", x, y + dy, PAL["ui_xp"])
                dy -= 8
            if info["score_gained"] > 0:
                self._spawn_float(f"+{info['score_gained']}PT", x, y + dy, PAL["ui_cream"])
                dy -= 8
            if info["leveled_up"]:
                self._spawn_float(f"LEVEL {self.state['level']}!", GRID_X + 70, GRID_Y + 56, PAL["ui_gold"])
        else:
            self._set_toast(info["message"], PAL["ui_danger"])
            self._spawn_float("!", x, y, PAL["ui_danger"])
        return info

    def use_active_tool_on_plot(self, pos: tuple[int, int]) -> dict[str, Any]:
        tool = TOOLS[self.selected_tool_idx]
        rect = self._plot_rect(pos[0], pos[1])
        fx = (float(rect.centerx), float(rect.top + 4))
        plot = self.state["plots"][pos]

        # Protect ripe crops: clicking a ready crop with Plant/Water/Harvest/Clear safely harvests it!
        crop = plot["crop"]
        if crop is not None and not plot["withered"]:
            gdays = int(CROP_CONFIG[crop]["growth_days"])
            gp = float(plot.get("growth_progress", float(plot["age"])))
            is_ripe = bool(plot["ready"]) or int(plot["age"]) >= gdays or gp >= float(gdays)
            if is_ripe and tool["kind"] in ("harvest", "clear", "water", "plant"):
                return self.execute_action(("harvest", pos, None), fx_pos=fx)

        action = (tool["kind"], pos, tool["crop"])
        return self.execute_action(action, fx_pos=fx)

    def end_day(self, seed: int | None = None) -> dict[str, Any]:
        """Advance 1 day continuously and open the Morning Report overlay."""
        next_state, summary = advance_day(self.state, seed=seed)
        self.state = next_state
        self.morning_report = summary
        self.modal = "morning"
        self._set_toast(
            f"DAY {summary['new_day']} {summary['new_season'].upper()} — {summary['market_news']}",
            PAL["ui_gold"],
        )
        return summary

    # -----------------------------------------------------------------------
    # Input Handling
    # -----------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
            return

        if event.type == pygame.MOUSEMOTION:
            lx, ly = event.pos[0] // SCALE, event.pos[1] // SCALE
            self._update_hover(lx, ly)
            return

        if event.type == pygame.KEYDOWN:
            self._handle_keydown(event.key, event.mod)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            lx, ly = event.pos[0] // SCALE, event.pos[1] // SCALE
            self._handle_click(lx, ly)

    def _update_hover(self, lx: int, ly: int) -> None:
        if self.modal is not None:
            return
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                if self._plot_rect(r, c).collidepoint(lx, ly):
                    self.hovered_plot = (r, c)
                    self.cursor = (r, c)
                    return

    def _handle_keydown(self, key: int, mod: int = 0) -> None:
        # Morning report dismissal
        if self.modal == "morning":
            if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_e):
                self.modal = None
            return

        # Menu modal shortcuts
        if self.modal == "menu":
            if key in (pygame.K_ESCAPE, pygame.K_r):
                self.modal = None
            elif key == pygame.K_n:
                self.reset_farm(scenario=None)
            elif key == pygame.K_s:
                self.save_game()
            elif key == pygame.K_l:
                self.load_game()
            elif key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
                idx = key - pygame.K_1
                self.reset_farm(scenario=SCENARIOS[idx])
            return

        # Market modal shortcuts
        if self.modal == "market":
            if key in (pygame.K_ESCAPE, pygame.K_m):
                self.modal = None
            elif key in (pygame.K_1, pygame.K_LEFT):
                self.market_tab = "sell"
            elif key in (pygame.K_2, pygame.K_RIGHT):
                self.market_tab = "buy"
            return

        # Stats modal shortcuts
        if self.modal == "stats":
            if key in (pygame.K_ESCAPE, pygame.K_TAB):
                self.modal = None
            return

        ctrl_held = bool(mod & pygame.KMOD_CTRL)

        # Main gameplay controls
        if key == pygame.K_ESCAPE or key == pygame.K_r:
            self.modal = "menu"
        elif key == pygame.K_m:
            self.modal = "market"
        elif key == pygame.K_TAB:
            self.modal = "stats"
        elif key == pygame.K_SPACE:
            self.end_day()
        elif key == pygame.K_f:
            self.execute_action(("refill_water", None, None), fx_pos=(58, 56))
        elif key == pygame.K_q:
            self.execute_action(("eat_snack", None, None), fx_pos=(318, 162))
        elif key == pygame.K_F5 or (ctrl_held and key == pygame.K_s):
            self.save_game()
        elif key == pygame.K_F9 or (ctrl_held and key == pygame.K_l):
            self.load_game()
        elif key in (pygame.K_w, pygame.K_UP):
            self.cursor = ((self.cursor[0] - 1) % GRID_SIZE, self.cursor[1])
            self.hovered_plot = self.cursor
        elif key in (pygame.K_s, pygame.K_DOWN):
            self.cursor = ((self.cursor[0] + 1) % GRID_SIZE, self.cursor[1])
            self.hovered_plot = self.cursor
        elif key in (pygame.K_a, pygame.K_LEFT):
            self.cursor = (self.cursor[0], (self.cursor[1] - 1) % GRID_SIZE)
            self.hovered_plot = self.cursor
        elif key in (pygame.K_d, pygame.K_RIGHT):
            self.cursor = (self.cursor[0], (self.cursor[1] + 1) % GRID_SIZE)
            self.hovered_plot = self.cursor
        elif key in (pygame.K_e, pygame.K_RETURN):
            self.use_active_tool_on_plot(self.cursor)
        elif pygame.K_1 <= key <= pygame.K_9:
            self.selected_tool_idx = key - pygame.K_1

    def _handle_click(self, lx: int, ly: int) -> None:
        # Check dynamic modal / button targets first (top-most first)
        for rect, tag, payload in reversed(self._click_targets):
            if rect.collidepoint(lx, ly):
                self._dispatch_ui_target(tag, payload, (float(lx), float(ly)))
                return

        if self.modal == "morning":
            self.modal = None
            return
        if self.modal is not None:
            return

        # Farmyard fixed stations
        if self.well_rect.collidepoint(lx, ly):
            self.execute_action(("refill_water", None, None), fx_pos=(58, 56))
            return
        if self.stall_rect.collidepoint(lx, ly):
            self.modal = "market"
            return
        if self.upd2_rect.collidepoint(lx, ly):
            self._open_quest_ai_advisor_stub()
            return

        # 4x4 Farm Grid plots
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                if self._plot_rect(r, c).collidepoint(lx, ly):
                    self.cursor = (r, c)
                    self.hovered_plot = (r, c)
                    self.use_active_tool_on_plot((r, c))
                    return

    def _dispatch_ui_target(self, tag: str, payload: Any, fx: tuple[float, float]) -> None:
        if tag == "select_tool":
            self.selected_tool_idx = int(payload)
        elif tag == "open_modal":
            self.modal = payload
        elif tag == "open_market_sell":
            self.market_tab = "sell"
            self.modal = "market"
        elif tag == "close_modal":
            self.modal = None
        elif tag == "market_tab":
            self.market_tab = str(payload)
        elif tag == "action":
            self.execute_action(payload, fx_pos=fx)
        elif tag == "end_day":
            self.end_day()
        elif tag == "save":
            self.save_game()
        elif tag == "load":
            self.load_game()
        elif tag == "new_farm":
            self.reset_farm(scenario=None)
        elif tag == "scenario":
            self.reset_farm(scenario=str(payload))
        elif tag == "upd2_stub":
            self._open_quest_ai_advisor_stub()

    # -----------------------------------------------------------------------
    # Update Loop
    # -----------------------------------------------------------------------
    def update(self, dt: float) -> None:
        self.tick_time += dt
        if self.toast_timer > 0:
            self.toast_timer = max(0.0, self.toast_timer - dt)

        if self.barn_flash:
            self.barn_flash = {k: v - dt for k, v in self.barn_flash.items() if v - dt > 0.0}

        self.floating_texts = [ft for ft in self.floating_texts if ft.update(dt)]

        # Live dynamic crop growth during active gameplay (paused while a modal is open)
        if self.modal is None and dt > 0.0:
            self.state, growth_events = tick_real_time_growth(self.state, dt)
            for coord, ev_type in growth_events:
                rect = self._plot_rect(coord[0], coord[1])
                if ev_type == "ripe":
                    self._spawn_float("RIPE!", float(rect.centerx), float(rect.top + 2), PAL["ui_gold"])
                elif ev_type == "stage":
                    self._spawn_float("+GROW", float(rect.centerx), float(rect.top + 4), PAL["ui_xp"])

        weather = self.state["weather_forecast"]
        for p in self.particles:
            speed = p[2]
            if weather == "Rainy":
                p[0] -= 28.0 * speed * dt
                p[1] += 120.0 * speed * dt
            elif weather == "Storm":
                p[0] -= 52.0 * speed * dt
                p[1] += 165.0 * speed * dt
            elif weather == "Drought":
                p[0] += math.sin(self.tick_time * 3.0 + p[1] * 0.1) * 10.0 * dt
                p[1] -= 16.0 * speed * dt
            else:  # Sunny shimmer
                p[0] += 8.0 * speed * dt
                p[1] += math.sin(self.tick_time * 2.0 + p[0] * 0.05) * 6.0 * dt

            if p[0] < 0:
                p[0] += LOGICAL_W
            elif p[0] >= LOGICAL_W:
                p[0] -= LOGICAL_W
            if p[1] < 34:
                p[1] = 196.0
            elif p[1] > 198:
                p[1] = 35.0

    # -----------------------------------------------------------------------
    # Rendering Pipeline
    # -----------------------------------------------------------------------
    def render(self) -> None:
        self._click_targets = []
        self._draw_background()
        self._draw_stations()
        self._draw_farm_grid()
        self._draw_weather_particles()
        self._draw_top_hud()
        self._draw_inspector_panel()
        self._draw_hotbar()
        self._draw_floating_texts()

        if self.modal is not None:
            # Clear background click targets so clicks inside an open modal NEVER bleed through!
            self._click_targets = []
            if self.modal == "market":
                self._draw_market_modal()
            elif self.modal == "stats":
                self._draw_stats_modal()
            elif self.modal == "morning":
                self._draw_morning_modal()
            elif self.modal == "menu":
                self._draw_menu_modal()

        scaled = pygame.transform.scale(self.canvas, (WINDOW_W, WINDOW_H))
        self.screen.blit(scaled, (0, 0))
        if not self.headless:
            pygame.display.flip()

    def _draw_panel(
        self,
        rect: pygame.Rect,
        bg: tuple[int, int, int] = PAL["ui_panel"],
        border: tuple[int, int, int] = PAL["ui_wood_light"],
        inner: tuple[int, int, int] = PAL["ui_wood_dark"],
    ) -> None:
        pygame.draw.rect(self.canvas, inner, rect)
        pygame.draw.rect(self.canvas, bg, rect.inflate(-2, -2))
        pygame.draw.rect(self.canvas, border, rect, 1)

    def _draw_button(
        self,
        rect: pygame.Rect,
        label: str,
        tag: str,
        payload: Any = None,
        bg: tuple[int, int, int] = PAL["ui_wood_mid"],
        fg: tuple[int, int, int] = PAL["ui_cream"],
        border: tuple[int, int, int] = PAL["ui_wood_light"],
        enabled: bool = True,
    ) -> None:
        use_bg = bg if enabled else PAL["ui_panel_alt"]
        use_fg = fg if enabled else PAL["ui_muted"]
        use_bd = border if enabled else PAL["stone_dark"]
        pygame.draw.rect(self.canvas, use_bg, rect)
        pygame.draw.rect(self.canvas, use_bd, rect, 1)
        self.font.draw(
            self.canvas,
            label,
            rect.centerx,
            rect.centery - 3,
            use_fg,
            align="center",
        )
        if enabled:
            self._click_targets.append((rect, tag, payload))

    def _draw_background(self) -> None:
        season = self.state["season"]
        if season == "Autumn":
            c1, c2 = PAL["bg_autumn_1"], PAL["bg_autumn_2"]
        elif season == "Winter":
            c1, c2 = PAL["bg_winter_1"], PAL["bg_winter_2"]
        elif season == "Summer":
            c1, c2 = PAL["bg_summer_1"], PAL["bg_summer_2"]
        else:
            c1, c2 = PAL["bg_grass_1"], PAL["bg_grass_2"]

        self.canvas.fill(c1)
        # Checkerboard pixel meadow grass tiles
        for ty in range(34, 198, 12):
            for tx in range(0, LOGICAL_W, 12):
                if ((tx // 12) + (ty // 12)) % 2 == 0:
                    pygame.draw.rect(self.canvas, c2, (tx, ty, 12, 12))
                # Subtle pixel tufts
                if (tx * 7 + ty * 13) % 29 == 0:
                    pygame.draw.rect(self.canvas, PAL["bg_grass_3"], (tx + 4, ty + 5, 2, 1))
                    pygame.draw.rect(self.canvas, PAL["bg_grass_3"], (tx + 5, ty + 4, 1, 2))

        # Dirt farmyard path connecting Well/Market to Farm Grid
        pygame.draw.rect(self.canvas, PAL["dirt_path"], (100, 56, 16, 122))
        pygame.draw.rect(self.canvas, PAL["dirt_path_dark"], (100, 56, 16, 1))
        pygame.draw.rect(self.canvas, PAL["dirt_path_dark"], (100, 177, 16, 1))

        # Wooden fence around 4x4 farm yard
        yard = pygame.Rect(GRID_X - 6, GRID_Y - 6, 4 * TILE_SIZE + 3 * TILE_GAP + 12, 4 * TILE_SIZE + 3 * TILE_GAP + 12)
        pygame.draw.rect(self.canvas, PAL["dirt_path_dark"], yard)
        pygame.draw.rect(self.canvas, PAL["dirt_path"], yard.inflate(-4, -4))
        # Fence rails & posts
        pygame.draw.rect(self.canvas, PAL["fence_dark"], yard, 2)
        pygame.draw.rect(self.canvas, PAL["fence_light"], yard.inflate(-2, -2), 1)
        for px in range(yard.left, yard.right, 16):
            pygame.draw.rect(self.canvas, PAL["fence_dark"], (px, yard.top - 2, 3, 5))
            pygame.draw.rect(self.canvas, PAL["fence_light"], (px + 1, yard.top - 2, 1, 4))
            pygame.draw.rect(self.canvas, PAL["fence_dark"], (px, yard.bottom - 3, 3, 5))

    def _draw_stations(self) -> None:
        # 1. Stone Water Well
        self._draw_panel(self.well_rect, bg=PAL["ui_panel_alt"], border=PAL["ui_water"])
        self.canvas.blit(self.sprites["well"], (self.well_rect.x + 3, self.well_rect.y + 4))
        self.font.draw(self.canvas, "WELL", self.well_rect.x + 42, self.well_rect.y + 7, PAL["ui_water"])
        self.font.draw(self.canvas, "REFILL", self.well_rect.x + 42, self.well_rect.y + 16, PAL["ui_cream"])
        self.font.draw(self.canvas, "[F] 1E", self.well_rect.x + 42, self.well_rect.y + 26, PAL["ui_muted"])
        # Shimmer pixel on well water
        if int(self.tick_time * 3) % 2 == 0:
            pygame.draw.rect(self.canvas, PAL["white"], (self.well_rect.x + 20, self.well_rect.y + 27, 4, 1))

        # 2. Market Stall
        self._draw_panel(self.stall_rect, bg=PAL["ui_panel_alt"], border=PAL["ui_gold"])
        self.canvas.blit(self.sprites["stall"], (self.stall_rect.x + 3, self.stall_rect.y + 5))
        self.font.draw(self.canvas, "MARKET", self.stall_rect.x + 42, self.stall_rect.y + 7, PAL["ui_gold"])
        self.font.draw(self.canvas, "BUY/SELL", self.stall_rect.x + 42, self.stall_rect.y + 16, PAL["ui_cream"])
        self.font.draw(self.canvas, "[M] SHOP", self.stall_rect.x + 42, self.stall_rect.y + 26, PAL["ui_muted"])

        # 3. Reserved Update 2 Noticeboard (Inactive AI/Quest placeholder)
        self._draw_panel(self.upd2_rect, bg=(38, 30, 42), border=(110, 88, 134))
        self.font.draw(self.canvas, "QUESTS & AI", self.upd2_rect.centerx, self.upd2_rect.y + 6, PAL["ui_purple"], align="center")
        self.font.draw(self.canvas, "NEXT UPDATE", self.upd2_rect.centerx, self.upd2_rect.y + 16, PAL["ui_muted"], align="center")
        self.font.draw(self.canvas, "(INACTIVE)", self.upd2_rect.centerx, self.upd2_rect.y + 25, (124, 112, 136), align="center")

    def _draw_farm_grid(self) -> None:
        plots = self.state["plots"]
        active_tool = TOOLS[self.selected_tool_idx]
        bob = -1 if int(self.tick_time * 3.0) % 2 == 0 else 0

        # Determine 3x3 scarecrow preview center (when holding Scarecrow or hovering a Scarecrow plot)
        scarecrow_preview_center: tuple[int, int] | None = None
        if self.hovered_plot is not None:
            if active_tool["kind"] == "scarecrow" or plots[self.hovered_plot]["scarecrow"]:
                scarecrow_preview_center = self.hovered_plot

        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                rect = self._plot_rect(r, c)
                plot = plots[(r, c)]

                # Soil base
                is_wet = bool(plot["watered"])
                soil_main = PAL["soil_wet"] if is_wet else PAL["soil_dry"]
                soil_dark = PAL["soil_wet_dark"] if is_wet else PAL["soil_dry_dark"]
                pygame.draw.rect(self.canvas, soil_dark, rect)
                pygame.draw.rect(self.canvas, soil_main, rect.inflate(-2, -2))

                # Furrow rows
                for fy in (7, 15, 23):
                    pygame.draw.line(
                        self.canvas,
                        soil_dark,
                        (rect.x + 3, rect.y + fy),
                        (rect.right - 4, rect.y + fy),
                    )

                # Low soil health dry cracks
                if float(plot["soil_health"]) < 0.65 and not is_wet:
                    pygame.draw.line(self.canvas, PAL["soil_crack"], (rect.x + 5, rect.y + 5), (rect.x + 10, rect.y + 10))
                    pygame.draw.line(self.canvas, PAL["soil_crack"], (rect.x + 19, rect.y + 18), (rect.x + 25, rect.y + 24))

                # Fertilizer nutrient flecks
                if plot["fertilized"]:
                    for fx, fy, fc in (
                        (5, 6, PAL["fert_fleck_1"]),
                        (24, 9, PAL["fert_fleck_2"]),
                        (8, 22, PAL["fert_fleck_2"]),
                        (22, 24, PAL["fert_fleck_1"]),
                        (15, 11, PAL["fert_fleck_1"]),
                    ):
                        pygame.draw.rect(self.canvas, fc, (rect.x + fx, rect.y + fy, 2, 2))

                # Crop sprite
                crop = plot["crop"]
                if plot["withered"]:
                    self.canvas.blit(self.sprites["withered"], (rect.x + 4, rect.y + 3))
                elif crop is not None:
                    spec = CROP_CONFIG[crop]
                    gdays = int(spec["growth_days"])
                    age = int(plot["age"])
                    gp = float(plot.get("growth_progress", float(age)))
                    is_ripe = bool(plot["ready"]) or age >= gdays or gp >= float(gdays)
                    if is_ripe:
                        stage = 3
                    elif gp < 0.75:
                        stage = 0
                    elif gp < max(1.6, float(gdays) - 0.9):
                        stage = 1
                    else:
                        stage = 2
                    sprite = self.sprites[f"{crop}_{stage}"]
                    oy = (bob if stage == 3 else 0)
                    self.canvas.blit(sprite, (rect.x + 4, rect.y + 3 + oy))

                    # Ready-to-harvest sparkle pixels
                    if stage == 3:
                        phase = int(self.tick_time * 4 + r + c) % 3
                        sx = rect.x + 6 + phase * 8
                        sy = rect.y + 5 + (phase % 2) * 4
                        pygame.draw.rect(self.canvas, PAL["white"], (sx, sy, 2, 2))
                        pygame.draw.rect(self.canvas, PAL["ui_gold"], (sx - 1, sy, 1, 1))
                        pygame.draw.rect(self.canvas, PAL["ui_gold"], (sx + 2, sy + 1, 1, 1))

                    # Continuous smooth live growth bar along bottom edge
                    bar_bg = pygame.Rect(rect.x + 3, rect.bottom - 4, rect.w - 6, 3)
                    pygame.draw.rect(self.canvas, PAL["ui_wood_dark"], bar_bg)
                    frac = 1.0 if is_ripe else max(0.0, min(1.0, gp / max(1.0, float(gdays))))
                    fw = int(round((bar_bg.w - 2) * frac))
                    hydrated_now = is_wet or bool(plot["sprinkler"]) or self.state["weather_forecast"] == "Rainy"
                    bcol = PAL["ui_gold"] if is_ripe else (PAL["ui_xp"] if hydrated_now else (142, 168, 92))
                    if fw > 0:
                        pygame.draw.rect(self.canvas, bcol, (bar_bg.x + 1, bar_bg.y + 1, fw, 1))

                    # Subtle pulsing blue water droplet reminder when a growing crop is dry
                    if not is_ripe and not hydrated_now and int(self.tick_time * 2.5 + r + c) % 2 == 0:
                        pygame.draw.rect(self.canvas, PAL["ui_water"], (rect.right - 5, rect.bottom - 9, 2, 3))
                        pygame.draw.rect(self.canvas, PAL["white"], (rect.right - 5, rect.bottom - 8, 1, 1))

                # Sprinkler nozzle in top-right corner
                if plot["sprinkler"]:
                    self.canvas.blit(self.sprites["sprinkler"], (rect.right - 9, rect.y + 1))

                # Scarecrow in top-left corner
                if plot["scarecrow"]:
                    self.canvas.blit(self.sprites["scarecrow"], (rect.x + 1, rect.y + 1))

                # 3x3 Scarecrow protection highlight border
                if scarecrow_preview_center is not None:
                    sr, sc = scarecrow_preview_center
                    if abs(r - sr) <= 1 and abs(c - sc) <= 1:
                        pygame.draw.rect(self.canvas, (242, 212, 92), rect, 1)

                # Cursor / Hover outline
                if self.cursor == (r, c):
                    pygame.draw.rect(self.canvas, PAL["ui_select"], rect.inflate(2, 2), 1)

    def _draw_weather_particles(self) -> None:
        weather = self.state["weather_forecast"]
        if weather == "Rainy":
            for x, y, spd in self.particles:
                pygame.draw.line(self.canvas, (150, 212, 255), (int(x), int(y)), (int(x - 2), int(y + 5 * spd)))
        elif weather == "Storm":
            for x, y, spd in self.particles:
                pygame.draw.line(self.canvas, (186, 224, 255), (int(x), int(y)), (int(x - 4), int(y + 7 * spd)))
            # Subtle periodic lightning shimmer
            if int(self.tick_time * 5) % 29 == 0:
                flash = pygame.Surface((LOGICAL_W, 164), pygame.SRCALPHA)
                flash.fill((235, 245, 255, 42))
                self.canvas.blit(flash, (0, 34))
        elif weather == "Drought":
            haze = pygame.Surface((LOGICAL_W, 164), pygame.SRCALPHA)
            haze.fill((255, 168, 64, 18))
            self.canvas.blit(haze, (0, 34))
            for x, y, _ in self.particles[:22]:
                pygame.draw.rect(self.canvas, (255, 214, 118), (int(x), int(y), 2, 1))
        else:  # Sunny motes
            for x, y, _ in self.particles[:16]:
                pygame.draw.rect(self.canvas, (255, 248, 196), (int(x), int(y), 1, 1))

    def _draw_top_hud(self) -> None:
        hud_rect = pygame.Rect(0, 0, LOGICAL_W, 34)
        self._draw_panel(hud_rect, bg=PAL["ui_panel"], border=PAL["ui_wood_light"])

        st = self.state
        season_short = st["season"][:3].upper()
        date_str = f"Y{st['year']} {season_short} D{st['day']}"
        self.font.draw(self.canvas, date_str, 6, 4, PAL["ui_cream"])

        # Weather icon + text
        w_icon = self.sprites.get(f"weather_{st['weather_forecast']}", self.sprites["weather_Sunny"])
        self.canvas.blit(w_icon, (64, 3))
        w_col = (
            PAL["ui_water"]
            if st["weather_forecast"] == "Rainy"
            else PAL["ui_danger"]
            if st["weather_forecast"] == "Drought"
            else PAL["ui_purple"]
            if st["weather_forecast"] == "Storm"
            else PAL["ui_gold"]
        )
        self.font.draw(self.canvas, st["weather_forecast"][:6], 74, 4, w_col)

        # Pest alert blinking badge
        if st["pest_alert"]:
            if int(self.tick_time * 4) % 2 == 0:
                pygame.draw.rect(self.canvas, (116, 26, 26), (112, 2, 34, 10))
            self.canvas.blit(self.sprites["icon_pest"], (113, 3))
            self.font.draw(self.canvas, "PEST", 123, 4, PAL["ui_danger"])

        # Level, Rank & XP bar
        rank = compute_player_rank(st)
        self.canvas.blit(self.sprites["icon_xp"], (148, 3))
        self.font.draw(self.canvas, f"LV{st['level']} {rank[:14]}", 158, 4, PAL["ui_xp"])

        xp_bar = pygame.Rect(250, 4, 38, 6)
        pygame.draw.rect(self.canvas, PAL["ui_wood_dark"], xp_bar)
        xp_ratio = min(1.0, float(st["xp"]) / max(1.0, float(st["xp_to_next"])))
        fill_w = int(round((xp_bar.w - 2) * xp_ratio))
        if fill_w > 0:
            pygame.draw.rect(self.canvas, PAL["ui_xp"], (xp_bar.x + 1, xp_bar.y + 1, fill_w, xp_bar.h - 2))
        pygame.draw.rect(self.canvas, PAL["ui_wood_light"], xp_bar, 1)

        # Trophy / Player Score & Best
        self.canvas.blit(self.sprites["icon_trophy"], (294, 3))
        self.font.draw(self.canvas, f"{st['farm_score']}/{st['high_score']}", 304, 4, PAL["ui_gold"])

        # Row 2: Gold, Water, Energy, Market News & Top Quick Buttons
        self.canvas.blit(self.sprites["icon_gold"], (6, 19))
        self.font.draw(self.canvas, f"{st['gold']}G", 16, 20, PAL["ui_gold"])

        self.canvas.blit(self.sprites["icon_water"], (56, 19))
        self.font.draw(self.canvas, f"{st['water']}/{st['max_water']}", 66, 20, PAL["ui_water"])

        self.canvas.blit(self.sprites["icon_energy"], (104, 19))
        self.font.draw(self.canvas, f"{st['energy']}/{st['max_energy']}", 114, 20, PAL["ui_energy"])

        # Market News / Active Toast ticker
        ticker = self.toast_text if self.toast_timer > 0 else f"MKT: {st['market_news']}"
        t_col = self.toast_color if self.toast_timer > 0 else PAL["ui_muted"]
        self.font.draw(self.canvas, ticker[:26], 156, 20, t_col)

        # Quick modal buttons
        self._draw_button(pygame.Rect(288, 17, 30, 13), "MKT", "open_modal", "market", fg=PAL["ui_gold"])
        self._draw_button(pygame.Rect(320, 17, 30, 13), "STAT", "open_modal", "stats", fg=PAL["ui_cream"])
        self._draw_button(pygame.Rect(352, 17, 28, 13), "MENU", "open_modal", "menu", fg=PAL["ui_muted"])

    def _draw_inspector_panel(self) -> None:
        panel = pygame.Rect(262, 38, 118, 156)
        self._draw_panel(panel, bg=PAL["ui_panel"], border=PAL["ui_wood_light"])

        pos = self.hovered_plot if self.hovered_plot is not None else self.cursor
        plot = self.state["plots"][pos]

        self.font.draw(self.canvas, f"PLOT ({pos[0]},{pos[1]})", panel.x + 6, panel.y + 6, PAL["ui_gold"])
        pygame.draw.line(self.canvas, PAL["ui_wood_mid"], (panel.x + 4, panel.y + 14), (panel.right - 5, panel.y + 14))

        crop = plot["crop"]
        weather = str(self.state["weather_forecast"])
        if plot["withered"]:
            self.font.draw(self.canvas, "WITHERED!", panel.x + 6, panel.y + 18, PAL["ui_danger"])
            self.font.draw(self.canvas, "USE [9] CLEAR", panel.x + 6, panel.y + 27, PAL["ui_muted"])
        elif crop is None:
            self.font.draw(self.canvas, "EMPTY SOIL", panel.x + 6, panel.y + 18, PAL["ui_cream"])
            self.font.draw(self.canvas, "READY TO PLANT", panel.x + 6, panel.y + 27, PAL["ui_muted"])
        else:
            spec = CROP_CONFIG[crop]
            gdays = int(spec["growth_days"])
            gp = float(plot.get("growth_progress", float(plot["age"])))
            is_ripe = bool(plot["ready"]) or int(plot["age"]) >= gdays or gp >= float(gdays)
            pct = 100 if is_ripe else int(round((gp / max(1.0, float(gdays))) * 100))
            self.font.draw(self.canvas, f"{str(spec['label']).upper()} ({pct}%)", panel.x + 6, panel.y + 18, PAL["ui_cream"])
            if is_ripe:
                self.font.draw(self.canvas, "RIPE! CLICK HARV", panel.x + 6, panel.y + 27, PAL["ui_gold"])
            else:
                self.font.draw(
                    self.canvas,
                    f"GROW {gp:.1f}/{gdays}D",
                    panel.x + 6,
                    panel.y + 27,
                    PAL["ui_xp"],
                )
                # Live mini growth bar
                gbar = pygame.Rect(panel.x + 6, panel.y + 34, panel.w - 12, 3)
                pygame.draw.rect(self.canvas, PAL["ui_wood_dark"], gbar)
                gfill = int(round((gbar.w - 2) * min(1.0, gp / max(1.0, float(gdays)))))
                if gfill > 0:
                    pygame.draw.rect(self.canvas, PAL["ui_xp"], (gbar.x + 1, gbar.y + 1, gfill, 1))

        # Plot status tags
        tags: list[tuple[str, tuple[int, int, int]]] = []
        if plot["watered"]:
            tags.append(("WET 4X", PAL["ui_water"]))
        elif weather == "Rainy" and crop is not None:
            tags.append(("RAIN 4X", PAL["ui_water"]))
        elif crop is not None and not plot["withered"] and not plot["ready"]:
            if weather == "Drought":
                tags.append(("DROUGHT!", PAL["ui_danger"]))
            else:
                tags.append(("DRY 1X", PAL["ui_energy"]))
        if plot["fertilized"]:
            tags.append(("FERT", PAL["ui_xp"]))
        if plot["sprinkler"]:
            tags.append(("SPRK", PAL["ui_water"]))
        if plot["scarecrow"]:
            tags.append(("CROW", PAL["ui_gold"]))
        if not tags:
            tags.append(("DRY", PAL["ui_muted"]))

        tx = panel.x + 6
        for label, col in tags[:3]:
            self.font.draw(self.canvas, label, tx, panel.y + 40, col)
            tx += len(label) * 5 + 4

        # Soil health meter
        sh = float(plot["soil_health"])
        sh_pct = int(round(sh * 100))
        self.font.draw(self.canvas, f"SOIL {sh_pct}%", panel.x + 6, panel.y + 50, PAL["ui_cream"])
        sbar = pygame.Rect(panel.x + 6, panel.y + 58, panel.w - 12, 5)
        pygame.draw.rect(self.canvas, PAL["ui_wood_dark"], sbar)
        scol = PAL["ui_xp"] if sh >= 0.75 else (PAL["ui_gold"] if sh >= 0.50 else PAL["ui_danger"])
        pygame.draw.rect(self.canvas, scol, (sbar.x + 1, sbar.y + 1, int((sbar.w - 2) * sh), sbar.h - 2))
        pygame.draw.rect(self.canvas, PAL["ui_wood_light"], sbar, 1)

        # Barn Harvest Inventory summary (clickable to open Market Sell tab!)
        pygame.draw.line(self.canvas, PAL["ui_wood_mid"], (panel.x + 4, panel.y + 68), (panel.right - 5, panel.y + 68))
        inv = self.state["inventory"]
        total_barn = sum(int(inv.get(c, 0)) for c in CROPS)
        self.font.draw(self.canvas, "BARN STOCK:", panel.x + 6, panel.y + 72, PAL["ui_gold"])
        if total_barn > 0:
            self._draw_button(
                pygame.Rect(panel.right - 34, panel.y + 70, 28, 10),
                "SELL",
                "open_market_sell",
                None,
                bg=(46, 86, 54),
                fg=PAL["ui_gold"],
                border=PAL["ui_xp"],
            )
        prices = self.state["prices"]
        for idx, c_name in enumerate(CROPS):
            ry = panel.y + 83 + idx * 10
            short = "PMPKN" if c_name == "pumpkin" else c_name.upper()
            flashing = self.barn_flash.get(c_name, 0.0) > 0.0
            if flashing:
                pygame.draw.rect(self.canvas, (76, 66, 28), (panel.x + 4, ry - 1, panel.w - 8, 8))
            qty = int(inv[c_name])
            txt_col = PAL["ui_gold"] if (flashing or qty > 0) else PAL["ui_cream"]
            self.font.draw(self.canvas, f"{short} X{qty}", panel.x + 6, ry, txt_col)
            self.font.draw(self.canvas, f"{prices[c_name]}G", panel.right - 6, ry, PAL["ui_gold"], align="right")

        # Action Buttons inside right panel
        pygame.draw.line(self.canvas, PAL["ui_wood_mid"], (panel.x + 4, panel.y + 115), (panel.right - 5, panel.y + 115))
        snacks = int(self.state["supplies"].get("snack", 0))
        self._draw_button(
            pygame.Rect(panel.x + 6, panel.y + 118, panel.w - 12, 13),
            f"[Q] SNACK X{snacks}",
            "action",
            ("eat_snack", None, None),
            bg=(62, 54, 34),
            fg=PAL["ui_energy"],
        )
        self._draw_button(
            pygame.Rect(panel.x + 6, panel.y + 134, 51, 15),
            "F5 SAVE",
            "save",
            None,
            bg=PAL["ui_wood_mid"],
            fg=PAL["ui_cream"],
        )
        self._draw_button(
            pygame.Rect(panel.x + 61, panel.y + 134, 51, 15),
            "END DAY",
            "end_day",
            None,
            bg=(46, 86, 54),
            fg=PAL["ui_xp"],
            border=PAL["ui_xp"],
        )

    def _draw_hotbar(self) -> None:
        bar = pygame.Rect(0, 198, LOGICAL_W, 42)
        self._draw_panel(bar, bg=PAL["ui_panel"], border=PAL["ui_wood_light"])

        slot_w = 39
        slot_h = 34
        gap = 3
        total_w = len(TOOLS) * slot_w + (len(TOOLS) - 1) * gap
        start_x = (LOGICAL_W - total_w) // 2
        sy = 202

        level = int(self.state["level"])
        seeds = self.state["seeds"]
        supplies = self.state["supplies"]

        for idx, tool in enumerate(TOOLS):
            rect = pygame.Rect(start_x + idx * (slot_w + gap), sy, slot_w, slot_h)
            selected = idx == self.selected_tool_idx
            locked = False
            badge = ""

            kind = tool["kind"]
            crop = tool["crop"]
            if kind == "plant" and crop is not None:
                req_lv = int(CROP_CONFIG[crop]["unlock_level"])
                locked = level < req_lv
                badge = f"L{req_lv}" if locked else f"SD:{seeds.get(crop, 0)}"
            elif kind == "water":
                badge = f"{self.state['water']}"
            elif kind == "harvest":
                badge = "1E"
            elif kind == "fertilize":
                req_lv = int(SUPPLY_CONFIG["fertilizer"]["unlock_level"])
                locked = level < req_lv and supplies.get("fertilizer", 0) <= 0
                badge = f"L{req_lv}" if locked else f"X{supplies.get('fertilizer', 0)}"
            elif kind == "scarecrow":
                badge = f"X{supplies.get('scarecrow', 0)}"
            elif kind == "sprinkler":
                req_lv = int(SUPPLY_CONFIG["sprinkler"]["unlock_level"])
                locked = level < req_lv and supplies.get("sprinkler", 0) <= 0
                badge = f"L{req_lv}" if locked else f"X{supplies.get('sprinkler', 0)}"
            elif kind == "clear":
                badge = "1E"

            bg = (74, 56, 36) if selected else (34, 24, 22)
            bd = PAL["ui_select"] if selected else (PAL["stone_dark"] if locked else PAL["ui_wood_light"])
            pygame.draw.rect(self.canvas, bg, rect)
            pygame.draw.rect(self.canvas, bd, rect, 1)

            # Key number top-left
            self.font.draw(self.canvas, tool["key"], rect.x + 2, rect.y + 2, PAL["ui_gold"] if selected else PAL["ui_muted"])

            # Tool icon centered
            if locked:
                self.canvas.blit(self.sprites["icon_lock"], (rect.centerx - 4, rect.y + 8))
            elif kind == "plant" and crop is not None:
                mini = pygame.transform.scale(self.sprites[f"{crop}_3"], (14, 14))
                self.canvas.blit(mini, (rect.centerx - 7, rect.y + 5))
            elif kind == "water":
                self.canvas.blit(self.sprites["tool_water"], (rect.centerx - 5, rect.y + 7))
            elif kind == "harvest":
                self.canvas.blit(self.sprites["tool_harvest"], (rect.centerx - 5, rect.y + 7))
            elif kind == "fertilize":
                self.canvas.blit(self.sprites["tool_fertilize"], (rect.centerx - 5, rect.y + 7))
            elif kind == "scarecrow":
                mini = pygame.transform.scale(self.sprites["scarecrow"], (10, 12))
                self.canvas.blit(mini, (rect.centerx - 5, rect.y + 6))
            elif kind == "sprinkler":
                self.canvas.blit(self.sprites["sprinkler"], (rect.centerx - 4, rect.y + 8))
            elif kind == "clear":
                self.canvas.blit(self.sprites["tool_clear"], (rect.centerx - 5, rect.y + 7))

            # Label + count at bottom
            self.font.draw(self.canvas, tool["label"], rect.centerx, rect.y + 20, PAL["ui_cream"] if not locked else PAL["ui_muted"], align="center")
            bcol = PAL["ui_danger"] if locked else PAL["ui_gold"]
            self.font.draw(self.canvas, badge, rect.centerx, rect.y + 27, bcol, align="center")

            self._click_targets.append((rect, "select_tool", idx))

    def _draw_floating_texts(self) -> None:
        for ft in self.floating_texts:
            self.font.draw(self.canvas, ft.text, int(ft.x), int(ft.y), ft.color, align="center")

    def _draw_dim_backdrop(self) -> None:
        dim = pygame.Surface((LOGICAL_W, LOGICAL_H), pygame.SRCALPHA)
        dim.fill((12, 10, 14, 175))
        self.canvas.blit(dim, (0, 0))

    # -----------------------------------------------------------------------
    # Market & Shop Modal (Sell Crops + Buy Seeds / Supplies / Upgrades)
    # -----------------------------------------------------------------------
    def _draw_market_modal(self) -> None:
        self._draw_dim_backdrop()
        box = pygame.Rect(24, 18, 336, 204)
        self._draw_panel(box, bg=PAL["ui_panel"], border=PAL["ui_gold"])

        self.font.draw(self.canvas, "FARM MARKET & SUPPLY SHOP", box.x + 10, box.y + 7, PAL["ui_gold"])
        self.font.draw(self.canvas, f"GOLD: {self.state['gold']}G", box.right - 56, box.y + 7, PAL["ui_gold"], align="right")
        self._draw_button(pygame.Rect(box.right - 46, box.y + 4, 40, 13), "CLOSE", "close_modal", None, bg=(108, 38, 38))

        # Tabs
        sell_active = self.market_tab == "sell"
        self._draw_button(
            pygame.Rect(box.x + 10, box.y + 20, 120, 14),
            "[1] SELL CROPS",
            "market_tab",
            "sell",
            bg=(76, 58, 34) if sell_active else PAL["ui_panel_alt"],
            fg=PAL["ui_gold"] if sell_active else PAL["ui_muted"],
            border=PAL["ui_gold"] if sell_active else PAL["ui_wood_light"],
        )
        self._draw_button(
            pygame.Rect(box.x + 136, box.y + 20, 144, 14),
            "[2] BUY & UPGRADES",
            "market_tab",
            "buy",
            bg=(76, 58, 34) if not sell_active else PAL["ui_panel_alt"],
            fg=PAL["ui_gold"] if not sell_active else PAL["ui_muted"],
            border=PAL["ui_gold"] if not sell_active else PAL["ui_wood_light"],
        )

        # News banner
        news_rect = pygame.Rect(box.x + 10, box.y + 38, box.w - 20, 14)
        pygame.draw.rect(self.canvas, PAL["ui_panel_alt"], news_rect)
        pygame.draw.rect(self.canvas, PAL["ui_wood_mid"], news_rect, 1)
        self.font.draw(self.canvas, f"NEWS: {self.state['market_news']}", news_rect.x + 6, news_rect.y + 4, PAL["ui_xp"])

        if sell_active:
            self._draw_market_sell_tab(box)
        else:
            self._draw_market_buy_tab(box)

    def _draw_market_sell_tab(self, box: pygame.Rect) -> None:
        lv_mult = level_market_bonus_mult(int(self.state["level"]))
        if lv_mult > 1.0:
            bonus_pct = int(round((lv_mult - 1.0) * 100))
            self.font.draw(self.canvas, f"LV{self.state['level']} MARKET BONUS: +{bonus_pct}%", box.x + 12, box.y + 56, PAL["ui_xp"])
        else:
            self.font.draw(self.canvas, "SELL HARVESTED CROPS AT LIVE DAILY PRICES", box.x + 12, box.y + 56, PAL["ui_muted"])

        inv = self.state["inventory"]
        prices = self.state["prices"]

        for idx, crop in enumerate(CROPS):
            ry = box.y + 70 + idx * 42
            row = pygame.Rect(box.x + 10, ry, box.w - 20, 36)
            pygame.draw.rect(self.canvas, PAL["ui_panel_alt"], row)
            pygame.draw.rect(self.canvas, PAL["ui_wood_mid"], row, 1)

            spec = CROP_CONFIG[crop]
            mini = pygame.transform.scale(self.sprites[f"{crop}_3"], (22, 22))
            self.canvas.blit(mini, (row.x + 6, row.y + 7))

            qty = int(inv[crop])
            live_price = int(round(int(prices[crop]) * lv_mult))
            base_price = int(spec["base_price"])
            pct = int(round(((live_price - base_price) / max(1, base_price)) * 100))
            trend = f"^{pct:+d}%" if pct > 3 else (f"v{pct:+d}%" if pct < -3 else "-0%")
            t_col = PAL["ui_xp"] if pct > 3 else (PAL["ui_danger"] if pct < -3 else PAL["ui_muted"])

            self.font.draw(self.canvas, str(spec["label"]), row.x + 34, row.y + 6, PAL["ui_cream"])
            self.font.draw(self.canvas, f"OWNED: {qty}", row.x + 34, row.y + 18, PAL["ui_gold"] if qty > 0 else PAL["ui_muted"])

            self.font.draw(self.canvas, f"{live_price}G/EA", row.x + 114, row.y + 6, PAL["ui_gold"])
            self.font.draw(self.canvas, trend, row.x + 114, row.y + 18, t_col)

            self._draw_button(
                pygame.Rect(row.right - 122, row.y + 10, 54, 16),
                "SELL 1",
                "action",
                ("sell", None, crop),
                bg=(46, 86, 54),
                fg=PAL["ui_cream"],
                enabled=qty > 0,
            )
            self._draw_button(
                pygame.Rect(row.right - 62, row.y + 10, 56, 16),
                "SELL ALL",
                "action",
                ("sell_all", None, crop),
                bg=(58, 98, 46),
                fg=PAL["ui_gold"],
                enabled=qty > 0,
            )

    def _draw_market_buy_tab(self, box: pygame.Rect) -> None:
        level = int(self.state["level"])
        gold = int(self.state["gold"])

        # Left column: Seeds + Upgrades
        self.font.draw(self.canvas, "SEEDS", box.x + 12, box.y + 56, PAL["ui_gold"])
        for idx, crop in enumerate(CROPS):
            spec = CROP_CONFIG[crop]
            ry = box.y + 66 + idx * 22
            req = int(spec["unlock_level"])
            unlocked = level >= req
            cost = int(spec["seed_cost"])
            owned = int(self.state["seeds"][crop])

            self.font.draw(
                self.canvas,
                f"{str(spec['label'])[:5]} {cost}G (X{owned})",
                box.x + 12,
                ry + 3,
                PAL["ui_cream"] if unlocked else PAL["ui_muted"],
            )
            if unlocked:
                self._draw_button(
                    pygame.Rect(box.x + 112, ry, 24, 14),
                    "+1",
                    "action",
                    ("buy_seed", crop, 1),
                    enabled=gold >= cost,
                )
                self._draw_button(
                    pygame.Rect(box.x + 139, ry, 24, 14),
                    "+5",
                    "action",
                    ("buy_seed", crop, 5),
                    enabled=gold >= cost * 5,
                )
            else:
                self.font.draw(self.canvas, f"LV {req}", box.x + 122, ry + 3, PAL["ui_danger"])

        # Upgrades below seeds
        self.font.draw(self.canvas, "PERMANENT UPGRADES", box.x + 12, box.y + 136, PAL["ui_purple"])
        for idx, upg_key in enumerate(("upgrade_can", "upgrade_energy")):
            spec = UPGRADE_CONFIG[upg_key]
            ry = box.y + 148 + idx * 24
            tier_key = str(spec["state_key"])
            tier = int(self.state["upgrades"][tier_key])
            max_t = int(spec["max_tier"])
            req = int(spec["unlock_level"])

            short = "CAN +4W" if upg_key == "upgrade_can" else "BOOTS +4E"
            self.font.draw(self.canvas, f"{short} T{tier}/{max_t}", box.x + 12, ry + 3, PAL["ui_cream"])
            if tier >= max_t:
                self.font.draw(self.canvas, "MAX", box.x + 126, ry + 3, PAL["ui_xp"])
            elif level < req:
                self.font.draw(self.canvas, f"LV {req}", box.x + 122, ry + 3, PAL["ui_danger"])
            else:
                cost = int(spec["costs"][tier])
                self._draw_button(
                    pygame.Rect(box.x + 108, ry, 55, 14),
                    f"BUY {cost}G",
                    "action",
                    ("buy_upgrade", upg_key, None),
                    bg=(66, 44, 88),
                    fg=PAL["ui_gold"],
                    enabled=gold >= cost,
                )

        # Right column: Supplies
        rx = box.x + 174
        pygame.draw.line(self.canvas, PAL["ui_wood_mid"], (rx - 5, box.y + 56), (rx - 5, box.bottom - 10))
        self.font.draw(self.canvas, "FARM SUPPLIES", rx, box.y + 56, PAL["ui_gold"])
        for idx, item in enumerate(("fertilizer", "scarecrow", "sprinkler", "snack")):
            spec = SUPPLY_CONFIG[item]
            ry = box.y + 66 + idx * 32
            req = int(spec["unlock_level"])
            unlocked = level >= req
            cost = int(spec["cost"])
            owned = int(self.state["supplies"][item])

            short_names = {
                "fertilizer": "FERTILIZER",
                "scarecrow": "SCARECROW",
                "sprinkler": "SPRINKLER",
                "snack": "SNACK",
            }
            self.font.draw(
                self.canvas,
                f"{short_names[item]} X{owned}",
                rx,
                ry + 3,
                PAL["ui_cream"] if unlocked else PAL["ui_muted"],
            )
            self.font.draw(self.canvas, str(spec["desc"])[:30], rx, ry + 18, PAL["ui_muted"])

            if unlocked:
                self._draw_button(
                    pygame.Rect(box.right - 52, ry + 1, 42, 13),
                    f"{cost}G",
                    "action",
                    ("buy_supply", item, 1),
                    bg=(46, 78, 56),
                    fg=PAL["ui_gold"],
                    enabled=gold >= cost,
                )
            else:
                self.font.draw(self.canvas, f"LV {req}", box.right - 36, ry + 3, PAL["ui_danger"])

    # -----------------------------------------------------------------------
    # Farm Stats & Ledger Overlay ([Tab])
    # -----------------------------------------------------------------------
    def _draw_stats_modal(self) -> None:
        self._draw_dim_backdrop()
        box = pygame.Rect(44, 24, 296, 192)
        self._draw_panel(box, bg=PAL["ui_panel"], border=PAL["ui_xp"])

        st = self.state
        stats = st["stats"]
        rank = compute_player_rank(st)

        self.font.draw(self.canvas, "FARM LEDGER & PLAYER STATS", box.x + 10, box.y + 8, PAL["ui_xp"])
        self._draw_button(pygame.Rect(box.right - 46, box.y + 5, 40, 13), "CLOSE", "close_modal", None, bg=(108, 38, 38))
        pygame.draw.line(self.canvas, PAL["ui_wood_mid"], (box.x + 8, box.y + 22), (box.right - 8, box.y + 22))

        rows = [
            ("FARMER RANK", f"LV {st['level']} - {rank}", PAL["ui_gold"]),
            ("FARM SCORE", f"{st['farm_score']} PTS (BEST {st['high_score']})", PAL["ui_gold"]),
            ("XP PROGRESS", f"{st['xp']} / {st['xp_to_next']} XP", PAL["ui_xp"]),
            ("DATE / PLAYED", f"Y{st['year']} {st['season']} D{st['day']} ({stats['days_played']} DAYS)", PAL["ui_cream"]),
            ("LIFETIME GOLD", f"{stats['gold_earned']}G EARNED (NOW {st['gold']}G)", PAL["ui_gold"]),
            ("CROPS PLANTED", f"{stats['planted']}", PAL["ui_cream"]),
            ("TOTAL HARVESTED", f"{stats['harvested']} (SOLD {stats['sold']})", PAL["ui_cream"]),
            ("  - WHEAT", f"{stats['harvest_by_crop']['wheat']}", PAL["wheat_1"]),
            ("  - BERRY", f"{stats['harvest_by_crop']['berry']}", PAL["berry_1"]),
            ("  - PUMPKIN", f"{stats['harvest_by_crop']['pumpkin']}", PAL["pumpkin_1"]),
            ("UPGRADES", f"CAN T{st['upgrades']['can_tier']} | BOOTS T{st['upgrades']['boots_tier']}", PAL["ui_purple"]),
            ("UNLOCKED CROPS", ", ".join(c.upper() for c in st["unlocked_crops"]), PAL["ui_xp"]),
        ]
        for idx, (label, val, col) in enumerate(rows):
            ry = box.y + 28 + idx * 12
            self.font.draw(self.canvas, label, box.x + 12, ry, PAL["ui_muted"])
            self.font.draw(self.canvas, val, box.x + 114, ry, col)

    # -----------------------------------------------------------------------
    # Morning Report Overlay (after End Day)
    # -----------------------------------------------------------------------
    def _draw_morning_modal(self) -> None:
        self._draw_dim_backdrop()
        box = pygame.Rect(58, 34, 268, 172)
        self._draw_panel(box, bg=PAL["ui_panel"], border=PAL["ui_gold"])

        rep = self.morning_report or {}
        title = f"MORNING REPORT - Y{rep.get('new_year', 1)} {str(rep.get('new_season', 'Spring')).upper()} DAY {rep.get('new_day', 1)}"
        self.font.draw(self.canvas, title, box.centerx, box.y + 10, PAL["ui_gold"], align="center")
        pygame.draw.line(self.canvas, PAL["ui_wood_mid"], (box.x + 10, box.y + 20), (box.right - 10, box.y + 20))

        lines = [
            (f"YESTERDAY WEATHER: {str(rep.get('actual_weather', '')).upper()}", PAL["ui_cream"]),
            (f"AUTO-WATERED: {rep.get('rain_watered', 0)} RAIN | {rep.get('sprinkler_watered', 0)} SPRINKLER", PAL["ui_water"]),
            (f"CROPS GROWN: {rep.get('grown', 0)} | NEWLY RIPE: {rep.get('matured', 0)}", PAL["ui_xp"]),
            (
                f"WITHERED: {rep.get('withered', 0)} | PEST LOSSES: {rep.get('pest_losses', 0)}",
                PAL["ui_danger"] if (rep.get("withered", 0) or rep.get("pest_losses", 0)) else PAL["ui_muted"],
            ),
            (f"DAILY REWARD: +{rep.get('score_gained', 0)} PTS | +{rep.get('xp_gained', 0)} XP", PAL["ui_gold"]),
            (f"TODAY WEATHER: {str(rep.get('next_weather', '')).upper()}" + (" + PEST ALERT!" if rep.get("pest_alert_tomorrow") else ""), PAL["ui_energy"]),
            (f"MARKET: {str(rep.get('market_news', '')).upper()}", PAL["ui_xp"]),
        ]
        if rep.get("season_changed"):
            lines.append((f"NEW SEASON STARTED: {str(rep.get('new_season', '')).upper()}!", PAL["ui_gold"]))
        if rep.get("leveled_up"):
            lines.append((f"LEVEL UP! NOW LEVEL {self.state['level']}!", PAL["ui_gold"]))

        for idx, (text, col) in enumerate(lines):
            self.font.draw(self.canvas, text[:48], box.x + 14, box.y + 28 + idx * 13, col)

        self._draw_button(
            pygame.Rect(box.centerx - 54, box.bottom - 24, 108, 16),
            "[SPACE] CONTINUE",
            "close_modal",
            None,
            bg=(46, 86, 54),
            fg=PAL["ui_gold"],
            border=PAL["ui_xp"],
        )

    # -----------------------------------------------------------------------
    # Pause / Save / New Game / Scenario Sandbox Menu ([R] / [Esc])
    # -----------------------------------------------------------------------
    def _draw_menu_modal(self) -> None:
        self._draw_dim_backdrop()
        box = pygame.Rect(68, 22, 248, 196)
        self._draw_panel(box, bg=PAL["ui_panel"], border=PAL["ui_wood_light"])

        self.font.draw(self.canvas, "FARM MENU & SANDBOX", box.centerx, box.y + 8, PAL["ui_gold"], align="center")
        self._draw_button(pygame.Rect(box.x + 16, box.y + 24, 102, 16), "[ESC] RESUME", "close_modal", None, bg=(46, 86, 54))
        self._draw_button(pygame.Rect(box.x + 130, box.y + 24, 102, 16), "[N] NEW FARM", "new_farm", None, bg=(96, 62, 34))
        self._draw_button(pygame.Rect(box.x + 16, box.y + 44, 102, 16), "[S] SAVE GAME", "save", None)
        self._draw_button(pygame.Rect(box.x + 130, box.y + 44, 102, 16), "[L] LOAD GAME", "load", None)

        pygame.draw.line(self.canvas, PAL["ui_wood_mid"], (box.x + 12, box.y + 66), (box.right - 12, box.y + 66))
        self.font.draw(self.canvas, "SANDBOX SCENARIOS (KEYS 1-5):", box.centerx, box.y + 72, PAL["ui_cream"], align="center")

        labels = (
            ("1", "drought", "1. SUMMER DROUGHT"),
            ("2", "low_gold", "2. LOW GOLD CRUNCH"),
            ("3", "pest_outbreak", "3. PEST OUTBREAK"),
            ("4", "price_spike", "4. MARKET PRICE SPIKE"),
            ("5", "end_of_season", "5. END OF SEASON"),
        )
        for idx, (_k, scen, text) in enumerate(labels):
            self._draw_button(
                pygame.Rect(box.x + 24, box.y + 84 + idx * 19, 200, 15),
                text,
                "scenario",
                scen,
                bg=PAL["ui_panel_alt"],
                fg=PAL["ui_cream"],
            )

        self.font.draw(
            self.canvas,
            "WASD/CLICK:FARM  M:SHOP  SPACE:DAY  TAB:STATS",
            box.centerx,
            box.bottom - 12,
            PAL["ui_muted"],
            align="center",
        )

    # -----------------------------------------------------------------------
    # Main Loop
    # -----------------------------------------------------------------------
    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.render()
        pygame.quit()


def main() -> None:
    game = SproutEnergyGame(seed=42)
    game.run()


if __name__ == "__main__":
    main()
