"""Unified ModProject (.bwmod / .acslproj.json) model and compiler for BigWhite."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import hashlib
import json
import random
import struct
from typing import Any, Dict, List, Optional, Tuple

from .analyzer import analyze_seed
from .difficulty import (
    DifficultyConfig,
    apply_difficulty_to_parts,
    compute_enemy_ai_and_opi_overrides,
    validate_difficulty_config,
)
from .experimental import (
    ExperimentalConfig,
    apply_experimental_to_parts,
    build_experimental_elf_patches,
    build_mission_bonus_patches,
    has_active_experimental_features,
    mutate_opponent_ai_blocks,
    validate_experimental_config,
)
from .logic import (
    RandomizerConfig,
    RandomizerResult,
    StarterAcBuild,
    _is_legal_starter,
    normalize_seed,
    randomize_game,
)
from .non_ac_enemies import (
    NonAcEnemy,
    NonAcGlobalConfig,
    materialize_non_ac_patches,
    validate_non_ac_global_config,
)
from .paint import generate_paint_bytes
from .parts_db import (
    AI_BLOCK_SIZE,
    ARENA_BIO_BND_START,
    ARENA_LADDER_COUNT,
    OP_INTENSIFY_BIT,
    OP_INTENSIFY_FULL_ENH,
    GamePartsDatabase,
    Part,
    SLOT_TO_CAT,
    Unlock3030Slot,
)
from .stats_chaos import StatDeltaSummary, materialize_part_patches


EDITABLE_INT_FIELDS = frozenset({
    "price", "weight", "en_drain", "ap", "shell_def", "en_def", "part_cooling",
    "max_weight", "core_op_slots", "ob_thrust", "ob_en_drain",
    "max_leg_weight", "move_speed", "boost_power", "boost_drain",
    "fcs_max_lock", "fcs_lock_speed", "fcs_sight_w", "fcs_sight_h",
    "en_output", "max_charge", "gen_redzone", "cooling", "forced_cooling",
    "op_slot_cost", "weapon_damage", "weapon_ammo", "weapon_ammo_cost",
    "weapon_reload", "weapon_heat", "blade_en_drain", "blade_length",
    "weapon_mode2_ammo", "weapon_mode2_damage", "weapon_mode2_reload",
    "weapon_mode2_cost", "weapon_mode2_heat",
})
EDITABLE_FLOAT_FIELDS = frozenset({
    "fcs_lock_range", "weapon_velocity", "weapon_range",
    "weapon_mode2_velocity", "weapon_mode2_range",
})


def _key_str(key: Tuple[int, int]) -> str:
    return f"{key[0]}:{key[1]}"


def _parse_key(text: str) -> Tuple[int, int]:
    a, b = str(text).split(":", 1)
    return int(a), int(b)


@dataclass
class ModProject:
    """Serializable Editor + Randomizer project (.bwmod)."""

    version: str = "4.7.0"
    randomize_enabled: bool = True
    randomizer: RandomizerConfig = field(default_factory=RandomizerConfig)
    difficulty: DifficultyConfig = field(default_factory=DifficultyConfig)
    experimental: ExperimentalConfig = field(default_factory=ExperimentalConfig)
    non_ac_global: NonAcGlobalConfig = field(default_factory=NonAcGlobalConfig)
    non_ac_overrides: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    part_edits: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    starter_ac_slots: Optional[List[int]] = None
    starter_paint_hex: Optional[str] = None
    starter_stash_keys: Optional[List[str]] = None
    shop_tier_overrides: Optional[List[List[str]]] = None
    unlock_3030_overrides: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    hidden_part_overrides: Dict[str, str] = field(default_factory=dict)
    mission_pay_overrides: Dict[str, int] = field(default_factory=dict)
    arena_pilot_overrides: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    opponent_ac_overrides: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "randomize_enabled": self.randomize_enabled,
            "randomizer": asdict(self.randomizer),
            "difficulty": asdict(self.difficulty),
            "experimental": asdict(self.experimental),
            "non_ac_global": asdict(self.non_ac_global),
            "non_ac_overrides": self.non_ac_overrides,
            "part_edits": self.part_edits,
            "starter_ac_slots": self.starter_ac_slots,
            "starter_paint_hex": self.starter_paint_hex,
            "starter_stash_keys": self.starter_stash_keys,
            "shop_tier_overrides": self.shop_tier_overrides,
            "unlock_3030_overrides": self.unlock_3030_overrides,
            "hidden_part_overrides": self.hidden_part_overrides,
            "mission_pay_overrides": self.mission_pay_overrides,
            "arena_pilot_overrides": self.arena_pilot_overrides,
            "opponent_ac_overrides": self.opponent_ac_overrides,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ModProject":
        r_raw = data.get("randomizer") or {}
        valid_r = set(RandomizerConfig.__dataclass_fields__.keys())
        rcfg = RandomizerConfig(**{k: v for k, v in r_raw.items() if k in valid_r})

        d_raw = data.get("difficulty") or {}
        valid_d = set(DifficultyConfig.__dataclass_fields__.keys())
        dcfg = validate_difficulty_config(
            DifficultyConfig(**{k: v for k, v in d_raw.items() if k in valid_d})
        )

        e_raw = data.get("ex") or data.get("experimental") or {}
        valid_e = set(ExperimentalConfig.__dataclass_fields__.keys())
        ecfg = validate_experimental_config(
            ExperimentalConfig(**{k: v for k, v in e_raw.items() if k in valid_e})
        )

        ng_raw = data.get("non_ac_global") or {}
        valid_ng = set(NonAcGlobalConfig.__dataclass_fields__.keys())
        ngcfg = validate_non_ac_global_config(
            NonAcGlobalConfig(**{k: v for k, v in ng_raw.items() if k in valid_ng})
        )

        return cls(
            version=str(data.get("version", "4.6.0")),
            randomize_enabled=bool(data.get("randomize_enabled", True)),
            randomizer=rcfg,
            difficulty=dcfg,
            experimental=ecfg,
            non_ac_global=ngcfg,
            non_ac_overrides=dict(data.get("non_ac_overrides") or {}),
            part_edits=dict(data.get("part_edits") or {}),
            starter_ac_slots=list(data["starter_ac_slots"]) if data.get("starter_ac_slots") else None,
            starter_paint_hex=data.get("starter_paint_hex"),
            starter_stash_keys=list(data["starter_stash_keys"]) if data.get("starter_stash_keys") is not None else None,
            shop_tier_overrides=list(data["shop_tier_overrides"]) if data.get("shop_tier_overrides") is not None else None,
            unlock_3030_overrides=dict(data.get("unlock_3030_overrides") or {}),
            hidden_part_overrides=dict(data.get("hidden_part_overrides") or {}),
            mission_pay_overrides={str(k): int(v) for k, v in (data.get("mission_pay_overrides") or {}).items()},
            arena_pilot_overrides=dict(data.get("arena_pilot_overrides") or {}),
            opponent_ac_overrides=dict(data.get("opponent_ac_overrides") or {}),
        )

    def save_json(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load_json(cls, path: str) -> "ModProject":
        with open(path, "r", encoding="utf-8") as f:
            return cls.from_dict(json.load(f))


@dataclass
class CompiledProject:
    """Fully resolved RandomizerResult + editor/difficulty overrides ready for preview or ISO patching."""

    result: RandomizerResult
    mission_pay_overrides: Dict[int, int] = field(default_factory=dict)
    arena_prize_overrides: Dict[int, int] = field(default_factory=dict)
    arena_pilot_name_overrides: Dict[int, str] = field(default_factory=dict)
    opponent_op_mask_overrides: Dict[int, Tuple[int, int]] = field(default_factory=dict)
    opponent_ai_overrides: Dict[int, bytes] = field(default_factory=dict)
    standalone_ai_overrides: Dict[int, bytes] = field(default_factory=dict)
    mission_bonus_overrides: Dict[int, bytes] = field(default_factory=dict)
    experimental_elf_patches: Dict[int, bytes] = field(default_factory=dict)
    effective_non_ac: Dict[int, NonAcEnemy] = field(default_factory=dict)
    non_ac_sub_patches: List[Tuple[int, bytes, bytes]] = field(default_factory=list)
    non_ac_edit_count: int = 0
    starter_is_legal: bool = True
    warnings: List[str] = field(default_factory=list)


def _starter_from_slots(slots: List[int], eff_parts: Dict[Tuple[int, int], Part]) -> StarterAcBuild:
    def opt(si: int) -> Optional[Part]:
        pidx = slots[si]
        if pidx == 0:
            return None
        return eff_parts[(SLOT_TO_CAT[si], pidx)]

    return StarterAcBuild(
        head=eff_parts[(0, slots[0])],
        core=eff_parts[(1, slots[1])],
        arms=eff_parts[(2, slots[2])],
        legs=eff_parts[(3, slots[3])],
        booster=opt(4),
        fcs=eff_parts[(5, slots[5])],
        generator=eff_parts[(6, slots[6])],
        radiator=eff_parts[(7, slots[7])],
        inside=opt(8),
        extension=opt(9),
        r_back=opt(10),
        l_back=opt(11),
        r_arm=opt(12),
        l_arm=opt(13),
    )


def _vanilla_baseline_result(db: GamePartsDatabase, rcfg: RandomizerConfig) -> RandomizerResult:
    """Create a pure-vanilla RandomizerResult (used when randomize_enabled=False in Editor mode)."""
    eff_parts = dict(db.parts_by_key)
    starter_ac = _starter_from_slots(list(db.vanilla_starter_slots), eff_parts)
    tiers = tuple([eff_parts[k] for k in t] for t in db.vanilla_shop_tiers)
    u3030 = [(slot, eff_parts[(slot.orig_cat, slot.orig_pidx)]) for slot in db.vanilla_unlock_3030]
    hidden = [(hp, hp) for hp in db.vanilla_hidden_parts]
    umodes = {slot.record_index: slot.mode for slot in db.vanilla_unlock_3030}
    return RandomizerResult(
        seed=normalize_seed(rcfg.seed or "VANILLA_EDIT"),
        config=replace(rcfg, seed=normalize_seed(rcfg.seed or "VANILLA_EDIT")),
        starter_ac=starter_ac,
        shop_tiers=tiers,  # type: ignore[arg-type]
        unlock_3030_map=u3030,
        hidden_map=hidden,
        price_overrides={},
        effective_parts=eff_parts,
        unlock_3030_modes=umodes,
    )


def compile_project(db: GamePartsDatabase, project: ModProject) -> CompiledProject:
    """Compile a ModProject (randomizer + difficulty + experimental + manual overrides) into Verified ISO patches."""
    warnings: List[str] = []
    diff = validate_difficulty_config(project.difficulty)
    exp = validate_experimental_config(project.experimental)

    if project.randomize_enabled:
        base_res = randomize_game(db, project.randomizer)
    else:
        base_res = _vanilla_baseline_result(db, project.randomizer)

    cur_parts: Dict[Tuple[int, int], Part] = dict(base_res.effective_parts)
    cur_parts = apply_difficulty_to_parts(db, cur_parts, diff)
    cur_parts = apply_experimental_to_parts(cur_parts, exp)

    price_overrides: Dict[Tuple[int, int], int] = dict(base_res.price_overrides)
    if abs(diff.shop_price_mult - 1.0) >= 1e-4:
        for k, orig_p in db.parts_by_key.items():
            base_pr = price_overrides.get(k, orig_p.price)
            if orig_p.price > 0:
                price_overrides[k] = max(100, int(round(base_pr * diff.shop_price_mult)))

    name_overrides: Dict[Tuple[int, int], str] = dict(base_res.name_overrides)

    # Apply manual part stat / price / name edits on top
    for k_str, edits in project.part_edits.items():
        pk = _parse_key(k_str)
        if pk not in cur_parts:
            warnings.append(f"Ignored unknown part_edits key {k_str}")
            continue
        p = cur_parts[pk]
        upd: Dict[str, Any] = {}
        for fld, val in edits.items():
            if fld == "price":
                pr = max(0, min(9_999_999, int(val)))
                if pr == db.parts_by_key[pk].price and abs(diff.shop_price_mult - 1.0) < 1e-4 and pk in price_overrides and not project.randomizer.randomize_prices:
                    price_overrides.pop(pk, None)
                else:
                    price_overrides[pk] = pr
            elif fld == "name":
                clean = str(val).encode("ascii", errors="replace").decode("ascii").strip()[:13]
                if clean:
                    name_overrides[pk] = clean
            elif fld in EDITABLE_INT_FIELDS:
                upd[fld] = max(0, min(65535, int(val)))
            elif fld in EDITABLE_FLOAT_FIELDS:
                upd[fld] = max(0.0, min(10000.0, float(val)))
        if upd:
            cur_parts[pk] = replace(p, **upd)

    # Re-materialize verified non-overlapping OTH + combat weapon BND + catalog patches
    stat_sub_patches, stat_deltas, eff_names = materialize_part_patches(
        db, cur_parts, name_overrides=name_overrides
    )
    for k, donor in base_res.weapon_shuffle_map.items():
        if k in stat_deltas:
            stat_deltas[k].donor_name = donor

    # Starter AC, Paint & Stash overrides
    starter_slots = list(project.starter_ac_slots) if project.starter_ac_slots else list(base_res.starter_ac.slots)
    starter_ac = _starter_from_slots(starter_slots, cur_parts)
    starter_paint = base_res.starter_paint
    if project.starter_paint_hex is not None:
        raw_paint = bytes.fromhex(project.starter_paint_hex)
        if len(raw_paint) != 80:
            raise ValueError(f"starter_paint_hex must decode to 80 bytes, got {len(raw_paint)}")
        starter_paint = raw_paint

    starter_stash = (
        [cur_parts[_parse_key(ks)] for ks in project.starter_stash_keys]
        if project.starter_stash_keys is not None
        else list(base_res.starter_stash)
    )

    # Shop Tiers overrides
    if project.shop_tier_overrides is not None:
        if len(project.shop_tier_overrides) != 3:
            raise ValueError("shop_tier_overrides must have exactly 3 lists (Tier 0, 1, 2)")
        shop_tiers = tuple([cur_parts[_parse_key(ks)] for ks in lst] for lst in project.shop_tier_overrides)
    else:
        shop_tiers = tuple([cur_parts[p.key] for p in lst] for lst in base_res.shop_tiers)

    # ID=3030 unlocks overrides
    unlock_modes = dict(base_res.unlock_3030_modes)
    unlock_3030_map: List[Tuple[Unlock3030Slot, Part]] = []
    for slot, p in base_res.unlock_3030_map:
        ov = project.unlock_3030_overrides.get(str(slot.record_index))
        new_p = cur_parts[_parse_key(ov["part_key"])] if (ov and "part_key" in ov) else cur_parts[p.key]
        if ov and "mode" in ov:
            unlock_modes[slot.record_index] = int(ov["mode"])
        unlock_3030_map.append((slot, new_p))

    # Hidden Parts overrides
    hidden_map: List[Tuple[Part, Part]] = []
    for orig_p, new_p in base_res.hidden_map:
        ks = _key_str(orig_p.key)
        target_p = (
            cur_parts[_parse_key(project.hidden_part_overrides[ks])]
            if ks in project.hidden_part_overrides
            else cur_parts[new_p.key]
        )
        hidden_map.append((orig_p, target_p))

    # Mission Payout overrides (multiplier + manual edits)
    mission_pay_map: Dict[int, int] = {}
    for m in db.missions:
        if abs(diff.mission_pay_mult - 1.0) >= 1e-4:
            mission_pay_map[m.index] = max(0, int(round(m.base_pay * diff.mission_pay_mult)))
    for m_idx_s, val in project.mission_pay_overrides.items():
        mission_pay_map[int(m_idx_s)] = max(0, int(val))

    # Arena Ladder & Bio/Prize overrides
    arena_bio_overrides: Dict[int, Tuple[str, str]] = dict(base_res.arena_bio_overrides)
    arena_pilot_name_overrides: Dict[int, str] = {}
    arena_prize_overrides: Dict[int, int] = {}

    order = base_res.arena_ladder_order if base_res.arena_ladder_order else list(range(ARENA_LADDER_COUNT))
    if abs(diff.arena_prize_mult - 1.0) >= 1e-4 and db.raw_arena_bios:
        for rank_idx in range(ARENA_LADDER_COUNT):
            orig_bio = db.raw_arena_bios[ARENA_BIO_BND_START + rank_idx]
            orig_prize = struct.unpack_from("<I", orig_bio, 320)[0]
            arena_prize_overrides[rank_idx] = max(100, int(round(orig_prize * diff.arena_prize_mult)))

    for slot_s, pov in project.arena_pilot_overrides.items():
        rank_idx = int(slot_s)
        if not (0 <= rank_idx < ARENA_LADDER_COUNT):
            continue
        orig_idx = order[rank_idx]
        if "prize" in pov and pov["prize"] is not None:
            arena_prize_overrides[rank_idx] = max(0, int(pov["prize"]))
        if "pilot" in pov and pov["pilot"]:
            arena_pilot_name_overrides[orig_idx] = str(pov["pilot"]).strip()[:23]
        orig_bio_raw = db.raw_arena_bios[ARENA_BIO_BND_START + orig_idx]
        cur_ac_nm = arena_bio_overrides.get(orig_idx, (None, None))[0] or (
            orig_bio_raw[24:48].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
        )
        cur_bio_txt = arena_bio_overrides.get(orig_idx, (None, None))[1] or (
            orig_bio_raw[52:314].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
        )
        new_ac_nm = str(pov["ac_name"]).strip()[:23] if pov.get("ac_name") else cur_ac_nm
        new_bio_txt = str(pov["bio"]).strip() if pov.get("bio") is not None else cur_bio_txt
        if pov.get("ac_name") or pov.get("bio") is not None:
            arena_bio_overrides[orig_idx] = (new_ac_nm, new_bio_txt)

    # Opponent AC overrides (Difficulty OP-I / AI + optional Cross-Pool Chaos + manual editor overrides)
    seed_str = base_res.seed
    op_mask_ov, ai_ov = compute_enemy_ai_and_opi_overrides(db, diff, seed_str)
    arena_ac_ov = dict(base_res.arena_ac_overrides)
    mission_ac_ov = dict(base_res.mission_ac_overrides)
    arena_set = set(db.arena_ac_bnds)
    mission_set = set(db.mission_ac_bnds)

    if exp.enabled and exp.cross_pool_ac_shuffle:
        all_bids = sorted(arena_set | mission_set)
        if len(all_bids) > 1:
            donors = list(all_bids)
            rng_x = random.Random(
                int.from_bytes(hashlib.sha256(f"{seed_str}::CROSS_POOL_AC".encode("utf-8")).digest()[:8], "big")
            )
            rng_x.shuffle(donors)
            for dst_b, src_b in zip(all_bids, donors):
                tgt = arena_ac_ov if dst_b in arena_set else mission_ac_ov
                _old_h, old_p, _old_d = tgt.get(dst_b, (None, None, dst_b))
                tgt[dst_b] = (db.raw_opponent_ac_headers[src_b], old_p, src_b)

    if exp.enabled and exp.clone_army_mode != "off":
        if exp.clone_army_mode == "player_clones":
            clone_slots_raw = struct.pack("<14H", *starter_slots)
            clone_paint_raw = (
                starter_paint if starter_paint is not None else db.raw_starter_3002[0x20:0x70]
            )
            donor_bid = 3002
        elif exp.clone_army_mode == "champion_clones":
            champ_hdr = db.raw_opponent_ac_headers[4350]
            clone_slots_raw = champ_hdr[0:28]
            clone_paint_raw = champ_hdr[0x20:0x70]
            donor_bid = 4350
        elif exp.clone_army_mode == "custom_clone":
            champ_hdr = db.raw_opponent_ac_headers[4350]
            clone_slots_raw = (
                struct.pack("<14H", *exp.clone_custom_slots)
                if len(exp.clone_custom_slots) == 14
                else champ_hdr[0:28]
            )
            clone_paint_raw = (
                bytes.fromhex(exp.clone_custom_paint_hex)
                if len(exp.clone_custom_paint_hex) == 160
                else champ_hdr[0x20:0x70]
            )
            donor_bid = 4350
        else:
            raise ValueError(f"Unknown clone_army_mode: {exp.clone_army_mode!r}")
        for bid in sorted(arena_set | mission_set):
            tgt = arena_ac_ov if bid in arena_set else mission_ac_ov
            prev_hdr, _prev_p, _prev_d = tgt.get(bid, (None, None, bid))
            hdr_buf = bytearray(prev_hdr or db.raw_opponent_ac_headers[bid])
            hdr_buf[0:28] = clone_slots_raw
            hdr_buf[0x20:0x70] = clone_paint_raw
            tgt[bid] = (bytes(hdr_buf), clone_paint_raw, donor_bid)
            if exp.clone_army_mode == "custom_clone":
                if exp.clone_custom_opi == "none":
                    op_mask_ov[bid] = (0, 0)
                elif exp.clone_custom_opi == "opi":
                    m0, m1 = op_mask_ov.get(bid, db.raw_opponent_op_masks[bid])
                    op_mask_ov[bid] = (m0, m1 | OP_INTENSIFY_BIT)
                elif exp.clone_custom_opi == "full_op":
                    op_mask_ov[bid] = (OP_INTENSIFY_FULL_ENH, OP_INTENSIFY_BIT)
                if exp.clone_custom_ai_donor in db.raw_opponent_ai_blocks:
                    ai_ov[bid] = db.raw_opponent_ai_blocks[exp.clone_custom_ai_donor]

    for bid_s, oov in project.opponent_ac_overrides.items():
        bid = int(bid_s)
        target_map = arena_ac_ov if bid in arena_set else (mission_ac_ov if bid in mission_set else None)
        if target_map is None:
            continue
        prev_hdr, prev_paint, prev_donor = target_map.get(bid, (None, None, bid))
        if oov.get("slots"):
            base_hdr = bytearray(prev_hdr or db.raw_opponent_ac_headers[bid])
            base_hdr[0:28] = struct.pack("<14H", *[int(x) for x in oov["slots"]])
            prev_hdr = bytes(base_hdr)
        if oov.get("paint_hex"):
            pb = bytes.fromhex(oov["paint_hex"])
            if len(pb) != 80:
                raise ValueError(f"Opponent BND {bid} paint_hex must be 80 bytes")
            prev_paint = pb
        if prev_hdr is not None or prev_paint is not None:
            target_map[bid] = (prev_hdr, prev_paint, prev_donor)
        if oov.get("op_mask") is not None:
            m0, m1 = oov["op_mask"]
            op_mask_ov[bid] = (int(m0), int(m1))
        if oov.get("ai_donor_bnd") is not None:
            donor_b = int(oov["ai_donor_bnd"])
            if donor_b in db.raw_opponent_ai_blocks:
                ai_ov[bid] = db.raw_opponent_ai_blocks[donor_b]

    standalone_ai_ov: Dict[int, bytes] = {}
    if exp.enabled and exp.ai_chaos_mode != "vanilla":
        cur_opp_ai = {
            bid: ai_ov.get(bid, db.raw_opponent_ai_blocks[bid])
            for bid in sorted(arena_set | mission_set)
            if bid in ai_ov or bid in db.raw_opponent_ai_blocks
        }
        mut_opp_ai, standalone_ai_ov = mutate_opponent_ai_blocks(
            cur_opp_ai,
            db.raw_standalone_ai_bnds,
            exp,
            seed_str,
        )
        ai_ov.update(mut_opp_ai)
    mission_bonus_ov = build_mission_bonus_patches(db.raw_mission_bonus_bnds, exp)

    # Prune identity price_overrides only if unchanged
    clean_prices = {
        k: v for k, v in price_overrides.items()
        if v != db.parts_by_key[k].price
    }

    extra_shop_waves = [
        (w_idx, w_mission, [cur_parts[p.key] for p in w_parts])
        for w_idx, w_mission, w_parts in base_res.extra_shop_waves
    ]
    drip_shop_unlocks = [
        (rec_idx, d_mission, cur_parts[p.key])
        for rec_idx, d_mission, p in base_res.drip_shop_unlocks
    ]

    compiled_res = replace(
        base_res,
        starter_ac=starter_ac,
        shop_tiers=shop_tiers,  # type: ignore[arg-type]
        unlock_3030_map=unlock_3030_map,
        hidden_map=hidden_map,
        price_overrides=clean_prices,
        effective_parts=cur_parts,
        stat_sub_patches=stat_sub_patches,
        starter_paint=starter_paint,
        starter_stash=starter_stash,
        unlock_3030_modes=unlock_modes,
        arena_ac_overrides=arena_ac_ov,
        mission_ac_overrides=mission_ac_ov,
        name_overrides=eff_names,
        stat_deltas=stat_deltas,
        arena_bio_overrides=arena_bio_overrides,
        extra_shop_waves=extra_shop_waves,
        drip_shop_unlocks=drip_shop_unlocks,
    )
    compiled_res.difficulty = analyze_seed(db, compiled_res)

    is_legal = _is_legal_starter(
        starter_ac,
        en_margin=0,
        require_lockon_weapon=False,
        archetype="standard",
    )
    if starter_ac.leg_load > starter_ac.legs.max_leg_weight:
        warnings.append(f"Starter Overweight: {starter_ac.leg_load} > {starter_ac.legs.max_leg_weight}")
    if starter_ac.core_load > starter_ac.core.max_weight:
        warnings.append(f"Starter Core Overloaded: {starter_ac.core_load} > {starter_ac.core.max_weight}")
    if starter_ac.en_surplus < 0:
        warnings.append(f"Starter EN Deficit: {starter_ac.en_surplus}")

    if exp.enabled and exp.allow_illegal_starter:
        is_legal = True
        if warnings:
            warnings = [f"[EXPERIMENTAL BYPASS] {w}" for w in warnings]

    exp_elf = build_experimental_elf_patches(db.iso_path, exp)
    if has_active_experimental_features(exp):
        warnings.append(
            f"EXPERIMENTAL LAB ARMED ({len(exp_elf)} ELF floats, "
            f"{len(standalone_ai_ov)} standalone AI, {len(mission_bonus_ov)} bonus tables)"
        )

    eff_non_ac, non_ac_sub_patches, non_ac_edit_count = materialize_non_ac_patches(
        db.raw_enemy_sub0,
        db.raw_enemy_sub1,
        db.non_ac_enemies,
        project.non_ac_global,
        project.non_ac_overrides,
        seed_str,
    )

    return CompiledProject(
        result=compiled_res,
        mission_pay_overrides=mission_pay_map,
        arena_prize_overrides=arena_prize_overrides,
        arena_pilot_name_overrides=arena_pilot_name_overrides,
        opponent_op_mask_overrides=op_mask_ov,
        opponent_ai_overrides=ai_ov,
        standalone_ai_overrides=standalone_ai_ov,
        mission_bonus_overrides=mission_bonus_ov,
        experimental_elf_patches=exp_elf,
        effective_non_ac=eff_non_ac,
        non_ac_sub_patches=non_ac_sub_patches,
        non_ac_edit_count=non_ac_edit_count,
        starter_is_legal=is_legal,
        warnings=warnings,
    )
