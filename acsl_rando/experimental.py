"""Opt-in Experimental Lab: verified SLUS_206.44 combat/physics engine floats & sandbox cheats."""

from __future__ import annotations

from dataclasses import dataclass, replace
import struct
from typing import Dict, Tuple

from .iso_bnd import ELF_VA_TO_FOFF_DELTA, SilentLineIso
from .parts_db import Part


WEAPON_BREAK_MODES: Tuple[str, ...] = ("vanilla", "disabled", "fragile_2x", "glass_5x")

# Verified live SLUS_206.44 tuning struct VAs (confirmed via .text LWC1 disassembly)
VA_TURN_STDSPD = 0x569A34
VA_BOOST_ADD = 0x569A50
VA_BOOST_SUB = 0x569A54
VA_FLYMV_MAXSPD = 0x569A7C
VA_FLYUP_MAXSPD = 0x569A84
VA_DASH_MAXSPD = 0x569A8C
VA_P1_DAMAGERATE = 0x569BC8
VA_VS_DAMAGERATE = 0x569BCC
VA_P1_HEATRATE = 0x569BD0
VA_VS_HEATRATE = 0x569BD4
VA_DMGREACT2FRAME = 0x569BDC
VA_REACTSPDSTEP = 0x569BE0
VA_REACT_MAXXZSPD = 0x569BE4
VA_OW_MOVESPD_MIN = 0x569C80
VA_OW_OBOO_MIN = 0x569C84
VA_WEPDST_CONS = 0x569C98

_ELF_FLOAT_DEFAULTS: Dict[int, float] = {
    VA_TURN_STDSPD: 0.0155,
    VA_BOOST_ADD: 0.018,
    VA_BOOST_SUB: 0.028,
    VA_FLYMV_MAXSPD: 1.04,
    VA_FLYUP_MAXSPD: 0.9,
    VA_DASH_MAXSPD: 1.34,
    VA_P1_DAMAGERATE: 2.0,
    VA_VS_DAMAGERATE: 3.6,
    VA_P1_HEATRATE: 1.0,
    VA_VS_HEATRATE: 2.6,
    VA_DMGREACT2FRAME: 0.64,
    VA_REACTSPDSTEP: 11.875,
    VA_REACT_MAXXZSPD: 2.0,
    VA_OW_MOVESPD_MIN: 0.5,
    VA_OW_OBOO_MIN: 0.5,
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


def validate_experimental_config(cfg: ExperimentalConfig) -> ExperimentalConfig:
    """Clamp numeric sliders and validate enum options on ExperimentalConfig."""
    wb = (cfg.weapon_break_mode or "vanilla").strip().lower()
    if wb not in WEAPON_BREAK_MODES:
        raise ValueError(f"Unknown weapon_break_mode: {cfg.weapon_break_mode!r}")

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
