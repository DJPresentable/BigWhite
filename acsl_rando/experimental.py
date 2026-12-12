"""Opt-in Experimental Lab: verified SLUS_206.44 combat/physics engine floats & sandbox cheats."""

from __future__ import annotations

from dataclasses import dataclass, replace
import math
import random
import struct
from typing import Dict, List, Sequence, Tuple

from .iso_bnd import ELF_VA_TO_FOFF_DELTA, SilentLineIso
from .parts_db import AI_BLOCK_SIZE, Part


WEAPON_BREAK_MODES: Tuple[str, ...] = ("vanilla", "disabled", "fragile_2x", "glass_5x")
AI_CHAOS_MODES: Tuple[str, ...] = (
    "vanilla",
    "psycho_1f",
    "rushdown_blade",
    "coward_kite",
    "lobotomy_drunk",
    "franken_ai",
)
CLONE_ARMY_MODES: Tuple[str, ...] = ("off", "player_clones", "champion_clones", "custom_clone")
CLONE_CUSTOM_OPI_MODES: Tuple[str, ...] = ("keep", "none", "opi", "full_op")

# Verified live SLUS_206.44 tuning & .rodata VAs (confirmed via .text LWC1 disassembly)
VA_JUMPSPD = 0x33FC78
VA_DASHJUMPSPD = 0x33FC7C
VA_FALL_MAXSPD = 0x33FC80
VA_GRAVITY = 0x33FC84
VA_BLADE_SPD0 = 0x33FC8C
VA_BLADE_BRK = 0x33FC90
VA_MIS_AVOID = 0x569950
VA_TURN_STDSPD = 0x569A34
VA_BOOST_ADD = 0x569A50
VA_BOOST_SUB = 0x569A54
VA_FLYMV_MAXSPD = 0x569A7C
VA_FLYUP_MAXSPD = 0x569A84
VA_DASH_MAXSPD = 0x569A8C
VA_OBOOST_MAXSCALE = 0x569B74
VA_OBOOST_SPD0 = 0x569B78
VA_OBOOST_ACC = 0x569B7C
VA_P1_DAMAGERATE = 0x569BC8
VA_VS_DAMAGERATE = 0x569BCC
VA_P1_HEATRATE = 0x569BD0
VA_VS_HEATRATE = 0x569BD4
VA_DMGREACT2FRAME = 0x569BDC
VA_REACTSPDSTEP = 0x569BE0
VA_REACT_MAXXZSPD = 0x569BE4
VA_FLARE_DAMAGERATE = 0x569BF4
VA_FLAREHEAT = 0x569BF8
VA_FLARETIME = 0x569BFC
VA_OW_MOVESPD_MIN = 0x569C80
VA_OW_OBOO_MIN = 0x569C84
VA_OW_GNDBLADE_MIN = 0x569C94
VA_WEPDST_CONS = 0x569C98

_ELF_FLOAT_DEFAULTS: Dict[int, float] = {
    VA_JUMPSPD: 1.15,
    VA_DASHJUMPSPD: 0.55,
    VA_FALL_MAXSPD: 1.48,
    VA_GRAVITY: 0.04,
    VA_BLADE_SPD0: 3.0,
    VA_BLADE_BRK: 0.3,
    VA_MIS_AVOID: 150.0,
    VA_TURN_STDSPD: 0.0155,
    VA_BOOST_ADD: 0.018,
    VA_BOOST_SUB: 0.028,
    VA_FLYMV_MAXSPD: 1.04,
    VA_FLYUP_MAXSPD: 0.9,
    VA_DASH_MAXSPD: 1.34,
    VA_OBOOST_MAXSCALE: 0.8,
    VA_OBOOST_SPD0: 4.0,
    VA_OBOOST_ACC: 0.05,
    VA_P1_DAMAGERATE: 2.0,
    VA_VS_DAMAGERATE: 3.6,
    VA_P1_HEATRATE: 1.0,
    VA_VS_HEATRATE: 2.6,
    VA_DMGREACT2FRAME: 0.64,
    VA_REACTSPDSTEP: 11.875,
    VA_REACT_MAXXZSPD: 2.0,
    VA_FLARE_DAMAGERATE: 0.03,
    VA_FLAREHEAT: 18.0,
    VA_FLARETIME: 120.0,
    VA_OW_MOVESPD_MIN: 0.5,
    VA_OW_OBOO_MIN: 0.5,
    VA_OW_GNDBLADE_MIN: 0.5,
    VA_WEPDST_CONS: 250.0,
}

