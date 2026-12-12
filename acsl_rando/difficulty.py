"""Universal Difficulty Engine for combat scaling, economy, and opponent AI/OP-I."""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import random
from typing import Dict, Tuple

from .parts_db import (
    OP_INTENSIFY_BIT,
    OP_INTENSIFY_FULL_ENH,
    GamePartsDatabase,
    Part,
)


DIFFICULTY_PRESETS: Tuple[str, ...] = ("story", "standard", "veteran", "nightmare", "custom")
ENEMY_OPI_MODES: Tuple[str, ...] = ("vanilla", "none", "all_opi", "all_full_op")
ENEMY_AI_MODES: Tuple[str, ...] = ("vanilla", "shuffle_ai", "rookie_ai", "ace_ai")


@dataclass(frozen=True)
class DifficultyConfig:
    """Global gameplay difficulty multipliers and opponent AC tuning knobs."""

    preset: str = "standard"
    player_ap_mult: float = 1.0
    player_def_mult: float = 1.0
    weapon_damage_mult: float = 1.0
    ammo_mult: float = 1.0
    ammo_cost_mult: float = 1.0
    mission_pay_mult: float = 1.0
    arena_prize_mult: float = 1.0
    shop_price_mult: float = 1.0
    enemy_ac_opi: str = "vanilla"
    enemy_ac_ai: str = "vanilla"


DIFFICULTY_PRESET_SPECS: Dict[str, Dict[str, object]] = {
    "story": {
        "player_ap_mult": 1.50,
        "player_def_mult": 1.25,
        "weapon_damage_mult": 1.35,
        "ammo_mult": 1.50,
        "ammo_cost_mult": 0.50,
        "mission_pay_mult": 1.75,
        "arena_prize_mult": 1.50,
        "shop_price_mult": 0.70,
        "enemy_ac_opi": "none",
        "enemy_ac_ai": "rookie_ai",
    },
    "standard": {
        "player_ap_mult": 1.0,
        "player_def_mult": 1.0,
        "weapon_damage_mult": 1.0,
        "ammo_mult": 1.0,
        "ammo_cost_mult": 1.0,
        "mission_pay_mult": 1.0,
        "arena_prize_mult": 1.0,
        "shop_price_mult": 1.0,
        "enemy_ac_opi": "vanilla",
        "enemy_ac_ai": "vanilla",
    },
    "veteran": {
        "player_ap_mult": 0.85,
        "player_def_mult": 0.90,
        "weapon_damage_mult": 0.90,
        "ammo_mult": 0.85,
        "ammo_cost_mult": 1.40,
        "mission_pay_mult": 0.80,
        "arena_prize_mult": 0.85,
        "shop_price_mult": 1.30,
        "enemy_ac_opi": "all_opi",
        "enemy_ac_ai": "shuffle_ai",
    },
    "nightmare": {
        "player_ap_mult": 0.65,
        "player_def_mult": 0.75,
        "weapon_damage_mult": 0.80,
        "ammo_mult": 0.70,
        "ammo_cost_mult": 2.00,
        "mission_pay_mult": 0.60,
        "arena_prize_mult": 0.65,
        "shop_price_mult": 1.80,
        "enemy_ac_opi": "all_full_op",
        "enemy_ac_ai": "ace_ai",
    },
    "custom": {},
}

DIFFICULTY_PRESET_DESCRIPTIONS: Dict[str, str] = {
    "story": "Forgiving campaign: 1.5x AP, 1.35x weapon dmg, 1.5x ammo, half ammo cost, 1.75x mission pay, no enemy OP-I",
    "standard": "Balanced vanilla combat damage, rewards, and opponent AI profiles",
    "veteran": "Tactical challenge: 0.85x AP & ammo, 1.4x ammo cost, 0.8x mission pay, OP-INTENSIFY on all enemy ACs",
    "nightmare": "Brutal gauntlet: 0.65x AP, 0.75x def, 2x ammo cost, 0.6x mission pay, Full OP-I + Ace AI on all enemy ACs",
    "custom": "Custom multiplier sliders and opponent AI tuning",
}


