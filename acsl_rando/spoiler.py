"""Spoiler log, JSON spoiler, and blind Race Manifest writers for Wild Edition."""

from __future__ import annotations

import hashlib
import json
import struct
from typing import Any, Dict, List, Tuple

from .hints import get_hidden_part_hint, get_unlock_3030_hint
from .logic import RandomizerResult
from .parts_db import ARENA_AC_B49_BASE, ARENA_BIO_BND_START, ARENA_LADDER_COUNT, CAT_NAMES, SLOT_TO_CAT, GamePartsDatabase, Part
from .preset_code import encode_preset_code


_FAST_UNLOCK_HINT_OVERRIDES: Dict[int, str] = {
    32: "Arena: Defeat 1 opponent (Fast)",
    33: "Arena: Defeat 3 opponents (Fast)",
    34: "Arena: Defeat 6 opponents (Fast)",
    35: "Arena: Defeat 10 opponents (Fast)",
    47: "Corporate: Clear 5 Mirage missions (Fast)",
    48: "Corporate: Clear 4 Crest missions (Fast)",
    49: "Corporate: Clear 3 Kisaragi missions (Fast)",
}


def _fmt_part(p: Part | None, price_overrides: Dict[Tuple[int, int], int] | None = None) -> str:
    if p is None:
        return "(None)"
    if price_overrides is not None and p.key in price_overrides:
        eff = price_overrides[p.key]
        price_str = f", price={eff}c (was {p.price}c)" if eff != p.price else f", price={eff}c"
    else:
        price_str = f", price={p.price}c"
    return f"{p.name} [{p.cat_name}] (wt={p.weight}, en={p.en_drain}{price_str})"


