"""Non-AC Enemy Editor engine for Silent Line (BND 10 sub[0] params & sub[1] weapons)."""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import math
import random
import struct
from typing import Any, Dict, List, Optional, Tuple

from .iso_bnd import SilentLineIso


BND_ENEMY_PARAM_ID = 10
ENEMY_SUB0_OFF = 0x150
ENEMY_SUB0_SIZE = 0x10000
ENEMY_SUB1_OFF = 0x10150
ENEMY_SUB1_SIZE = 0x8000
ENEMY_SUB9_OFF = 0x397B0
ENEMY_SUB9_SIZE = 0x1000

ENEMY_COUNT = 128
ENEMY_REC_SIZE = 512
ENEMY_WPN_BANK_SIZE = 256
ENEMY_WPN_SLOT_SIZE = 128

STAGE_BND_START = 4001
STAGE_BND_END = 4040
STAGE_SPAWN_OFF = 0x40290
STAGE_SPAWN_SLOTS = 256
STAGE_SPAWN_REC_SIZE = 128

BIG_WHITE_ENEMY_IDX = 46

# Exact verified byte offsets inside each 512-byte BND 10 sub[0] enemy record
_OFF_BEH = 0x00
_OFF_FLAGS = 0x02
_OFF_AP = 0x04
_OFF_HITBOX_R = 0x08
_OFF_HITBOX_H = 0x0C
_OFF_SPECIAL_DEF = 0x12
_OFF_WPN_BANK = 0x2B
_OFF_SHELL_DEF = 0x42
_OFF_EN_DEF = 0x43
_OFF_TURN_SPD = 0x4C
_OFF_FWD_ACCEL = 0x50
_OFF_MAX_FWD_SPD = 0x54
_OFF_STRAFE_ACCEL = 0x58
_OFF_MAX_STRAFE_SPD = 0x5C
_OFF_MAX_VERT_SPD = 0x64

# Exact verified byte offsets inside each 128-byte BND 10 sub[1] weapon slot
_W_OFF_AMMO = 0x04
_W_OFF_RELOAD = 0x10
_W_OFF_FLAGS = 0x18
_W_OFF_DAMAGE = 0x1A
_W_OFF_HEAT = 0x1C
_W_OFF_VELOCITY = 0x34
_W_OFF_RANGE = 0x38

