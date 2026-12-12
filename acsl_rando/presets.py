"""Curated one-click game mode presets for Ultra Edition."""

from __future__ import annotations

from dataclasses import replace
from typing import Dict, TYPE_CHECKING

from .parts_db import MODE_PRESETS

if TYPE_CHECKING:
    from .logic import RandomizerConfig


MODE_PRESET_DESCRIPTIONS: Dict[str, str] = {
    "custom": "Custom settings (keep manual configuration)",
    "rags_to_raven": "Poverty economy, random paint, OP-I hidden only, shuffled Arena & Mission ACs, fast unlocks & balanced curve",
    "classic_wild": "Balanced progression chaos, 4 stash parts, price chaos, Arena ACs & fast unlocks",
    "for_answer_turbo": "1.6x leg speed, 1.5x booster/OB thrust, God FCS, hitscan rounds & fast pacing",
    "souls_survival": "Poverty starved shop, scarcity ammo, mild chaos, OP-I hidden only & shuffled Arena",
    "musical_chairs": "Full Weapon Musical Chairs, wild chaos/ballistics, Stat Grade tags & all rival ACs",
    "mecha_god_sandbox": "Half EN drain, God FCS, 3x ammo, 20 OP slots (1-cost), $1 shop, instant tiers & full stash",
    "discord_gauntlet": "Starved hyperinflation shop, wild stat chaos, shuffled unlock modes & brutal Arena",
    "mystery_chaos": "Mystery callsign codenames, full weapon shuffle, wild everything & shuffled Arena ladder",
}


MODE_PRESET_SPECS: Dict[str, Dict[str, object]] = {
    "custom": {},
    "rags_to_raven": {
        "economy_mode": "poverty",
        "poverty_mode": True,
        "paint_theme": "random",
        "op_intensify_hidden_only": True,
        "shuffle_arena_ranks": True,
        "randomize_arena_acs": True,
        "randomize_mission_acs": True,
        "randomize_arena_paint": False,
        "weighted_tiers": True,
        "shop_curve": "balanced",
        "respect_shop_quantities": True,
        "fast_unlocks": True,
        "shuffle_unlock_modes": True,
        "require_lockon_weapon": True,
        "starter_back_second_copy": True,
        "shop_tier_pace": "vanilla",
        "starter_stash_count": 0,
        "randomize_starter_extras": False,
    },
    "classic_wild": {
        "shop_curve": "balanced",
        "weighted_tiers": True,
        "randomize_prices": True,
        "economy_mode": "chaos_prices",
        "starter_stash_count": 4,
        "paint_theme": "random",
        "randomize_arena_acs": True,
        "randomize_arena_paint": True,
        "fast_unlocks": True,
        "shop_tier_pace": "fast",
    },
    "for_answer_turbo": {
        "physics_mode": "for_answer_turbo",
        "fcs_chaos": "god_fcs",
        "ballistics_mode": "hitscan",
        "ammo_mode": "double",
        "op_slot_mode": "cheap",
        "starter_stash_count": 6,
        "shop_curve": "open",
        "shop_tier_pace": "fast",
        "paint_theme": "white_glint",
    },
    "souls_survival": {
        "poverty_mode": True,
        "economy_mode": "poverty",
        "shop_curve": "starved",
        "weighted_tiers": True,
        "ammo_mode": "scarcity",
        "frame_chaos": "mild",
        "weapon_chaos": "mild",
        "op_intensify_hidden_only": True,
        "require_lockon_weapon": False,
        "shuffle_arena_ranks": True,
    },
    "musical_chairs": {
        "weapon_stat_shuffle": "full_chaos",
        "weapon_chaos": "wild",
        "ballistics_mode": "wild",
        "fcs_chaos": "wild",
        "name_tag_mode": "stat_grades",
        "randomize_arena_acs": True,
        "randomize_mission_acs": True,
        "shuffle_arena_ranks": True,
        "paint_theme": "cyberpunk",
    },
    "mecha_god_sandbox": {
        "physics_mode": "low_en_drain",
        "fcs_chaos": "god_fcs",
        "ammo_mode": "triple",
        "op_slot_mode": "cheap",
        "economy_mode": "dollar_store",
        "shop_curve": "open",
        "shop_tier_pace": "instant",
        "starter_stash_count": 12,
        "start_with_opi": True,
        "starter_archetype": "full_arsenal",
        "paint_theme": "gold_royal",
    },
    "discord_gauntlet": {
        "shop_curve": "starved",
        "weighted_tiers": True,
        "economy_mode": "hyperinflation",
        "frame_chaos": "wild",
        "weapon_chaos": "wild",
        "weapon_stat_shuffle": "within_cat",
        "name_tag_mode": "stat_grades",
        "shuffle_unlock_modes": True,
        "shuffle_arena_ranks": True,
        "randomize_arena_acs": True,
        "randomize_mission_acs": True,
        "op_intensify_hidden_only": True,
    },
    "mystery_chaos": {
        "name_tag_mode": "mystery",
        "weapon_stat_shuffle": "full_chaos",
        "frame_chaos": "wild",
        "weapon_chaos": "wild",
        "fcs_chaos": "wild",
        "ballistics_mode": "wild",
        "economy_mode": "chaos_prices",
        "shuffle_arena_ranks": True,
        "paint_theme": "random",
    },
}


def apply_mode_preset(base_config: "RandomizerConfig", preset_name: str) -> "RandomizerConfig":
    """Return a clean RandomizerConfig with a curated preset applied (resetting other tweaks to defaults)."""
    from .logic import RandomizerConfig

    pname = (preset_name or "custom").strip().lower()
    if pname not in MODE_PRESETS:
        raise ValueError(f"Unknown mode_preset: {preset_name!r}")
    if pname == "custom":
        return replace(base_config, mode_preset="custom")

    fresh = RandomizerConfig(
        seed=base_config.seed,
        plando_path=base_config.plando_path,
        no_spoiler=base_config.no_spoiler,
        json_spoiler=base_config.json_spoiler,
        html_spoiler=base_config.html_spoiler,
        mode_preset=pname,
    )
    overrides = MODE_PRESET_SPECS[pname]
    return replace(fresh, **overrides)
