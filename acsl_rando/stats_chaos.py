"""OTH stat, FCS, ballistics, physics, weapon musical chairs, and name-tag engine."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
import hashlib
import random
import struct
from typing import Dict, Iterator, List, Tuple

from .parts_db import (
    AMMO_MODES,
    BALLISTICS_MODES,
    BND_CATALOG_3026_ID,
    BND_CATALOG_ID,
    CHAOS_LEVELS,
    FCS_CHAOS_MODES,
    NAME_TAG_MODES,
    OP_SLOT_MODES,
    PHYSICS_MODES,
    WEAPON_SHUFFLE_MODES,
    GamePartsDatabase,
    Part,
)


_CHAOS_BOUNDS: Dict[str, Tuple[float, float]] = {
    "mild": (0.80, 1.25),
    "wild": (0.55, 1.75),
    "absurd": (0.35, 2.50),
}

_WPN_CHAOS_BOUNDS: Dict[str, Tuple[float, float]] = {
    "mild": (0.80, 1.25),
    "wild": (0.55, 1.80),
    "absurd": (0.30, 2.80),
}

_BALLISTICS_BOUNDS: Dict[str, Tuple[float, float]] = {
    "mild": (0.80, 1.30),
    "wild": (0.50, 2.00),
}

_MYSTERY_CALLSIGNS: Tuple[str, ...] = (
    "VIPER", "GHOST", "RAVEN", "NOVA", "SHADE", "TITAN", "DRIFT", "APEX",
    "SPECT", "KRAKN", "VORTX", "BLAZE", "FROST", "TALON", "ORION", "ZEPHR",
    "PHOEN", "LANCE", "ONYX", "COBALT", "CREST", "RAZOR", "OMEGA", "ALPHA",
    "PULSR", "VALKR", "SIGMA", "SCORP", "HYDRA", "SOLAR", "LUNAR", "VENOM",
)


@dataclass
class StatDeltaSummary:
    """Human-readable stat delta summary for one modified part."""

    name: str
    display_name: str
    cat_name: str
    donor_name: str = ""
    changes: List[str] = field(default_factory=list)


@dataclass
class StatChaosResult:
    """Output bundle from apply_stat_chaos; also unpacks as a 3-tuple for legacy callers."""

    effective_parts: Dict[Tuple[int, int], Part]
    stat_sub_patches: Dict[int, List[Tuple[int, bytes, bytes]]]
    highlights: List[str]
    weapon_shuffle_map: Dict[Tuple[int, int], str] = field(default_factory=dict)
    name_overrides: Dict[Tuple[int, int], str] = field(default_factory=dict)
    stat_deltas: Dict[Tuple[int, int], StatDeltaSummary] = field(default_factory=dict)

    def __iter__(self) -> Iterator[object]:
        yield self.effective_parts
        yield self.stat_sub_patches
        yield self.highlights


def _sub_rng(seed: str, salt: str) -> random.Random:
    digest = hashlib.sha256(f"{seed}::{salt}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def _clamp_int(val: float, lo: int, hi: int) -> int:
    return max(lo, min(hi, int(round(val))))


def _clamp_f32(val: float, lo: float, hi: float) -> float:
    return float(max(lo, min(hi, val)))


def _apply_weapon_musical_chairs(
    db: GamePartsDatabase,
    cur: Dict[Tuple[int, int], Part],
    seed: str,
    mode: str,
) -> Tuple[Dict[Tuple[int, int], str], List[Tuple[float, str]]]:
    """Permute weapon stat profiles across weapons while leaving visuals/icons untouched."""
    if mode == "off":
        return {}, []

    rng = _sub_rng(seed, "WPN_SHUFFLE")
    shuffle_map: Dict[Tuple[int, int], str] = {}
    highlights: List[Tuple[float, str]] = []

    single_keys = sorted(
        k
        for k, p in cur.items()
        if p.cat in (10, 11, 12)
        and p.weapon_block_rel >= 0
        and p.weapon_damage > 0
        and p.weapon_ammo > 0
        and not (p.cat == 12 and p.sub in (1, 30))
    )

    if mode == "within_cat":
        groups: List[List[Tuple[int, int]]] = [
            [k for k in single_keys if k[0] == cat] for cat in (10, 11, 12)
        ]
    else:
        groups = [single_keys]

    def _permute_single(keys: List[Tuple[int, int]]) -> None:
        if len(keys) < 2:
            return
        donors = list(keys)
        rng.shuffle(donors)
        snap = {k: cur[k] for k in keys}
        for dest_k, src_k in zip(keys, donors):
            if dest_k == src_k:
                continue
            src_p = snap[src_k]
            dst_p = snap[dest_k]
            cur[dest_k] = replace(
                dst_p,
                weapon_ammo=src_p.weapon_ammo,
                weapon_ammo_cost=src_p.weapon_ammo_cost,
                weapon_reload=src_p.weapon_reload,
                weapon_damage=src_p.weapon_damage,
                weapon_heat=src_p.weapon_heat,
                weapon_velocity=src_p.weapon_velocity if (dst_p.weapon_velocity > 0 and src_p.weapon_velocity > 0) else dst_p.weapon_velocity,
                weapon_range=src_p.weapon_range if (dst_p.weapon_range > 0 and src_p.weapon_range > 0) else dst_p.weapon_range,
            )
            shuffle_map[dest_k] = src_p.name
            ratio = abs(src_p.weapon_damage - dst_p.weapon_damage) / max(1, dst_p.weapon_damage)
            highlights.append((ratio + 0.5, f"{dst_p.name} <- {src_p.name} stats!"))

    for g in groups:
        _permute_single(g)

    # Also permute Weapon Arms (dual weapon block) strictly within cat==2
    warm_keys = sorted(
        k
        for k, p in cur.items()
        if p.cat == 2 and p.sub == 7 and p.weapon_block_rel >= 0 and p.weapon_damage > 0 and p.weapon_ammo > 0
    )
    if len(warm_keys) >= 2:
        donors = list(warm_keys)
        rng.shuffle(donors)
        snap = {k: cur[k] for k in warm_keys}
        for dest_k, src_k in zip(warm_keys, donors):
            if dest_k == src_k:
                continue
            src_p = snap[src_k]
            dst_p = snap[dest_k]
            updates = {
                "weapon_ammo": src_p.weapon_ammo,
                "weapon_ammo_cost": src_p.weapon_ammo_cost,
                "weapon_reload": src_p.weapon_reload,
                "weapon_damage": src_p.weapon_damage,
                "weapon_heat": src_p.weapon_heat,
            }
            if dst_p.weapon_velocity > 0 and src_p.weapon_velocity > 0:
                updates["weapon_velocity"] = src_p.weapon_velocity
            if dst_p.weapon_range > 0 and src_p.weapon_range > 0:
                updates["weapon_range"] = src_p.weapon_range
            if dst_p.weapon_block2_rel >= 0 and src_p.weapon_block2_rel >= 0 and src_p.weapon_mode2_damage > 0:
                updates["weapon_mode2_ammo"] = src_p.weapon_mode2_ammo
                updates["weapon_mode2_cost"] = src_p.weapon_mode2_cost
                updates["weapon_mode2_reload"] = src_p.weapon_mode2_reload
                updates["weapon_mode2_damage"] = src_p.weapon_mode2_damage
                updates["weapon_mode2_heat"] = src_p.weapon_mode2_heat
                if dst_p.weapon_mode2_velocity > 0 and src_p.weapon_mode2_velocity > 0:
                    updates["weapon_mode2_velocity"] = src_p.weapon_mode2_velocity
                if dst_p.weapon_mode2_range > 0 and src_p.weapon_mode2_range > 0:
                    updates["weapon_mode2_range"] = src_p.weapon_mode2_range
            cur[dest_k] = replace(dst_p, **updates)
            shuffle_map[dest_k] = src_p.name
            highlights.append((1.0, f"{dst_p.name} <- {src_p.name} stats!"))

    return shuffle_map, highlights


def _apply_fcs_and_ballistics_and_physics(
    db: GamePartsDatabase,
    cur: Dict[Tuple[int, int], Part],
    seed: str,
    fcs_chaos: str,
    ballistics_mode: str,
    physics_mode: str,
    scored_highlights: List[Tuple[float, str]],
) -> None:
    """Apply FCS chaos, ballistics chaos, and physics/combat-tempo presets to cur in-place."""
    if fcs_chaos != "off":
        fcs_rng = _sub_rng(seed, "FCS")
        for key in sorted(cur.keys()):
            p = cur[key]
            if p.cat != 5:
                continue
            if fcs_chaos == "god_fcs":
                nl = 12
                nsp = 1
                nw = 85
                nh = 70
                nrng = 1500.0
            else:
                flo, fhi = _CHAOS_BOUNDS["mild" if fcs_chaos == "mild" else "wild"]
                if fcs_chaos == "wild":
                    fhi = 1.85
                nl = _clamp_int(p.fcs_max_lock * fcs_rng.uniform(flo, fhi), 1, 12)
                nsp = _clamp_int(p.fcs_lock_speed * fcs_rng.uniform(flo, fhi), 1, 15)
                nw = _clamp_int(p.fcs_sight_w * fcs_rng.uniform(flo, fhi), 15, 90)
                nh = _clamp_int(p.fcs_sight_h * fcs_rng.uniform(flo, fhi), 15, 75)
                nrng = _clamp_f32(p.fcs_lock_range * fcs_rng.uniform(flo, fhi), 200.0, 1800.0)
            cur[key] = replace(
                p,
                fcs_max_lock=nl,
                fcs_lock_speed=nsp,
                fcs_sight_w=nw,
                fcs_sight_h=nh,
                fcs_lock_range=nrng,
            )
            scored_highlights.append(
                (abs(nl - p.fcs_max_lock) / max(1, p.fcs_max_lock) + 0.2,
                 f"{p.name} FCS: {nl} locks, {int(round(nrng))}m range")
            )

    if ballistics_mode != "off":
        b_rng = _sub_rng(seed, "BALLISTICS")
        for key in sorted(cur.keys()):
            p = cur[key]
            updates: Dict[str, object] = {}
            if p.cat == 12 and p.sub == 1 and p.blade_length > 0:
                if ballistics_mode == "hitscan":
                    updates["blade_length"] = _clamp_int(p.blade_length * 1.60, 18, 120)
                else:
                    blo, bhi = _BALLISTICS_BOUNDS[ballistics_mode]
                    updates["blade_length"] = _clamp_int(p.blade_length * b_rng.uniform(blo, bhi), 18, 120)
            if p.weapon_block_rel >= 0:
                if ballistics_mode == "hitscan":
                    if p.weapon_velocity > 0.0:
                        updates["weapon_velocity"] = _clamp_f32(p.weapon_velocity * 2.50, 0.3, 35.0)
                    if p.weapon_range > 0.0:
                        updates["weapon_range"] = _clamp_f32(p.weapon_range * 1.60, 80.0, 2500.0)
                else:
                    blo, bhi = _BALLISTICS_BOUNDS[ballistics_mode]
                    if p.weapon_velocity > 0.0:
                        updates["weapon_velocity"] = _clamp_f32(p.weapon_velocity * b_rng.uniform(blo, bhi), 0.3, 35.0)
                    if p.weapon_range > 0.0:
                        updates["weapon_range"] = _clamp_f32(p.weapon_range * b_rng.uniform(blo, bhi), 80.0, 2500.0)
            if p.weapon_block2_rel >= 0:
                if ballistics_mode == "hitscan":
                    if p.weapon_mode2_velocity > 0.0:
                        updates["weapon_mode2_velocity"] = _clamp_f32(p.weapon_mode2_velocity * 2.50, 0.3, 35.0)
                    if p.weapon_mode2_range > 0.0:
                        updates["weapon_mode2_range"] = _clamp_f32(p.weapon_mode2_range * 1.60, 80.0, 2500.0)
                else:
                    blo, bhi = _BALLISTICS_BOUNDS[ballistics_mode]
                    if p.weapon_mode2_velocity > 0.0:
                        updates["weapon_mode2_velocity"] = _clamp_f32(p.weapon_mode2_velocity * b_rng.uniform(blo, bhi), 0.3, 35.0)
                    if p.weapon_mode2_range > 0.0:
                        updates["weapon_mode2_range"] = _clamp_f32(p.weapon_mode2_range * b_rng.uniform(blo, bhi), 80.0, 2500.0)
            if updates:
                cur[key] = replace(p, **updates)

    if physics_mode != "vanilla":
        for key in sorted(cur.keys()):
            p = cur[key]
            orig = db.parts_by_key[key]
            updates = {}
            if physics_mode == "for_answer_turbo":
                if p.cat == 3:
                    updates["move_speed"] = _clamp_int(p.move_speed * 1.60, 150, 1200)
                    updates["max_leg_weight"] = _clamp_int(p.max_leg_weight * 1.15, 3600, 16000)
                elif p.cat == 4:
                    updates["boost_power"] = _clamp_int(p.boost_power * 1.50, 8000, 55000)
                    updates["boost_drain"] = _clamp_int(p.boost_drain * 0.60, 1000, 15000)
                elif p.cat == 1:
                    updates["ob_thrust"] = _clamp_int(p.ob_thrust * 1.50, 15000, 50000)
                    if orig.ob_en_drain > 0:
                        updates["ob_en_drain"] = _clamp_int(p.ob_en_drain * 0.65, 1500, 18000)
                elif p.cat == 6:
                    updates["en_output"] = _clamp_int(p.en_output * 1.25, 5500, 22000)
                    updates["max_charge"] = _clamp_int(p.max_charge * 1.30, 20000, 65000)
            elif physics_mode == "heavy_armor":
                if p.cat in (0, 1, 2, 3):
                    updates["ap"] = _clamp_int(p.ap * 2.00, 500, 15000)
                    updates["shell_def"] = _clamp_int(p.shell_def * 1.50, 80, 3500)
                    updates["en_def"] = _clamp_int(p.en_def * 1.50, 80, 3500)
                if p.cat == 3:
                    updates["move_speed"] = _clamp_int(p.move_speed * 0.78, 100, 950)
                if p.weapon_damage > 0:
                    updates["weapon_damage"] = _clamp_int(p.weapon_damage * 1.30, 20, 15000)
                if p.weapon_mode2_damage > 0:
                    updates["weapon_mode2_damage"] = _clamp_int(p.weapon_mode2_damage * 1.30, 20, 15000)
            elif physics_mode == "rocket_tag":
                if p.cat in (0, 1, 2, 3):
                    updates["ap"] = _clamp_int(p.ap * 0.50, 200, 9000)
                if p.weapon_damage > 0:
                    updates["weapon_damage"] = _clamp_int(p.weapon_damage * 1.80, 20, 15000)
                if p.weapon_mode2_damage > 0:
                    updates["weapon_mode2_damage"] = _clamp_int(p.weapon_mode2_damage * 1.80, 20, 15000)
            elif physics_mode == "low_en_drain":
                if p.cat <= 12 and p.cat != 6 and orig.en_drain > 0:
                    updates["en_drain"] = _clamp_int(p.en_drain * 0.50, 1, 5000)
                if p.cat == 4:
                    updates["boost_drain"] = _clamp_int(p.boost_drain * 0.50, 800, 15000)
                if p.cat == 1 and orig.ob_en_drain > 0:
                    updates["ob_en_drain"] = _clamp_int(p.ob_en_drain * 0.50, 1200, 18000)
                if p.cat == 6:
                    updates["en_output"] = _clamp_int(p.en_output * 1.40, 5500, 24000)
                    updates["max_charge"] = _clamp_int(p.max_charge * 1.40, 20000, 65000)
            if updates:
                cur[key] = replace(p, **updates)


def _score_part_delta(orig: Part, now: Part) -> Tuple[float, List[str]]:
    """Compute a normalized quality score (>0 = buffed, <0 = nerfed) and human diff strings."""
    ratios: List[float] = []
    changes: List[str] = []

    def check_u(label: str, o: float, n: float, higher_is_better: bool = True) -> None:
        if o <= 0 or abs(n - o) < 1e-4:
            return
        rel = (n - o) / o
        ratios.append(rel if higher_is_better else -rel)
        if isinstance(o, float) or isinstance(n, float):
            changes.append(f"{label}: {o:.1f}->{n:.1f}")
        else:
            changes.append(f"{label}: {o}->{n}")

    check_u("Wt", orig.weight, now.weight, higher_is_better=False)
    if orig.cat != 6:
        check_u("EN", orig.en_drain, now.en_drain, higher_is_better=False)
    if orig.cat in (0, 1, 2, 3):
        check_u("AP", orig.ap, now.ap)
        check_u("DefS", orig.shell_def, now.shell_def)
        check_u("DefE", orig.en_def, now.en_def)
        check_u("Cool", orig.part_cooling, now.part_cooling)
    if orig.cat == 1:
        check_u("MaxWt", orig.max_weight, now.max_weight)
        check_u("OpSl", orig.core_op_slots, now.core_op_slots)
        check_u("OBThr", orig.ob_thrust, now.ob_thrust)
        check_u("OBDrn", orig.ob_en_drain, now.ob_en_drain, higher_is_better=False)
    elif orig.cat == 3:
        check_u("Load", orig.max_leg_weight, now.max_leg_weight)
        check_u("Spd", orig.move_speed, now.move_speed)
    elif orig.cat == 4:
        check_u("Thrust", orig.boost_power, now.boost_power)
        check_u("BDrn", orig.boost_drain, now.boost_drain, higher_is_better=False)
    elif orig.cat == 5:
        check_u("Locks", orig.fcs_max_lock, now.fcs_max_lock)
        check_u("LkSpd", orig.fcs_lock_speed, now.fcs_lock_speed, higher_is_better=False)
        check_u("SightW", orig.fcs_sight_w, now.fcs_sight_w)
        check_u("SightH", orig.fcs_sight_h, now.fcs_sight_h)
        check_u("Range", orig.fcs_lock_range, now.fcs_lock_range)
    elif orig.cat == 6:
        check_u("Out", orig.en_output, now.en_output)
        check_u("Cap", orig.max_charge, now.max_charge)
    elif orig.cat == 7:
        check_u("Cool", orig.cooling, now.cooling)
        check_u("FCool", orig.forced_cooling, now.forced_cooling)
    elif orig.cat == 13:
        check_u("SlCost", orig.op_slot_cost, now.op_slot_cost, higher_is_better=False)

    if orig.cat == 12 and orig.sub == 1:
        check_u("Dmg", orig.weapon_damage, now.weapon_damage)
        check_u("BDrn", orig.blade_en_drain, now.blade_en_drain, higher_is_better=False)
        check_u("Len", orig.blade_length, now.blade_length)
    elif orig.weapon_block_rel >= 0:
        check_u("Dmg", orig.weapon_damage, now.weapon_damage)
        check_u("Ammo", orig.weapon_ammo, now.weapon_ammo)
        check_u("Rld", orig.weapon_reload, now.weapon_reload, higher_is_better=False)
        check_u("Heat", orig.weapon_heat, now.weapon_heat, higher_is_better=False)
        check_u("Vel", orig.weapon_velocity, now.weapon_velocity)
        check_u("Rng", orig.weapon_range, now.weapon_range)

    mean_score = (sum(ratios) / len(ratios)) if ratios else 0.0
    return mean_score, changes


def _compute_name_overrides(
    db: GamePartsDatabase,
    cur: Dict[Tuple[int, int], Part],
    seed: str,
    name_tag_mode: str,
) -> Dict[Tuple[int, int], str]:
    """Generate <= 13-char ASCII in-game names for stat_grades or mystery mode."""
    if name_tag_mode == "off":
        return {}

    overrides: Dict[Tuple[int, int], str] = {}
    if name_tag_mode == "stat_grades":
        for key, now in cur.items():
            orig = db.parts_by_key[key]
            score, _ = _score_part_delta(orig, now)
            if score >= 0.25:
                suffix = "++"
            elif score >= 0.10:
                suffix = "+"
            elif score <= -0.25:
                suffix = "--"
            elif score <= -0.10:
                suffix = "-"
            else:
                continue
            max_stem = 13 - len(suffix)
            stem = orig.name[:max_stem].rstrip()
            if len(stem) < 3:
                stem = orig.name[:max(3, max_stem)]
            overrides[key] = f"{stem}{suffix}"[:13]
        return overrides

    # mystery mode: deterministic procedural codenames (e.g. X001-VIPER)
    m_rng = _sub_rng(seed, "MYSTERY_NAMES")
    keys = sorted(cur.keys())
    nums = list(range(1, len(keys) + 1))
    m_rng.shuffle(nums)
    for idx, key in enumerate(keys):
        tag_word = _MYSTERY_CALLSIGNS[(idx + nums[idx]) % len(_MYSTERY_CALLSIGNS)]
        codename = f"X{nums[idx]:03d}-{tag_word}"[:13]
        overrides[key] = codename
    return overrides


def materialize_part_patches(
    db: GamePartsDatabase,
    cur: Dict[Tuple[int, int], Part],
    name_overrides: Dict[Tuple[int, int], str] | None = None,
) -> Tuple[Dict[int, List[Tuple[int, bytes, bytes]]], Dict[Tuple[int, int], StatDeltaSummary], Dict[Tuple[int, int], str]]:
    """Materialize verified non-overlapping OTH, combat weapon BND, and catalog patches against vanilla."""
    patch_map: Dict[Tuple[int, int], Tuple[bytes, bytes]] = {}
    stat_deltas: Dict[Tuple[int, int], StatDeltaSummary] = {}
    eff_names: Dict[Tuple[int, int], str] = dict(name_overrides or {})

    def add_u16(bnd_id: int, rel_off: int, orig_v: int, new_v: int) -> None:
        if bnd_id >= 0 and rel_off >= 0 and new_v != orig_v:
            patch_map[(bnd_id, rel_off)] = (struct.pack("<H", orig_v), struct.pack("<H", new_v))

    def add_u8(bnd_id: int, rel_off: int, orig_v: int, new_v: int) -> None:
        if bnd_id >= 0 and rel_off >= 0 and new_v != orig_v:
            patch_map[(bnd_id, rel_off)] = (struct.pack("<B", orig_v), struct.pack("<B", new_v))

    def add_f32(bnd_id: int, rel_off: int, orig_v: float, new_v: float, check_v: float | None = None) -> None:
        ref = orig_v if check_v is None else check_v
        if bnd_id >= 0 and rel_off >= 0 and abs(new_v - ref) >= 1e-4:
            old_b = struct.pack("<f", orig_v)
            new_b = struct.pack("<f", new_v)
            if old_b != new_b:
                patch_map[(bnd_id, rel_off)] = (old_b, new_b)

    for key in sorted(cur.keys()):
        orig = db.parts_by_key[key]
        now = cur[key]
        base = orig.oth_base_off

        add_u16(orig.bnd_id, base + 0xBC, orig.weight, now.weight)
        add_u16(orig.bnd_id, base + 0xBE, orig.en_drain, now.en_drain)

        if orig.cat in (0, 1, 2, 3):
            add_u16(orig.bnd_id, base + 0x100, orig.ap, now.ap)
            add_u16(orig.bnd_id, base + 0x102, orig.shell_def, now.shell_def)
            add_u16(orig.bnd_id, base + 0x104, orig.en_def, now.en_def)
            add_u16(orig.bnd_id, base + 0x106, orig.part_cooling, now.part_cooling)
        if orig.cat == 1:
            add_u16(orig.bnd_id, base + 0x108, orig.max_weight, now.max_weight)
            add_u8(orig.bnd_id, base + 0x10C, orig.core_op_slots, now.core_op_slots)
            add_u16(orig.bnd_id, base + 0x110, orig.ob_thrust, now.ob_thrust)
            if orig.ob_en_drain > 0:
                add_u16(orig.bnd_id, base + 0x112, orig.ob_en_drain, now.ob_en_drain)
        elif orig.cat == 3:
            add_u16(orig.bnd_id, base + 0x10A, orig.max_leg_weight, now.max_leg_weight)
            add_u16(orig.bnd_id, base + 0x10C, orig.move_speed, now.move_speed)
        elif orig.cat == 4:
            add_u16(orig.bnd_id, base + 0x100, orig.boost_power, now.boost_power)
            add_u16(orig.bnd_id, base + 0x102, orig.boost_drain, now.boost_drain)
        elif orig.cat == 5:
            add_u8(orig.bnd_id, base + 0x102, orig.fcs_max_lock, now.fcs_max_lock)
            add_u16(orig.bnd_id, base + 0x104, orig.fcs_lock_speed, now.fcs_lock_speed)
            add_u16(orig.bnd_id, base + 0x10C, orig.fcs_sight_w, now.fcs_sight_w)
            add_u16(orig.bnd_id, base + 0x10E, orig.fcs_sight_h, now.fcs_sight_h)
            add_f32(orig.bnd_id, base + 0x110, orig.fcs_lock_range, now.fcs_lock_range)
        elif orig.cat == 6:
            add_u16(orig.bnd_id, base + 0x100, orig.en_output, now.en_output)
            add_u16(orig.bnd_id, base + 0x102, orig.max_charge, now.max_charge)
        elif orig.cat == 7:
            add_u16(orig.bnd_id, base + 0x100, orig.cooling, now.cooling)
            add_u16(orig.bnd_id, base + 0x102, orig.forced_cooling, now.forced_cooling)
        elif orig.cat == 13:
            add_u16(orig.bnd_id, base + 0x100, orig.op_slot_cost, now.op_slot_cost)

        if orig.cat == 12 and orig.sub == 1:
            add_u16(orig.bnd_id, base + 0x106, orig.blade_en_drain, now.blade_en_drain)
            add_u16(orig.bnd_id, base + 0x10A, orig.blade_length, now.blade_length)
            add_u16(orig.bnd_id, base + 0x10E, orig.weapon_damage, now.weapon_damage)
        else:
            if orig.weapon_block_rel >= 0:
                wb = base + orig.weapon_block_rel
                add_u16(orig.bnd_id, wb + 0x04, orig.weapon_ammo, now.weapon_ammo)
                add_u16(orig.bnd_id, wb + 0x06, orig.weapon_ammo_cost, now.weapon_ammo_cost)
                add_u8(orig.bnd_id, wb + 0x10, orig.weapon_reload, now.weapon_reload)
                add_u16(orig.bnd_id, wb + 0x1A, orig.weapon_damage, now.weapon_damage)
                add_u16(orig.bnd_id, wb + 0x1C, orig.weapon_heat, now.weapon_heat)
                add_f32(orig.bnd_id, wb + 0x34, orig.weapon_velocity, now.weapon_velocity)
                add_f32(orig.bnd_id, wb + 0x38, orig.weapon_range, now.weapon_range)
                if orig.combat_bnd_id >= 0 and orig.combat_wb_off >= 0:
                    cwb = orig.combat_wb_off
                    add_u16(orig.combat_bnd_id, cwb + 0x04, orig.weapon_ammo, now.weapon_ammo)
                    add_u16(orig.combat_bnd_id, cwb + 0x06, orig.weapon_ammo_cost, now.weapon_ammo_cost)
                    add_u8(orig.combat_bnd_id, cwb + 0x10, orig.weapon_reload, now.weapon_reload)
                    add_u16(orig.combat_bnd_id, cwb + 0x1A, orig.weapon_damage, now.weapon_damage)
                    add_u16(orig.combat_bnd_id, cwb + 0x1C, orig.weapon_heat, now.weapon_heat)
                    add_f32(orig.combat_bnd_id, cwb + 0x34, orig.weapon_velocity, now.weapon_velocity)
                    add_f32(
                        orig.combat_bnd_id,
                        cwb + 0x38,
                        orig.combat_orig_range,
                        now.weapon_range,
                        check_v=orig.weapon_range,
                    )
            if orig.weapon_block2_rel >= 0:
                wb2 = base + orig.weapon_block2_rel
                add_u16(orig.bnd_id, wb2 + 0x04, orig.weapon_mode2_ammo, now.weapon_mode2_ammo)
                add_u16(orig.bnd_id, wb2 + 0x06, orig.weapon_mode2_cost, now.weapon_mode2_cost)
                add_u8(orig.bnd_id, wb2 + 0x10, orig.weapon_mode2_reload, now.weapon_mode2_reload)
                add_u16(orig.bnd_id, wb2 + 0x1A, orig.weapon_mode2_damage, now.weapon_mode2_damage)
                add_u16(orig.bnd_id, wb2 + 0x1C, orig.weapon_mode2_heat, now.weapon_mode2_heat)
                add_f32(orig.bnd_id, wb2 + 0x34, orig.weapon_mode2_velocity, now.weapon_mode2_velocity)
                add_f32(orig.bnd_id, wb2 + 0x38, orig.weapon_mode2_range, now.weapon_mode2_range)
                if orig.combat_bnd_id >= 0 and orig.combat_wb2_off >= 0:
                    cwb2 = orig.combat_wb2_off
                    add_u16(orig.combat_bnd_id, cwb2 + 0x04, orig.weapon_mode2_ammo, now.weapon_mode2_ammo)
                    add_u16(orig.combat_bnd_id, cwb2 + 0x06, orig.weapon_mode2_cost, now.weapon_mode2_cost)
                    add_u8(orig.combat_bnd_id, cwb2 + 0x10, orig.weapon_mode2_reload, now.weapon_mode2_reload)
                    add_u16(orig.combat_bnd_id, cwb2 + 0x1A, orig.weapon_mode2_damage, now.weapon_mode2_damage)
                    add_u16(orig.combat_bnd_id, cwb2 + 0x1C, orig.weapon_mode2_heat, now.weapon_mode2_heat)
                    add_f32(orig.combat_bnd_id, cwb2 + 0x34, orig.weapon_mode2_velocity, now.weapon_mode2_velocity)
                    add_f32(
                        orig.combat_bnd_id,
                        cwb2 + 0x38,
                        orig.combat_orig_mode2_range,
                        now.weapon_mode2_range,
                        check_v=orig.weapon_mode2_range,
                    )

        if key not in eff_names and now.name != orig.name:
            eff_names[key] = now.name

        if key in eff_names:
            tag_name = eff_names[key][:13]
            eff_names[key] = tag_name
            cat_bytes = tag_name[:13].encode("ascii", errors="replace").ljust(13, b" ") + b"\x00"
            oth_bytes = tag_name[:18].encode("ascii", errors="replace").ljust(18, b" ")
            if orig.cat3000_name_off >= 0:
                exp3000 = bytes(db.raw_catalog_3000[orig.cat3000_name_off: orig.cat3000_name_off + 14])
                if exp3000 != cat_bytes:
                    patch_map[(BND_CATALOG_ID, orig.cat3000_name_off)] = (exp3000, cat_bytes)
            if orig.cat3026_name_off >= 0:
                exp3026 = bytes(db.raw_catalog_3026[orig.cat3026_name_off: orig.cat3026_name_off + 14])
                if exp3026 != cat_bytes:
                    patch_map[(BND_CATALOG_3026_ID, orig.cat3026_name_off)] = (exp3026, cat_bytes)
            if len(orig.oth_raw_name) == 18 and orig.oth_raw_name != oth_bytes:
                patch_map[(orig.bnd_id, base)] = (orig.oth_raw_name, oth_bytes)

        _, chg_list = _score_part_delta(orig, now)
        disp = eff_names.get(key, orig.name)
        if chg_list or disp != orig.name:
            stat_deltas[key] = StatDeltaSummary(
                name=orig.name,
                display_name=disp,
                cat_name=orig.cat_name,
                donor_name="",
                changes=chg_list,
            )

    grouped: Dict[int, List[Tuple[int, bytes, bytes]]] = {}
    for (bnd_id, rel_off), (old_b, new_b) in sorted(patch_map.items()):
        grouped.setdefault(bnd_id, []).append((rel_off, old_b, new_b))

    for bnd_id, plist in grouped.items():
        plist_sorted = sorted(plist, key=lambda x: x[0])
        prev_end = -1
        for rel_off, old_b, _ in plist_sorted:
            if rel_off < prev_end:
                raise ValueError(f"Overlapping sub-patch detected in BND {bnd_id} at 0x{rel_off:X}")
            prev_end = rel_off + len(old_b)

    return grouped, stat_deltas, eff_names


def apply_stat_chaos(
    db: GamePartsDatabase,
    seed: str,
    frame_chaos: str = "off",
    weapon_chaos: str = "off",
    ammo_mode: str = "vanilla",
    op_slot_mode: str = "vanilla",
    fcs_chaos: str = "off",
    weapon_stat_shuffle: str = "off",
    ballistics_mode: str = "off",
    physics_mode: str = "vanilla",
    name_tag_mode: str = "off",
) -> StatChaosResult:
    """Compute modified Part dataclasses and verified non-overlapping OTH & catalog patches."""
    fc = (frame_chaos or "off").strip().lower()
    wc = (weapon_chaos or "off").strip().lower()
    am = (ammo_mode or "vanilla").strip().lower()
    om = (op_slot_mode or "vanilla").strip().lower()
    fcs_m = (fcs_chaos or "off").strip().lower()
    ws_m = (weapon_stat_shuffle or "off").strip().lower()
    bal_m = (ballistics_mode or "off").strip().lower()
    phy_m = (physics_mode or "vanilla").strip().lower()
    nt_m = (name_tag_mode or "off").strip().lower()

    for val, valid, lbl in (
        (fc, CHAOS_LEVELS, "frame_chaos"),
        (wc, CHAOS_LEVELS, "weapon_chaos"),
        (am, AMMO_MODES, "ammo_mode"),
        (om, OP_SLOT_MODES, "op_slot_mode"),
        (fcs_m, FCS_CHAOS_MODES, "fcs_chaos"),
        (ws_m, WEAPON_SHUFFLE_MODES, "weapon_stat_shuffle"),
        (bal_m, BALLISTICS_MODES, "ballistics_mode"),
        (phy_m, PHYSICS_MODES, "physics_mode"),
        (nt_m, NAME_TAG_MODES, "name_tag_mode"),
    ):
        if val not in valid:
            raise ValueError(f"Unknown {lbl}: {val!r}")

    cur: Dict[Tuple[int, int], Part] = dict(db.parts_by_key)
    all_off = (
        fc == "off"
        and wc == "off"
        and am == "vanilla"
        and om == "vanilla"
        and fcs_m == "off"
        and ws_m == "off"
        and bal_m == "off"
        and phy_m == "vanilla"
        and nt_m == "off"
    )
    if all_off:
        return StatChaosResult(effective_parts=cur, stat_sub_patches={}, highlights=[])

    scored_highlights: List[Tuple[float, str]] = []

    # Pass A: Weapon Musical Chairs (before multipliers so chaos/physics compose cleanly)
    weapon_shuffle_map, shuf_hl = _apply_weapon_musical_chairs(db, cur, seed, ws_m)
    scored_highlights.extend(shuf_hl)

    # Pass B: Base Wild Edition stat/weapon/ammo/op_slot chaos (preserves Wild RNG stream)
    rng = _sub_rng(seed, "STATS")
    ultra_rng = _sub_rng(seed, "ULTRA_STATS")

    for key in sorted(cur.keys()):
        p = cur[key]
        updates: Dict[str, object] = {}

        if fc != "off":
            lo, hi = _CHAOS_BOUNDS[fc]
            if p.cat <= 12:
                updates["weight"] = _clamp_int(p.weight * rng.uniform(lo, hi), 10, 6500)
                if p.en_drain > 0 and p.cat != 6:
                    updates["en_drain"] = _clamp_int(p.en_drain * rng.uniform(lo, hi), 1, 5000)

            if p.cat in (0, 1, 2, 3):
                new_ap = _clamp_int(p.ap * rng.uniform(lo, hi), 300, 9000)
                updates["ap"] = new_ap
                updates["shell_def"] = _clamp_int(p.shell_def * rng.uniform(lo, hi), 50, 2500)
                updates["en_def"] = _clamp_int(p.en_def * rng.uniform(lo, hi), 50, 2500)
                updates["part_cooling"] = _clamp_int(p.part_cooling * rng.uniform(lo, hi), 50, 2500)
                if abs(new_ap - p.ap) > 0:
                    scored_highlights.append(
                        (abs(new_ap - p.ap) / max(1, p.ap), f"{p.name} AP: {p.ap} -> {new_ap}")
                    )

            if p.cat == 1:
                updates["max_weight"] = _clamp_int(p.max_weight * rng.uniform(lo, hi), 2500, 9000)
                updates["ob_thrust"] = _clamp_int(p.ob_thrust * ultra_rng.uniform(lo, hi), 12000, 42000)
                if p.ob_en_drain > 0:
                    updates["ob_en_drain"] = _clamp_int(p.ob_en_drain * ultra_rng.uniform(lo, hi), 2000, 18000)
            elif p.cat == 3:
                updates["max_leg_weight"] = _clamp_int(p.max_leg_weight * rng.uniform(lo, hi), 3600, 15000)
                updates["move_speed"] = _clamp_int(p.move_speed * rng.uniform(lo, hi), 120, 950)
            elif p.cat == 4:
                new_bp = _clamp_int(p.boost_power * rng.uniform(lo, hi), 6000, 45000)
                updates["boost_power"] = new_bp
                updates["boost_drain"] = _clamp_int(p.boost_drain * rng.uniform(lo, hi), 1500, 15000)
                scored_highlights.append(
                    (abs(new_bp - p.boost_power) / max(1, p.boost_power), f"{p.name} Thrust: {p.boost_power} -> {new_bp}")
                )
            elif p.cat == 6:
                new_out = _clamp_int(p.en_output * rng.uniform(lo, hi), 5200, 18000)
                updates["en_output"] = new_out
                updates["max_charge"] = _clamp_int(p.max_charge * rng.uniform(lo, hi), 18000, 65000)
                scored_highlights.append(
                    (abs(new_out - p.en_output) / max(1, p.en_output), f"{p.name} EN Out: {p.en_output} -> {new_out}")
                )
            elif p.cat == 7:
                updates["cooling"] = _clamp_int(p.cooling * rng.uniform(lo, hi), 3000, 25000)
                updates["forced_cooling"] = _clamp_int(p.forced_cooling * rng.uniform(lo, hi), 3000, 25000)

        if wc != "off":
            wlo, whi = _WPN_CHAOS_BOUNDS[wc]
            if p.cat == 12 and p.sub == 1:
                updates["blade_en_drain"] = _clamp_int(p.blade_en_drain * rng.uniform(wlo, whi), 300, 8000)
                new_dmg = _clamp_int(p.weapon_damage * rng.uniform(wlo, whi), 150, 8000)
                updates["weapon_damage"] = new_dmg
                if p.blade_length > 0:
                    updates["blade_length"] = _clamp_int(p.blade_length * ultra_rng.uniform(wlo, whi), 18, 110)
                scored_highlights.append(
                    (abs(new_dmg - p.weapon_damage) / max(1, p.weapon_damage), f"{p.name} Blade Dmg: {p.weapon_damage} -> {new_dmg}")
                )
            elif p.weapon_block_rel >= 0:
                if p.weapon_damage > 0:
                    new_dmg = _clamp_int(p.weapon_damage * rng.uniform(wlo, whi), 20, 12000)
                    updates["weapon_damage"] = new_dmg
                    scored_highlights.append(
                        (abs(new_dmg - p.weapon_damage) / max(1, p.weapon_damage), f"{p.name} Dmg: {p.weapon_damage} -> {new_dmg}")
                    )
                if p.weapon_heat > 0:
                    updates["weapon_heat"] = _clamp_int(p.weapon_heat * rng.uniform(wlo, whi), 1, 5000)
                if p.weapon_reload > 0:
                    updates["weapon_reload"] = _clamp_int(p.weapon_reload * rng.uniform(wlo, whi), 2, 250)
                if p.weapon_ammo_cost > 0:
                    updates["weapon_ammo_cost"] = _clamp_int(p.weapon_ammo_cost * rng.uniform(wlo, whi), 5, 12000)

            if p.weapon_block2_rel >= 0:
                if p.weapon_mode2_damage > 0:
                    updates["weapon_mode2_damage"] = _clamp_int(p.weapon_mode2_damage * rng.uniform(wlo, whi), 20, 12000)
                if p.weapon_mode2_heat > 0:
                    updates["weapon_mode2_heat"] = _clamp_int(p.weapon_mode2_heat * rng.uniform(wlo, whi), 1, 5000)
                if p.weapon_mode2_reload > 0:
                    updates["weapon_mode2_reload"] = _clamp_int(p.weapon_mode2_reload * rng.uniform(wlo, whi), 2, 250)
                if p.weapon_mode2_cost > 0:
                    updates["weapon_mode2_cost"] = _clamp_int(p.weapon_mode2_cost * rng.uniform(wlo, whi), 5, 12000)

        if am != "vanilla" and not (p.cat == 12 and p.sub == 30):
            if p.weapon_block_rel >= 0 and p.weapon_ammo > 0:
                if am == "scarcity":
                    new_ammo = _clamp_int(p.weapon_ammo * 0.50, 2, 9999)
                elif am == "double":
                    new_ammo = _clamp_int(p.weapon_ammo * 2.0, 2, 6000)
                elif am == "triple":
                    new_ammo = _clamp_int(p.weapon_ammo * 3.0, 2, 9999)
                else:
                    new_ammo = _clamp_int(p.weapon_ammo * rng.uniform(0.35, 3.00), 2, 9999)
                updates["weapon_ammo"] = new_ammo
                scored_highlights.append(
                    (abs(new_ammo - p.weapon_ammo) / max(1, p.weapon_ammo), f"{p.name} Ammo: {p.weapon_ammo} -> {new_ammo}")
                )
            if p.weapon_block2_rel >= 0 and p.weapon_mode2_ammo > 0:
                if am == "scarcity":
                    na2 = _clamp_int(p.weapon_mode2_ammo * 0.50, 2, 9999)
                elif am == "double":
                    na2 = _clamp_int(p.weapon_mode2_ammo * 2.0, 2, 6000)
                elif am == "triple":
                    na2 = _clamp_int(p.weapon_mode2_ammo * 3.0, 2, 9999)
                else:
                    na2 = _clamp_int(p.weapon_mode2_ammo * rng.uniform(0.35, 3.00), 2, 9999)
                updates["weapon_mode2_ammo"] = na2

        if om != "vanilla":
            if p.cat == 1:
                updates["core_op_slots"] = 20 if om == "cheap" else rng.randint(6, 20)
            elif p.cat == 13:
                if om == "cheap":
                    updates["op_slot_cost"] = 1
                else:
                    updates["op_slot_cost"] = 1 if p.name == "OP-INTENSIFY" else rng.randint(1, 5)

        if updates:
            cur[key] = replace(p, **updates)

    # Pass C/D/E: FCS Chaos, Ballistics Chaos, Physics Presets
    _apply_fcs_and_ballistics_and_physics(db, cur, seed, fcs_m, bal_m, phy_m, scored_highlights)

    # Pass F: In-game Name Tags (computed from final stats vs vanilla)
    name_overrides = _compute_name_overrides(db, cur, seed, nt_m)

    # Materialize diff patches strictly against original vanilla bytes (OTH + combat weapon BNDs + catalogs)
    grouped, stat_deltas, eff_names = materialize_part_patches(db, cur, name_overrides=name_overrides)
    for k, donor in weapon_shuffle_map.items():
        if k in stat_deltas:
            stat_deltas[k].donor_name = donor
        else:
            orig = db.parts_by_key[k]
            stat_deltas[k] = StatDeltaSummary(
                name=orig.name,
                display_name=eff_names.get(k, orig.name),
                cat_name=orig.cat_name,
                donor_name=donor,
                changes=[],
            )

    scored_highlights.sort(key=lambda item: -item[0])
    top_highlights: List[str] = []
    seen_txt = set()
    for _, line in scored_highlights:
        if line not in seen_txt:
            top_highlights.append(line)
            seen_txt.add(line)
        if len(top_highlights) >= 16:
            break

    return StatChaosResult(
        effective_parts=cur,
        stat_sub_patches=grouped,
        highlights=top_highlights,
        weapon_shuffle_map=weapon_shuffle_map,
        name_overrides=eff_names,
        stat_deltas=stat_deltas,
    )