# Curated names and categories for notable bosses & distinct Silent Line non-AC units
_CURATED_ENEMIES: Dict[int, Tuple[str, str]] = {
    1: ("Auto-Turret (Dual)", "turret"),
    3: ("Light Laser Turret", "turret"),
    5: ("Cargo Defense Turret", "turret"),
    7: ("Heavy Laser Battery", "turret"),
    11: ("Patrol Helicopter", "aerial"),
    12: ("Security Interceptor", "aerial"),
    14: ("Archive Ambush Giant Unit", "boss"),
    15: ("Medium Hover MT", "mt"),
    17: ("Medium Hover MT (Var)", "mt"),
    18: ("Base Defense Battery", "turret"),
    19: ("Recon MT", "mt"),
    20: ("Assault Helicopter", "aerial"),
    21: ("High-Speed Scout", "mt"),
    22: ("Facility Guard MT", "mt"),
    24: ("Proto Facility Guard MT", "mt"),
    25: ("Swarm Gunship", "aerial"),
    26: ("Core Defense MT", "mt"),
    27: ("Test Range Chopper", "aerial"),
    28: ("Mirage HQ Interceptor", "aerial"),
    30: ("Archive Raider MT", "mt"),
    31: ("Standard Biped MT", "mt"),
    32: ("Heavy Biped MT (Lab)", "heavy_mt"),
    33: ("Elite Guard MT", "heavy_mt"),
    34: ("Support Guard MT", "mt"),
    36: ("Heavy Armored MT", "heavy_mt"),
    37: ("Agile Combat MT", "heavy_mt"),
    38: ("Defense Line MT", "mt"),
    39: ("Power Plant MT", "mt"),
    40: ("Fortress Garrison MT", "mt"),
    41: ("Factory Guard Chopper", "aerial"),
    42: ("Riot Enforcer MT", "heavy_mt"),
    43: ("Recon Chopper", "aerial"),
    44: ("Bio Weapon (Giant)", "boss"),
    45: ("New Tech Prototype Boss", "boss"),
    46: ("Big White (Massive MT I-C003-IN)", "boss"),
    47: ("IBIS (Silent Line Final AI)", "boss"),
    51: ("Fortress Gunship", "aerial"),
    52: ("Siege Cannon Unit", "mt"),
    54: ("Satellite Area Drone", "aerial"),
    55: ("Heavy Assault Craft", "aerial"),
    56: ("Test Assault Craft", "aerial"),
    57: ("Satellite Defense Turret", "turret"),
    58: ("Unmanned AI Drone", "aerial"),
    60: ("Airport Interceptor", "aerial"),
    68: ("Massive Cargo Transport", "boss"),
    69: ("Escort Turret", "turret"),
    70: ("Infiltration Probe A", "aerial"),
    71: ("Desert Turret A", "turret"),
    72: ("Desert Turret B", "turret"),
    73: ("Airspace Fighter", "aerial"),
    74: ("Airspace Interceptor", "aerial"),
    75: ("Infiltration Probe B", "aerial"),
    76: ("Assault Interceptor", "aerial"),
    90: ("Super-Heavy Defense MT", "heavy_mt"),
    101: ("Fortress Security Probe", "aerial"),
    102: ("New Tech Core Module", "boss"),
    103: ("New Tech Sub-Module A", "boss"),
    104: ("New Tech Sub-Module B", "boss"),
    105: ("New Tech Sub-Module C", "boss"),
    106: ("Elite Squad MT (Light)", "mt"),
    107: ("Elite Squad MT (Heavy)", "heavy_mt"),
}

NON_AC_EDITABLE_INT_FIELDS = frozenset({
    "ap", "shell_def", "en_def", "special_def",
    "w0_damage", "w0_heat", "w0_ammo", "w0_reload",
    "w1_damage", "w1_heat", "w1_ammo", "w1_reload",
})

NON_AC_EDITABLE_FLOAT_FIELDS = frozenset({
    "hitbox_radius", "hitbox_height",
    "turn_speed", "fwd_accel", "max_fwd_speed",
    "strafe_accel", "max_strafe_speed", "max_vert_speed",
    "w0_velocity", "w0_range", "w1_velocity", "w1_range",
})


def def_damage_pct(defense_val: int) -> float:
    """Return damage taken percentage for Silent Line non-AC defense (-8..+7)."""
    d = max(-8, min(7, int(defense_val)))
    return round((8 - d) / 8.0 * 100.0, 2)


def weapon_type_label(flags: int) -> str:
    """Return human-readable damage class from BND 10 sub[1] weapon flags."""
    if flags & 0x20:
        return "Energy"
    if flags & 0x10:
        return "Shell"
    return "Special"


def _clamp_def(val: int) -> int:
    return max(-8, min(7, int(val)))


def _safe_float(val: float) -> float:
    return 0.0 if (not math.isfinite(val)) else float(val)


@dataclass(frozen=True)
class NonAcEnemy:
    """One non-AC enemy definition from BND 10 sub[0] + sub[1]."""

    index: int
    name: str
    category: str
    protected: bool
    missions: Tuple[str, ...]
    total_spawns: int
    behavior_id: int
    flags: int
    weapon_bank_idx: int
    shared_weapon_bank_peers: Tuple[int, ...]

    ap: int
    shell_def: int
    en_def: int
    special_def: int
    hitbox_radius: float
    hitbox_height: float
    turn_speed: float
    fwd_accel: float
    max_fwd_speed: float
    strafe_accel: float
    max_strafe_speed: float
    max_vert_speed: float

    w0_flags: int
    w0_damage: int
    w0_heat: int
    w0_ammo: int
    w0_reload: int
    w0_velocity: float
    w0_range: float

    w1_flags: int
    w1_damage: int
    w1_heat: int
    w1_ammo: int
    w1_reload: int
    w1_velocity: float
    w1_range: float