_WEAPON_BREAK_VALUES: Dict[str, float] = {
    "vanilla": 250.0,
    "disabled": 999999.0,
    "fragile_2x": 125.0,
    "glass_5x": 50.0,
}


@dataclass(frozen=True)
class ExperimentalConfig:
    """Opt-in experimental engine & sandbox options (all OFF / 1.0x by default)."""

    enabled: bool = False
    p1_damage_taken_mult: float = 1.0
    vs_damage_mult: float = 1.0
    heat_buildup_mult: float = 1.0
    weapon_break_mode: str = "vanilla"
    turn_speed_mult: float = 1.0
    boost_speed_mult: float = 1.0
    en_regen_mult: float = 1.0
    boost_drain_mult: float = 1.0
    knockback_mult: float = 1.0
    no_overweight_penalty: bool = False
    sandbox_unlimited_build: bool = False
    rapid_fire_weapons: bool = False
    cross_pool_ac_shuffle: bool = False
    allow_illegal_starter: bool = False
    # v4.3.0 Experimental Lab expansions (AI, physics, chaos, progression)
    gravity_mult: float = 1.0
    jump_mult: float = 1.0
    blade_lunge_mult: float = 1.0
    oboost_speed_mult: float = 1.0
    flare_chaos_mult: float = 1.0
    ai_missile_avoid_mult: float = 1.0
    ai_chaos_mode: str = "vanilla"
    clone_army_mode: str = "off"
    clone_custom_slots: Tuple[int, ...] = ()
    clone_custom_paint_hex: str = ""
    clone_custom_opi: str = "keep"
    clone_custom_ai_donor: int = 0
    heaven_or_hell: bool = False
    mission_bonus_mult: float = 1.0


def validate_experimental_config(cfg: ExperimentalConfig) -> ExperimentalConfig:
    """Clamp numeric sliders and validate enum options on ExperimentalConfig."""
    wb = (cfg.weapon_break_mode or "vanilla").strip().lower()
    if wb not in WEAPON_BREAK_MODES:
        raise ValueError(f"Unknown weapon_break_mode: {cfg.weapon_break_mode!r}")
    ai_mode = (cfg.ai_chaos_mode or "vanilla").strip().lower()
    if ai_mode not in AI_CHAOS_MODES:
        raise ValueError(f"Unknown ai_chaos_mode: {cfg.ai_chaos_mode!r}")
    clone_mode = (cfg.clone_army_mode or "off").strip().lower()
    if clone_mode not in CLONE_ARMY_MODES:
        raise ValueError(f"Unknown clone_army_mode: {cfg.clone_army_mode!r}")
    custom_opi = (cfg.clone_custom_opi or "keep").strip().lower()
    if custom_opi not in CLONE_CUSTOM_OPI_MODES:
        raise ValueError(f"Unknown clone_custom_opi: {cfg.clone_custom_opi!r}")

    raw_slots = tuple(int(x) for x in (cfg.clone_custom_slots or ()))
    if len(raw_slots) not in (0, 14):
        raise ValueError(f"clone_custom_slots must have 0 or 14 entries, got {len(raw_slots)}")
    clean_slots = tuple(max(0, min(255, x)) for x in raw_slots)

    clean_paint = (cfg.clone_custom_paint_hex or "").strip().lower()
    if clean_paint:
        raw_pb = bytes.fromhex(clean_paint)
        if len(raw_pb) != 80:
            raise ValueError(f"clone_custom_paint_hex must decode to 80 bytes, got {len(raw_pb)}")

    clean_ai_donor = max(0, int(cfg.clone_custom_ai_donor or 0))

    def _cf(v: float, lo: float, hi: float) -> float:
        return round(max(lo, min(hi, float(v))), 3)

    return ExperimentalConfig(
        enabled=bool(cfg.enabled),
        p1_damage_taken_mult=_cf(cfg.p1_damage_taken_mult, 0.10, 5.0),
        vs_damage_mult=_cf(cfg.vs_damage_mult, 0.10, 5.0),
        heat_buildup_mult=_cf(cfg.heat_buildup_mult, 0.0, 4.0),
        weapon_break_mode=wb,
        turn_speed_mult=_cf(cfg.turn_speed_mult, 0.50, 3.0),
        boost_speed_mult=_cf(cfg.boost_speed_mult, 0.50, 3.0),
        en_regen_mult=_cf(cfg.en_regen_mult, 0.25, 5.0),
        boost_drain_mult=_cf(cfg.boost_drain_mult, 0.0, 3.0),
        knockback_mult=_cf(cfg.knockback_mult, 0.0, 3.0),
        no_overweight_penalty=bool(cfg.no_overweight_penalty),
        sandbox_unlimited_build=bool(cfg.sandbox_unlimited_build),
        rapid_fire_weapons=bool(cfg.rapid_fire_weapons),
        cross_pool_ac_shuffle=bool(cfg.cross_pool_ac_shuffle),
        allow_illegal_starter=bool(cfg.allow_illegal_starter),
        gravity_mult=_cf(cfg.gravity_mult, 0.15, 3.0),
        jump_mult=_cf(cfg.jump_mult, 0.50, 3.0),
        blade_lunge_mult=_cf(cfg.blade_lunge_mult, 0.50, 4.0),
        oboost_speed_mult=_cf(cfg.oboost_speed_mult, 0.50, 3.5),
        flare_chaos_mult=_cf(cfg.flare_chaos_mult, 0.0, 5.0),
        ai_missile_avoid_mult=_cf(cfg.ai_missile_avoid_mult, 0.0, 5.0),
        ai_chaos_mode=ai_mode,
        clone_army_mode=clone_mode,
        clone_custom_slots=clean_slots,
        clone_custom_paint_hex=clean_paint,
        clone_custom_opi=custom_opi,
        clone_custom_ai_donor=clean_ai_donor,
        heaven_or_hell=bool(cfg.heaven_or_hell),
        mission_bonus_mult=_cf(cfg.mission_bonus_mult, 0.0, 5.0),
    )