def apply_difficulty_preset(preset_name: str, base: DifficultyConfig | None = None) -> DifficultyConfig:
    """Return a DifficultyConfig matching one of the curated difficulty presets."""
    pname = (preset_name or "standard").strip().lower()
    if pname not in DIFFICULTY_PRESETS:
        raise ValueError(f"Unknown difficulty preset: {preset_name!r}")
    if pname == "custom":
        return replace(base or DifficultyConfig(), preset="custom")
    return DifficultyConfig(preset=pname, **DIFFICULTY_PRESET_SPECS[pname])  # type: ignore[arg-type]


def validate_difficulty_config(cfg: DifficultyConfig) -> DifficultyConfig:
    """Clamp and validate a DifficultyConfig."""
    p = (cfg.preset or "standard").strip().lower()
    if p not in DIFFICULTY_PRESETS:
        raise ValueError(f"Unknown difficulty preset: {cfg.preset!r}")
    opi = (cfg.enemy_ac_opi or "vanilla").strip().lower()
    if opi not in ENEMY_OPI_MODES:
        raise ValueError(f"Unknown enemy_ac_opi: {cfg.enemy_ac_opi!r}")
    ai = (cfg.enemy_ac_ai or "vanilla").strip().lower()
    if ai not in ENEMY_AI_MODES:
        raise ValueError(f"Unknown enemy_ac_ai: {cfg.enemy_ac_ai!r}")

    def _cf(v: float, lo: float, hi: float) -> float:
        return round(max(lo, min(hi, float(v))), 3)

    return DifficultyConfig(
        preset=p,
        player_ap_mult=_cf(cfg.player_ap_mult, 0.25, 3.0),
        player_def_mult=_cf(cfg.player_def_mult, 0.25, 3.0),
        weapon_damage_mult=_cf(cfg.weapon_damage_mult, 0.25, 3.0),
        ammo_mult=_cf(cfg.ammo_mult, 0.25, 3.0),
        ammo_cost_mult=_cf(cfg.ammo_cost_mult, 0.10, 4.0),
        mission_pay_mult=_cf(cfg.mission_pay_mult, 0.25, 4.0),
        arena_prize_mult=_cf(cfg.arena_prize_mult, 0.25, 4.0),
        shop_price_mult=_cf(cfg.shop_price_mult, 0.10, 4.0),
        enemy_ac_opi=opi,
        enemy_ac_ai=ai,
    )


def _clamp_int(val: float, lo: int, hi: int) -> int:
    return max(lo, min(hi, int(round(val))))