@dataclass(frozen=True)
class NonAcGlobalConfig:
    """Global Non-AC scaling & Big White quick-tuner settings."""

    ap_mult: float = 1.0
    shell_def_shift: int = 0
    en_def_shift: int = 0
    wpn_dmg_mult: float = 1.0
    speed_mult: float = 1.0
    randomize_defenses: bool = False
    big_white_en_def: Optional[int] = None
    big_white_shell_def: Optional[int] = None
    big_white_ap_mult: float = 1.0


def validate_non_ac_global_config(cfg: NonAcGlobalConfig) -> NonAcGlobalConfig:
    """Clamp and validate a NonAcGlobalConfig."""

    def _cf(v: float, lo: float, hi: float) -> float:
        return round(max(lo, min(hi, float(v))), 3)

    def _ci(v: int, lo: int, hi: int) -> int:
        return max(lo, min(hi, int(round(float(v)))))

    def _opt_def(v: Any) -> Optional[int]:
        if v is None or v == "":
            return None
        return _ci(int(v), -8, 7)

    return NonAcGlobalConfig(
        ap_mult=_cf(cfg.ap_mult, 0.1, 5.0),
        shell_def_shift=_ci(cfg.shell_def_shift, -15, 15),
        en_def_shift=_ci(cfg.en_def_shift, -15, 15),
        wpn_dmg_mult=_cf(cfg.wpn_dmg_mult, 0.1, 5.0),
        speed_mult=_cf(cfg.speed_mult, 0.25, 3.0),
        randomize_defenses=bool(cfg.randomize_defenses),
        big_white_en_def=_opt_def(cfg.big_white_en_def),
        big_white_shell_def=_opt_def(cfg.big_white_shell_def),
        big_white_ap_mult=_cf(cfg.big_white_ap_mult, 0.1, 3.5),
    )


def _classify_enemy(idx: int, beh: int, ap: int, max_fwd: float, max_stf: float, total_spawns: int, protected: bool) -> Tuple[str, str]:
    if protected:
        if idx in (0, 29, 50, 122):
            return (f"Scripted Trigger / Target #{idx}", "scripted")
        if idx in (6, 8, 9, 65, 66):
            return (f"Protected Mission Object #{idx}", "scripted")
        return (f"Protected Unit #{idx}", "scripted")
    if total_spawns == 0:
        if idx in _CURATED_ENEMIES:
            return _CURATED_ENEMIES[idx]
        return (f"Unused Slot #{idx}", "unused")
    if idx in _CURATED_ENEMIES:
        return _CURATED_ENEMIES[idx]
    if beh in (1, 7, 8):
        return (f"Defense Turret #{idx}", "turret")
    if beh in (5, 6, 13, 15, 55, 57, 101) or (max_stf > 0.0 and max_fwd == 0.0):
        return (f"Aerial / Interceptor #{idx}", "aerial")
    if ap >= 2500:
        return (f"Heavy MT #{idx}", "heavy_mt")
    return (f"Standard MT #{idx}", "mt")


def _read_wpn_slot(sub1: bytes, bank_idx: int, slot: int) -> Tuple[int, int, int, int, int, float, float]:
    base = bank_idx * ENEMY_WPN_BANK_SIZE + slot * ENEMY_WPN_SLOT_SIZE
    if base + ENEMY_WPN_SLOT_SIZE > len(sub1):
        return (0, 0, 0, 0, 0, 0.0, 0.0)
    ammo = struct.unpack_from("<H", sub1, base + _W_OFF_AMMO)[0]
    reload = sub1[base + _W_OFF_RELOAD]
    wflags = struct.unpack_from("<H", sub1, base + _W_OFF_FLAGS)[0]
    dmg = struct.unpack_from("<H", sub1, base + _W_OFF_DAMAGE)[0]
    heat = struct.unpack_from("<H", sub1, base + _W_OFF_HEAT)[0]
    vel, rng = struct.unpack_from("<ff", sub1, base + _W_OFF_VELOCITY)
    return (wflags, dmg, heat, ammo, reload, _safe_float(vel), _safe_float(rng))


