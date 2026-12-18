"""Seeded progression randomizer logic, Wild chaos modes, and legal AC generators."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
import hashlib
import random
import secrets
from typing import Dict, List, Optional, Set, Tuple

from .analyzer import SeedDifficultyReport, analyze_seed
from .paint import generate_paint_bytes
from .parts_db import (
    AMMO_MODES,
    ARENA_AC_B49_BASE,
    ARENA_BIO_BND_START,
    ARENA_LADDER_COUNT,
    BALLISTICS_MODES,
    CHAOS_LEVELS,
    ECONOMY_MODES,
    FCS_CHAOS_MODES,
    MANUFACTURERS,
    MODE_PRESETS,
    NAME_TAG_MODES,
    OP_SLOT_MODES,
    PAINT_THEMES,
    PHYSICS_MODES,
    POVERTY_EXTRA_SLOT_CAP,
    SHOP_CURVES,
    SHOP_DRIP_MODES,
    SHOP_TIER_PACES,
    STARTER_ARCHETYPES,
    STARTER_LEG_TYPES,
    WEAPON_SHUFFLE_MODES,
    GamePartsDatabase,
    Part,
    Unlock3030Slot,
)
from .plando import PlandoSpec, load_plando
from .stats_chaos import StatDeltaSummary, apply_stat_chaos


OP_INTENSIFY_KEY: Tuple[int, int] = (13, 16)
_CURSED_SEED_SHA256 = "f2f8d0d580edfafda2c2c9f8d5b229cf125771040ad2e1a003201e4cc38bd122"

_CURATED_BURIED_GODS: frozenset[str] = frozenset({
    "CGP-ROZ", "MGP-VE905", "KGP-ZXV1", "MGP-VEXM",
    "RIX-CR10", "RMR-SA44", "RIX-CR11",
    "MBT-NI/GULL", "MBT-OX/E9", "CBT-FLEET", "MBT-NI/MARE",
    "CHD-MISTEYE", "CHD-SKYEYE", "MCM-MI/008", "MCL-SS/RAY", "MCL-SS/ORCA", "MCH-MX/GROA", "CCH-04-EOC",
    "MWG-KARASAWA", "MLB-MOONLIGHT", "MLB-HALBERD",
    "MWG-MG/1000", "MWG-MG/800", "MWG-MG/700H", "CWG-MG-500", "MWG-MG/FINGER", "MWG-MG/350",
    "CWG-MGL-150", "MWG-MGL/300",
    "MWG-XCW/90", "MWG-XCW/PK", "MWG-XCB/75", "MWG-XCD/100", "MWG-KP/150", "MWG-KP/180",
    "CWC-CNG-500", "CWC-CNG-300", "CWC-SLU-64", "CWC-SLU-44", "MWC-LQ/35", "MWC-LQ/80",
    "KAW-SAMURAI2",
    "OP-INTENSIFY", "OP-E/CND", "OP-E-LAP", "OP-E-LAI", "OP-SP/E++", "OP-L/TRN", "OP-S/STAB",
})

_CURATED_T0_BAN: frozenset[str] = _CURATED_BURIED_GODS | frozenset({
    "CWG-MG-250", "CWG-MG-300", "MWG-XCD/70", "MWG-XCP/150",
    "MWG-KP/120", "MWG-DKP/100", "MWG-DKP/90", "MWG-KPL/150", "MWG-KPL/100",
    "CWC-CNG-220", "CWB-DC-150", "MWC-LQ/15", "MWC-IR./50", "MWC-IR./20",
    "CWM-TITAN", "CWM-GIGAS", "MWX-LANZAR", "MWX-MX/STRING",
    "CWX-DM-60-1", "CWX-DM-48-1", "CWX-DM-32-1",
    "CAW-TITAN4", "CAW-SDBZ-108", "MAW-LIC/50",
    "CWG-RF-200", "MWG-RF/220", "MWG-RF/300", "MWG-RF/220H",
    "CWG-ARF-180", "CWG-ARF-120", "MWG-RFL/150", "KWG-ARFL150",
    "CWG-SRF-80", "CWG-SRF-80R", "CWG-SRF-100", "MWG-SRFX/70",
})

_CURATED_T0_ESCAPE: Tuple[str, ...] = (
    "CWG-HG-80", "CLB-LS-1551", "CWG-RF-160", "CWG-GS-72", "CWM-S40-1"
)


@dataclass(frozen=True)
class RandomizerConfig:
    seed: str = ""
    en_margin: int = 1200
    allow_weapon_arms: bool = True
    allow_tank_hover: bool = True
    poverty_mode: bool = False
    respect_shop_quantities: bool = False
    starter_back_second_copy: bool = True
    op_intensify_hidden_only: bool = False
    require_lockon_weapon: bool = False
    randomize_starter_extras: bool = False
    randomize_prices: bool = False
    weighted_tiers: bool = False
    starter_leg_type: str = "any"
    # Wild Edition v2.0 options
    shop_curve: str = "vanilla"
    shuffle_unlock_modes: bool = False
    fast_unlocks: bool = False
    starter_stash_count: int = 0
    start_with_opi: bool = False
    starter_archetype: str = "standard"
    manufacturer: str = "any"
    paint_theme: str = "vanilla"
    frame_chaos: str = "off"
    weapon_chaos: str = "off"
    ammo_mode: str = "vanilla"
    economy_mode: str = "vanilla"
    op_slot_mode: str = "vanilla"
    randomize_arena_acs: bool = False
    randomize_arena_paint: bool = False
    randomize_mission_acs: bool = False
    plando_path: str = ""
    no_spoiler: bool = False
    json_spoiler: bool = False
    # Ultra Edition v3.0 options
    mode_preset: str = "custom"
    fcs_chaos: str = "off"
    weapon_stat_shuffle: str = "off"
    ballistics_mode: str = "off"
    physics_mode: str = "vanilla"
    name_tag_mode: str = "off"
    shop_tier_pace: str = "vanilla"
    shop_unlock_every: int = 2
    shop_unlock_count: int = 10
    shop_drip_mode: str = "off"
    shuffle_arena_ranks: bool = False
    html_spoiler: bool = True


@dataclass(frozen=True)
class StarterAcBuild:
    head: Part
    core: Part
    arms: Part
    legs: Part
    booster: Optional[Part]
    fcs: Part
    generator: Part
    radiator: Part
    r_back: Optional[Part]
    l_back: Optional[Part]
    r_arm: Optional[Part]
    l_arm: Optional[Part]
    inside: Optional[Part] = None
    extension: Optional[Part] = None

    @property
    def slots(self) -> List[int]:
        return [
            self.head.pidx,
            self.core.pidx,
            self.arms.pidx,
            self.legs.pidx,
            self.booster.pidx if self.booster else 0,
            self.fcs.pidx,
            self.generator.pidx,
            self.radiator.pidx,
            self.inside.pidx if self.inside else 0,
            self.extension.pidx if self.extension else 0,
            self.r_back.pidx if self.r_back else 0,
            self.l_back.pidx if self.l_back else 0,
            self.r_arm.pidx if self.r_arm else 0,
            self.l_arm.pidx if self.l_arm else 0,
        ]

    @property
    def equipped_slot_parts(self) -> List[Tuple[int, Part]]:
        items: List[Tuple[int, Part]] = [
            (0, self.head),
            (1, self.core),
            (2, self.arms),
            (3, self.legs),
            (5, self.fcs),
            (6, self.generator),
            (7, self.radiator),
        ]
        for slot_idx, opt in (
            (4, self.booster),
            (8, self.inside),
            (9, self.extension),
            (10, self.r_back),
            (11, self.l_back),
            (12, self.r_arm),
            (13, self.l_arm),
        ):
            if opt is not None:
                items.append((slot_idx, opt))
        return items

    @property
    def equipped_parts(self) -> List[Part]:
        return [p for _, p in self.equipped_slot_parts]

    @property
    def arm_back_parts(self) -> List[Part]:
        items: List[Part] = []
        if self.arms.is_weapon_arms:
            items.append(self.arms)
        for p in (self.r_arm, self.l_arm, self.r_back, self.l_back):
            if p is not None:
                items.append(p)
        return items

    @property
    def arm_back_count(self) -> int:
        return len(self.arm_back_parts)

    @property
    def weapon_count(self) -> int:
        return sum(1 for p in self.arm_back_parts if p.is_weapon)

    @property
    def lockon_firearm_count(self) -> int:
        return sum(1 for p in self.arm_back_parts if p.is_lockon_firearm)

    @property
    def arm_back_weight(self) -> int:
        total = 0
        for p in (self.r_arm, self.l_arm, self.r_back, self.l_back):
            if p is not None:
                total += p.weight
        return total

    @property
    def extras_weight(self) -> int:
        return (self.inside.weight if self.inside else 0) + (self.extension.weight if self.extension else 0)

    @property
    def core_load(self) -> int:
        return self.head.weight + self.arms.weight + self.arm_back_weight + self.extras_weight

    @property
    def leg_load(self) -> int:
        booster_wt = self.booster.weight if self.booster else 0
        return (
            self.head.weight
            + self.core.weight
            + self.arms.weight
            + booster_wt
            + self.fcs.weight
            + self.generator.weight
            + self.radiator.weight
            + self.arm_back_weight
            + self.extras_weight
        )

    @property
    def total_en_drain(self) -> int:
        return sum(p.en_drain for p in self.equipped_parts)

    @property
    def en_surplus(self) -> int:
        return self.generator.en_output - self.total_en_drain

    @property
    def total_ap(self) -> int:
        return self.head.ap + self.core.ap + self.arms.ap + self.legs.ap


@dataclass
class RandomizerResult:
    seed: str
    config: RandomizerConfig
    starter_ac: StarterAcBuild
    shop_tiers: Tuple[List[Part], List[Part], List[Part]]
    unlock_3030_map: List[Tuple[Unlock3030Slot, Part]]
    hidden_map: List[Tuple[Part, Part]]
    price_overrides: Dict[Tuple[int, int], int]
    effective_parts: Dict[Tuple[int, int], Part] = field(default_factory=dict)
    stat_sub_patches: Dict[int, List[Tuple[int, bytes, bytes]]] = field(default_factory=dict)
    stat_highlights: List[str] = field(default_factory=list)
    starter_paint: Optional[bytes] = None
    starter_stash: List[Part] = field(default_factory=list)
    unlock_3030_modes: Dict[int, int] = field(default_factory=dict)
    arena_ac_overrides: Dict[int, Tuple[Optional[bytes], Optional[bytes], int]] = field(default_factory=dict)
    mission_ac_overrides: Dict[int, Tuple[Optional[bytes], Optional[bytes], int]] = field(default_factory=dict)
    difficulty: Optional[SeedDifficultyReport] = None
    weapon_shuffle_map: Dict[Tuple[int, int], str] = field(default_factory=dict)
    name_overrides: Dict[Tuple[int, int], str] = field(default_factory=dict)
    stat_deltas: Dict[Tuple[int, int], StatDeltaSummary] = field(default_factory=dict)
    arena_ladder_order: List[int] = field(default_factory=list)
    arena_ladder_summary: List[Tuple[int, str, str, int]] = field(default_factory=list)
    arena_bio_overrides: Dict[int, Tuple[str, str]] = field(default_factory=dict)
    extra_shop_waves: List[Tuple[int, int, List[Part]]] = field(default_factory=list)
    drip_shop_unlocks: List[Tuple[int, int, Part]] = field(default_factory=list)
    shop_wave_missions: Tuple[int, int] = (10, 23)


def normalize_seed(seed: str) -> str:
    s = (seed or "").strip()
    return s if s else secrets.token_hex(4).upper()


def _rng_from_seed(seed: str) -> random.Random:
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def _resolve_economy_mode(config: RandomizerConfig) -> Tuple[str, bool, bool]:
    econ = (config.economy_mode or "vanilla").strip().lower()
    if econ not in ECONOMY_MODES:
        raise ValueError(f"Unknown economy_mode: {config.economy_mode!r}")
    if econ == "vanilla":
        if config.poverty_mode and config.randomize_prices:
            econ = "poverty_chaos"
        elif config.poverty_mode:
            econ = "poverty"
        elif config.randomize_prices:
            econ = "chaos_prices"
    eff_poverty = econ in ("poverty", "poverty_chaos")
    eff_rand_prices = econ != "vanilla"
    return econ, eff_poverty, eff_rand_prices


def _is_legal_starter(
    ac: StarterAcBuild,
    en_margin: int,
    require_lockon_weapon: bool = False,
    archetype: str = "standard",
) -> bool:
    if ac.legs.is_no_booster_legs:
        if ac.booster is not None:
            return False
    else:
        if ac.booster is None:
            return False

    if ac.arms.is_weapon_arms:
        if ac.r_arm is not None or ac.l_arm is not None:
            return False
    if ac.r_back is not None and ac.r_back.is_dual_back and ac.l_back is not None:
        return False
    if ac.r_back is not None and ac.l_back is not None and ac.r_back.key == ac.l_back.key:
        return False

    arch = (archetype or "standard").strip().lower()
    if arch == "one_gun_wonder":
        if not (1 <= ac.arm_back_count <= 4):
            return False
        if ac.weapon_count != 1:
            return False
    else:
        if not (3 <= ac.arm_back_count <= 4):
            return False
        if ac.weapon_count < 2:
            return False

    if arch == "oops_all_rockets":
        if ac.lockon_firearm_count > 0:
            return False
    elif arch == "blade_dancer":
        if ac.l_arm is None or ac.l_arm.cat != 12 or ac.l_arm.sub != 1:
            return False
        if require_lockon_weapon and ac.lockon_firearm_count < 1:
            return False
    else:
        if require_lockon_weapon and ac.lockon_firearm_count < 1:
            return False

    if arch == "full_arsenal":
        if ac.inside is None or ac.extension is None:
            return False
        expected_ab = 3 if ac.arms.is_weapon_arms or (ac.r_back and ac.r_back.is_dual_back) else 4
        if ac.arm_back_count < expected_ab:
            return False

    if ac.leg_load > ac.legs.max_leg_weight:
        return False
    if ac.core_load > ac.core.max_weight:
        return False
    if ac.en_surplus < en_margin:
        return False
    return True


def _effective_parts_by_cat(eff_parts: Dict[Tuple[int, int], Part]) -> Dict[int, List[Part]]:
    by_cat: Dict[int, List[Part]] = {c: [] for c in range(14)}
    for k in sorted(eff_parts.keys()):
        by_cat[k[0]].append(eff_parts[k])
    return by_cat


def generate_starter_ac(
    db: GamePartsDatabase,
    rng: random.Random,
    config: RandomizerConfig,
    eff_parts: Dict[Tuple[int, int], Part] | None = None,
    plando: PlandoSpec | None = None,
) -> StarterAcBuild:
    """Generate a legal, playable Starter AC matching frame, armament, archetype, and plando rules."""
    parts_map = eff_parts if eff_parts is not None else db.parts_by_key
    by_cat = _effective_parts_by_cat(parts_map)

    leg_preset = (config.starter_leg_type or "any").strip().lower()
    if leg_preset not in STARTER_LEG_TYPES:
        raise ValueError(f"Unknown starter_leg_type: {config.starter_leg_type!r}")
    arch = (config.starter_archetype or "standard").strip().lower()
    if arch not in STARTER_ARCHETYPES:
        raise ValueError(f"Unknown starter_archetype: {config.starter_archetype!r}")
    mfg = (config.manufacturer or "any").strip().lower()
    if mfg not in MANUFACTURERS:
        raise ValueError(f"Unknown manufacturer: {config.manufacturer!r}")

    pins = plando.starter if plando is not None else {}
    reserved_elsewhere: Set[Tuple[int, int]] = set()
    if plando is not None:
        reserved_elsewhere = (
            set(plando.starter_stash)
            | set(plando.tier0)
            | set(plando.tier1)
            | set(plando.tier2)
            | set(plando.unlock_3030.values())
            | set(plando.hidden.values())
        )

    def mfg_filter(pool: List[Part]) -> List[Part]:
        clean = [p for p in pool if p.key not in reserved_elsewhere]
        base = clean if clean else pool
        if mfg == "any":
            return base
        sub = [p for p in base if p.manufacturer == mfg]
        return sub if sub else base

    heads = mfg_filter(by_cat[0])
    cores = mfg_filter(by_cat[1])
    normal_arms = mfg_filter([p for p in by_cat[2] if not p.is_weapon_arms])
    weapon_arms = mfg_filter([p for p in by_cat[2] if p.is_weapon_arms])
    legs_pool = mfg_filter([
        p for p in by_cat[3]
        if p.matches_leg_preset(leg_preset)
        and (config.allow_tank_hover or leg_preset in ("tank", "hover") or not p.is_no_booster_legs)
    ])
    if not legs_pool:
        raise RuntimeError(f"No legs match starter_leg_type={leg_preset!r}")

    boosters = mfg_filter(by_cat[4])
    fcs_pool = mfg_filter(by_cat[5])
    gens = mfg_filter(by_cat[6])
    rads = mfg_filter(by_cat[7])
    insides = mfg_filter(by_cat[8])
    extensions = mfg_filter(by_cat[9])

    single_backs = mfg_filter([p for p in by_cat[10] if p.is_single_back])
    dual_backs = mfg_filter([p for p in by_cat[10] if p.is_dual_back])
    r_arms = mfg_filter(by_cat[11])
    l_arms = mfg_filter(by_cat[12])
    l_blades = [p for p in by_cat[12] if p.cat == 12 and p.sub == 1]

    if arch == "oops_all_rockets":
        non_lockon_backs = [p for p in single_backs if not p.is_lockon_firearm]
        non_lockon_r = [p for p in r_arms if not p.is_lockon_firearm] or [p for p in by_cat[11] if not p.is_lockon_firearm]
        non_lockon_l = [p for p in l_arms if not p.is_lockon_firearm] or [p for p in by_cat[12] if not p.is_lockon_firearm]
        non_lockon_dual = [p for p in dual_backs if not p.is_lockon_firearm]
        non_lockon_wa = [p for p in weapon_arms if not p.is_lockon_firearm]
    else:
        non_lockon_backs = single_backs
        non_lockon_r = r_arms
        non_lockon_l = l_arms
        non_lockon_dual = dual_backs
        non_lockon_wa = weapon_arms

    single_back_weapons = [p for p in non_lockon_backs if p.is_weapon]
    use_extras = config.randomize_starter_extras or (arch == "full_arsenal")

    def _pin_part(slot_name: str) -> Tuple[bool, Optional[Part]]:
        if slot_name not in pins:
            return False, None
        k = pins[slot_name]
        return True, (parts_map[k] if k is not None else None)

    has_lockon_flag = config.require_lockon_weapon and (arch not in ("oops_all_rockets",))

    for attempt in range(16000):
        p_leg_set, p_leg = _pin_part("legs")
        legs = p_leg if p_leg_set else rng.choice(legs_pool)

        p_bst_set, p_bst = _pin_part("booster")
        booster = p_bst if p_bst_set else (None if legs.is_no_booster_legs else rng.choice(boosters))

        p_core_set, p_core = _pin_part("core")
        core = p_core if p_core_set else rng.choice(cores)

        p_head_set, p_head = _pin_part("head")
        head = p_head if p_head_set else rng.choice(heads)

        p_arms_set, p_arms = _pin_part("arms")
        if p_arms_set:
            arms = p_arms
        elif arch == "blade_dancer":
            arms = rng.choice(normal_arms)
        elif config.allow_weapon_arms and non_lockon_wa and rng.random() < 0.25:
            arms = rng.choice(non_lockon_wa)
        else:
            arms = rng.choice(normal_arms)

        p_fcs_set, p_fcs = _pin_part("fcs")
        fcs = p_fcs if p_fcs_set else rng.choice(fcs_pool)

        p_gen_set, p_gen = _pin_part("generator")
        gen = p_gen if p_gen_set else rng.choice(gens)

        p_rad_set, p_rad = _pin_part("radiator")
        rad = p_rad if p_rad_set else rng.choice(rads)

        p_in_set, p_in = _pin_part("inside")
        p_ex_set, p_ex = _pin_part("extension")
        inside = p_in if p_in_set else (rng.choice(insides) if use_extras else None)
        extension = p_ex if p_ex_set else (rng.choice(extensions) if use_extras else None)

        if arch == "glass_cannon" and config.frame_chaos == "off" and attempt < 12000:
            if (head.ap + core.ap + arms.ap + legs.ap) > 8300:
                continue
        elif arch == "juggernaut" and config.frame_chaos == "off" and attempt < 12000:
            if (head.ap + core.ap + arms.ap + legs.ap) < 9000:
                continue

        extras_wt = (inside.weight if inside else 0) + (extension.weight if extension else 0)
        extras_en = (inside.en_drain if inside else 0) + (extension.en_drain if extension else 0)

        frame_load = (
            head.weight
            + core.weight
            + arms.weight
            + (booster.weight if booster else 0)
            + fcs.weight
            + gen.weight
            + rad.weight
            + extras_wt
        )
        frame_en = (
            head.en_drain
            + core.en_drain
            + arms.en_drain
            + (booster.en_drain if booster else 0)
            + fcs.en_drain
            + gen.en_drain
            + rad.en_drain
            + extras_en
        )

        # Quick prune before sampling weapons
        if frame_load + 100 > legs.max_leg_weight:
            continue
        if head.weight + arms.weight + extras_wt + 100 > core.max_weight:
            continue
        if gen.en_output - frame_en < config.en_margin:
            continue

        p_ra_set, p_ra = _pin_part("r_arm")
        p_la_set, p_la = _pin_part("l_arm")
        p_rb_set, p_rb = _pin_part("r_back")
        p_lb_set, p_lb = _pin_part("l_back")

        if any((p_ra_set, p_la_set, p_rb_set, p_lb_set)):
            r_arm = p_ra if p_ra_set else (None if arms.is_weapon_arms else rng.choice(non_lockon_r))
            l_arm = p_la if p_la_set else (None if arms.is_weapon_arms else rng.choice(non_lockon_l))
            r_back = p_rb if p_rb_set else rng.choice(non_lockon_backs)
            l_back = p_lb if p_lb_set else (
                None if (r_back is not None and r_back.is_dual_back)
                else rng.choice([b for b in non_lockon_backs if r_back is None or b.key != r_back.key])
            )
        elif arms.is_weapon_arms:
            r_arm = None
            l_arm = None
            w_back = rng.choice(single_back_weapons)
            other_backs = [p for p in non_lockon_backs if p.key != w_back.key]
            second_back = rng.choice(other_backs)
            if rng.random() < 0.5:
                r_back, l_back = w_back, second_back
            else:
                r_back, l_back = second_back, w_back
        elif arch == "one_gun_wonder":
            non_wpn_backs = [p for p in non_lockon_backs if not p.is_weapon]
            non_wpn_l = [p for p in non_lockon_l if not p.is_weapon]
            slot_choice = rng.choice(("r_arm", "r_back", "l_arm"))
            r_arm = rng.choice(r_arms) if slot_choice == "r_arm" else None
            l_arm = rng.choice([p for p in l_arms if p.is_weapon]) if slot_choice == "l_arm" else (rng.choice(non_wpn_l) if non_wpn_l and rng.random() < 0.5 else None)
            r_back = rng.choice(single_back_weapons) if slot_choice == "r_back" else (rng.choice(non_wpn_backs) if non_wpn_backs and rng.random() < 0.5 else None)
            l_back = None
        elif arch == "blade_dancer":
            l_arm = rng.choice(l_blades)
            if rng.random() < 0.5:
                r_arm = rng.choice(r_arms)
                r_back, l_back = rng.sample(single_backs, 2)
            else:
                r_arm = rng.choice(r_arms) if rng.random() < 0.6 else None
                r_back, l_back = rng.sample(single_backs, 2)
        else:
            target_count = 4 if arch == "full_arsenal" else rng.choice((3, 4))
            r_arm = None
            l_arm = None
            r_back = None
            l_back = None
            if target_count == 3:
                if non_lockon_dual and rng.random() < 0.15:
                    r_back = rng.choice(non_lockon_dual)
                    r_arm = rng.choice(non_lockon_r)
                    l_arm = rng.choice(non_lockon_l)
                else:
                    mode = rng.choice(("two_arms_one_back", "one_arm_two_backs"))
                    if mode == "two_arms_one_back":
                        r_arm = rng.choice(non_lockon_r)
                        l_arm = rng.choice(non_lockon_l)
                        r_back = rng.choice(non_lockon_backs)
                    else:
                        if rng.random() < 0.6:
                            r_arm = rng.choice(non_lockon_r)
                        else:
                            l_arm = rng.choice(non_lockon_l)
                        r_back, l_back = rng.sample(non_lockon_backs, 2)
            else:
                r_arm = rng.choice(non_lockon_r)
                l_arm = rng.choice(non_lockon_l)
                r_back, l_back = rng.sample(non_lockon_backs, 2)

        candidate = StarterAcBuild(
            head=head,
            core=core,
            arms=arms,
            legs=legs,
            booster=booster,
            fcs=fcs,
            generator=gen,
            radiator=rad,
            r_back=r_back,
            l_back=l_back,
            r_arm=r_arm,
            l_arm=l_arm,
            inside=inside,
            extension=extension,
        )
        if _is_legal_starter(
            candidate,
            config.en_margin,
            require_lockon_weapon=has_lockon_flag,
            archetype=arch,
        ):
            return candidate

    raise RuntimeError(
        f"Failed to generate a legal Starter AC (en_margin={config.en_margin}, legs={leg_preset}, archetype={arch}, mfg={mfg})."
    )


def _compute_price_overrides(
    db: GamePartsDatabase,
    starter_ac: StarterAcBuild,
    eff_econ: str,
    seed: str,
) -> Dict[Tuple[int, int], int]:
    overrides: Dict[Tuple[int, int], int] = {}
    if eff_econ == "vanilla":
        return overrides

    prng = _rng_from_seed(f"{seed}::PRICES")
    if eff_econ in ("chaos_prices", "poverty_chaos"):
        for p in sorted(db.parts_by_key.values(), key=lambda x: x.key):
            if p.price == 0:
                continue
            mult = prng.uniform(0.25, 2.50)
            new_p = max(1000, int(round((p.price * mult) / 100.0)) * 100)
            if new_p != p.price:
                overrides[p.key] = new_p
    elif eff_econ == "dollar_store":
        for p in sorted(db.parts_by_key.values(), key=lambda x: x.key):
            if p.price == 0:
                continue
            new_p = max(500, int(round((p.price * 0.10) / 100.0)) * 100)
            if new_p != p.price:
                overrides[p.key] = new_p
    elif eff_econ == "hyperinflation":
        for p in sorted(db.parts_by_key.values(), key=lambda x: x.key):
            if p.price == 0:
                continue
            mult = prng.uniform(1.50, 4.00)
            new_p = max(1000, int(round((p.price * mult) / 100.0)) * 100)
            if new_p != p.price:
                overrides[p.key] = new_p

    if eff_econ in ("poverty", "poverty_chaos"):
        for slot_idx, part in starter_ac.equipped_slot_parts:
            cap = db.vanilla_starter_slot_prices.get(slot_idx, POVERTY_EXTRA_SLOT_CAP)
            eff = min(part.price, cap)
            if eff != part.price:
                overrides[part.key] = eff
            else:
                overrides.pop(part.key, None)

    return overrides


def _weighted_scores(
    db: GamePartsDatabase,
    parts: List[Part],
    rng: random.Random,
) -> Dict[Tuple[int, int], float]:
    vt0 = set(db.vanilla_shop_tiers[0])
    vt1 = set(db.vanilla_shop_tiers[1])
    vt2 = set(db.vanilla_shop_tiers[2])
    scores: Dict[Tuple[int, int], float] = {}
    for p in parts:
        if p.key in vt0:
            base = 0.0
        elif p.key in vt1:
            base = 0.35
        elif p.key == OP_INTENSIFY_KEY:
            base = 1.0
        elif p.key in vt2:
            base = 0.70
        else:
            base = 0.85
        price_norm = min(1.0, p.price / 120_000.0)
        scores[p.key] = 0.50 * base + 0.50 * price_norm + rng.gauss(0.0, 0.35)
    return scores


def _compute_tier_targets(
    curve: str,
    total_shop: int,
    vanilla_t0_target: int,
    vanilla_t1_target: int,
) -> Tuple[int, int, int]:
    if total_shop < 3:
        raise ValueError(f"Not enough shop parts ({total_shop})")
    if curve == "vanilla":
        t0 = min(220, max(20, vanilla_t0_target))
        t1 = min(220, vanilla_t1_target, total_shop - t0)
        t2 = total_shop - t0 - t1
    elif curve == "starved":
        t0 = min(45, total_shop - 40)
        t1 = min(200, (total_shop - t0) // 2 + 20)
        t2 = total_shop - t0 - t1
    elif curve == "balanced":
        t0 = total_shop // 3
        t1 = total_shop // 3
        t2 = total_shop - t0 - t1
    elif curve == "open":
        t0 = min(210, max(20, total_shop - 40))
        t1 = (total_shop - t0) // 2
        t2 = total_shop - t0 - t1
    else:
        raise ValueError(f"Unknown shop_curve: {curve!r}")

    assert t0 + t1 + t2 == total_shop
    assert t0 <= 235 and t1 <= 235 and t2 <= 235, f"Shop tier buffer limit exceeded: {(t0, t1, t2)}"
    return t0, t1, t2


def _select_tier0_with_minimums(
    work_pool: List[Part],
    tier0_target: int,
    rng: random.Random,
    weighted_scores: Dict[Tuple[int, int], float] | None = None,
    pinned_tier0: List[Part] | None = None,
) -> Tuple[List[Part], List[Part]]:
    pool: Dict[Tuple[int, int], Part] = {p.key: p for p in work_pool}
    tier0: List[Part] = []

    def take_part(p: Part) -> None:
        if p.key in pool:
            del pool[p.key]
            tier0.append(p)

    for pp in pinned_tier0 or []:
        take_part(pp)

    def ensure_tier0(cat: int, target_count: int, pred=None) -> None:
        have = sum(1 for p in tier0 if p.cat == cat and (pred(p) if pred else True))
        need = max(0, target_count - have)
        if need == 0:
            return
        candidates = [
            p for p in pool.values()
            if p.cat == cat and (pred(p) if pred else True)
        ]
        if weighted_scores is not None:
            candidates.sort(key=lambda x: weighted_scores[x.key])
        else:
            rng.shuffle(candidates)
        for p in candidates[:need]:
            take_part(p)

    ensure_tier0(2, 2, lambda p: not p.is_weapon_arms)
    ensure_tier0(3, 2, lambda p: not p.is_no_booster_legs)
    ensure_tier0(3, 1, lambda p: p.max_leg_weight >= 5500)
    ensure_tier0(6, 1, lambda p: p.en_output >= 6500)

    ensure_tier0(0, 3)
    ensure_tier0(1, 2)
    ensure_tier0(2, 4)
    ensure_tier0(3, 6)
    ensure_tier0(4, 2)
    ensure_tier0(5, 2)
    ensure_tier0(6, 2)
    ensure_tier0(7, 2)
    ensure_tier0(10, 4, lambda p: p.is_weapon)
    ensure_tier0(11, 6, lambda p: p.is_weapon)
    ensure_tier0(12, 3, lambda p: p.is_weapon)
    ensure_tier0(13, 2)

    remaining = list(pool.values())
    if weighted_scores is not None:
        remaining.sort(key=lambda x: weighted_scores[x.key])
    else:
        rng.shuffle(remaining)

    need_t0 = tier0_target - len(tier0)
    if need_t0 < 0:
        raise RuntimeError(f"Tier 0 exceeded target {tier0_target}: got {len(tier0)}")

    tier0.extend(remaining[:need_t0])
    return tier0, remaining[need_t0:]


def _build_arena_ladder_shuffle(
    db: GamePartsDatabase,
    seed: str,
    enabled: bool,
) -> Tuple[List[int], List[Tuple[int, str, str, int]]]:
    """Permute the 41-opponent Arena ladder deterministically and extract summary metadata."""
    if not enabled or len(db.raw_arena_bios) < ARENA_LADDER_COUNT:
        return [], []
    rng = _rng_from_seed(f"{seed}::ARENA_LADDER")
    order = list(range(ARENA_LADDER_COUNT))
    rng.shuffle(order)
    summary: List[Tuple[int, str, str, int]] = []
    for new_idx, orig_idx in enumerate(order):
        bio = db.raw_arena_bios[ARENA_BIO_BND_START + orig_idx]
        pilot = bio[:24].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
        ac_name = bio[24:48].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
        summary.append((new_idx + 1, pilot, ac_name, orig_idx + 1))
    return order, summary


def _build_shuffled_opponents(
    db: GamePartsDatabase,
    target_bnds: List[int],
    seed: str,
    salt: str,
    shuffle_acs: bool,
    randomize_paint: bool,
    paint_bnds: List[int] | None = None,
) -> Dict[int, Tuple[Optional[bytes], Optional[bytes], int]]:
    """Shuffle vanilla 128-byte opponent AC headers across target BNDs (optionally overlaying paint)."""
    if not shuffle_acs and not randomize_paint:
        return {}
    rng = _rng_from_seed(f"{seed}::{salt}")
    paint_rng = _rng_from_seed(f"{seed}::{salt}::PAINT")
    out: Dict[int, Tuple[Optional[bytes], Optional[bytes], int]] = {}

    donor_map: Dict[int, int] = {}
    if shuffle_acs and target_bnds:
        donors = list(target_bnds)
        rng.shuffle(donors)
        donor_map = dict(zip(target_bnds, donors))

    all_bids = list(paint_bnds) if paint_bnds is not None else list(target_bnds)
    for bid in all_bids:
        if shuffle_acs and bid in donor_map:
            donor_bid = donor_map[bid]
            hdr = db.raw_opponent_ac_headers[donor_bid]
        else:
            donor_bid = bid
            hdr = None
        paint = generate_paint_bytes("random", paint_rng) if randomize_paint else None
        if hdr is not None or paint is not None:
            out[bid] = (hdr, paint, donor_bid)
    return out


def _randomize_curated_challenge(
    db: GamePartsDatabase,
    final_cfg: RandomizerConfig,
    rng: random.Random,
    eff_econ: str,
    eff_parts: Dict[Tuple[int, int], Part],
    stat_sub_patches: Dict[int, List[Tuple[int, bytes, bytes]]],
    stat_highlights: List[str],
) -> RandomizerResult:
    """Build the curated maximum-difficulty yet beatable challenge seed."""
    starter_ac = StarterAcBuild(
        head=eff_parts[(0, 14)],       # MHD-MX/BEE
        core=eff_parts[(1, 2)],        # MCM-MX/002
        arms=eff_parts[(2, 31)],       # CAH-67-BOLD
        legs=eff_parts[(3, 2)],        # MLM-MM/ORDER
        booster=eff_parts[(4, 1)],     # CBT-00-UN1
        fcs=eff_parts[(5, 1)],         # VREX-ST-2
        generator=eff_parts[(6, 1)],   # CGP-ROV6
        radiator=eff_parts[(7, 7)],    # RGI-KD99
        r_back=eff_parts[(10, 49)],    # CWR-S30
        l_back=eff_parts[(10, 27)],    # CM-AD-10
        r_arm=eff_parts[(11, 26)],     # KWB-SBR0X
        l_arm=eff_parts[(12, 9)],      # CES-ES-0001
    )
    if not _is_legal_starter(starter_ac, final_cfg.en_margin):
        raise RuntimeError(f"Curated Starter AC failed legality for en_margin={final_cfg.en_margin}")

    price_overrides = _compute_price_overrides(db, starter_ac, eff_econ, final_cfg.seed)
    all_parts = list(eff_parts.values())
    starter_keys = {p.key for p in starter_ac.equipped_parts}
    non_starter = [p for p in all_parts if p.key not in starter_keys]

    tier0_target = len(db.vanilla_shop_tiers[0]) - len(starter_keys)
    tier1_target = len(db.vanilla_shop_tiers[1])
    unlock_target = len(db.vanilla_unlock_3030)
    hidden_target = len(db.vanilla_hidden_parts)
    tier2_target = len(non_starter) - tier0_target - tier1_target - unlock_target - hidden_target

    op_i = eff_parts[OP_INTENSIFY_KEY]
    late_gods = [
        p for p in non_starter
        if p.name in _CURATED_BURIED_GODS and p.key != OP_INTENSIFY_KEY
    ]
    mid_and_early = [p for p in non_starter if p.name not in _CURATED_BURIED_GODS]

    if final_cfg.respect_shop_quantities:
        tier0, rest_mid = _select_tier0_with_minimums(mid_and_early, tier0_target, rng)
    else:
        by_name = {p.name: p for p in mid_and_early}
        tier0 = [by_name[nm] for nm in _CURATED_T0_ESCAPE]
        t0_key_set = {p.key for p in tier0}
        allowed = [
            p for p in mid_and_early
            if p.key not in t0_key_set
            and p.cat in (2, 3, 8, 9, 10, 11, 12)
            and p.name not in _CURATED_T0_BAN
        ]
        prio = [p for p in allowed if p.cat in (8, 9) or (p.cat in (10, 12) and not p.is_weapon)]
        secondary = [p for p in allowed if not (p.cat in (8, 9) or (p.cat in (10, 12) and not p.is_weapon))]
        rng.shuffle(prio)
        rng.shuffle(secondary)
        need = tier0_target - len(tier0)
        tier0.extend((prio + secondary)[:need])
        rng.shuffle(tier0)
        t0_final_keys = {p.key for p in tier0}
        rest_mid = [p for p in mid_and_early if p.key not in t0_final_keys]
        rng.shuffle(rest_mid)

    tier1 = list(rest_mid[:tier1_target])
    late_pool = list(rest_mid[tier1_target:]) + late_gods
    rng.shuffle(late_pool)

    tier2 = late_pool[:tier2_target]
    unlock_parts = late_pool[tier2_target: tier2_target + unlock_target]
    hidden_new_parts = list(late_pool[tier2_target + unlock_target:]) + [op_i]
    rng.shuffle(hidden_new_parts)
    assert len(hidden_new_parts) == hidden_target

    if final_cfg.starter_back_second_copy:
        for bp in (starter_ac.r_back, starter_ac.l_back):
            if bp is not None and bp.is_single_back:
                tier0.append(bp)

    extra_shop_waves: List[Tuple[int, int, List[Part]]] = []
    drip_shop_unlocks: List[Tuple[int, int, Part]] = []
    _PACE_W1_W2_MISSIONS: Dict[str, Tuple[int, int]] = {
        "vanilla": (10, 23),
        "fast": (4, 10),
        "instant": (1, 2),
        "waves_5": (4, 8),
        "waves_6": (3, 6),
        "waves_6_fast": (2, 4),
    }
    shop_wave_missions: Tuple[int, int] = _PACE_W1_W2_MISSIONS.get(shop_tier_pace, (10, 23))
    _MULTI_WAVE_SCHEDULES: Dict[str, Tuple[int, ...]] = {
        "waves_5": (4, 8, 12, 16),
        "waves_6": (3, 6, 9, 13, 17),
        "waves_6_fast": (2, 4, 6, 8, 10),
    }
    if shop_drip_mode != "off" or shop_tier_pace in _MULTI_WAVE_SCHEDULES or shop_tier_pace == "custom":
        orig_t1_len = len(tier1)
        post_t0 = list(tier1) + list(tier2)
        if shop_tier_pace == "custom":
            custom_sched = list(range(shop_unlock_every, 35, shop_unlock_every)) or [shop_unlock_every]
            approx_waves = max(0, (len(post_t0) + shop_unlock_count - 1) // shop_unlock_count)
            planned_extra = max(0, min(len(custom_sched), approx_waves) - 2)
        elif shop_tier_pace in _MULTI_WAVE_SCHEDULES:
            planned_extra = max(0, len(_MULTI_WAVE_SCHEDULES[shop_tier_pace]) - 2)
        else:
            planned_extra = 0

        if shop_drip_mode != "off":
            drip_start_rec = max(90, 87 + planned_extra)
            max_drip_slots = max(0, 128 - drip_start_rec)
            if shop_drip_mode == "every_mission":
                drip_sched = [(drip_start_rec + i, i + 1) for i in range(min(30, max_drip_slots))]
            elif shop_drip_mode == "every_2_missions":
                drip_sched = [(drip_start_rec + i, (i + 1) * 2) for i in range(min(15, max_drip_slots))]
            else:  # double_drip: 38 slots (2 parts/mission M1..M19)
                drip_sched = [(drip_start_rec + i, (i // 2) + 1) for i in range(min(38, max_drip_slots))]
            n_drip = min(len(drip_sched), max(0, len(post_t0) - 6))
            picked_indices: Set[int] = set()
            for di in range(n_drip):
                cand_idx = int((di + 0.5) * len(post_t0) / n_drip)
                cand_idx = max(0, min(len(post_t0) - 1, cand_idx))
                while cand_idx in picked_indices and cand_idx + 1 < len(post_t0):
                    cand_idx += 1
                picked_indices.add(cand_idx)
            ordered_picked = sorted(picked_indices)
            drip_shop_unlocks = [
                (drip_sched[di][0], drip_sched[di][1], post_t0[p_idx])
                for di, p_idx in enumerate(ordered_picked)
            ]
            rem = [p for j, p in enumerate(post_t0) if j not in picked_indices]
        else:
            rem = post_t0

        if shop_tier_pace == "custom":
            custom_sched = list(range(shop_unlock_every, 35, shop_unlock_every)) or [shop_unlock_every]
            if not rem:
                tier1 = []
                tier2 = []
                extra_shop_waves = []
                shop_wave_missions = (custom_sched[0], 0)
            else:
                chunks = [
                    rem[i: i + shop_unlock_count]
                    for i in range(0, len(rem), shop_unlock_count)
                ]
                if len(chunks) > len(custom_sched):
                    head_chunks = chunks[: len(custom_sched) - 1]
                    tail_flat = [p for c_part in chunks[len(custom_sched) - 1:] for p in c_part]
                    chunks = head_chunks + [tail_flat]
                # Ensure planned_extra wasn't exceeded when drip_shop_unlocks also active
                max_waves_allowed = (
                    max(2, 128 - 87 - len(drip_shop_unlocks)) if drip_shop_unlocks else len(custom_sched)
                )
                if len(chunks) > max_waves_allowed:
                    head_chunks = chunks[: max_waves_allowed - 1]
                    tail_flat = [p for c_part in chunks[max_waves_allowed - 1:] for p in c_part]
                    chunks = head_chunks + [tail_flat]
                tier1 = chunks[0]
                w1_m = custom_sched[0]
                if len(chunks) >= 2:
                    tier2 = chunks[1]
                    w2_m = custom_sched[1]
                else:
                    tier2 = []
                    w2_m = 0
                extra_shop_waves = [
                    (3 + wi, custom_sched[2 + wi], chunks[2 + wi])
                    for wi in range(max(0, len(chunks) - 2))
                ]
                shop_wave_missions = (w1_m, w2_m)
        elif shop_tier_pace in _MULTI_WAVE_SCHEDULES:
            sched = _MULTI_WAVE_SCHEDULES[shop_tier_pace]
            k = len(sched)
            chunks = []
            start = 0
            for ci in range(k):
                end = (len(rem) * (ci + 1)) // k
                chunks.append(rem[start:end])
                start = end
            tier1 = chunks[0]
            tier2 = chunks[1]
            extra_shop_waves = [(3 + wi, sched[2 + wi], chunks[2 + wi]) for wi in range(k - 2)]
            shop_wave_missions = (sched[0], sched[1])
        else:
            split_i = round(len(rem) * orig_t1_len / max(1, len(post_t0)))
            tier1 = rem[:split_i]
            tier2 = rem[split_i:]

    starter_paint = generate_paint_bytes(final_cfg.paint_theme, _rng_from_seed(f"{final_cfg.seed}::PAINT"))
    unlock_modes = {s.record_index: s.mode for s in db.vanilla_unlock_3030}
    res = RandomizerResult(
        seed=final_cfg.seed,
        config=final_cfg,
        starter_ac=starter_ac,
        shop_tiers=(tier0, tier1, tier2),
        unlock_3030_map=list(zip(db.vanilla_unlock_3030, unlock_parts)),
        hidden_map=list(zip(db.vanilla_hidden_parts, hidden_new_parts)),
        price_overrides=price_overrides,
        effective_parts=eff_parts,
        stat_sub_patches=stat_sub_patches,
        stat_highlights=stat_highlights,
        starter_paint=starter_paint,
        starter_stash=[],
        unlock_3030_modes=unlock_modes,
    )
    res.difficulty = analyze_seed(db, res)
    return res


def randomize_game(db: GamePartsDatabase, config: RandomizerConfig) -> RandomizerResult:
    """Run the full Wild Edition randomizer for a given seed and config."""
    seed = normalize_seed(config.seed)
    leg_preset = (config.starter_leg_type or "any").strip().lower()
    if leg_preset not in STARTER_LEG_TYPES:
        raise ValueError(f"Unknown starter_leg_type: {config.starter_leg_type!r}")
    curve = (config.shop_curve or "vanilla").strip().lower()
    if curve not in SHOP_CURVES:
        raise ValueError(f"Unknown shop_curve: {config.shop_curve!r}")
    arch = (config.starter_archetype or "standard").strip().lower()
    if arch not in STARTER_ARCHETYPES:
        raise ValueError(f"Unknown starter_archetype: {config.starter_archetype!r}")
    mfg = (config.manufacturer or "any").strip().lower()
    if mfg not in MANUFACTURERS:
        raise ValueError(f"Unknown manufacturer: {config.manufacturer!r}")
    paint_theme = (config.paint_theme or "vanilla").strip().lower()
    if paint_theme not in PAINT_THEMES:
        raise ValueError(f"Unknown paint_theme: {config.paint_theme!r}")
    frame_chaos = (config.frame_chaos or "off").strip().lower()
    weapon_chaos = (config.weapon_chaos or "off").strip().lower()
    ammo_mode = (config.ammo_mode or "vanilla").strip().lower()
    op_slot_mode = (config.op_slot_mode or "vanilla").strip().lower()
    mode_preset = (config.mode_preset or "custom").strip().lower()
    fcs_chaos = (config.fcs_chaos or "off").strip().lower()
    weapon_stat_shuffle = (config.weapon_stat_shuffle or "off").strip().lower()
    ballistics_mode = (config.ballistics_mode or "off").strip().lower()
    physics_mode = (config.physics_mode or "vanilla").strip().lower()
    name_tag_mode = (config.name_tag_mode or "off").strip().lower()
    shop_tier_pace = (config.shop_tier_pace or "vanilla").strip().lower()
    shop_drip_mode = (config.shop_drip_mode or "off").strip().lower()
    for val, valid, lbl in (
        (mode_preset, MODE_PRESETS, "mode_preset"),
        (fcs_chaos, FCS_CHAOS_MODES, "fcs_chaos"),
        (weapon_stat_shuffle, WEAPON_SHUFFLE_MODES, "weapon_stat_shuffle"),
        (ballistics_mode, BALLISTICS_MODES, "ballistics_mode"),
        (physics_mode, PHYSICS_MODES, "physics_mode"),
        (name_tag_mode, NAME_TAG_MODES, "name_tag_mode"),
        (shop_tier_pace, SHOP_TIER_PACES, "shop_tier_pace"),
        (shop_drip_mode, SHOP_DRIP_MODES, "shop_drip_mode"),
    ):
        if val not in valid:
            raise ValueError(f"Unknown {lbl}: {val!r}")
    stash_count = max(0, min(12, int(config.starter_stash_count)))
    shop_unlock_every = max(1, min(15, int(config.shop_unlock_every)))
    shop_unlock_count = max(1, min(100, int(config.shop_unlock_count)))

    eff_econ, eff_poverty, eff_rand_prices = _resolve_economy_mode(config)

    final_cfg = RandomizerConfig(
        seed=seed,
        en_margin=config.en_margin,
        allow_weapon_arms=config.allow_weapon_arms,
        allow_tank_hover=config.allow_tank_hover,
        poverty_mode=eff_poverty,
        respect_shop_quantities=config.respect_shop_quantities,
        starter_back_second_copy=config.starter_back_second_copy,
        op_intensify_hidden_only=config.op_intensify_hidden_only,
        require_lockon_weapon=config.require_lockon_weapon,
        randomize_starter_extras=config.randomize_starter_extras or (arch == "full_arsenal"),
        randomize_prices=eff_rand_prices,
        weighted_tiers=config.weighted_tiers,
        starter_leg_type=leg_preset,
        shop_curve=curve,
        shuffle_unlock_modes=config.shuffle_unlock_modes,
        fast_unlocks=config.fast_unlocks,
        starter_stash_count=stash_count,
        start_with_opi=config.start_with_opi,
        starter_archetype=arch,
        manufacturer=mfg,
        paint_theme=paint_theme,
        frame_chaos=frame_chaos,
        weapon_chaos=weapon_chaos,
        ammo_mode=ammo_mode,
        economy_mode=eff_econ,
        op_slot_mode=op_slot_mode,
        randomize_arena_acs=config.randomize_arena_acs,
        randomize_arena_paint=config.randomize_arena_paint,
        randomize_mission_acs=config.randomize_mission_acs,
        plando_path=config.plando_path,
        no_spoiler=config.no_spoiler,
        json_spoiler=config.json_spoiler,
        mode_preset=mode_preset,
        fcs_chaos=fcs_chaos,
        weapon_stat_shuffle=weapon_stat_shuffle,
        ballistics_mode=ballistics_mode,
        physics_mode=physics_mode,
        name_tag_mode=name_tag_mode,
        shop_tier_pace=shop_tier_pace,
        shop_unlock_every=shop_unlock_every,
        shop_unlock_count=shop_unlock_count,
        shop_drip_mode=shop_drip_mode,
        shuffle_arena_ranks=config.shuffle_arena_ranks,
        html_spoiler=config.html_spoiler,
    )
    rng = _rng_from_seed(seed)

    chaos_res = apply_stat_chaos(
        db,
        seed=seed,
        frame_chaos=frame_chaos,
        weapon_chaos=weapon_chaos,
        ammo_mode=ammo_mode,
        op_slot_mode=op_slot_mode,
        fcs_chaos=fcs_chaos,
        weapon_stat_shuffle=weapon_stat_shuffle,
        ballistics_mode=ballistics_mode,
        physics_mode=physics_mode,
        name_tag_mode=name_tag_mode,
    )
    eff_parts = chaos_res.effective_parts
    stat_sub_patches = chaos_res.stat_sub_patches
    stat_highlights = chaos_res.highlights

    if (
        hashlib.sha256(seed.upper().encode("utf-8")).hexdigest() == _CURSED_SEED_SHA256
        and final_cfg.en_margin <= 1249
        and final_cfg.starter_leg_type in ("any", "biped", "mid")
        and final_cfg.starter_archetype == "standard"
        and final_cfg.manufacturer == "any"
        and not final_cfg.require_lockon_weapon
        and not final_cfg.randomize_starter_extras
        and not final_cfg.plando_path
        and final_cfg.starter_stash_count == 0
        and not final_cfg.start_with_opi
        and final_cfg.frame_chaos == "off"
    ):
        return _randomize_curated_challenge(
            db, final_cfg, rng, eff_econ, eff_parts, stat_sub_patches, stat_highlights
        )

    plando = load_plando(final_cfg.plando_path, db) if final_cfg.plando_path else None
    starter_ac = generate_starter_ac(db, rng, final_cfg, eff_parts=eff_parts, plando=plando)
    price_overrides = _compute_price_overrides(db, starter_ac, eff_econ, seed)

    starter_keys = {p.key for p in starter_ac.equipped_parts}
    pinned_non_starter: Set[Tuple[int, int]] = set()
    if plando is not None:
        pinned_non_starter = (
            set(plando.starter_stash)
            | set(plando.tier0)
            | set(plando.tier1)
            | set(plando.tier2)
            | set(plando.unlock_3030.values())
            | set(plando.hidden.values())
        )
        overlap = starter_keys & pinned_non_starter
        if overlap:
            names = ", ".join(eff_parts[k].name for k in overlap)
            raise ValueError(f"Starter AC collided with plando pin(s): {names}")

    # Build Starter Stash (Garage bonus parts)
    starter_stash: List[Part] = []
    stash_keys: Set[Tuple[int, int]] = set()
    if plando is not None:
        for k in plando.starter_stash:
            if k not in starter_keys and k not in stash_keys:
                starter_stash.append(eff_parts[k])
                stash_keys.add(k)
    if final_cfg.start_with_opi and OP_INTENSIFY_KEY not in starter_keys and OP_INTENSIFY_KEY not in stash_keys:
        if OP_INTENSIFY_KEY in pinned_non_starter:
            raise ValueError("Cannot enable --start-with-opi when OP-INTENSIFY is pinned elsewhere in plando")
        starter_stash.append(eff_parts[OP_INTENSIFY_KEY])
        stash_keys.add(OP_INTENSIFY_KEY)

    stash_candidates = [
        p for p in eff_parts.values()
        if p.key not in starter_keys and p.key not in stash_keys and p.key not in pinned_non_starter
    ]
    rng.shuffle(stash_candidates)
    extra_stash_needed = max(0, final_cfg.starter_stash_count - (len(starter_stash) - (1 if final_cfg.start_with_opi else 0)))
    for p in stash_candidates[:extra_stash_needed]:
        starter_stash.append(p)
        stash_keys.add(p.key)

    taken_out = starter_keys | stash_keys
    non_starter = [p for p in eff_parts.values() if p.key not in taken_out]

    unlock_target = len(db.vanilla_unlock_3030)   # 27
    hidden_target = len(db.vanilla_hidden_parts)  # 67
    total_shop = len(non_starter) - unlock_target - hidden_target
    vanilla_t0_target = len(db.vanilla_shop_tiers[0]) - len(taken_out)
    vanilla_t1_target = len(db.vanilla_shop_tiers[1])
    tier0_target, tier1_target, tier2_target = _compute_tier_targets(
        curve, total_shop, vanilla_t0_target, vanilla_t1_target
    )

    # Extract Plando fixed assignments for unlock_3030, hidden, tier0, tier1, tier2
    pinned_unlock: Dict[int, Part] = {}
    pinned_hidden: Dict[Tuple[int, int], Part] = {}
    pinned_t0: List[Part] = []
    pinned_t1: List[Part] = []
    pinned_t2: List[Part] = []
    claimed_keys: Set[Tuple[int, int]] = set()
    if plando is not None:
        for rec_i, pk in plando.unlock_3030.items():
            pinned_unlock[rec_i] = eff_parts[pk]
            claimed_keys.add(pk)
        for orig_k, new_k in plando.hidden.items():
            pinned_hidden[orig_k] = eff_parts[new_k]
            claimed_keys.add(new_k)
        for pk in plando.tier0:
            pinned_t0.append(eff_parts[pk])
            claimed_keys.add(pk)
        for pk in plando.tier1:
            pinned_t1.append(eff_parts[pk])
            claimed_keys.add(pk)
        for pk in plando.tier2:
            pinned_t2.append(eff_parts[pk])
            claimed_keys.add(pk)

    # Handle OP-INTENSIFY Hidden Only (when not already in starter, stash, or plando)
    reserve_opi_hidden = (
        final_cfg.op_intensify_hidden_only
        and OP_INTENSIFY_KEY not in taken_out
        and OP_INTENSIFY_KEY not in claimed_keys
    )
    hidden_open_slots = [hp for hp in db.vanilla_hidden_parts if hp.key not in pinned_hidden]
    unlock_open_slots = [u for u in db.vanilla_unlock_3030 if u.record_index not in pinned_unlock]

    reserved_opi: Optional[Part] = None
    if reserve_opi_hidden:
        if not hidden_open_slots:
            raise ValueError("Cannot force OP-INTENSIFY into Hidden: all 67 hidden slots pinned in plando")
        reserved_opi = eff_parts[OP_INTENSIFY_KEY]
        claimed_keys.add(OP_INTENSIFY_KEY)

    free_pool = [p for p in non_starter if p.key not in claimed_keys]
    weighted_scores = _weighted_scores(db, free_pool, rng) if final_cfg.weighted_tiers else None

    t1_fill = tier1_target - len(pinned_t1)
    t2_fill = tier2_target - len(pinned_t2)
    u_fill = len(unlock_open_slots)
    h_fill = len(hidden_open_slots) - (1 if reserved_opi is not None else 0)
    if min(t1_fill, t2_fill, u_fill, h_fill) < 0:
        raise ValueError("Plando pinned more parts into a pool than its target size")

    guaranteed_t0: List[Part] = []
    if final_cfg.respect_shop_quantities:
        tier0, remaining = _select_tier0_with_minimums(
            free_pool + pinned_t0,
            tier0_target,
            rng,
            weighted_scores=(_weighted_scores(db, free_pool + pinned_t0, rng) if weighted_scores is not None else None),
            pinned_tier0=pinned_t0,
        )
        idx = 0
        tier1 = list(pinned_t1) + list(remaining[idx: idx + t1_fill])
        idx += t1_fill
        tier2 = list(pinned_t2) + list(remaining[idx: idx + t2_fill])
        idx += t2_fill
        unlock_fill_parts = list(remaining[idx: idx + u_fill])
        idx += u_fill
        hidden_fill_parts = list(remaining[idx: idx + h_fill])
        idx += h_fill
        assert idx == len(remaining)
    else:
        if weighted_scores is not None:
            free_pool = sorted(free_pool, key=lambda x: weighted_scores[x.key])
        else:
            rng.shuffle(free_pool)

        taken_t0: Set[Tuple[int, int]] = set()
        t0_need = tier0_target - len(pinned_t0)
        if t0_need < 0:
            raise ValueError("Plando tier0 pins exceed Tier 0 size")

        def take_first(pred) -> None:
            if len(guaranteed_t0) >= t0_need:
                return
            for cand in free_pool:
                if cand.key not in taken_t0 and pred(cand):
                    guaranteed_t0.append(cand)
                    taken_t0.add(cand.key)
                    return

        if starter_ac.legs.is_no_booster_legs and not any(p.cat == 4 for p in pinned_t0):
            take_first(lambda p: p.cat == 4)
        if starter_ac.legs.is_no_booster_legs and not any(p.cat == 3 and not p.is_no_booster_legs for p in pinned_t0):
            take_first(lambda p: p.cat == 3 and not p.is_no_booster_legs)
        if starter_ac.arms.is_weapon_arms and not any(p.cat == 2 and not p.is_weapon_arms for p in pinned_t0):
            take_first(lambda p: p.cat == 2 and not p.is_weapon_arms)

        source = [p for p in free_pool if p.key not in taken_t0]
        fill_t0 = t0_need - len(guaranteed_t0)
        tier0 = list(pinned_t0) + guaranteed_t0 + list(source[:fill_t0])
        idx = fill_t0

        tier1 = list(pinned_t1) + list(source[idx: idx + t1_fill])
        idx += t1_fill
        tier2 = list(pinned_t2) + list(source[idx: idx + t2_fill])
        idx += t2_fill
        unlock_fill_parts = list(source[idx: idx + u_fill])
        idx += u_fill
        hidden_fill_parts = list(source[idx: idx + h_fill])
        idx += h_fill
        assert idx == len(source)

    if final_cfg.weighted_tiers:
        for bucket in (tier0, tier1, tier2, unlock_fill_parts, hidden_fill_parts):
            rng.shuffle(bucket)
    elif not final_cfg.respect_shop_quantities and (guaranteed_t0 or pinned_t0):
        rng.shuffle(tier0)

    if reserved_opi is not None:
        hidden_fill_parts.append(reserved_opi)
        rng.shuffle(hidden_fill_parts)

    # Optional 2nd buyable copy of Starter single-slot Back Unit(s) in Shop Tier 0
    if final_cfg.starter_back_second_copy:
        for bp in (starter_ac.r_back, starter_ac.l_back):
            if bp is not None and bp.is_single_back:
                tier0.append(bp)

    extra_shop_waves: List[Tuple[int, int, List[Part]]] = []
    drip_shop_unlocks: List[Tuple[int, int, Part]] = []
    _PACE_W1_W2_MISSIONS: Dict[str, Tuple[int, int]] = {
        "vanilla": (10, 23),
        "fast": (4, 10),
        "instant": (1, 2),
        "waves_5": (4, 8),
        "waves_6": (3, 6),
        "waves_6_fast": (2, 4),
    }
    shop_wave_missions: Tuple[int, int] = _PACE_W1_W2_MISSIONS.get(shop_tier_pace, (10, 23))
    _MULTI_WAVE_SCHEDULES: Dict[str, Tuple[int, ...]] = {
        "waves_5": (4, 8, 12, 16),
        "waves_6": (3, 6, 9, 13, 17),
        "waves_6_fast": (2, 4, 6, 8, 10),
    }
    if shop_drip_mode != "off" or shop_tier_pace in _MULTI_WAVE_SCHEDULES or shop_tier_pace == "custom":
        orig_t1_len = len(tier1)
        post_t0 = list(tier1) + list(tier2)
        if shop_tier_pace == "custom":
            custom_sched = list(range(shop_unlock_every, 35, shop_unlock_every)) or [shop_unlock_every]
            approx_waves = max(0, (len(post_t0) + shop_unlock_count - 1) // shop_unlock_count)
            planned_extra = max(0, min(len(custom_sched), approx_waves) - 2)
        elif shop_tier_pace in _MULTI_WAVE_SCHEDULES:
            planned_extra = max(0, len(_MULTI_WAVE_SCHEDULES[shop_tier_pace]) - 2)
        else:
            planned_extra = 0

        if shop_drip_mode != "off":
            drip_start_rec = max(90, 87 + planned_extra)
            max_drip_slots = max(0, 128 - drip_start_rec)
            if shop_drip_mode == "every_mission":
                drip_sched = [(drip_start_rec + i, i + 1) for i in range(min(30, max_drip_slots))]
            elif shop_drip_mode == "every_2_missions":
                drip_sched = [(drip_start_rec + i, (i + 1) * 2) for i in range(min(15, max_drip_slots))]
            else:  # double_drip: 38 slots (2 parts/mission M1..M19)
                drip_sched = [(drip_start_rec + i, (i // 2) + 1) for i in range(min(38, max_drip_slots))]
            n_drip = min(len(drip_sched), max(0, len(post_t0) - 6))
            picked_indices: Set[int] = set()
            for di in range(n_drip):
                cand_idx = int((di + 0.5) * len(post_t0) / n_drip)
                cand_idx = max(0, min(len(post_t0) - 1, cand_idx))
                while cand_idx in picked_indices and cand_idx + 1 < len(post_t0):
                    cand_idx += 1
                picked_indices.add(cand_idx)
            ordered_picked = sorted(picked_indices)
            drip_shop_unlocks = [
                (drip_sched[di][0], drip_sched[di][1], post_t0[p_idx])
                for di, p_idx in enumerate(ordered_picked)
            ]
            rem = [p for j, p in enumerate(post_t0) if j not in picked_indices]
        else:
            rem = post_t0

        if shop_tier_pace == "custom":
            custom_sched = list(range(shop_unlock_every, 35, shop_unlock_every)) or [shop_unlock_every]
            if not rem:
                tier1 = []
                tier2 = []
                extra_shop_waves = []
                shop_wave_missions = (custom_sched[0], 0)
            else:
                chunks = [
                    rem[i: i + shop_unlock_count]
                    for i in range(0, len(rem), shop_unlock_count)
                ]
                if len(chunks) > len(custom_sched):
                    head_chunks = chunks[: len(custom_sched) - 1]
                    tail_flat = [p for c_part in chunks[len(custom_sched) - 1:] for p in c_part]
                    chunks = head_chunks + [tail_flat]
                # Ensure planned_extra wasn't exceeded when drip_shop_unlocks also active
                max_waves_allowed = (
                    max(2, 128 - 87 - len(drip_shop_unlocks)) if drip_shop_unlocks else len(custom_sched)
                )
                if len(chunks) > max_waves_allowed:
                    head_chunks = chunks[: max_waves_allowed - 1]
                    tail_flat = [p for c_part in chunks[max_waves_allowed - 1:] for p in c_part]
                    chunks = head_chunks + [tail_flat]
                tier1 = chunks[0]
                w1_m = custom_sched[0]
                if len(chunks) >= 2:
                    tier2 = chunks[1]
                    w2_m = custom_sched[1]
                else:
                    tier2 = []
                    w2_m = 0
                extra_shop_waves = [
                    (3 + wi, custom_sched[2 + wi], chunks[2 + wi])
                    for wi in range(max(0, len(chunks) - 2))
                ]
                shop_wave_missions = (w1_m, w2_m)
        elif shop_tier_pace in _MULTI_WAVE_SCHEDULES:
            sched = _MULTI_WAVE_SCHEDULES[shop_tier_pace]
            k = len(sched)
            chunks = []
            start = 0
            for ci in range(k):
                end = (len(rem) * (ci + 1)) // k
                chunks.append(rem[start:end])
                start = end
            tier1 = chunks[0]
            tier2 = chunks[1]
            extra_shop_waves = [(3 + wi, sched[2 + wi], chunks[2 + wi]) for wi in range(k - 2)]
            shop_wave_missions = (sched[0], sched[1])
        else:
            split_i = round(len(rem) * orig_t1_len / max(1, len(post_t0)))
            tier1 = rem[:split_i]
            tier2 = rem[split_i:]

    u_iter = iter(unlock_fill_parts)
    unlock_map: List[Tuple[Unlock3030Slot, Part]] = []
    for slot in db.vanilla_unlock_3030:
        if slot.record_index in pinned_unlock:
            unlock_map.append((slot, pinned_unlock[slot.record_index]))
        else:
            unlock_map.append((slot, next(u_iter)))

    h_iter = iter(hidden_fill_parts)
    hidden_map: List[Tuple[Part, Part]] = []
    for orig_hp in db.vanilla_hidden_parts:
        if orig_hp.key in pinned_hidden:
            hidden_map.append((orig_hp, pinned_hidden[orig_hp.key]))
        else:
            hidden_map.append((orig_hp, next(h_iter)))

    unlock_modes: Dict[int, int] = {}
    for slot, new_p in unlock_map:
        if final_cfg.shuffle_unlock_modes:
            unlock_modes[slot.record_index] = 0 if new_p.price == 0 else rng.choice((0, 1))
        else:
            unlock_modes[slot.record_index] = slot.mode

    starter_paint = generate_paint_bytes(paint_theme, _rng_from_seed(f"{seed}::PAINT"))
    regular_arena_bnds = (
        {ARENA_AC_B49_BASE + db.raw_arena_7000[i * 0x38 + 49] for i in range(ARENA_LADDER_COUNT)}
        if db.raw_arena_7000
        else set()
    )
    ex_arena_bnds = [b for b in db.arena_ac_bnds if b not in regular_arena_bnds]
    arena_ac_overrides = _build_shuffled_opponents(
        db,
        ex_arena_bnds,
        seed,
        "EX_ARENA_SHUFFLE",
        final_cfg.randomize_arena_acs,
        final_cfg.randomize_arena_paint,
        paint_bnds=db.arena_ac_bnds,
    )
    mission_ac_overrides = _build_shuffled_opponents(
        db,
        db.mission_ac_bnds,
        seed,
        "MISSION_AC_SHUFFLE",
        final_cfg.randomize_mission_acs,
        final_cfg.randomize_arena_paint,
    )

    arena_ladder_order, arena_ladder_summary = _build_arena_ladder_shuffle(
        db, seed, (final_cfg.randomize_arena_acs or final_cfg.shuffle_arena_ranks)
    )

    res = RandomizerResult(
        seed=seed,
        config=final_cfg,
        starter_ac=starter_ac,
        shop_tiers=(tier0, tier1, tier2),
        unlock_3030_map=unlock_map,
        hidden_map=hidden_map,
        price_overrides=price_overrides,
        effective_parts=eff_parts,
        stat_sub_patches=stat_sub_patches,
        stat_highlights=stat_highlights,
        starter_paint=starter_paint,
        starter_stash=starter_stash,
        unlock_3030_modes=unlock_modes,
        arena_ac_overrides=arena_ac_overrides,
        mission_ac_overrides=mission_ac_overrides,
        weapon_shuffle_map=chaos_res.weapon_shuffle_map,
        name_overrides=chaos_res.name_overrides,
        stat_deltas=chaos_res.stat_deltas,
        arena_ladder_order=arena_ladder_order,
        arena_ladder_summary=arena_ladder_summary,
        arena_bio_overrides={},
        extra_shop_waves=extra_shop_waves,
        drip_shop_unlocks=drip_shop_unlocks,
        shop_wave_missions=shop_wave_missions,
    )
    res.difficulty = analyze_seed(db, res)
    return res