def compute_placement_checksum(res: RandomizerResult) -> str:
    """Compute deterministic SHA-256 verification digest across all randomized placements."""
    h = hashlib.sha256()
    payload = {
        "seed": res.seed,
        "slots": res.starter_ac.slots,
        "stash": [list(p.key) for p in res.starter_stash],
        "tiers": [[list(p.key) for p in t] for t in res.shop_tiers],
        "u3030": [[s.record_index, list(p.key), res.unlock_3030_modes.get(s.record_index, s.mode)] for s, p in res.unlock_3030_map],
        "hidden": [[list(op.key), list(np.key)] for op, np in res.hidden_map],
        "prices": {f"{k[0]}:{k[1]}": v for k, v in sorted(res.price_overrides.items())},
    }
    h.update(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    return h.hexdigest()[:16].upper()


def format_spoiler(db: GamePartsDatabase, res: RandomizerResult) -> str:
    ac = res.starter_ac
    cfg = res.config
    po = res.price_overrides if res.price_overrides else None
    preset_code = encode_preset_code(cfg)

    lines: List[str] = []
    lines.append("========================================================================")
    lines.append("  SILENT LINE: ARMORED CORE (SLUS-20644) - BIGWHITE SPOILER LOG")
    lines.append("========================================================================")
    lines.append(f"Seed              : {res.seed}")
    lines.append(f"Mode Preset       : {cfg.mode_preset}")
    lines.append(f"Preset Code       : {preset_code}")
    lines.append(f"Checksum          : {compute_placement_checksum(res)}")
    if res.difficulty is not None:
        d = res.difficulty
        lines.append(
            f"Difficulty Rating : {d.score}/100 [{d.tier_label}] "
            f"(Starter={d.starter_score}/35, Tier0={d.tier0_score}/25, Prog={d.progression_score}/25, Econ={d.economy_score}/15)"
        )
    lines.append(
        f"Starter Options   : Legs={cfg.starter_leg_type}, Archetype={cfg.starter_archetype}, "
        f"Mfg={cfg.manufacturer}, Paint={cfg.paint_theme}, EN>={cfg.en_margin}, "
        f"LockOn={cfg.require_lockon_weapon}, Extras={cfg.randomize_starter_extras}"
    )
    lines.append(
        f"Shop & Unlocks    : Curve={cfg.shop_curve}, TierPace={cfg.shop_tier_pace}"
        + (f"(every={cfg.shop_unlock_every}m,count={cfg.shop_unlock_count})" if cfg.shop_tier_pace == "custom" else "")
        + f", Drip={cfg.shop_drip_mode}, Econ={cfg.economy_mode}, "
        f"Tier0Mins={cfg.respect_shop_quantities}, Weighted={cfg.weighted_tiers}, "
        f"Back2nd={cfg.starter_back_second_copy}, OPI-Hid={cfg.op_intensify_hidden_only}, "
        f"ShuffleModes={cfg.shuffle_unlock_modes}, FastUnlocks={cfg.fast_unlocks}"
    )
    lines.append(
        f"Ultra Chaos       : Frame={cfg.frame_chaos}, Weapon={cfg.weapon_chaos}, "
        f"FCS={cfg.fcs_chaos}, WpnShuffle={cfg.weapon_stat_shuffle}, Ballistics={cfg.ballistics_mode}, "
        f"Physics={cfg.physics_mode}, NameTags={cfg.name_tag_mode}, Ammo={cfg.ammo_mode}, OpSlots={cfg.op_slot_mode}"
    )
    lines.append(
        f"Stash & Rivals    : Stash={len(res.starter_stash)} (StartOPI={cfg.start_with_opi}), "
        f"ArenaACs={cfg.randomize_arena_acs}, ArenaPaint={cfg.randomize_arena_paint}, "
        f"MissionACs={cfg.randomize_mission_acs}, ShuffleArenaLadder={cfg.shuffle_arena_ranks}"
    )
    lines.append("")

    if res.difficulty is not None and (res.difficulty.notes or res.difficulty.key_part_locations):
        lines.append("--- DIFFICULTY BREAKDOWN & KEY PART LOCATIONS ---")
        for n in res.difficulty.notes:
            lines.append(f"  * {n}")
        for name, loc in res.difficulty.key_part_locations.items():
            lines.append(f"  - {name:14s}: {loc}")
        lines.append("")

    lines.append("--- STARTING AC ---")
    lines.append(f"  Head      : {_fmt_part(ac.head, po)} (AP={ac.head.ap})")
    lines.append(f"  Core      : {_fmt_part(ac.core, po)} (AP={ac.core.ap}, MaxArmWt={ac.core.max_weight}, OpSlots={ac.core.core_op_slots})")
    lines.append(
        f"  Arms      : {_fmt_part(ac.arms, po)} (AP={ac.arms.ap}"
        + (", WEAPON ARMS" if ac.arms.is_weapon_arms else "")
        + ")"
    )
    leg_tag = ac.legs.leg_archetype.upper() or "STANDARD"
    lines.append(f"  Legs      : {_fmt_part(ac.legs, po)} (AP={ac.legs.ap}, MaxLegWt={ac.legs.max_leg_weight}, Spd={ac.legs.move_speed}, {leg_tag})")
    lines.append(f"  Booster   : {_fmt_part(ac.booster, po) if ac.booster else '(None - Tank/Hover legs)'}")
    lines.append(f"  FCS       : {_fmt_part(ac.fcs, po)}")
    lines.append(f"  Generator : {_fmt_part(ac.generator, po)} (Output={ac.generator.en_output})")
    lines.append(f"  Radiator  : {_fmt_part(ac.radiator, po)} (Cooling={ac.radiator.cooling})")
    lines.append(f"  Inside    : {_fmt_part(ac.inside, po)}")
    lines.append(f"  Extension : {_fmt_part(ac.extension, po)}")
    lines.append(f"  R-Back    : {_fmt_part(ac.r_back, po)}")
    lines.append(f"  L-Back    : {_fmt_part(ac.l_back, po)}")
    lines.append(f"  R-Arm     : {_fmt_part(ac.r_arm, po)}")
    lines.append(f"  L-Arm     : {_fmt_part(ac.l_arm, po)}")
    lines.append("")
    orig_val = sum(p.price for p in ac.equipped_parts)
    eff_val = sum(res.price_overrides.get(p.key, p.price) for p in ac.equipped_parts)
    lines.append(
        f"  Totals    : AP={ac.total_ap} | LegLoad={ac.leg_load}/{ac.legs.max_leg_weight} | "
        f"CoreLoad={ac.core_load}/{ac.core.max_weight} | "
        f"EN={ac.total_en_drain}/{ac.generator.en_output} (+{ac.en_surplus} surplus)"
    )
    lines.append(f"  Armament  : {ac.arm_back_count} arm+back parts, {ac.weapon_count} weapons ({ac.lockon_firearm_count} lock-on)")
    lines.append(f"  Value     : {eff_val:,}c" + (f" (original: {orig_val:,}c)" if res.price_overrides else ""))
    lines.append("")

    if res.starter_stash:
        lines.append(f"--- STARTING GARAGE STASH ({len(res.starter_stash)} bonus parts granted at New Game) ---")
        for sp in res.starter_stash:
            lines.append(f"  + {_fmt_part(sp, po)}")
        lines.append("")

    if res.stat_highlights:
        lines.append("--- STAT & WEAPON CHAOS HIGHLIGHTS ---")
        for hl in res.stat_highlights:
            lines.append(f"  * {hl}")
        lines.append("")

    if res.weapon_shuffle_map:
        lines.append(f"--- WEAPON MUSICAL CHAIRS ({len(res.weapon_shuffle_map)} swapped weapon profiles) ---")
        for dest_k, donor in sorted(res.weapon_shuffle_map.items()):
            dst_name = db.parts_by_key[dest_k].name
            lines.append(f"  {dst_name:16s} <- {donor}")
        lines.append("")

    if res.arena_ladder_summary:
        lines.append(f"--- SHUFFLED ARENA LADDER ({len(res.arena_ladder_summary)} opponents) ---")
        for new_rk, pilot, ac_name, orig_rk in res.arena_ladder_summary:
            lines.append(f"  Rank #{new_rk:2d}: {pilot:16s} | {ac_name:18s} (was #{orig_rk:2d})")
        lines.append("")

    starter_keys = {p.key for p in ac.equipped_parts}
    show_prices = cfg.economy_mode in ("chaos_prices", "poverty_chaos", "dollar_store", "hyperinflation")
    for tier_idx, tier_parts in enumerate(res.shop_tiers):
        w1_m, w2_m = res.shop_wave_missions
        if tier_idx == 0:
            label = "Tier 0 (Initial Shop)"
        elif tier_idx == 1:
            label = f"Wave 1 / Tier 1 (After Mission {w1_m})"
        else:
            label = (
                f"Wave 2 / Tier 2 (After Mission {w2_m})"
                if w2_m > 0
                else "Wave 2 / Tier 2 (Disabled / Empty)"
            )
        extra_2nd = sum(1 for p in tier_parts if p.key in starter_keys) if tier_idx == 0 else 0
        if extra_2nd > 0:
            copy_word = "copy" if extra_2nd == 1 else "copies"
            lines.append(
                f"--- SHOP {label.upper()} ({len(tier_parts)} parts; includes {extra_2nd} starter back 2nd {copy_word}) ---"
            )
        else:
            lines.append(f"--- SHOP {label.upper()} ({len(tier_parts)} parts) ---")
        by_cat = {c: [] for c in range(14)}
        for p in tier_parts:
            by_cat[p.cat].append(p)
        for c in range(14):
            plist = sorted(by_cat[c], key=lambda x: x.pidx)
            if show_prices:
                entries = [
                    f"{p.name} ({res.price_overrides.get(p.key, p.price):,}c)"
                    + (" (2nd copy)" if p.key in starter_keys else "")
                    for p in plist
                ]
            else:
                entries = [
                    f"{p.name} (2nd copy)" if p.key in starter_keys else p.name
                    for p in plist
                ]
            names = ", ".join(entries) if entries else "(None)"
            lines.append(f"  {CAT_NAMES[c]:9s} ({len(plist):2d}): {names}")
        lines.append("")

    lines.append(f"--- PROGRESSION / ARENA / MAIL UNLOCKS (ID=3030: {len(res.unlock_3030_map)} slots, vanilla slot -> randomized part) ---")
    for slot, new_p in res.unlock_3030_map:
        orig = db.parts_by_key[(slot.orig_cat, slot.orig_pidx)]
        eff_mode = res.unlock_3030_modes.get(slot.record_index, slot.mode)
        mode_str = "SHOP" if eff_mode != 0 else "REWARD"
        hint = (
            _FAST_UNLOCK_HINT_OVERRIDES[slot.record_index]
            if (cfg.fast_unlocks and slot.record_index in _FAST_UNLOCK_HINT_OVERRIDES)
            else get_unlock_3030_hint(slot.record_index)
        )
        lines.append(
            f"  [rec {slot.record_index:2d} | {mode_str:6s}] "
            f"{orig.name:16s} ({orig.cat_name:9s}) -> {new_p.name:16s} ({new_p.cat_name:9s}) | {hint}"
        )
    lines.append("")

    lines.append(f"--- MISSION HIDDEN / SECRET REWARD PARTS ({len(res.hidden_map)} parts, vanilla hidden part -> randomized part) ---")
    for orig_p, new_p in res.hidden_map:
        hint = get_hidden_part_hint(orig_p.key)
        lines.append(
            f"  {orig_p.name:16s} ({orig_p.cat_name:9s}) -> {new_p.name:16s} ({new_p.cat_name:9s}) | {hint}"
        )
    lines.append("")

    if res.extra_shop_waves:
        lines.append(f"--- MULTI-WAVE SHOP RELEASES ({len(res.extra_shop_waves)} extra waves) ---")
        for wave_idx, m_num, wave_parts in res.extra_shop_waves:
            names = ", ".join(p.name for p in sorted(wave_parts, key=lambda x: (x.cat, x.pidx))) or "(None)"
            lines.append(f"  Wave {wave_idx} (After Mission {m_num:2d}, {len(wave_parts):2d} parts): {names}")
        lines.append("")

    if res.drip_shop_unlocks:
        lines.append(f"--- DRIP-FEED SHOP UNLOCKS ({len(res.drip_shop_unlocks)} parts across missions) ---")
        for rec_idx, m_num, d_part in res.drip_shop_unlocks:
            pr = res.price_overrides.get(d_part.key, d_part.price)
            lines.append(
                f"  [rec {rec_idx:3d} | Mission {m_num:2d}] {d_part.name:16s} ({d_part.cat_name:9s}, {pr:,}c)"
            )
        lines.append("")

    def _fmt_hdr_summary(hdr_128: bytes) -> str:
        slots = struct.unpack_from("<14H", hdr_128, 0)
        def _pn(si: int) -> str:
            pidx = slots[si]
            if pidx == 0:
                return "-"
            p = db.parts_by_key.get((SLOT_TO_CAT[si], pidx))
            return p.name if p else f"{SLOT_TO_CAT[si]}:{pidx}"
        ap = sum(
            db.parts_by_key[(SLOT_TO_CAT[si], slots[si])].ap
            for si in (0, 1, 2, 3)
            if (SLOT_TO_CAT[si], slots[si]) in db.parts_by_key
        )
        return f"{_pn(3)} | {_pn(1)} | R={_pn(12)} | L={_pn(13)} (AP={ap})"

    if res.arena_ac_overrides:
        lines.append(f"--- EX ARENA & PAINT OVERRIDES ({len(res.arena_ac_overrides)} ACs modified) ---")
        for bid, (donor_hdr, _paint, donor_bid) in sorted(res.arena_ac_overrides.items()):
            if donor_hdr is not None:
                lines.append(f"  BND {bid} <- BND {donor_bid}: {_fmt_hdr_summary(donor_hdr)}")
            else:
                lines.append(f"  BND {bid}: Custom paint applied")
        lines.append("")

    if res.mission_ac_overrides:
        lines.append(f"--- MISSION ENEMY ACs ({len(res.mission_ac_overrides)} ACs modified) ---")
        for bid, (donor_hdr, _paint, donor_bid) in sorted(res.mission_ac_overrides.items()):
            if donor_hdr is not None:
                lines.append(f"  BND {bid} <- BND {donor_bid}: {_fmt_hdr_summary(donor_hdr)}")
            else:
                lines.append(f"  BND {bid}: Custom paint applied")
        lines.append("")

    return "\n".join(lines)


def write_spoiler(path: str, db: GamePartsDatabase, res: RandomizerResult) -> None:
    text = format_spoiler(db, res)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def write_race_manifest(path: str, res: RandomizerResult) -> None:
    """Write a spoiler-free race verification manifest (zero placement leaks)."""
    cfg = res.config
    lines = [
        "========================================================================",
        "  SILENT LINE: ARMORED CORE - RACE VERIFICATION MANIFEST (SPOILER-FREE)",
        "========================================================================",
        f"Seed        : {res.seed}",
        f"Preset Code : {encode_preset_code(cfg)}",
        f"Checksum    : {compute_placement_checksum(res)}",
        "",
        "All runners sharing this Seed + Preset Code + Checksum have identical swaps,",
        "starting builds, shop tiers, prices, and stat rolls.",
        "",
    ]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def write_json_spoiler(path: str, db: GamePartsDatabase, res: RandomizerResult) -> None:
    """Write machine-readable JSON spoiler data."""
    cfg = res.config
    data: Dict[str, Any] = {
        "seed": res.seed,
        "preset_code": encode_preset_code(cfg),
        "checksum": compute_placement_checksum(res),
        "difficulty": (
            {
                "score": res.difficulty.score,
                "tier_label": res.difficulty.tier_label,
                "starter_score": res.difficulty.starter_score,
                "tier0_score": res.difficulty.tier0_score,
                "progression_score": res.difficulty.progression_score,
                "economy_score": res.difficulty.economy_score,
                "key_part_locations": res.difficulty.key_part_locations,
                "notes": res.difficulty.notes,
            }
            if res.difficulty
            else None
        ),
        "starter_ac": {
            "slots": res.starter_ac.slots,
            "total_ap": res.starter_ac.total_ap,
            "en_surplus": res.starter_ac.en_surplus,
            "parts": {str(slot_i): p.name for slot_i, p in res.starter_ac.equipped_slot_parts},
        },
        "starter_stash": [p.name for p in res.starter_stash],
        "shop_tiers": [[p.name for p in tier] for tier in res.shop_tiers],
        "extra_shop_waves": [
            {"wave_index": w_i, "mission": m_n, "parts": [p.name for p in w_p]}
            for w_i, m_n, w_p in res.extra_shop_waves
        ],
        "drip_shop_unlocks": [
            {"record_index": r_i, "mission": m_n, "part": p.name}
            for r_i, m_n, p in res.drip_shop_unlocks
        ],
        "unlock_3030": [
            {
                "record_index": slot.record_index,
                "vanilla_part": db.parts_by_key[(slot.orig_cat, slot.orig_pidx)].name,
                "randomized_part": new_p.name,
                "mode": "SHOP" if res.unlock_3030_modes.get(slot.record_index, slot.mode) != 0 else "REWARD",
                "hint": get_unlock_3030_hint(slot.record_index),
            }
            for slot, new_p in res.unlock_3030_map
        ],
        "hidden_parts": [
            {
                "vanilla_part": orig_p.name,
                "randomized_part": new_p.name,
                "hint": get_hidden_part_hint(orig_p.key),
            }
            for orig_p, new_p in res.hidden_map
        ],
        "stat_highlights": res.stat_highlights,
        "weapon_shuffle": {db.parts_by_key[k].name: v for k, v in sorted(res.weapon_shuffle_map.items())},
        "name_tags": {db.parts_by_key[k].name: v for k, v in sorted(res.name_overrides.items())},
        "arena_ladder": [
            {"new_rank": rk, "pilot": p, "ac_name": acn, "orig_rank": ork}
            for rk, p, acn, ork in res.arena_ladder_summary
        ],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
