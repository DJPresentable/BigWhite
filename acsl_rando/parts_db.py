"""Extract Silent Line playable parts, OTH stats, shop tiers, ID=3030 unlocks, and hidden parts."""

from __future__ import annotations

from dataclasses import dataclass, field
import os
import struct
from typing import Dict, List, Set, Tuple
import unicodedata

from .iso_bnd import ELF_VA_TO_FOFF_DELTA, SilentLineIso
from .non_ac_enemies import NonAcEnemy, load_non_ac_enemies_from_iso


CAT_NAMES: Tuple[str, ...] = (
    "Head",
    "Core",
    "Arms",
    "Legs",
    "Booster",
    "FCS",
    "Generator",
    "Radiator",
    "Inside",
    "Extension",
    "Back",
    "RArm",
    "LArm",
    "Optional",
)

CAT_BASE_BND: Tuple[int, ...] = (
    3100, 3130, 3160, 3210, 3280, 3300, 3320,
    3350, 3380, 3430, 3480, 3580, 3680, 3780,
)

SHOP_TIER_VAS: Tuple[int, int, int] = (0x004EA028, 0x004EA128, 0x004EA228)
SHOP_TIER_BUF_SIZE = 256
BND_CATALOG_ID = 3000
BND_CATALOG_3026_ID = 3026
BND_STARTER_ID = 3002
BND_STARTER_ALT_ID = 3090
BND_UNLOCK_ID = 3030
BND_MASK_ID = 60
LST_3000_SUB2_OFF = 0xBB80
SLOT_TO_CAT: Tuple[int, ...] = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 11, 12)
STARTER_LEG_TYPES: Tuple[str, ...] = (
    "any",
    "biped",
    "light",
    "mid",
    "heavy",
    "rj",
    "quad",
    "tank",
    "hover",
)
POVERTY_EXTRA_SLOT_CAP = 10_000

SHOP_CURVES: Tuple[str, ...] = ("vanilla", "starved", "balanced", "open")
STARTER_ARCHETYPES: Tuple[str, ...] = (
    "standard",
    "glass_cannon",
    "juggernaut",
    "blade_dancer",
    "oops_all_rockets",
    "one_gun_wonder",
    "full_arsenal",
)
MANUFACTURERS: Tuple[str, ...] = ("any", "crest", "mirage", "kisaragi")
PAINT_THEMES: Tuple[str, ...] = (
    "vanilla",
    "random",
    "gundam",
    "nineball",
    "eva01",
    "white_glint",
    "stealth",
    "gold_royal",
    "cyberpunk",
    "military",
)
CHAOS_LEVELS: Tuple[str, ...] = ("off", "mild", "wild", "absurd")
AMMO_MODES: Tuple[str, ...] = ("vanilla", "scarcity", "double", "triple", "chaos")
ECONOMY_MODES: Tuple[str, ...] = (
    "vanilla",
    "poverty",
    "chaos_prices",
    "poverty_chaos",
    "dollar_store",
    "hyperinflation",
)
OP_SLOT_MODES: Tuple[str, ...] = ("vanilla", "cheap", "chaos")
FCS_CHAOS_MODES: Tuple[str, ...] = ("off", "mild", "wild", "god_fcs")
WEAPON_SHUFFLE_MODES: Tuple[str, ...] = ("off", "within_cat", "full_chaos")
BALLISTICS_MODES: Tuple[str, ...] = ("off", "mild", "wild", "hitscan")
PHYSICS_MODES: Tuple[str, ...] = ("vanilla", "for_answer_turbo", "heavy_armor", "rocket_tag", "low_en_drain")
NAME_TAG_MODES: Tuple[str, ...] = ("off", "stat_grades", "mystery")
SHOP_TIER_PACES: Tuple[str, ...] = ("vanilla", "fast", "instant", "waves_5", "waves_6", "waves_6_fast", "custom")
SHOP_DRIP_MODES: Tuple[str, ...] = ("off", "every_mission", "every_2_missions", "double_drip")
BND_ARENA_ROSTER_ID = 7000
ARENA_BIO_BND_START = 7100
ARENA_LADDER_COUNT = 41
BND_MAIL_ID = 3009
MAIL_RECORD_SIZE = 0xD00
MAIL_COUNT = 128
ARENA_AC_B49_BASE = 4249
BND_MISSION_INFO_ID = 2000
MISSION_REC_SIZE = 0x180
MISSION_PAY_OFF = 40
COMBAT_WPN_BND_BASE: Dict[int, int] = {
    2: 45600,
    8: 48000,
    10: 47300,
    11: 46600,
    12: 47000,
}
OP_INTENSIFY_BIT = 0x8000
OP_INTENSIFY_FULL_ENH = 0x0000FFFF
AI_BLOCK_OFF = 0x80
AI_BLOCK_SIZE = 0x1400
MODE_PRESETS: Tuple[str, ...] = (
    "custom",
    "classic_wild",
    "rags_to_raven",
    "for_answer_turbo",
    "souls_survival",
    "musical_chairs",
    "mecha_god_sandbox",
    "discord_gauntlet",
    "mystery_chaos",
)
ARENA_AC_BND_RANGE: Tuple[int, int] = (4310, 4377)
MISSION_AC_BND_RANGE: Tuple[int, int] = (4250, 4295)