def has_active_experimental_features(cfg: ExperimentalConfig) -> bool:
    """Return True strictly when Experimental Lab is armed AND at least one option is active."""
    if not cfg.enabled:
        return False
    return any([
        abs(cfg.p1_damage_taken_mult - 1.0) >= 1e-4,
        abs(cfg.vs_damage_mult - 1.0) >= 1e-4,
        abs(cfg.heat_buildup_mult - 1.0) >= 1e-4,
        cfg.weapon_break_mode != "vanilla",
        abs(cfg.turn_speed_mult - 1.0) >= 1e-4,
        abs(cfg.boost_speed_mult - 1.0) >= 1e-4,
        abs(cfg.en_regen_mult - 1.0) >= 1e-4,
        abs(cfg.boost_drain_mult - 1.0) >= 1e-4,
        abs(cfg.knockback_mult - 1.0) >= 1e-4,
        cfg.no_overweight_penalty,
        cfg.sandbox_unlimited_build,
        cfg.rapid_fire_weapons,
        cfg.cross_pool_ac_shuffle,
        cfg.allow_illegal_starter,
        abs(cfg.gravity_mult - 1.0) >= 1e-4,
        abs(cfg.jump_mult - 1.0) >= 1e-4,
        abs(cfg.blade_lunge_mult - 1.0) >= 1e-4,
        abs(cfg.oboost_speed_mult - 1.0) >= 1e-4,
        abs(cfg.flare_chaos_mult - 1.0) >= 1e-4,
        abs(cfg.ai_missile_avoid_mult - 1.0) >= 1e-4,
        cfg.ai_chaos_mode != "vanilla",
        cfg.clone_army_mode != "off",
        cfg.heaven_or_hell,
        abs(cfg.mission_bonus_mult - 1.0) >= 1e-4,
    ])


