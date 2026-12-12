"""Difficulty rating analyzer and multi-roll Seed Hunter for Silent Line Wild Edition."""

from __future__ import annotations

from dataclasses import dataclass, replace
import secrets
from typing import TYPE_CHECKING, Dict, List, Tuple

from .hints import get_hidden_part_hint, get_unlock_3030_hint
from .parts_db import GamePartsDatabase

if TYPE_CHECKING:
    from .logic import RandomizerConfig, RandomizerResult


KEY_CARRY_NAMES: Tuple[str, ...] = (
    "OP-INTENSIFY",
    "CGP-ROZ",
    "MGP-VE905",
    "MBT-NI/GULL",
    "MWG-KARASAWA",
    "MLB-MOONLIGHT",
    "MWG-MG/1000",
)


@dataclass(frozen=True)
class SeedDifficultyReport:
    score: int          # 0..100
    tier_label: str     # CHILL / MODERATE / SPICY / BRUTAL / NIGHTMARE / DEMON
    starter_score: int
    tier0_score: int
    progression_score: int
    economy_score: int
    key_part_locations: Dict[str, str]
    notes: List[str]


def _tier_label_for_score(score: int) -> str:
    if score >= 85:
        return "DEMON"
    if score >= 70:
        return "NIGHTMARE"
    if score >= 55:
        return "BRUTAL"
    if score >= 40:
        return "SPICY"
    if score >= 25:
        return "MODERATE"
    return "CHILL"