_LEG_SUB_TO_ARCHETYPE: Dict[int, str] = {
    1: "mid",
    3: "light",
    5: "heavy",
    7: "rj",
    9: "rj",
    11: "quad",
    13: "tank",
    15: "hover",
}


@dataclass(frozen=True)
class Part:
    cat: int
    pidx: int
    sub: int
    model: str
    name: str
    type_label: str
    price: int
    weight: int
    en_drain: int
    ap: int = 0
    max_weight: int = 0       # Core upper/arm weight limit
    max_leg_weight: int = 0   # Legs max load weight
    en_output: int = 0        # Generator output
    max_charge: int = 0       # Generator capacity
    cooling: int = 0          # Radiator cooling
    bnd_id: int = 0
    oth_price_off: int = 0
    cat3000_price_off: int = 0
    cat3026_price_off: int = -1
    lst3000_price_off: int = -1
    oth_base_off: int = 0
    shell_def: int = 0
    en_def: int = 0
    part_cooling: int = 0
    core_op_slots: int = 0
    move_speed: int = 0
    boost_power: int = 0
    boost_drain: int = 0
    gen_redzone: int = 0
    forced_cooling: int = 0
    op_slot_cost: int = 0
    weapon_block_rel: int = -1
    weapon_block2_rel: int = -1
    weapon_ammo: int = 0
    weapon_ammo_cost: int = 0
    weapon_reload: int = 0
    weapon_damage: int = 0
    weapon_heat: int = 0
    blade_en_drain: int = 0
    weapon_mode2_ammo: int = 0
    weapon_mode2_damage: int = 0
    weapon_mode2_reload: int = 0
    weapon_mode2_cost: int = 0
    weapon_mode2_heat: int = 0
    # Ultra Edition v3.0.0 verified OTH & name fields
    ob_thrust: int = 0
    ob_en_drain: int = 0
    fcs_max_lock: int = 0
    fcs_lock_speed: int = 0
    fcs_sight_w: int = 0
    fcs_sight_h: int = 0
    fcs_lock_range: float = 0.0
    blade_length: int = 0
    weapon_velocity: float = 0.0
    weapon_range: float = 0.0
    weapon_mode2_velocity: float = 0.0
    weapon_mode2_range: float = 0.0
    cat3000_name_off: int = -1
    cat3026_name_off: int = -1
    oth_raw_name: bytes = b""
    # In-mission combat weapon BND mirrors (45600/46600/47000/47300/48000 + pidx)
    combat_bnd_id: int = -1
    combat_wb_off: int = -1
    combat_wb2_off: int = -1
    combat_orig_range: float = 0.0
    combat_orig_mode2_range: float = 0.0

    @property
    def key(self) -> Tuple[int, int]:
        return (self.cat, self.pidx)

    @property
    def cat_name(self) -> str:
        return CAT_NAMES[self.cat]

    @property
    def is_weapon_arms(self) -> bool:
        return self.cat == 2 and self.sub == 7

    @property
    def is_tank_legs(self) -> bool:
        return self.cat == 3 and self.sub == 13

    @property
    def is_hover_legs(self) -> bool:
        return self.cat == 3 and self.sub == 15

    @property
    def is_no_booster_legs(self) -> bool:
        return self.cat == 3 and self.sub in (13, 15)

    @property
    def is_single_back(self) -> bool:
        return self.cat == 10 and self.sub < 19

    @property
    def is_dual_back(self) -> bool:
        return self.cat == 10 and self.sub >= 19

    @property
    def is_weapon(self) -> bool:
        if self.cat == 11:
            return True
        if self.cat == 12:
            return self.sub != 30  # 30 = Energy Shield / Shield
        if self.cat == 10:
            return self.sub in (1, 5, 9, 19)  # Missiles, Rockets, Cannons, Dual-Back Weapons
        if self.cat == 2:
            return self.sub == 7  # Weapon Arms
        return False

    @property
    def is_lockon_firearm(self) -> bool:
        """True for ranged lock-on firearms (excludes rockets, blades, flamethrowers, vertical/torpedo)."""
        if not self.is_weapon:
            return False
        if self.cat == 2:
            return self.sub == 7 and self.name not in ("KAW-SAMURAI2", "CAW-DVG36-01")
        if self.cat == 10:
            return self.sub in (1, 9, 19) and self.type_label not in (
                "GROUND TORPEDO",
                "VERTICAL MISSILE",
            )
        if self.cat == 11:
            return self.sub != 27 and self.type_label not in (
                "FLAMETHROWER",
                "HAND ROCKET",
                "HAND LARGE ROCKET",
            )
        if self.cat == 12:
            return self.sub not in (1, 21, 30) and self.type_label != "FLAMETHROWER"
        return False

    @property
    def manufacturer(self) -> str:
        """Infer corporate manufacturer from Silent Line part naming conventions."""
        if self.name.startswith(("C", "VREX", "RIX")):
            return "crest"
        if self.name.startswith(("M", "AOX", "PLS", "RMR")):
            return "mirage"
        if self.name.startswith(("K", "RGI")):
            return "kisaragi"
        return "other"

    @property
    def leg_archetype(self) -> str:
        """Return archetype tag for leg parts ('light', 'mid', 'heavy', 'rj', 'quad', 'tank', 'hover')."""
        if self.cat != 3:
            return ""
        return _LEG_SUB_TO_ARCHETYPE.get(self.sub, "")

    def matches_leg_preset(self, preset: str) -> bool:
        """Return whether a Leg part matches a starter leg preset name."""
        if self.cat != 3:
            return False
        p = (preset or "any").strip().lower()
        if p == "any":
            return True
        if p == "biped":
            return self.sub in (1, 3, 5)
        if p == "light":
            return self.sub == 3
        if p == "mid":
            return self.sub == 1
        if p == "heavy":
            return self.sub == 5
        if p == "rj":
            return self.sub in (7, 9)
        if p == "quad":
            return self.sub == 11
        if p == "tank":
            return self.sub == 13
        if p == "hover":
            return self.sub == 15
        raise ValueError(f"Unknown starter leg preset: {preset!r}")