def _desired_elf_floats(cfg: ExperimentalConfig) -> Dict[int, float]:
    out: Dict[int, float] = {}
    if not cfg.enabled:
        return out

    if abs(cfg.p1_damage_taken_mult - 1.0) >= 1e-4:
        out[VA_P1_DAMAGERATE] = _ELF_FLOAT_DEFAULTS[VA_P1_DAMAGERATE] * cfg.p1_damage_taken_mult
    if abs(cfg.vs_damage_mult - 1.0) >= 1e-4:
        out[VA_VS_DAMAGERATE] = _ELF_FLOAT_DEFAULTS[VA_VS_DAMAGERATE] * cfg.vs_damage_mult
    if abs(cfg.heat_buildup_mult - 1.0) >= 1e-4:
        out[VA_P1_HEATRATE] = _ELF_FLOAT_DEFAULTS[VA_P1_HEATRATE] * cfg.heat_buildup_mult
        out[VA_VS_HEATRATE] = _ELF_FLOAT_DEFAULTS[VA_VS_HEATRATE] * cfg.heat_buildup_mult
    if cfg.weapon_break_mode != "vanilla":
        out[VA_WEPDST_CONS] = _WEAPON_BREAK_VALUES[cfg.weapon_break_mode]
    if abs(cfg.turn_speed_mult - 1.0) >= 1e-4:
        out[VA_TURN_STDSPD] = _ELF_FLOAT_DEFAULTS[VA_TURN_STDSPD] * cfg.turn_speed_mult
    if abs(cfg.boost_speed_mult - 1.0) >= 1e-4:
        for va in (VA_DASH_MAXSPD, VA_FLYMV_MAXSPD, VA_FLYUP_MAXSPD):
            out[va] = _ELF_FLOAT_DEFAULTS[va] * cfg.boost_speed_mult
    if abs(cfg.en_regen_mult - 1.0) >= 1e-4:
        out[VA_BOOST_ADD] = _ELF_FLOAT_DEFAULTS[VA_BOOST_ADD] * cfg.en_regen_mult
    if abs(cfg.boost_drain_mult - 1.0) >= 1e-4:
        out[VA_BOOST_SUB] = _ELF_FLOAT_DEFAULTS[VA_BOOST_SUB] * cfg.boost_drain_mult
    if abs(cfg.knockback_mult - 1.0) >= 1e-4:
        for va in (VA_DMGREACT2FRAME, VA_REACTSPDSTEP, VA_REACT_MAXXZSPD):
            out[va] = _ELF_FLOAT_DEFAULTS[va] * cfg.knockback_mult
    if cfg.no_overweight_penalty:
        out[VA_OW_MOVESPD_MIN] = 1.0
        out[VA_OW_OBOO_MIN] = 1.0
        out[VA_OW_GNDBLADE_MIN] = 1.0
    if abs(cfg.gravity_mult - 1.0) >= 1e-4:
        out[VA_GRAVITY] = _ELF_FLOAT_DEFAULTS[VA_GRAVITY] * cfg.gravity_mult
        out[VA_FALL_MAXSPD] = _ELF_FLOAT_DEFAULTS[VA_FALL_MAXSPD] * cfg.gravity_mult
    if abs(cfg.jump_mult - 1.0) >= 1e-4:
        out[VA_JUMPSPD] = _ELF_FLOAT_DEFAULTS[VA_JUMPSPD] * cfg.jump_mult
        out[VA_DASHJUMPSPD] = _ELF_FLOAT_DEFAULTS[VA_DASHJUMPSPD] * cfg.jump_mult
    if abs(cfg.blade_lunge_mult - 1.0) >= 1e-4:
        out[VA_BLADE_SPD0] = _ELF_FLOAT_DEFAULTS[VA_BLADE_SPD0] * cfg.blade_lunge_mult
        out[VA_BLADE_BRK] = max(0.03, _ELF_FLOAT_DEFAULTS[VA_BLADE_BRK] / cfg.blade_lunge_mult)
    if abs(cfg.oboost_speed_mult - 1.0) >= 1e-4:
        out[VA_OBOOST_SPD0] = _ELF_FLOAT_DEFAULTS[VA_OBOOST_SPD0] * cfg.oboost_speed_mult
        out[VA_OBOOST_ACC] = _ELF_FLOAT_DEFAULTS[VA_OBOOST_ACC] * cfg.oboost_speed_mult
        out[VA_OBOOST_MAXSCALE] = _ELF_FLOAT_DEFAULTS[VA_OBOOST_MAXSCALE] * cfg.oboost_speed_mult
    if abs(cfg.flare_chaos_mult - 1.0) >= 1e-4:
        out[VA_FLARE_DAMAGERATE] = _ELF_FLOAT_DEFAULTS[VA_FLARE_DAMAGERATE] * cfg.flare_chaos_mult
        out[VA_FLAREHEAT] = _ELF_FLOAT_DEFAULTS[VA_FLAREHEAT] * cfg.flare_chaos_mult
        out[VA_FLARETIME] = _ELF_FLOAT_DEFAULTS[VA_FLARETIME] * cfg.flare_chaos_mult
    if abs(cfg.ai_missile_avoid_mult - 1.0) >= 1e-4:
        out[VA_MIS_AVOID] = _ELF_FLOAT_DEFAULTS[VA_MIS_AVOID] * cfg.ai_missile_avoid_mult
    if cfg.heaven_or_hell:
        out[VA_P1_DAMAGERATE] = 80.0
        out[VA_VS_DAMAGERATE] = 80.0
    return out