def analyze_seed(db: GamePartsDatabase, res: "RandomizerResult") -> SeedDifficultyReport:
    """Compute a 0..100 progression difficulty score and locate key carry parts."""
    ac = res.starter_ac
    notes: List[str] = []

    # 1. Starter AC score (0..35)
    starter_pts = 0
    if ac.total_ap < 7600:
        starter_pts += 12
        notes.append(f"Fragile Starter AP ({ac.total_ap})")
    elif ac.total_ap < 8500:
        starter_pts += 8
    elif ac.total_ap < 9500:
        starter_pts += 3

    if ac.en_surplus < 1350:
        starter_pts += 6
    elif ac.en_surplus < 1700:
        starter_pts += 3

    if ac.lockon_firearm_count == 0:
        starter_pts += 12
        notes.append("No starter lock-on firearm (rockets/blades only)")
    elif ac.weapon_count == 1:
        starter_pts += 10
        notes.append("Single weapon starter")
    elif ac.lockon_firearm_count == 1:
        starter_pts += 4

    if ac.legs.is_no_booster_legs:
        starter_pts += 4
        notes.append("No-booster Tank/Hover starter")
    if ac.arms.is_weapon_arms:
        starter_pts += 3

    if res.starter_stash or res.config.start_with_opi:
        relief = min(14, len(res.starter_stash) * 2 + (8 if res.config.start_with_opi else 0))
        starter_pts = max(0, starter_pts - relief)
    starter_score = max(0, min(35, starter_pts))

    # 2. Tier 0 shop famine score (0..25)
    t0 = res.shop_tiers[0]
    t0_cats = {c: sum(1 for p in t0 if p.cat == c) for c in range(14)}
    empty_core_cats = sum(1 for c in (0, 1, 2, 3, 4, 5, 6, 7) if t0_cats[c] == 0)
    t0_weapons = sum(1 for p in t0 if p.is_weapon)
    tier0_pts = min(16, empty_core_cats * 2)
    if t0_cats[6] == 0:
        tier0_pts += 4
        notes.append("0 Generators in Shop Tier 0")
    if t0_weapons < 10:
        tier0_pts += 5
        notes.append(f"Sparse Tier 0 weapons ({t0_weapons})")
    elif t0_weapons < 20:
        tier0_pts += 2
    if res.config.shop_curve == "starved":
        tier0_pts += 4
    elif res.config.shop_curve == "open":
        tier0_pts = max(0, tier0_pts - 6)
    tier0_score = max(0, min(25, tier0_pts))

    # 3. Key part placement & progression score (0..25)
    loc_map: Dict[str, str] = {}
    weight_by_name = {
        "OP-INTENSIFY": 8,
        "CGP-ROZ": 5,
        "MGP-VE905": 4,
        "MBT-NI/GULL": 3,
        "MWG-KARASAWA": 3,
        "MLB-MOONLIGHT": 3,
        "MWG-MG/1000": 3,
    }
    starter_and_stash = {p.key for p in ac.equipped_parts} | {p.key for p in res.starter_stash}
    for p in list(ac.equipped_parts) + list(res.starter_stash):
        if p.name in KEY_CARRY_NAMES:
            tag = "Starter AC" if p in ac.equipped_parts else "Starter Stash"
            loc_map[p.name] = tag

    prog_pts = 0
    for ti, label in ((0, "Shop Tier 0"), (1, "Shop Tier 1"), (2, "Shop Tier 2")):
        for p in res.shop_tiers[ti]:
            if p.name in KEY_CARRY_NAMES and p.name not in loc_map:
                loc_map[p.name] = label
                if ti == 2:
                    prog_pts += weight_by_name[p.name] * 0.7

    for w_idx, w_m, w_parts in getattr(res, "extra_shop_waves", ()):
        for p in w_parts:
            if p.name in KEY_CARRY_NAMES and p.name not in loc_map:
                loc_map[p.name] = f"Shop Wave {w_idx} (Mission {w_m})"
                prog_pts += weight_by_name[p.name] * 0.75

    for _rec, d_m, p in getattr(res, "drip_shop_unlocks", ()):
        if p.name in KEY_CARRY_NAMES and p.name not in loc_map:
            loc_map[p.name] = f"Shop Drip-Feed (Mission {d_m})"
            prog_pts += weight_by_name[p.name] * 0.75

    for slot, p in res.unlock_3030_map:
        if p.name in KEY_CARRY_NAMES and p.key not in starter_and_stash:
            loc_map[p.name] = f"ID=3030 ({get_unlock_3030_hint(slot.record_index)})"
            prog_pts += weight_by_name[p.name] * 0.9

    for orig_p, p in res.hidden_map:
        if p.name in KEY_CARRY_NAMES and p.key not in starter_and_stash:
            loc_map[p.name] = f"Hidden [{orig_p.name}: {get_hidden_part_hint(orig_p.key)}]"
            prog_pts += weight_by_name[p.name]

    if loc_map.get("OP-INTENSIFY", "").startswith(("Hidden", "ID=3030")):
        notes.append(f"OP-INTENSIFY locked in {loc_map['OP-INTENSIFY']}")
    progression_score = max(0, min(25, int(round(prog_pts))))

    # 4. Economy & ammo pressure (0..15)
    econ_pts = 0
    if res.config.poverty_mode or res.config.economy_mode in ("poverty", "poverty_chaos"):
        econ_pts += 7
    if res.config.economy_mode == "hyperinflation":
        econ_pts += 12
        notes.append("Hyperinflation economy (1.5x-4.0x prices)")
    elif res.config.economy_mode == "dollar_store":
        econ_pts = max(0, econ_pts - 4)
    elif res.config.randomize_prices or res.config.economy_mode in ("chaos_prices", "poverty_chaos"):
        econ_pts += 3

    if res.config.ammo_mode == "scarcity":
        econ_pts += 6
        notes.append("Ammo Scarcity (0.5x max ammo)")
    elif res.config.ammo_mode in ("double", "triple"):
        econ_pts = max(0, econ_pts - 3)
    economy_score = max(0, min(15, econ_pts))

    total = max(0, min(100, starter_score + tier0_score + progression_score + economy_score))
    return SeedDifficultyReport(
        score=total,
        tier_label=_tier_label_for_score(total),
        starter_score=starter_score,
        tier0_score=tier0_score,
        progression_score=progression_score,
        economy_score=economy_score,
        key_part_locations=loc_map,
        notes=notes,
    )


def hunt_seeds(
    db: GamePartsDatabase,
    base_config: "RandomizerConfig",
    mode: str = "hardest",
    trials: int = 100,
) -> Tuple["RandomizerResult", SeedDifficultyReport]:
    """Roll multiple seeds and return the hardest or easiest rated seed."""
    from .logic import randomize_game

    m = (mode or "hardest").strip().lower()
    if m not in ("hardest", "easiest"):
        raise ValueError(f"Unknown hunt mode: {mode!r}")
    count = max(1, int(trials))

    best_res: RandomizerResult | None = None
    best_rep: SeedDifficultyReport | None = None
    for _ in range(count):
        cand_seed = secrets.token_hex(4).upper()
        cand_cfg = replace(base_config, seed=cand_seed)
        res = randomize_game(db, cand_cfg)
        rep = res.difficulty or analyze_seed(db, res)
        if best_rep is None:
            best_res, best_rep = res, rep
        elif m == "hardest" and rep.score > best_rep.score:
            best_res, best_rep = res, rep
        elif m == "easiest" and rep.score < best_rep.score:
            best_res, best_rep = res, rep

    assert best_res is not None and best_rep is not None
    return best_res, best_rep