@dataclass(frozen=True)
class Unlock3030Slot:
    record_index: int
    orig_cat: int
    orig_pidx: int
    mode: int  # 0 = direct to inventory, 1 = unlock in shop
    orig_count: int


@dataclass(frozen=True)
class MissionInfo:
    index: int
    title: str
    base_pay: int
    rec_off: int


@dataclass
class GamePartsDatabase:
    parts_by_key: Dict[Tuple[int, int], Part]
    parts_by_cat: Dict[int, List[Part]]
    vanilla_shop_tiers: Tuple[List[Tuple[int, int]], List[Tuple[int, int]], List[Tuple[int, int]]]
    vanilla_unlock_3030: List[Unlock3030Slot]
    vanilla_hidden_parts: List[Part]
    vanilla_starter_slots: List[int]
    vanilla_starter_slot_prices: Dict[int, int]
    iso_path: str
    raw_starter_3002: bytes
    raw_starter_3090: bytes
    raw_unlock_3030: bytes
    raw_catalog_3000: bytes
    raw_catalog_3026: bytes
    arena_ac_bnds: List[int] = field(default_factory=list)
    mission_ac_bnds: List[int] = field(default_factory=list)
    raw_arena_7000: bytes = b""
    raw_arena_bios: Dict[int, bytes] = field(default_factory=dict)
    raw_mail_3009: bytes = b""
    raw_opponent_ac_headers: Dict[int, bytes] = field(default_factory=dict)
    missions: List[MissionInfo] = field(default_factory=list)
    raw_mission_2000: bytes = b""
    raw_opponent_ai_blocks: Dict[int, bytes] = field(default_factory=dict)
    raw_opponent_op_masks: Dict[int, Tuple[int, int]] = field(default_factory=dict)
    raw_standalone_ai_bnds: Dict[int, bytes] = field(default_factory=dict)
    raw_mission_bonus_bnds: Dict[int, bytes] = field(default_factory=dict)
    raw_enemy_sub0: bytes = b""
    raw_enemy_sub1: bytes = b""
    non_ac_enemies: Dict[int, NonAcEnemy] = field(default_factory=dict)


def _decode_part_text(raw: bytes) -> str:
    s = raw.split(b"\x00", 1)[0].decode("cp932", errors="replace")
    return unicodedata.normalize("NFKC", s).strip()