def apply_difficulty_to_parts(
    db: GamePartsDatabase,
    parts: Dict[Tuple[int, int], Part],
    diff: DifficultyConfig,
) -> Dict[Tuple[int, int], Part]:
    """Apply global AP, defense, weapon damage, ammo, and ammo-cost multipliers onto parts."""
    if (
        abs(diff.player_ap_mult - 1.0) < 1e-4
        and abs(diff.player_def_mult - 1.0) < 1e-4
        and abs(diff.weapon_damage_mult - 1.0) < 1e-4
        and abs(diff.ammo_mult - 1.0) < 1e-4
        and abs(diff.ammo_cost_mult - 1.0) < 1e-4
    ):
        return parts

    out: Dict[Tuple[int, int], Part] = {}
    for k, p in parts.items():
        upd: Dict[str, object] = {}
        if p.cat in (0, 1, 2, 3):
            if abs(diff.player_ap_mult - 1.0) >= 1e-4 and p.ap > 0:
                upd["ap"] = _clamp_int(p.ap * diff.player_ap_mult, 200, 18000)
            if abs(diff.player_def_mult - 1.0) >= 1e-4:
                if p.shell_def > 0:
                    upd["shell_def"] = _clamp_int(p.shell_def * diff.player_def_mult, 30, 4000)
                if p.en_def > 0:
                    upd["en_def"] = _clamp_int(p.en_def * diff.player_def_mult, 30, 4000)

        if p.cat == 12 and p.sub == 1:
            if abs(diff.weapon_damage_mult - 1.0) >= 1e-4 and p.weapon_damage > 0:
                upd["weapon_damage"] = _clamp_int(p.weapon_damage * diff.weapon_damage_mult, 20, 18000)
        elif p.weapon_block_rel >= 0:
            if abs(diff.weapon_damage_mult - 1.0) >= 1e-4:
                if p.weapon_damage > 0:
                    upd["weapon_damage"] = _clamp_int(p.weapon_damage * diff.weapon_damage_mult, 10, 18000)
                if p.weapon_mode2_damage > 0:
                    upd["weapon_mode2_damage"] = _clamp_int(p.weapon_mode2_damage * diff.weapon_damage_mult, 10, 18000)
            if abs(diff.ammo_mult - 1.0) >= 1e-4:
                if p.weapon_ammo > 0:
                    upd["weapon_ammo"] = _clamp_int(p.weapon_ammo * diff.ammo_mult, 1, 9999)
                if p.weapon_mode2_ammo > 0:
                    upd["weapon_mode2_ammo"] = _clamp_int(p.weapon_mode2_ammo * diff.ammo_mult, 1, 9999)
            if abs(diff.ammo_cost_mult - 1.0) >= 1e-4:
                if p.weapon_ammo_cost > 0:
                    upd["weapon_ammo_cost"] = _clamp_int(p.weapon_ammo_cost * diff.ammo_cost_mult, 1, 20000)
                if p.weapon_mode2_cost > 0:
                    upd["weapon_mode2_cost"] = _clamp_int(p.weapon_mode2_cost * diff.ammo_cost_mult, 1, 20000)

        out[k] = replace(p, **upd) if upd else p
    return out


def compute_enemy_ai_and_opi_overrides(
    db: GamePartsDatabase,
    diff: DifficultyConfig,
    seed: str,
) -> Tuple[Dict[int, Tuple[int, int]], Dict[int, bytes]]:
    """Compute global opponent AC Optional/OP-I bitmasks and AI brain swaps."""
    all_opp = sorted(set(db.arena_ac_bnds) | set(db.mission_ac_bnds))
    op_masks: Dict[int, Tuple[int, int]] = {}
    ai_blocks: Dict[int, bytes] = {}

    if diff.enemy_ac_opi != "vanilla":
        for bid in all_opp:
            orig_enh, orig_parts = db.raw_opponent_op_masks.get(bid, (0, 0))
            if diff.enemy_ac_opi == "none":
                op_masks[bid] = (0, 0)
            elif diff.enemy_ac_opi == "all_opi":
                op_masks[bid] = (orig_enh, orig_parts | OP_INTENSIFY_BIT)
            elif diff.enemy_ac_opi == "all_full_op":
                op_masks[bid] = (OP_INTENSIFY_FULL_ENH, orig_parts | OP_INTENSIFY_BIT)

    if diff.enemy_ac_ai != "vanilla" and db.raw_opponent_ai_blocks:
        rng = random.Random(int.from_bytes(hashlib.sha256(f"{seed}::OPP_AI".encode("utf-8")).digest()[:8], "big"))
        avail = sorted(db.raw_opponent_ai_blocks.keys())
        if diff.enemy_ac_ai == "shuffle_ai":
            donors = list(avail)
            rng.shuffle(donors)
            for dst_b, src_b in zip(avail, donors):
                ai_blocks[dst_b] = db.raw_opponent_ai_blocks[src_b]
        elif diff.enemy_ac_ai == "rookie_ai":
            rookie_pool = [b for b in range(4310, 4318) if b in db.raw_opponent_ai_blocks] or avail[:6]
            for dst_b in avail:
                ai_blocks[dst_b] = db.raw_opponent_ai_blocks[rng.choice(rookie_pool)]
        elif diff.enemy_ac_ai == "ace_ai":
            ace_pool = [b for b in range(4346, 4354) if b in db.raw_opponent_ai_blocks] or avail[-6:]
            for dst_b in avail:
                ai_blocks[dst_b] = db.raw_opponent_ai_blocks[rng.choice(ace_pool)]

    return op_masks, ai_blocks