def load_non_ac_enemies_from_iso(iso: SilentLineIso) -> Tuple[bytes, bytes, Dict[int, NonAcEnemy]]:
    """Load BND 10 sub[0] + sub[1] and map mission appearances from BND 4001..4040."""
    raw_sub0 = bytes(iso.read_bnd_slice(BND_ENEMY_PARAM_ID, ENEMY_SUB0_OFF, ENEMY_SUB0_SIZE))
    raw_sub1 = bytes(iso.read_bnd_slice(BND_ENEMY_PARAM_ID, ENEMY_SUB1_OFF, ENEMY_SUB1_SIZE))
    raw_sub9 = bytes(iso.read_bnd_slice(BND_ENEMY_PARAM_ID, ENEMY_SUB9_OFF, ENEMY_SUB9_SIZE))

    mission_titles: Dict[int, str] = {}
    for m_idx in range(1, min(60, len(raw_sub9) // 64)):
        raw_t = raw_sub9[m_idx * 64: (m_idx + 1) * 64].split(b"\x00", 1)[0]
        title = raw_t.decode("ascii", errors="replace").strip()
        if title:
            mission_titles[m_idx] = title

    ene_spawns: Dict[int, List[Tuple[str, int]]] = {i: [] for i in range(ENEMY_COUNT)}
    ene_totals: Dict[int, int] = {i: 0 for i in range(ENEMY_COUNT)}
    for bid in range(STAGE_BND_START, STAGE_BND_END + 1):
        entry = iso.bnd.get(bid)
        if entry is None or entry.size <= STAGE_SPAWN_OFF:
            continue
        read_len = min(STAGE_SPAWN_SLOTS * STAGE_SPAWN_REC_SIZE, entry.size - STAGE_SPAWN_OFF)
        chunk = iso.read_bnd_slice(bid, STAGE_SPAWN_OFF, read_len)
        m_num = bid - 4000
        m_title = mission_titles.get(m_num, f"Stage {m_num}")
        counts: Dict[int, int] = {}
        for k in range(read_len // STAGE_SPAWN_REC_SIZE):
            off = k * STAGE_SPAWN_REC_SIZE
            if struct.unpack_from("<I", chunk, off + 48)[0] == 0:
                continue
            eidx = struct.unpack_from("<H", chunk, off + 56)[0]
            if 0 <= eidx < ENEMY_COUNT:
                counts[eidx] = counts.get(eidx, 0) + 1
        for eidx, cnt in sorted(counts.items()):
            ene_spawns[eidx].append((f"{m_title} (x{cnt})", cnt))
            ene_totals[eidx] += cnt

    # Pre-scan records so we know which active combat units share a sub[1] weapon bank
    parsed_headers: Dict[int, Tuple[bool, int, int]] = {}
    bank_to_active_indices: Dict[int, List[int]] = {}
    for idx in range(ENEMY_COUNT):
        base = idx * ENEMY_REC_SIZE
        beh, flg, ap = struct.unpack_from("<HHH", raw_sub0, base)
        sdef_raw, edef_raw = struct.unpack_from("<bb", raw_sub0, base + _OFF_SHELL_DEF)
        wpn_bank = raw_sub0[base + _OFF_WPN_BANK]
        protected = bool(ap <= 1 or ap >= 60000 or abs(sdef_raw) > 20 or abs(edef_raw) > 20)
        parsed_headers[idx] = (protected, wpn_bank, ap)
        if not protected and ene_totals[idx] > 0:
            bank_to_active_indices.setdefault(wpn_bank, []).append(idx)

    enemies: Dict[int, NonAcEnemy] = {}
    for idx in range(ENEMY_COUNT):
        base = idx * ENEMY_REC_SIZE
        beh, flg, ap = struct.unpack_from("<HHH", raw_sub0, base)
        hr, hh = struct.unpack_from("<ff", raw_sub0, base + _OFF_HITBOX_R)
        spec_def = struct.unpack_from("<b", raw_sub0, base + _OFF_SPECIAL_DEF)[0]
        wpn_bank = raw_sub0[base + _OFF_WPN_BANK]
        sdef, edef = struct.unpack_from("<bb", raw_sub0, base + _OFF_SHELL_DEF)
        turn_spd, fwd_acc, max_fwd, stf_acc, max_stf = struct.unpack_from(
            "<5f", raw_sub0, base + _OFF_TURN_SPD
        )
        max_vert = struct.unpack_from("<f", raw_sub0, base + _OFF_MAX_VERT_SPD)[0]

        protected, _, _ = parsed_headers[idx]
        total_sp = ene_totals[idx]
        name, cat = _classify_enemy(
            idx, beh, ap, _safe_float(max_fwd), _safe_float(max_stf), total_sp, protected
        )
        peers = tuple(p for p in bank_to_active_indices.get(wpn_bank, []) if p != idx)
        w0 = _read_wpn_slot(raw_sub1, wpn_bank, 0)
        w1 = _read_wpn_slot(raw_sub1, wpn_bank, 1)

        enemies[idx] = NonAcEnemy(
            index=idx,
            name=name,
            category=cat,
            protected=protected,
            missions=tuple(lbl for lbl, _ in ene_spawns[idx]),
            total_spawns=total_sp,
            behavior_id=beh,
            flags=flg,
            weapon_bank_idx=wpn_bank,
            shared_weapon_bank_peers=peers,
            ap=ap,
            shell_def=sdef,
            en_def=edef,
            special_def=spec_def,
            hitbox_radius=round(_safe_float(hr), 3),
            hitbox_height=round(_safe_float(hh), 3),
            turn_speed=round(_safe_float(turn_spd), 4),
            fwd_accel=round(_safe_float(fwd_acc), 4),
            max_fwd_speed=round(_safe_float(max_fwd), 4),
            strafe_accel=round(_safe_float(stf_acc), 4),
            max_strafe_speed=round(_safe_float(max_stf), 4),
            max_vert_speed=round(_safe_float(max_vert), 4),
            w0_flags=w0[0],
            w0_damage=w0[1],
            w0_heat=w0[2],
            w0_ammo=w0[3],
            w0_reload=w0[4],
            w0_velocity=round(w0[5], 3),
            w0_range=round(w0[6], 2),
            w1_flags=w1[0],
            w1_damage=w1[1],
            w1_heat=w1[2],
            w1_ammo=w1[3],
            w1_reload=w1[4],
            w1_velocity=round(w1[5], 3),
            w1_range=round(w1[6], 2),
        )

    return raw_sub0, raw_sub1, enemies


def _diff_contiguous_chunks(
    base_offset: int,
    old_data: bytes,
    new_data: bytes,
) -> List[Tuple[int, bytes, bytes]]:
    """Emit minimal sorted non-overlapping (rel_off, old_bytes, new_bytes) patches."""
    if len(old_data) != len(new_data):
        raise ValueError("Old and new buffers must match in length")
    patches: List[Tuple[int, bytes, bytes]] = []
    n = len(old_data)
    i = 0
    while i < n:
        if old_data[i] == new_data[i]:
            i += 1
            continue
        start = i
        while i < n and old_data[i] != new_data[i]:
            i += 1
        patches.append((base_offset + start, old_data[start:i], bytes(new_data[start:i])))
    return patches


def _clamp_field_value(fld: str, val: Any) -> Any:
    if fld == "ap":
        return max(1, min(65535, int(round(float(val)))))
    if fld in ("shell_def", "en_def", "special_def"):
        return _clamp_def(int(round(float(val))))
    if fld in ("w0_damage", "w1_damage", "w0_heat", "w1_heat", "w0_ammo", "w1_ammo"):
        return max(0, min(65535, int(round(float(val)))))
    if fld in ("w0_reload", "w1_reload"):
        return max(0, min(255, int(round(float(val)))))
    if fld in ("hitbox_radius", "hitbox_height"):
        return round(max(0.0, min(100.0, float(val))), 3)
    if fld == "turn_speed":
        return round(max(0.0, min(0.5, float(val))), 4)
    if fld in ("fwd_accel", "strafe_accel"):
        return round(max(0.0, min(5.0, float(val))), 4)
    if fld in ("max_fwd_speed", "max_strafe_speed", "max_vert_speed"):
        return round(max(0.0, min(10.0, float(val))), 4)
    if fld in ("w0_velocity", "w1_velocity"):
        return round(max(0.0, min(100.0, float(val))), 3)
    if fld in ("w0_range", "w1_range"):
        return round(max(0.0, min(5000.0, float(val))), 2)
    raise ValueError(f"Unsupported non-AC enemy field: {fld!r}")


def _write_enemy_sub0_record(buf: bytearray, idx: int, e: NonAcEnemy) -> None:
    base = idx * ENEMY_REC_SIZE
    struct.pack_into("<H", buf, base + _OFF_AP, e.ap)
    struct.pack_into("<ff", buf, base + _OFF_HITBOX_R, e.hitbox_radius, e.hitbox_height)
    struct.pack_into("<b", buf, base + _OFF_SPECIAL_DEF, e.special_def)
    struct.pack_into("<bb", buf, base + _OFF_SHELL_DEF, e.shell_def, e.en_def)
    struct.pack_into(
        "<5f",
        buf,
        base + _OFF_TURN_SPD,
        e.turn_speed,
        e.fwd_accel,
        e.max_fwd_speed,
        e.strafe_accel,
        e.max_strafe_speed,
    )
    struct.pack_into("<f", buf, base + _OFF_MAX_VERT_SPD, e.max_vert_speed)


def _write_wpn_slot_fields(
    buf: bytearray,
    bank_idx: int,
    slot: int,
    dmg: int,
    heat: int,
    ammo: int,
    reload: int,
    vel: float,
    rng: float,
) -> None:
    base = bank_idx * ENEMY_WPN_BANK_SIZE + slot * ENEMY_WPN_SLOT_SIZE
    if base + ENEMY_WPN_SLOT_SIZE > len(buf):
        return
    struct.pack_into("<H", buf, base + _W_OFF_AMMO, ammo)
    buf[base + _W_OFF_RELOAD] = reload & 0xFF
    struct.pack_into("<HH", buf, base + _W_OFF_DAMAGE, dmg, heat)
    struct.pack_into("<ff", buf, base + _W_OFF_VELOCITY, vel, rng)


def materialize_non_ac_patches(
    raw_sub0: bytes,
    raw_sub1: bytes,
    base_enemies: Dict[int, NonAcEnemy],
    global_cfg: NonAcGlobalConfig,
    overrides: Dict[str, Dict[str, Any]],
    seed: str,
) -> Tuple[Dict[int, NonAcEnemy], List[Tuple[int, bytes, bytes]], int]:
    """Compile global scaling + Big White quick-tuner + manual edits into BND 10 sub-patches."""
    if not raw_sub0 or not raw_sub1 or not base_enemies:
        return {}, [], 0

    g = validate_non_ac_global_config(global_cfg)
    has_global_hull = (
        abs(g.ap_mult - 1.0) >= 1e-4
        or g.shell_def_shift != 0
        or g.en_def_shift != 0
        or abs(g.speed_mult - 1.0) >= 1e-4
        or g.randomize_defenses
    )
    has_global_wpn = abs(g.wpn_dmg_mult - 1.0) >= 1e-4
    has_bw_quick = (
        g.big_white_en_def is not None
        or g.big_white_shell_def is not None
        or abs(g.big_white_ap_mult - 1.0) >= 1e-4
    )

    if not has_global_hull and not has_global_wpn and not has_bw_quick and not overrides:
        return dict(base_enemies), [], 0

    new_sub0 = bytearray(raw_sub0)
    new_sub1 = bytearray(raw_sub1)

    working: Dict[int, NonAcEnemy] = dict(base_enemies)

    # 1. Global hull/defense/speed scaling + defense randomization (skip unused/protected)
    if has_global_hull:
        for idx, e in base_enemies.items():
            if e.protected or e.total_spawns == 0:
                continue
            sdef = e.shell_def
            edef = e.en_def
            if g.randomize_defenses:
                digest = hashlib.sha256(f"{seed}::NONAC_DEF::{idx}".encode("utf-8")).digest()
                rng = random.Random(int.from_bytes(digest[:8], "big"))
                sdef = rng.randint(-6, 6)
                edef = rng.randint(-6, 6)
            sdef = _clamp_def(sdef + g.shell_def_shift)
            edef = _clamp_def(edef + g.en_def_shift)
            new_ap = max(1, min(65535, int(round(e.ap * g.ap_mult)))) if abs(g.ap_mult - 1.0) >= 1e-4 else e.ap
            sm = g.speed_mult
            if abs(sm - 1.0) >= 1e-4:
                turn_spd = round(min(0.5, e.turn_speed * sm), 4)
                fwd_acc = round(min(5.0, e.fwd_accel * sm), 4)
                max_fwd = round(min(10.0, e.max_fwd_speed * sm), 4)
                stf_acc = round(min(5.0, e.strafe_accel * sm), 4)
                max_stf = round(min(10.0, e.max_strafe_speed * sm), 4)
                max_vert = round(min(10.0, e.max_vert_speed * sm), 4)
            else:
                turn_spd, fwd_acc, max_fwd = e.turn_speed, e.fwd_accel, e.max_fwd_speed
                stf_acc, max_stf, max_vert = e.strafe_accel, e.max_strafe_speed, e.max_vert_speed

            working[idx] = replace(
                e,
                ap=new_ap,
                shell_def=sdef,
                en_def=edef,
                turn_speed=turn_spd,
                fwd_accel=fwd_acc,
                max_fwd_speed=max_fwd,
                strafe_accel=stf_acc,
                max_strafe_speed=max_stf,
                max_vert_speed=max_vert,
            )

    # 2. Global weapon damage scaling: apply ONCE per weapon bank used by active non-protected units
    if has_global_wpn:
        active_banks = {
            e.weapon_bank_idx
            for e in base_enemies.values()
            if not e.protected and e.total_spawns > 0
        }
        for bank_idx in sorted(active_banks):
            w0 = _read_wpn_slot(raw_sub1, bank_idx, 0)
            w1 = _read_wpn_slot(raw_sub1, bank_idx, 1)
            d0 = max(1, min(65535, int(round(w0[1] * g.wpn_dmg_mult)))) if w0[1] > 0 else 0
            d1 = max(1, min(65535, int(round(w1[1] * g.wpn_dmg_mult)))) if w1[1] > 0 else 0
            _write_wpn_slot_fields(new_sub1, bank_idx, 0, d0, w0[2], w0[3], w0[4], w0[5], w0[6])
            _write_wpn_slot_fields(new_sub1, bank_idx, 1, d1, w1[2], w1[3], w1[4], w1[5], w1[6])

    # 3. Big White (#46) Quick-Tuner
    if BIG_WHITE_ENEMY_IDX in working and has_bw_quick:
        bw = working[BIG_WHITE_ENEMY_IDX]
        bw_ap = bw.ap
        if abs(g.big_white_ap_mult - 1.0) >= 1e-4:
            bw_ap = max(1, min(65535, int(round(base_enemies[BIG_WHITE_ENEMY_IDX].ap * g.big_white_ap_mult))))
        bw_sd = g.big_white_shell_def if g.big_white_shell_def is not None else bw.shell_def
        bw_ed = g.big_white_en_def if g.big_white_en_def is not None else bw.en_def
        working[BIG_WHITE_ENEMY_IDX] = replace(bw, ap=bw_ap, shell_def=bw_sd, en_def=bw_ed)

    # Sync bank values from step 2 before manual per-enemy overrides
    for idx, e in list(working.items()):
        w0 = _read_wpn_slot(new_sub1, e.weapon_bank_idx, 0)
        w1 = _read_wpn_slot(new_sub1, e.weapon_bank_idx, 1)
        working[idx] = replace(
            e,
            w0_damage=w0[1], w0_heat=w0[2], w0_ammo=w0[3], w0_reload=w0[4],
            w0_velocity=round(w0[5], 3), w0_range=round(w0[6], 2),
            w1_damage=w1[1], w1_heat=w1[2], w1_ammo=w1[3], w1_reload=w1[4],
            w1_velocity=round(w1[5], 3), w1_range=round(w1[6], 2),
        )

    # 4. Per-enemy manual overrides (sorted by numeric index for determinism)
    for idx_str in sorted(overrides.keys(), key=lambda x: int(x)):
        idx = int(idx_str)
        if idx not in working:
            continue
        ed = overrides[idx_str] or {}
        if not ed:
            continue
        e = working[idx]
        upd: Dict[str, Any] = {}
        for fld, raw_v in ed.items():
            if fld in NON_AC_EDITABLE_INT_FIELDS or fld in NON_AC_EDITABLE_FLOAT_FIELDS:
                upd[fld] = _clamp_field_value(fld, raw_v)
        if not upd:
            continue
        new_e = replace(e, **upd)
        working[idx] = new_e
        if any(k.startswith("w0_") for k in upd):
            _write_wpn_slot_fields(
                new_sub1, new_e.weapon_bank_idx, 0,
                new_e.w0_damage, new_e.w0_heat, new_e.w0_ammo, new_e.w0_reload,
                new_e.w0_velocity, new_e.w0_range,
            )
        if any(k.startswith("w1_") for k in upd):
            _write_wpn_slot_fields(
                new_sub1, new_e.weapon_bank_idx, 1,
                new_e.w1_damage, new_e.w1_heat, new_e.w1_ammo, new_e.w1_reload,
                new_e.w1_velocity, new_e.w1_range,
            )

    # 5. Propagate final bank state (for shared-bank peers) and serialize modified sub[0] records
    for idx, e in list(working.items()):
        w0 = _read_wpn_slot(new_sub1, e.weapon_bank_idx, 0)
        w1 = _read_wpn_slot(new_sub1, e.weapon_bank_idx, 1)
        final_e = replace(
            e,
            w0_damage=w0[1], w0_heat=w0[2], w0_ammo=w0[3], w0_reload=w0[4],
            w0_velocity=round(w0[5], 3), w0_range=round(w0[6], 2),
            w1_damage=w1[1], w1_heat=w1[2], w1_ammo=w1[3], w1_reload=w1[4],
            w1_velocity=round(w1[5], 3), w1_range=round(w1[6], 2),
        )
        working[idx] = final_e
        if final_e != base_enemies[idx]:
            _write_enemy_sub0_record(new_sub0, idx, final_e)

    # 6. Diff into minimal surgical non-overlapping BND 10 sub-patches
    patches: List[Tuple[int, bytes, bytes]] = []
    patches.extend(_diff_contiguous_chunks(ENEMY_SUB0_OFF, raw_sub0, bytes(new_sub0)))
    patches.extend(_diff_contiguous_chunks(ENEMY_SUB1_OFF, raw_sub1, bytes(new_sub1)))

    mod_count = sum(1 for idx, e in working.items() if e != base_enemies[idx])
    return working, patches, mod_count