def _extract_oth_chunk_with_offset(part_bnd: bytes) -> Tuple[int, bytes]:
    sc = struct.unpack_from("<I", part_bnd, 4)[0]
    for si in range(sc):
        so = struct.unpack_from("<I", part_bnd, 16 + si * 16)[0]
        tag = part_bnd[16 + si * 16 + 4: 16 + si * 16 + 8].rstrip(b"\x00").decode("ascii", errors="replace")
        if tag == "OTH":
            nx = struct.unpack_from("<I", part_bnd, 16 + (si + 1) * 16)[0] if si + 1 < sc else len(part_bnd)
            return so, bytes(part_bnd[so:nx])
    raise ValueError("Missing OTH sub-chunk in part asset")


def _extract_oth_chunk(part_bnd: bytes) -> bytes:
    return _extract_oth_chunk_with_offset(part_bnd)[1]


def _find_oth_header_offset(oth: bytes, catalog_name: str, catalog_price: int) -> int:
    for cand in (0x20, 0x30, 0x40, 0x10, 0x50):
        if cand + 0xC0 <= len(oth):
            p_check = struct.unpack_from("<I", oth, cand + 0x24)[0]
            nm_cand = _decode_part_text(oth[cand:cand + 18])
            if p_check == catalog_price and len(nm_cand) >= 3 and (
                nm_cand[:3] == catalog_name[:3] or cand in (0x20, 0x30, 0x40)
            ):
                return cand
    raise ValueError(f"Could not locate OTH header for '{catalog_name}' (price={catalog_price})")


def parse_shop_tier_table(elf: bytes, tier_va: int) -> List[Tuple[int, int]]:
    fo = tier_va - ELF_VA_TO_FOFF_DELTA
    buf = elf[fo: fo + SHOP_TIER_BUF_SIZE]
    items: List[Tuple[int, int]] = []
    cat = 0
    for b in buf:
        if b == 0xFF:
            break
        if b == 0x00:
            cat += 1
            continue
        items.append((cat, b))
    return items


def encode_packed_shop_tier_table(part_keys: List[Tuple[int, int]]) -> bytes:
    """Encode (cat, pidx) pairs into a compact packed shop tier table (no 256B padding)."""
    by_cat: Dict[int, List[int]] = {c: [] for c in range(14)}
    for c, pidx in part_keys:
        by_cat[c].append(pidx)
    out = bytearray()
    for c in range(14):
        for pidx in sorted(set(by_cat[c])):
            out.append(pidx)
        out.append(0x00)
    out.extend(b"\xFF\xFF")
    return bytes(out)


def encode_shop_tier_table(part_keys: List[Tuple[int, int]]) -> bytes:
    """Encode a list of (cat, pidx) into a 256-byte shop tier table."""
    packed = encode_packed_shop_tier_table(part_keys)
    if len(packed) > SHOP_TIER_BUF_SIZE:
        raise ValueError(f"Shop tier table overflow: {len(packed)} > {SHOP_TIER_BUF_SIZE} bytes")
    return packed + b"\x00" * (SHOP_TIER_BUF_SIZE - len(packed))