def build_experimental_elf_patches(iso_path: str, cfg: ExperimentalConfig) -> Dict[int, bytes]:
    """Read & verify vanilla SLUS_206.44 float values and emit ELF patches."""
    desired = _desired_elf_floats(cfg)
    if not desired:
        return {}

    patches: Dict[int, bytes] = {}
    with SilentLineIso(iso_path) as iso:
        elf_base = iso.elf_entry.iso_offset
        for va, new_val in sorted(desired.items()):
            foff = va - ELF_VA_TO_FOFF_DELTA
            expected_old = _ELF_FLOAT_DEFAULTS[va]
            iso._fp.seek(elf_base + foff)
            raw_old = iso._fp.read(4)
            got_old = struct.unpack("<f", raw_old)[0]
            if abs(got_old - expected_old) > 1e-3:
                raise ValueError(
                    f"ELF float mismatch at VA 0x{va:06X}: expected {expected_old}, got {got_old}"
                )
            patches[foff] = struct.pack("<f", float(new_val))
    return patches


def apply_experimental_to_parts(
    parts: Dict[Tuple[int, int], Part],
    cfg: ExperimentalConfig,
) -> Dict[Tuple[int, int], Part]:
    """Apply opt-in experimental sandbox/rapid-fire tweaks onto playable parts."""
    if not cfg.enabled or (not cfg.sandbox_unlimited_build and not cfg.rapid_fire_weapons):
        return parts

    out: Dict[Tuple[int, int], Part] = {}
    for k, p in parts.items():
        upd: Dict[str, object] = {}
        if cfg.sandbox_unlimited_build:
            if p.weight > 1:
                upd["weight"] = 1
            if p.cat == 6 and p.en_output > 0:
                upd["en_output"] = 32000
        if cfg.rapid_fire_weapons and p.weapon_block_rel >= 0:
            if p.weapon_reload > 1:
                upd["weapon_reload"] = max(1, p.weapon_reload // 4)
            if p.weapon_mode2_reload > 1:
                upd["weapon_mode2_reload"] = max(1, p.weapon_mode2_reload // 4)
        out[k] = replace(p, **upd) if upd else p
    return out



def _scale_ai_distance_floats(buf: bytearray, fn) -> None:
    """Apply transform `fn(val, off) -> float` over AI engagement float slots 0x18..0x48."""
    for off in range(0x18, min(0x48, len(buf) - 3), 4):
        val = struct.unpack_from("<f", buf, off)[0]
        if not math.isfinite(val):
            continue
        new_val = fn(val, off)
        if new_val is not None:
            struct.pack_into("<f", buf, off, float(new_val))


def mutate_ai_block(
    raw: bytes,
    mode: str,
    rng: random.Random,
    donor_pool: Sequence[bytes] | None = None,
) -> bytes:
    """Return a mutated 5,120-byte opponent/standalone AI block according to `mode`."""
    if mode == "vanilla" or len(raw) < 0x80:
        return raw

    buf = bytearray(raw)
    if mode == "psycho_1f":
        for idx in (1, 2, 3, 5, 6, 7):
            buf[idx] = max(buf[idx], 92)
        struct.pack_into("<H", buf, 0x0A, 1)
        old_interval = struct.unpack_from("<H", buf, 0x0C)[0]
        struct.pack_into("<H", buf, 0x0C, min(old_interval, 300) if old_interval > 0 else 300)
        _scale_ai_distance_floats(buf, lambda v, _: v * 0.75 if 1.0 <= v <= 1000.0 else None)
    elif mode == "rushdown_blade":
        for idx in (1, 2, 3):
            buf[idx] = 96
        for idx in (5, 6, 7):
            buf[idx] = 88
        struct.pack_into("<H", buf, 0x0A, 2)
        struct.pack_into("<H", buf, 0x0C, 450)
        _scale_ai_distance_floats(
            buf,
            lambda v, off: min(v, 30.0) if 1.0 <= v <= 1000.0 else (20.0 if off < 0x24 and v == 0.0 else None),
        )
    elif mode == "coward_kite":
        for idx in (1, 3, 6):
            buf[idx] = min(buf[idx] or 40, 45)
        for idx in (2, 5, 7):
            buf[idx] = 95
        struct.pack_into("<H", buf, 0x0A, 45)
        struct.pack_into("<H", buf, 0x0C, 1200)
        _scale_ai_distance_floats(
            buf,
            lambda v, off: min(900.0, v * 2.2) if 1.0 <= v <= 1000.0 else (140.0 if off < 0x24 and v == 0.0 else None),
        )
    elif mode == "lobotomy_drunk":
        for idx in (1, 2, 3, 5, 6, 7):
            buf[idx] = rng.randint(0, 100)
        struct.pack_into("<H", buf, 0x0A, rng.choice((0, 1, 240, 600)))
        struct.pack_into("<H", buf, 0x0C, rng.randint(30, 2400))
        _scale_ai_distance_floats(
            buf,
            lambda v, off: rng.choice((5.0, 15.0, 45.0, 120.0, 250.0)) if off < 0x38 else None,
        )
    elif mode == "franken_ai":
        if donor_pool:
            choices = [d for d in donor_pool if len(d) == len(raw) and d != raw] or list(donor_pool)
            d_hdr = rng.choice(choices)
            d_s1 = rng.choice(choices)
            d_s2 = rng.choice(choices)
            d_s3 = rng.choice(choices)
            buf[0x00:0x80] = d_hdr[0x00:0x80]
            if len(buf) >= 0x600:
                buf[0x80:0x600] = d_s1[0x80:0x600]
            if len(buf) >= 0xC00:
                buf[0x600:0xC00] = d_s2[0x600:0xC00]
            if len(buf) > 0xC00:
                buf[0xC00:] = d_s3[0xC00:len(buf)]
    else:
        raise ValueError(f"Unknown ai_chaos_mode: {mode!r}")

    return bytes(buf)


def mutate_opponent_ai_blocks(
    blocks: Dict[int, bytes],
    standalone_blocks: Dict[int, bytes],
    cfg: ExperimentalConfig,
    seed: str,
) -> Tuple[Dict[int, bytes], Dict[int, bytes]]:
    """Mutate all opponent AC AI blocks and standalone AI BNDs (5500..5655) when active."""
    if not cfg.enabled or cfg.ai_chaos_mode == "vanilla":
        return dict(blocks), dict(standalone_blocks)

    rng = random.Random(f"ai:{seed}:{cfg.ai_chaos_mode}")
    donor_pool: List[bytes] = [b for _, b in sorted(blocks.items())] + [
        b for _, b in sorted(standalone_blocks.items())
    ]
    out_blocks = {
        bid: mutate_ai_block(raw, cfg.ai_chaos_mode, rng, donor_pool=donor_pool)
        for bid, raw in sorted(blocks.items())
    }
    out_standalone = {
        bid: mutate_ai_block(raw, cfg.ai_chaos_mode, rng, donor_pool=donor_pool)
        for bid, raw in sorted(standalone_blocks.items())
    }
    return out_blocks, out_standalone


def build_mission_bonus_patches(
    raw_bonus_bnds: Dict[int, bytes],
    cfg: ExperimentalConfig,
) -> Dict[int, bytes]:
    """Scale signed i32 bonus/penalty amounts in offsets 64..575 (stride 16) across BND 2200..2252.

    Offsets 576..1087 store 32-byte Shift-JIS label strings and are never modified.
    """
    if not cfg.enabled or abs(cfg.mission_bonus_mult - 1.0) < 1e-4:
        return {}

    patches: Dict[int, bytes] = {}
    for bid, raw in sorted(raw_bonus_bnds.items()):
        buf = bytearray(raw)
        changed = False
        for off in range(64, min(len(buf) - 3, 576), 16):
            val = struct.unpack_from("<i", buf, off)[0]
            if val != 0:
                new_val = max(-2_000_000_000, min(2_000_000_000, int(round(val * cfg.mission_bonus_mult))))
                if new_val != val:
                    struct.pack_into("<i", buf, off, new_val)
                    changed = True
        if changed:
            patches[bid] = bytes(buf)
    return patches