def load_database_from_iso(iso_path: str) -> GamePartsDatabase:
    """Read and validate all playable parts and progression tables from a clean ISO."""
    abs_iso_path = os.path.abspath(iso_path)
    with SilentLineIso(abs_iso_path) as iso:
        elf = iso.read_elf()
        b3000 = bytes(iso.read_bnd(BND_CATALOG_ID))
        b3026 = bytes(iso.read_bnd(BND_CATALOG_3026_ID))
        b60 = iso.read_bnd(BND_MASK_ID)
        b3002 = bytes(iso.read_bnd(BND_STARTER_ID))
        b3090 = bytes(iso.read_bnd(BND_STARTER_ALT_ID))
        b3030 = bytes(iso.read_bnd(BND_UNLOCK_ID))

        map3026: Dict[Tuple[int, int], int] = {}
        pos3026 = 0x10
        for c in range(14):
            cnt3026 = struct.unpack_from("<I", b3026, pos3026)[0]
            pos3026 += 0x10
            for i in range(1, cnt3026):
                rec3026_off = pos3026 + i * 0x20
                pidx3026 = b3026[rec3026_off + 23]
                map3026[(c, pidx3026)] = rec3026_off + 28
            pos3026 += cnt3026 * 0x20

        lst_hdrs = [
            struct.unpack_from("<HH", b3000, LST_3000_SUB2_OFF + 4 + c * 4)
            for c in range(14)
        ]

        parts_by_key: Dict[Tuple[int, int], Part] = {}
        parts_by_cat: Dict[int, List[Part]] = {c: [] for c in range(14)}

        pos = 0xA0
        for c in range(14):
            cnt = struct.unpack_from("<I", b3000, pos)[0]
            pos += 0x10
            l_cnt, l_off = lst_hdrs[c]
            for i in range(1, cnt):
                rec_off = pos + i * 0x20
                rec = b3000[rec_off: rec_off + 0x20]
                mdl = rec[0:8].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
                name = _decode_part_text(rec[9:23])
                pidx = rec[23]
                sub = rec[24]
                price = struct.unpack_from("<I", rec, 28)[0]

                bid = CAT_BASE_BND[c] + pidx - 1
                if bid not in iso.bnd or iso.bnd[bid].size == 0 or b60[c * 256 + pidx] == 0:
                    continue

                oth_chunk_off, oth = _extract_oth_chunk_with_offset(iso.read_bnd(bid))
                idx = _find_oth_header_offset(oth, name, price)
                tp_label = _decode_part_text(oth[idx + 0x12: idx + 0x24])
                wt = struct.unpack_from("<H", oth, idx + 0xBC)[0]
                en = struct.unpack_from("<H", oth, idx + 0xBE)[0]

                ap = 0
                max_weight = 0
                max_leg_weight = 0
                en_output = 0
                max_charge = 0
                cooling = 0
                shell_def = 0
                en_def = 0
                part_cooling = 0
                core_op_slots = 0
                move_speed = 0
                boost_power = 0
                boost_drain = 0
                gen_redzone = 0
                forced_cooling = 0
                op_slot_cost = 0
                weapon_block_rel = -1
                weapon_block2_rel = -1
                weapon_ammo = 0
                weapon_ammo_cost = 0
                weapon_reload = 0
                weapon_damage = 0
                weapon_heat = 0
                blade_en_drain = 0
                weapon_mode2_ammo = 0
                weapon_mode2_damage = 0
                weapon_mode2_reload = 0
                weapon_mode2_cost = 0
                weapon_mode2_heat = 0
                ob_thrust = 0
                ob_en_drain = 0
                fcs_max_lock = 0
                fcs_lock_speed = 0
                fcs_sight_w = 0
                fcs_sight_h = 0
                fcs_lock_range = 0.0
                blade_length = 0
                weapon_velocity = 0.0
                weapon_range = 0.0
                weapon_mode2_velocity = 0.0
                weapon_mode2_range = 0.0
                oth_raw_name = bytes(oth[idx: idx + 18])

                if c in (0, 1, 2, 3):
                    ap = struct.unpack_from("<H", oth, idx + 0x100)[0]
                    shell_def = struct.unpack_from("<H", oth, idx + 0x102)[0]
                    en_def = struct.unpack_from("<H", oth, idx + 0x104)[0]
                    part_cooling = struct.unpack_from("<H", oth, idx + 0x106)[0]
                if c == 1:
                    max_weight = struct.unpack_from("<H", oth, idx + 0x108)[0]
                    core_op_slots = oth[idx + 0x10C]
                    ob_thrust = struct.unpack_from("<H", oth, idx + 0x110)[0]
                    ob_en_drain = struct.unpack_from("<H", oth, idx + 0x112)[0]
                elif c == 2 and sub == 7:
                    weapon_block_rel = 0x160
                    weapon_block2_rel = 0x1E0
                elif c == 3:
                    max_leg_weight = struct.unpack_from("<H", oth, idx + 0x10A)[0]
                    move_speed = struct.unpack_from("<H", oth, idx + 0x10C)[0]
                elif c == 4:
                    boost_power = struct.unpack_from("<H", oth, idx + 0x100)[0]
                    boost_drain = struct.unpack_from("<H", oth, idx + 0x102)[0]
                elif c == 5:
                    fcs_max_lock = oth[idx + 0x102]
                    fcs_lock_speed = struct.unpack_from("<H", oth, idx + 0x104)[0]
                    fcs_sight_w = struct.unpack_from("<H", oth, idx + 0x10C)[0]
                    fcs_sight_h = struct.unpack_from("<H", oth, idx + 0x10E)[0]
                    fcs_lock_range = struct.unpack_from("<f", oth, idx + 0x110)[0]
                elif c == 6:
                    en_output = struct.unpack_from("<H", oth, idx + 0x100)[0]
                    max_charge = struct.unpack_from("<H", oth, idx + 0x102)[0]
                    gen_redzone = struct.unpack_from("<H", oth, idx + 0x104)[0]
                elif c == 7:
                    cooling = struct.unpack_from("<H", oth, idx + 0x100)[0]
                    forced_cooling = struct.unpack_from("<H", oth, idx + 0x102)[0]
                elif c == 8:
                    weapon_block_rel = 0x120
                elif c == 10 and sub in (1, 5, 9, 19):
                    weapon_block_rel = 0x130
                elif c == 11:
                    weapon_block_rel = 0x130
                elif c == 12:
                    if sub == 1:
                        blade_en_drain = struct.unpack_from("<H", oth, idx + 0x106)[0]
                        blade_length = struct.unpack_from("<H", oth, idx + 0x10A)[0]
                        weapon_damage = struct.unpack_from("<H", oth, idx + 0x10E)[0]
                    elif sub != 30:
                        weapon_block_rel = 0x150
                elif c == 13:
                    op_slot_cost = struct.unpack_from("<H", oth, idx + 0x100)[0]

                if weapon_block_rel >= 0 and idx + weapon_block_rel + 0x20 <= len(oth):
                    wb = idx + weapon_block_rel
                    weapon_ammo = struct.unpack_from("<H", oth, wb + 0x04)[0]
                    weapon_ammo_cost = struct.unpack_from("<H", oth, wb + 0x06)[0]
                    weapon_reload = oth[wb + 0x10]
                    weapon_damage = struct.unpack_from("<H", oth, wb + 0x1A)[0]
                    weapon_heat = struct.unpack_from("<H", oth, wb + 0x1C)[0]
                    if wb + 0x3C <= len(oth):
                        weapon_velocity = struct.unpack_from("<f", oth, wb + 0x34)[0]
                        weapon_range = struct.unpack_from("<f", oth, wb + 0x38)[0]

                if weapon_block2_rel >= 0 and idx + weapon_block2_rel + 0x20 <= len(oth):
                    wb2 = idx + weapon_block2_rel
                    weapon_mode2_ammo = struct.unpack_from("<H", oth, wb2 + 0x04)[0]
                    weapon_mode2_cost = struct.unpack_from("<H", oth, wb2 + 0x06)[0]
                    weapon_mode2_reload = oth[wb2 + 0x10]
                    weapon_mode2_damage = struct.unpack_from("<H", oth, wb2 + 0x1A)[0]
                    weapon_mode2_heat = struct.unpack_from("<H", oth, wb2 + 0x1C)[0]
                    if wb2 + 0x3C <= len(oth):
                        weapon_mode2_velocity = struct.unpack_from("<f", oth, wb2 + 0x34)[0]
                        weapon_mode2_range = struct.unpack_from("<f", oth, wb2 + 0x38)[0]

                cat3000_price_off = rec_off + 28
                cat3000_name_off = rec_off + 9
                cat3026_price_off = map3026.get((c, pidx), -1)
                cat3026_name_off = (cat3026_price_off - 19) if cat3026_price_off >= 0 else -1
                oth_base_off = oth_chunk_off + idx
                oth_price_off = oth_base_off + 0x24
                lst3000_price_off = -1
                if pidx < l_cnt:
                    cand_off = LST_3000_SUB2_OFF + l_off + pidx * 0x18 + 20
                    if price > 0 and struct.unpack_from("<I", b3000, cand_off)[0] == price:
                        lst3000_price_off = cand_off

                combat_bnd_id = -1
                combat_wb_off = -1
                combat_wb2_off = -1
                combat_orig_range = 0.0
                combat_orig_mode2_range = 0.0
                if weapon_block_rel >= 0 and c in COMBAT_WPN_BND_BASE:
                    cbid = COMBAT_WPN_BND_BASE[c] + pidx
                    if cbid in iso.bnd and iso.bnd[cbid].size >= 0x80:
                        cbnd = iso.read_bnd(cbid)
                        off0 = struct.unpack_from("<I", cbnd, 4)[0]
                        if off0 + 0x3C <= len(cbnd):
                            c_ammo = struct.unpack_from("<H", cbnd, off0 + 0x04)[0]
                            c_dmg = struct.unpack_from("<H", cbnd, off0 + 0x1A)[0]
                            if c_ammo == weapon_ammo and c_dmg == weapon_damage:
                                combat_bnd_id = cbid
                                combat_wb_off = off0
                                combat_orig_range = struct.unpack_from("<f", cbnd, off0 + 0x38)[0]
                                if weapon_block2_rel >= 0 and off0 + 0x80 + 0x3C <= len(cbnd):
                                    c2_ammo = struct.unpack_from("<H", cbnd, off0 + 0x80 + 0x04)[0]
                                    c2_dmg = struct.unpack_from("<H", cbnd, off0 + 0x80 + 0x1A)[0]
                                    if c2_ammo == weapon_mode2_ammo and c2_dmg == weapon_mode2_damage:
                                        combat_wb2_off = off0 + 0x80
                                        combat_orig_mode2_range = struct.unpack_from("<f", cbnd, off0 + 0x80 + 0x38)[0]

                part = Part(
                    cat=c,
                    pidx=pidx,
                    sub=sub,
                    model=mdl,
                    name=name,
                    type_label=tp_label,
                    price=price,
                    weight=wt,
                    en_drain=en,
                    ap=ap,
                    max_weight=max_weight,
                    max_leg_weight=max_leg_weight,
                    en_output=en_output,
                    max_charge=max_charge,
                    cooling=cooling,
                    bnd_id=bid,
                    oth_price_off=oth_price_off,
                    cat3000_price_off=cat3000_price_off,
                    cat3026_price_off=cat3026_price_off,
                    lst3000_price_off=lst3000_price_off,
                    oth_base_off=oth_base_off,
                    shell_def=shell_def,
                    en_def=en_def,
                    part_cooling=part_cooling,
                    core_op_slots=core_op_slots,
                    move_speed=move_speed,
                    boost_power=boost_power,
                    boost_drain=boost_drain,
                    gen_redzone=gen_redzone,
                    forced_cooling=forced_cooling,
                    op_slot_cost=op_slot_cost,
                    weapon_block_rel=weapon_block_rel,
                    weapon_block2_rel=weapon_block2_rel,
                    weapon_ammo=weapon_ammo,
                    weapon_ammo_cost=weapon_ammo_cost,
                    weapon_reload=weapon_reload,
                    weapon_damage=weapon_damage,
                    weapon_heat=weapon_heat,
                    blade_en_drain=blade_en_drain,
                    weapon_mode2_ammo=weapon_mode2_ammo,
                    weapon_mode2_damage=weapon_mode2_damage,
                    weapon_mode2_reload=weapon_mode2_reload,
                    weapon_mode2_cost=weapon_mode2_cost,
                    weapon_mode2_heat=weapon_mode2_heat,
                    ob_thrust=ob_thrust,
                    ob_en_drain=ob_en_drain,
                    fcs_max_lock=fcs_max_lock,
                    fcs_lock_speed=fcs_lock_speed,
                    fcs_sight_w=fcs_sight_w,
                    fcs_sight_h=fcs_sight_h,
                    fcs_lock_range=fcs_lock_range,
                    blade_length=blade_length,
                    weapon_velocity=weapon_velocity,
                    weapon_range=weapon_range,
                    weapon_mode2_velocity=weapon_mode2_velocity,
                    weapon_mode2_range=weapon_mode2_range,
                    cat3000_name_off=cat3000_name_off,
                    cat3026_name_off=cat3026_name_off,
                    oth_raw_name=oth_raw_name,
                    combat_bnd_id=combat_bnd_id,
                    combat_wb_off=combat_wb_off,
                    combat_wb2_off=combat_wb2_off,
                    combat_orig_range=combat_orig_range,
                    combat_orig_mode2_range=combat_orig_mode2_range,
                )
                parts_by_key[part.key] = part
                parts_by_cat[c].append(part)
            pos += cnt * 0x20

        def _scan_opponent_ac_bnds(lo: int, hi: int) -> List[int]:
            found_bnds: List[int] = []
            for bid in range(lo, hi + 1):
                if bid not in iso.bnd or iso.bnd[bid].size < 0x80:
                    continue
                hdr = iso.read_bnd_slice(bid, 0, 28)
                slots = struct.unpack_from("<14H", hdr, 0)
                if not all((SLOT_TO_CAT[si], slots[si]) in parts_by_key for si in (0, 1, 2, 3, 5, 6, 7)):
                    continue
                if not all(slots[si] == 0 or (SLOT_TO_CAT[si], slots[si]) in parts_by_key for si in (4, 8, 9, 10, 11, 12, 13)):
                    continue
                found_bnds.append(bid)
            return found_bnds

        arena_ac_bnds = _scan_opponent_ac_bnds(*ARENA_AC_BND_RANGE)
        mission_ac_bnds = _scan_opponent_ac_bnds(*MISSION_AC_BND_RANGE)
        raw_opponent_ac_headers = {
            bid: bytes(iso.read_bnd_slice(bid, 0, 0x80))
            for bid in (arena_ac_bnds + mission_ac_bnds)
        }
        raw_opponent_op_masks = {
            bid: struct.unpack_from("<2I", raw_opponent_ac_headers[bid], 0x70)
            for bid in (arena_ac_bnds + mission_ac_bnds)
        }
        raw_opponent_ai_blocks = {
            bid: bytes(iso.read_bnd_slice(bid, AI_BLOCK_OFF, AI_BLOCK_SIZE))
            for bid in (arena_ac_bnds + mission_ac_bnds)
            if iso.bnd[bid].size >= AI_BLOCK_OFF + AI_BLOCK_SIZE
        }
        raw_standalone_ai_bnds = {
            bid: bytes(iso.read_bnd(bid))
            for bid in range(5500, 5700)
            if bid in iso.bnd and iso.bnd[bid].size == AI_BLOCK_SIZE
        }
        raw_mission_bonus_bnds = {
            bid: bytes(iso.read_bnd(bid))
            for bid in range(2200, 2260)
            if bid in iso.bnd and iso.bnd[bid].size == 1088
        }
        raw_arena_7000 = bytes(iso.read_bnd(BND_ARENA_ROSTER_ID))
        raw_arena_bios = {
            ARENA_BIO_BND_START + idx: bytes(iso.read_bnd(ARENA_BIO_BND_START + idx))
            for idx in range(ARENA_LADDER_COUNT)
        }
        raw_mail_3009 = bytes(iso.read_bnd(BND_MAIL_ID))
        raw_mission_2000 = bytes(iso.read_bnd(BND_MISSION_INFO_ID))
        missions: List[MissionInfo] = []
        for mi in range(len(raw_mission_2000) // MISSION_REC_SIZE):
            moff = mi * MISSION_REC_SIZE
            mrec = raw_mission_2000[moff: moff + MISSION_REC_SIZE]
            mtitle = mrec[:32].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
            if mtitle:
                mpay = struct.unpack_from("<I", mrec, MISSION_PAY_OFF)[0]
                missions.append(MissionInfo(index=mi, title=mtitle, base_pay=mpay, rec_off=moff))

        raw_enemy_sub0, raw_enemy_sub1, non_ac_enemies = load_non_ac_enemies_from_iso(iso)

    # Parse vanilla shop tiers (preserving unique keys)
    t0 = parse_shop_tier_table(elf, SHOP_TIER_VAS[0])
    t1 = parse_shop_tier_table(elf, SHOP_TIER_VAS[1])
    t2 = parse_shop_tier_table(elf, SHOP_TIER_VAS[2])
    shop_seen: Set[Tuple[int, int]] = set(t0) | set(t1) | set(t2)

    # Parse vanilla ID=3030 unlock records
    unlock_slots: List[Unlock3030Slot] = []
    unlock_seen: Set[Tuple[int, int]] = set()
    for r in range(128):
        off = r * 0x40
        b2 = b3030[off + 2]
        if 1 <= b2 <= 14:
            oc = b2 - 1
            opidx = b3030[off + 3]
            omode = b3030[off + 4]
            ocnt = b3030[off + 6]
            unlock_slots.append(Unlock3030Slot(r, oc, opidx, omode, ocnt))
            unlock_seen.add((oc, opidx))

    # Remaining playable parts are the 67 mission hidden / secret / arena parts
    hidden_parts = [
        p for k, p in sorted(parts_by_key.items())
        if k not in shop_seen and k not in unlock_seen
    ]

    starter_slots = list(struct.unpack_from("<14H", b3002, 0))
    vanilla_starter_slot_prices: Dict[int, int] = {}
    for slot_idx, pidx in enumerate(starter_slots):
        if pidx != 0:
            vanilla_starter_slot_prices[slot_idx] = parts_by_key[(SLOT_TO_CAT[slot_idx], pidx)].price

    return GamePartsDatabase(
        parts_by_key=parts_by_key,
        parts_by_cat=parts_by_cat,
        vanilla_shop_tiers=(t0, t1, t2),
        vanilla_unlock_3030=unlock_slots,
        vanilla_hidden_parts=hidden_parts,
        vanilla_starter_slots=starter_slots,
        vanilla_starter_slot_prices=vanilla_starter_slot_prices,
        iso_path=abs_iso_path,
        raw_starter_3002=b3002,
        raw_starter_3090=b3090,
        raw_unlock_3030=b3030,
        raw_catalog_3000=b3000,
        raw_catalog_3026=b3026,
        arena_ac_bnds=arena_ac_bnds,
        mission_ac_bnds=mission_ac_bnds,
        raw_arena_7000=raw_arena_7000,
        raw_arena_bios=raw_arena_bios,
        raw_mail_3009=raw_mail_3009,
        raw_opponent_ac_headers=raw_opponent_ac_headers,
        missions=missions,
        raw_mission_2000=raw_mission_2000,
        raw_opponent_ai_blocks=raw_opponent_ai_blocks,
        raw_opponent_op_masks=raw_opponent_op_masks,
        raw_standalone_ai_bnds=raw_standalone_ai_bnds,
        raw_mission_bonus_bnds=raw_mission_bonus_bnds,
        raw_enemy_sub0=raw_enemy_sub0,
        raw_enemy_sub1=raw_enemy_sub1,
        non_ac_enemies=non_ac_enemies,
    )
