"""Local Dark-Mode Web Studio HTTP server bridging browser UI and ModProject engine."""

from __future__ import annotations

from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import struct
import sys
import threading
import traceback
from typing import Any, Dict, Optional
import webbrowser

from . import __version__
from .analyzer import hunt_seeds
from .difficulty import (
    DIFFICULTY_PRESETS,
    DIFFICULTY_PRESET_DESCRIPTIONS,
    ENEMY_AI_MODES,
    ENEMY_OPI_MODES,
    apply_difficulty_preset,
)
from .experimental import (
    AI_CHAOS_MODES,
    CLONE_ARMY_MODES,
    CLONE_CUSTOM_OPI_MODES,
    WEAPON_BREAK_MODES,
    ExperimentalConfig,
    has_active_experimental_features,
    validate_experimental_config,
)
from .hints import get_hidden_part_hint, get_unlock_3030_hint
from .html_spoiler import write_html_spoiler
from .iso_bnd import copy_and_patch_iso
from .logic import normalize_seed
from .mips_patch import build_patches
from .non_ac_enemies import (
    NonAcGlobalConfig,
    def_damage_pct,
    validate_non_ac_global_config,
    weapon_type_label,
)
from .pack import generate_tournament_pack
from .paint import generate_paint_bytes
from .parts_db import (
    AMMO_MODES,
    ARENA_AC_B49_BASE,
    ARENA_BIO_BND_START,
    ARENA_LADDER_COUNT,
    BALLISTICS_MODES,
    CAT_NAMES,
    CHAOS_LEVELS,
    ECONOMY_MODES,
    FCS_CHAOS_MODES,
    MANUFACTURERS,
    MODE_PRESETS,
    NAME_TAG_MODES,
    OP_INTENSIFY_BIT,
    OP_SLOT_MODES,
    PAINT_THEMES,
    PHYSICS_MODES,
    SHOP_CURVES,
    SHOP_DRIP_MODES,
    SHOP_TIER_PACES,
    SLOT_TO_CAT,
    STARTER_ARCHETYPES,
    STARTER_LEG_TYPES,
    WEAPON_SHUFFLE_MODES,
    GamePartsDatabase,
    Part,
    load_database_from_iso,
)
from .preset_code import (
    decode_preset_code,
    decode_project_code,
    encode_preset_code,
    encode_project_code,
)
from .presets import MODE_PRESET_DESCRIPTIONS, apply_mode_preset
from .project import CompiledProject, ModProject, compile_project
from .spoiler import (
    compute_placement_checksum,
    write_json_spoiler,
    write_race_manifest,
    write_spoiler,
)
from .studio_ui import STUDIO_HTML
from .updater import (
    SKIP_UPDATE_ENV,
    UpdateInfo,
    check_for_update,
    cleanup_stale_staged_exe,
    download_update_binary,
    launch_windows_swap_and_restart,
)


class StudioSession:
    """Thread-safe in-memory state holder for one Silent Line Studio session."""

    def __init__(
        self,
        initial_iso: str = "",
        initial_project: Optional[ModProject] = None,
        skip_update_check: bool = False,
    ):
        self._lock = threading.Lock()
        if sys.platform == "win32" and getattr(sys, "frozen", False):
            cleanup_stale_staged_exe(sys.executable)
        self.iso_path = os.path.abspath(initial_iso) if initial_iso and os.path.isfile(initial_iso) else ""
        self.db: Optional[GamePartsDatabase] = load_database_from_iso(self.iso_path) if self.iso_path else None
        self.project: ModProject = initial_project or ModProject()
        if not self.project.randomizer.seed:
            self.project.randomizer = replace(self.project.randomizer, seed=normalize_seed(""))
        self.compiled: Optional[CompiledProject] = (
            compile_project(self.db, self.project) if self.db else None
        )
        self.build_running = False
        self.build_progress = 0.0
        self.build_message = "Ready."
        self.build_error = ""
        self.build_log = ""
        self.update_info: Optional[UpdateInfo] = None
        self.update_checked: bool = bool(skip_update_check or os.environ.get(SKIP_UPDATE_ENV) == "1")
        if not self.update_checked:
            threading.Thread(target=self._bg_check_update, daemon=True).start()

    def _bg_check_update(self) -> None:
        try:
            info = check_for_update(current_version=__version__, timeout=5.0)
            with self._lock:
                self.update_info = info
        finally:
            with self._lock:
                self.update_checked = True

    def force_check_update(self) -> Dict[str, Any]:
        info = check_for_update(current_version=__version__, timeout=5.0)
        with self._lock:
            self.update_info = info
            self.update_checked = True
        return self.update_status_payload()

    def update_status_payload(self) -> Dict[str, Any]:
        import sys
        with self._lock:
            info = self.update_info
            checked = self.update_checked
        return {
            "available": info is not None,
            "checking": not checked,
            "frozen": bool(sys.platform == "win32" and getattr(sys, "frozen", False)),
            "current_version": __version__,
            "latest_version": info.latest_version if info else __version__,
            "tag_name": info.tag_name if info else f"v{__version__}",
            "release_url": info.release_url if info else "",
            "asset_size": info.asset_size if info else 0,
        }

    def load_iso(self, iso_path: str) -> None:
        clean = os.path.abspath(iso_path)
        db = load_database_from_iso(clean)
        with self._lock:
            self.iso_path = clean
            self.db = db
            self.compiled = compile_project(db, self.project)

    def recompile(self) -> None:
        if self.db is None:
            return
        self.compiled = compile_project(self.db, self.project)

    def state_payload(self) -> Dict[str, Any]:
        with self._lock:
            from .app import default_output_path, _format_cli_summary

            seed_str = self.compiled.result.seed if self.compiled else (self.project.randomizer.seed or "SEED")
            def_out = default_output_path(self.iso_path, seed_str) if self.iso_path else ""
            options = {
                "cat_names": list(CAT_NAMES),
                "mode_presets": list(MODE_PRESETS),
                "mode_preset_descriptions": dict(MODE_PRESET_DESCRIPTIONS),
                "difficulty_presets": list(DIFFICULTY_PRESETS),
                "difficulty_preset_descriptions": dict(DIFFICULTY_PRESET_DESCRIPTIONS),
                "enemy_opi_modes": list(ENEMY_OPI_MODES),
                "enemy_ai_modes": list(ENEMY_AI_MODES),
                "weapon_break_modes": list(WEAPON_BREAK_MODES),
                "ai_chaos_modes": list(AI_CHAOS_MODES),
                "clone_army_modes": list(CLONE_ARMY_MODES),
                "clone_custom_opi_modes": list(CLONE_CUSTOM_OPI_MODES),
                "shop_curves": list(SHOP_CURVES),
                "shop_tier_paces": list(SHOP_TIER_PACES),
                "shop_drip_modes": list(SHOP_DRIP_MODES),
                "economy_modes": list(ECONOMY_MODES),
                "starter_leg_types": list(STARTER_LEG_TYPES),
                "starter_archetypes": list(STARTER_ARCHETYPES),
                "manufacturers": list(MANUFACTURERS),
                "paint_themes": list(PAINT_THEMES),
                "chaos_levels": list(CHAOS_LEVELS),
                "fcs_chaos_modes": list(FCS_CHAOS_MODES),
                "weapon_shuffle_modes": list(WEAPON_SHUFFLE_MODES),
                "ballistics_modes": list(BALLISTICS_MODES),
                "physics_modes": list(PHYSICS_MODES),
                "name_tag_modes": list(NAME_TAG_MODES),
                "ammo_modes": list(AMMO_MODES),
                "op_slot_modes": list(OP_SLOT_MODES),
            }
            if self.db is None or self.compiled is None:
                return {
                    "version": __version__,
                    "iso_path": self.iso_path,
                    "default_out_iso": def_out,
                    "project": self.project.to_dict(),
                    "options": options,
                    "compiled": {
                        "seed": seed_str,
                        "preset_code": encode_preset_code(self.project.randomizer),
                        "share_code": encode_project_code(self.project),
                        "difficulty_score": 0,
                        "difficulty_label": "",
                        "summary_text": "Pick your clean Silent Line - Armored Core (USA).iso above to begin.",
                        "starter_is_legal": True,
                        "experimental_active": has_active_experimental_features(self.project.experimental),
                        "warnings": [],
                        "starter": {"slots": [0]*14, "total_ap": 0, "leg_load": 0, "max_leg_weight": 0, "core_load": 0, "max_core_weight": 0, "total_en_drain": 0, "en_output": 0, "en_surplus": 0},
                        "starter_paint_hex": "00" * 80,
                        "starter_stash_keys": [],
                        "champion_slots": [0] * 14,
                        "champion_paint_hex": "00" * 80,
                    },
                    "parts": [],
                    "missions": [],
                    "arena_ladder": [],
                    "opponents": [],
                    "non_ac_enemies": [],
                    "non_ac_edit_count": 0,
                    "progression": {"unlocks": [], "hidden": [], "t0": [], "t1": [], "t2": []},
                }

            cp = self.compiled
            res = cp.result
            db = self.db
            ac = res.starter_ac
            paint_bytes = res.starter_paint if res.starter_paint is not None else db.raw_starter_3002[0x20:0x70]

            parts_out = []
            for k in sorted(res.effective_parts.keys()):
                p = res.effective_parts[k]
                parts_out.append({
                    "key": f"{p.cat}:{p.pidx}",
                    "cat": p.cat,
                    "pidx": p.pidx,
                    "sub": p.sub,
                    "cat_name": p.cat_name,
                    "model": p.model,
                    "name": p.name,
                    "display_name": res.name_overrides.get(k, p.name),
                    "type_label": p.type_label,
                    "price": res.price_overrides.get(k, p.price),
                    "weight": p.weight,
                    "en_drain": p.en_drain,
                    "ap": p.ap,
                    "shell_def": p.shell_def,
                    "en_def": p.en_def,
                    "part_cooling": p.part_cooling,
                    "max_weight": p.max_weight,
                    "core_op_slots": p.core_op_slots,
                    "ob_thrust": p.ob_thrust,
                    "ob_en_drain": p.ob_en_drain,
                    "max_leg_weight": p.max_leg_weight,
                    "move_speed": p.move_speed,
                    "boost_power": p.boost_power,
                    "boost_drain": p.boost_drain,
                    "fcs_max_lock": p.fcs_max_lock,
                    "fcs_lock_speed": p.fcs_lock_speed,
                    "fcs_sight_w": p.fcs_sight_w,
                    "fcs_sight_h": p.fcs_sight_h,
                    "fcs_lock_range": round(p.fcs_lock_range, 2),
                    "en_output": p.en_output,
                    "max_charge": p.max_charge,
                    "cooling": p.cooling,
                    "forced_cooling": p.forced_cooling,
                    "op_slot_cost": p.op_slot_cost,
                    "has_weapon_block": p.weapon_block_rel >= 0,
                    "weapon_damage": p.weapon_damage,
                    "weapon_ammo": p.weapon_ammo,
                    "weapon_ammo_cost": p.weapon_ammo_cost,
                    "weapon_reload": p.weapon_reload,
                    "weapon_heat": p.weapon_heat,
                    "weapon_velocity": round(p.weapon_velocity, 3),
                    "weapon_range": round(p.weapon_range, 2),
                    "blade_en_drain": p.blade_en_drain,
                    "blade_length": p.blade_length,
                })

            missions_out = [
                {
                    "index": m.index,
                    "title": m.title,
                    "base_pay": m.base_pay,
                    "eff_pay": cp.mission_pay_overrides.get(m.index, m.base_pay),
                }
                for m in db.missions
            ]

            order = res.arena_ladder_order if res.arena_ladder_order else list(range(ARENA_LADDER_COUNT))
            arena_out = []
            for rank_idx, orig_idx in enumerate(order):
                orig_bio = db.raw_arena_bios[ARENA_BIO_BND_START + orig_idx]
                slot_bio = db.raw_arena_bios[ARENA_BIO_BND_START + rank_idx]
                pilot = cp.arena_pilot_name_overrides.get(orig_idx) or (
                    orig_bio[:24].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
                )
                bio_ov = res.arena_bio_overrides.get(orig_idx)
                ac_nm = bio_ov[0] if bio_ov else orig_bio[24:48].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
                bio_txt = bio_ov[1] if bio_ov else orig_bio[52:314].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
                prize = cp.arena_prize_overrides.get(rank_idx, struct.unpack_from("<I", slot_bio, 320)[0])
                arena_out.append({
                    "rank_idx": rank_idx,
                    "rank_1based": rank_idx + 1,
                    "orig_rank_1based": orig_idx + 1,
                    "pilot": pilot,
                    "ac_name": ac_nm,
                    "prize": prize,
                    "bio": bio_txt,
                })

            # Opponent metadata lookup (for readable labels)
            arena_bnd_labels: Dict[int, str] = {}
            if db.raw_arena_7000:
                for i in range(ARENA_LADDER_COUNT):
                    b49 = db.raw_arena_7000[i * 0x38 + 49]
                    bid = ARENA_AC_B49_BASE + b49
                    pnm = db.raw_arena_bios[ARENA_BIO_BND_START + i][:24].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
                    arena_bnd_labels[bid] = f"Arena #{i+1} ({pnm})"

            opp_out = []
            for bid in sorted(db.arena_ac_bnds + db.mission_ac_bnds):
                ov_map = res.arena_ac_overrides if bid in db.arena_ac_bnds else res.mission_ac_overrides
                donor_hdr, _p, donor_bid = ov_map.get(bid, (None, None, bid))
                hdr = donor_hdr if donor_hdr is not None else db.raw_opponent_ac_headers[bid]
                slots = list(struct.unpack_from("<14H", hdr, 0))
                op_m = cp.opponent_op_mask_overrides.get(bid, struct.unpack_from("<2I", hdr, 0x70))
                hd = db.parts_by_key[(0, slots[0])].name
                cr = db.parts_by_key[(1, slots[1])].name
                lg = db.parts_by_key[(3, slots[3])].name
                lbl = arena_bnd_labels.get(bid) or ("EX Arena" if bid in db.arena_ac_bnds else "Mission AC")
                opp_out.append({
                    "bnd_id": bid,
                    "label": lbl,
                    "slots": slots,
                    "summary": f"{hd} | {cr} | {lg}",
                    "op_mask": [op_m[0], op_m[1]],
                    "has_opi": bool(op_m[1] & OP_INTENSIFY_BIT),
                    "has_ai": bid in db.raw_opponent_ai_blocks,
                })

            def _tier_list(tparts: list[Part]) -> list[dict[str, Any]]:
                return [
                    {
                        "name": res.name_overrides.get(p.key, p.name),
                        "cat_name": p.cat_name,
                        "price": res.price_overrides.get(p.key, p.price),
                    }
                    for p in tparts
                ]

            unlocks_out = [
                {
                    "record_index": s.record_index,
                    "orig_name": db.parts_by_key[(s.orig_cat, s.orig_pidx)].name,
                    "target_key": f"{p.cat}:{p.pidx}",
                    "target_name": res.name_overrides.get(p.key, p.name),
                    "mode": res.unlock_3030_modes.get(s.record_index, s.mode),
                    "hint": get_unlock_3030_hint(s.record_index),
                }
                for s, p in res.unlock_3030_map
            ]
            hidden_out = [
                {
                    "orig_key": f"{op.cat}:{op.pidx}",
                    "orig_name": op.name,
                    "target_key": f"{np.cat}:{np.pidx}",
                    "target_name": res.name_overrides.get(np.key, np.name),
                    "hint": get_hidden_part_hint(op.key),
                }
                for op, np in res.hidden_map
            ]

            def _non_ac_sort_key(e_obj: Any) -> tuple[int, int]:
                if e_obj.index == 46:
                    return (0, e_obj.index)
                if e_obj.category == "boss":
                    return (1, e_obj.index)
                if not e_obj.protected and e_obj.total_spawns > 0:
                    return (2, e_obj.index)
                if e_obj.protected:
                    return (3, e_obj.index)
                return (4, e_obj.index)

            non_ac_out = []
            for orig_e in sorted(db.non_ac_enemies.values(), key=_non_ac_sort_key):
                eff_e = cp.effective_non_ac.get(orig_e.index, orig_e)
                non_ac_out.append({
                    "index": eff_e.index,
                    "name": eff_e.name,
                    "category": eff_e.category,
                    "protected": eff_e.protected,
                    "missions": list(eff_e.missions),
                    "total_spawns": eff_e.total_spawns,
                    "behavior_id": eff_e.behavior_id,
                    "flags": eff_e.flags,
                    "weapon_bank_idx": eff_e.weapon_bank_idx,
                    "shared_weapon_bank_peers": list(eff_e.shared_weapon_bank_peers),
                    "modified": eff_e != orig_e,
                    "ap": eff_e.ap,
                    "shell_def": eff_e.shell_def,
                    "en_def": eff_e.en_def,
                    "special_def": eff_e.special_def,
                    "en_dmg_pct": def_damage_pct(eff_e.en_def),
                    "shell_dmg_pct": def_damage_pct(eff_e.shell_def),
                    "hitbox_radius": eff_e.hitbox_radius,
                    "hitbox_height": eff_e.hitbox_height,
                    "turn_speed": eff_e.turn_speed,
                    "fwd_accel": eff_e.fwd_accel,
                    "max_fwd_speed": eff_e.max_fwd_speed,
                    "strafe_accel": eff_e.strafe_accel,
                    "max_strafe_speed": eff_e.max_strafe_speed,
                    "max_vert_speed": eff_e.max_vert_speed,
                    "w0_flags": eff_e.w0_flags,
                    "w0_type": weapon_type_label(eff_e.w0_flags),
                    "w0_damage": eff_e.w0_damage,
                    "w0_heat": eff_e.w0_heat,
                    "w0_ammo": eff_e.w0_ammo,
                    "w0_reload": eff_e.w0_reload,
                    "w0_velocity": eff_e.w0_velocity,
                    "w0_range": eff_e.w0_range,
                    "w1_flags": eff_e.w1_flags,
                    "w1_type": weapon_type_label(eff_e.w1_flags),
                    "w1_damage": eff_e.w1_damage,
                    "w1_heat": eff_e.w1_heat,
                    "w1_ammo": eff_e.w1_ammo,
                    "w1_reload": eff_e.w1_reload,
                    "w1_velocity": eff_e.w1_velocity,
                    "w1_range": eff_e.w1_range,
                    "vanilla": {
                        "ap": orig_e.ap,
                        "shell_def": orig_e.shell_def,
                        "en_def": orig_e.en_def,
                        "special_def": orig_e.special_def,
                        "w0_damage": orig_e.w0_damage,
                        "w1_damage": orig_e.w1_damage,
                        "max_fwd_speed": orig_e.max_fwd_speed,
                        "max_strafe_speed": orig_e.max_strafe_speed,
                    },
                })

            return {
                "version": __version__,
                "iso_path": self.iso_path,
                "default_out_iso": def_out,
                "project": self.project.to_dict(),
                "options": options,
                "compiled": {
                    "seed": res.seed,
                    "preset_code": encode_preset_code(res.config),
                    "share_code": encode_project_code(self.project),
                    "difficulty_score": res.difficulty.score if res.difficulty else 0,
                    "difficulty_label": res.difficulty.tier_label if res.difficulty else "",
                    "summary_text": _format_cli_summary(res),
                    "starter_is_legal": cp.starter_is_legal,
                    "experimental_active": has_active_experimental_features(self.project.experimental),
                    "warnings": cp.warnings,
                    "starter": {
                        "slots": ac.slots,
                        "total_ap": ac.total_ap,
                        "leg_load": ac.leg_load,
                        "max_leg_weight": ac.legs.max_leg_weight,
                        "core_load": ac.core_load,
                        "max_core_weight": ac.core.max_weight,
                        "total_en_drain": ac.total_en_drain,
                        "en_output": ac.generator.en_output,
                        "en_surplus": ac.en_surplus,
                    },
                    "starter_paint_hex": paint_bytes.hex(),
                    "starter_stash_keys": [f"{p.cat}:{p.pidx}" for p in res.starter_stash],
                    "champion_slots": list(struct.unpack_from("<14H", db.raw_opponent_ac_headers[4350], 0)),
                    "champion_paint_hex": db.raw_opponent_ac_headers[4350][0x20:0x70].hex(),
                },
                "parts": parts_out,
                "missions": missions_out,
                "arena_ladder": arena_out,
                "opponents": opp_out,
                "non_ac_enemies": non_ac_out,
                "non_ac_edit_count": cp.non_ac_edit_count,
                "progression": {
                    "unlocks": unlocks_out,
                    "hidden": hidden_out,
                    "t0": _tier_list(res.shop_tiers[0]),
                    "t1": _tier_list(res.shop_tiers[1]),
                    "t2": _tier_list(res.shop_tiers[2]),
                },
            }

    def apply_patch(self, patch: Dict[str, Any]) -> None:
        with self._lock:
            if "randomize_enabled" in patch:
                self.project.randomize_enabled = bool(patch["randomize_enabled"])
            if "randomizer" in patch:
                r_upd = dict(patch["randomizer"])
                valid = set(self.project.randomizer.__dataclass_fields__.keys())
                self.project.randomizer = replace(
                    self.project.randomizer,
                    **{k: v for k, v in r_upd.items() if k in valid},
                )
            if "difficulty" in patch:
                from .difficulty import DifficultyConfig, validate_difficulty_config
                d_upd = dict(patch["difficulty"])
                cur_d = self.project.difficulty
                valid = set(DifficultyConfig.__dataclass_fields__.keys())
                self.project.difficulty = validate_difficulty_config(
                    replace(cur_d, **{k: v for k, v in d_upd.items() if k in valid})
                )
            if "experimental" in patch:
                e_upd = dict(patch["experimental"])
                cur_e = self.project.experimental
                valid = set(ExperimentalConfig.__dataclass_fields__.keys())
                self.project.experimental = validate_experimental_config(
                    replace(cur_e, **{k: v for k, v in e_upd.items() if k in valid})
                )
            if "part_edits" in patch:
                for pk, ed in patch["part_edits"].items():
                    self.project.part_edits.setdefault(pk, {}).update(ed)
            if "replace_part_edits" in patch:
                self.project.part_edits = dict(patch["replace_part_edits"])
            if "starter_ac_slots" in patch:
                self.project.starter_ac_slots = list(patch["starter_ac_slots"])
            if "starter_paint_hex" in patch:
                self.project.starter_paint_hex = patch["starter_paint_hex"]
            if "starter_stash_keys" in patch:
                self.project.starter_stash_keys = list(patch["starter_stash_keys"])
            if "mission_pay_overrides" in patch:
                for k, v in patch["mission_pay_overrides"].items():
                    self.project.mission_pay_overrides[str(k)] = int(v)
            if "arena_pilot_overrides" in patch:
                for k, v in patch["arena_pilot_overrides"].items():
                    self.project.arena_pilot_overrides.setdefault(str(k), {}).update(v)
            if "opponent_ac_overrides" in patch:
                for k, v in patch["opponent_ac_overrides"].items():
                    self.project.opponent_ac_overrides.setdefault(str(k), {}).update(v)
            if "non_ac_global" in patch:
                g_upd = dict(patch["non_ac_global"])
                cur_g = self.project.non_ac_global
                valid_g = set(NonAcGlobalConfig.__dataclass_fields__.keys())
                self.project.non_ac_global = validate_non_ac_global_config(
                    replace(cur_g, **{k: v for k, v in g_upd.items() if k in valid_g})
                )
            if "non_ac_overrides" in patch:
                for k, v in patch["non_ac_overrides"].items():
                    self.project.non_ac_overrides.setdefault(str(k), {}).update(v)
            if "replace_non_ac_overrides" in patch:
                self.project.non_ac_overrides = dict(patch["replace_non_ac_overrides"])
            if "clear_non_ac_enemy" in patch:
                self.project.non_ac_overrides.pop(str(patch["clear_non_ac_enemy"]), None)
            if "unlock_3030_overrides" in patch:
                for k, v in patch["unlock_3030_overrides"].items():
                    self.project.unlock_3030_overrides.setdefault(str(k), {}).update(v)
            if "hidden_part_overrides" in patch:
                self.project.hidden_part_overrides.update(patch["hidden_part_overrides"])
            self.recompile()

    def reset_edits(self, scope: str) -> None:
        with self._lock:
            if scope in ("all", "parts"):
                self.project.part_edits = {}
            if scope in ("all", "starter"):
                self.project.starter_ac_slots = None
                self.project.starter_paint_hex = None
                self.project.starter_stash_keys = None
            if scope in ("all", "missions"):
                self.project.mission_pay_overrides = {}
            if scope in ("all", "arena"):
                self.project.arena_pilot_overrides = {}
            if scope in ("all", "opponents"):
                self.project.opponent_ac_overrides = {}
            if scope in ("all", "non_ac"):
                self.project.non_ac_global = NonAcGlobalConfig()
                self.project.non_ac_overrides = {}
            if scope in ("all", "experimental"):
                self.project.experimental = ExperimentalConfig()
            if scope == "all":
                self.project.shop_tier_overrides = None
                self.project.unlock_3030_overrides = {}
                self.project.hidden_part_overrides = {}
            self.recompile()


def build_compiled_iso(
    iso_path: str,
    out_iso: str,
    db: GamePartsDatabase,
    cp: CompiledProject,
    progress_cb=None,
) -> tuple[str, str]:
    """Patch ISO and generate matching spoilers from a CompiledProject."""
    from .app import (
        default_html_spoiler_path,
        default_json_spoiler_path,
        default_output_path,
        default_spoiler_path,
    )

    res = cp.result
    final_iso = out_iso or default_output_path(iso_path, res.seed)
    spoiler_path = default_spoiler_path(final_iso, no_spoiler=res.config.no_spoiler)
    unlock_pairs = [(slot.record_index, part) for slot, part in res.unlock_3030_map]

    elf_patches, bnd_patches, bnd_sub_patches = build_patches(
        db=db,
        starter_slots=res.starter_ac.slots,
        shop_tiers=res.shop_tiers,
        unlock_3030_map=unlock_pairs,
        hidden_map=res.hidden_map,
        price_overrides=res.price_overrides,
        starter_stash=res.starter_stash,
        starter_paint=res.starter_paint,
        unlock_3030_modes=res.unlock_3030_modes,
        fast_unlocks=res.config.fast_unlocks,
        stat_sub_patches=res.stat_sub_patches,
        arena_ac_overrides=res.arena_ac_overrides,
        mission_ac_overrides=res.mission_ac_overrides,
        shop_tier_pace=res.config.shop_tier_pace,
        arena_ladder_order=res.arena_ladder_order,
        arena_bio_overrides=res.arena_bio_overrides,
        name_overrides=res.name_overrides,
        mission_pay_overrides=cp.mission_pay_overrides,
        arena_prize_overrides=cp.arena_prize_overrides,
        arena_pilot_name_overrides=cp.arena_pilot_name_overrides,
        opponent_op_mask_overrides=cp.opponent_op_mask_overrides,
        opponent_ai_overrides=cp.opponent_ai_overrides,
        extra_elf_patches=cp.experimental_elf_patches,
        extra_bnd_patches={**cp.standalone_ai_overrides, **cp.mission_bonus_overrides},
        extra_shop_waves=res.extra_shop_waves,
        drip_shop_unlocks=res.drip_shop_unlocks,
        shop_wave_missions=res.shop_wave_missions,
        non_ac_sub_patches=cp.non_ac_sub_patches,
    )

    copy_and_patch_iso(
        input_iso_path=iso_path,
        output_iso_path=final_iso,
        elf_patches=elf_patches,
        bnd_patches=bnd_patches,
        bnd_sub_patches=bnd_sub_patches,
        progress_cb=progress_cb,
        volume_label=f"BIGWHITE_{res.seed}",
    )
    if res.config.no_spoiler:
        write_race_manifest(spoiler_path, res)
    else:
        write_spoiler(spoiler_path, db, res)
        if res.config.json_spoiler:
            write_json_spoiler(default_json_spoiler_path(final_iso), db, res)
        if res.config.html_spoiler:
            write_html_spoiler(default_html_spoiler_path(final_iso), db, res)
    return final_iso, spoiler_path


def _open_native_dialog(kind: str, initial_dir: str) -> str:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        if kind == "iso":
            return filedialog.askopenfilename(title="Select Clean Silent Line (USA) ISO", filetypes=[("PS2 ISO", "*.iso"), ("All", "*.*")]) or ""
        if kind == "out":
            return filedialog.asksaveasfilename(title="Save Patched ISO As", defaultextension=".iso", initialdir=initial_dir, filetypes=[("PS2 ISO", "*.iso")]) or ""
        if kind == "open_proj":
            return filedialog.askopenfilename(title="Load BigWhite Mod File", filetypes=[("BigWhite Mod", "*.bwmod;*.acslproj.json;*.json"), ("All", "*.*")]) or ""
        if kind == "save_proj":
            return filedialog.asksaveasfilename(title="Save BigWhite Mod File", defaultextension=".bwmod", initialfile="my_bigwhite_mod.bwmod", filetypes=[("BigWhite Mod", "*.bwmod"), ("All", "*.*")]) or ""
        if kind == "pack_dir":
            return filedialog.askdirectory(title="Select Tournament Pack Folder") or ""
        return ""
    finally:
        root.destroy()


def make_studio_server(session: StudioSession, port: int = 0) -> ThreadingHTTPServer:
    """Create a local-only ThreadingHTTPServer bound to 127.0.0.1."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, code: int, obj: Any) -> None:
            raw = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> Dict[str, Any]:
            n = int(self.headers.get("Content-Length", "0") or 0)
            if n <= 0:
                return {}
            return json.loads(self.rfile.read(n).decode("utf-8"))

        def do_GET(self) -> None:  # noqa: N802
            try:
                if self.path == "/" or self.path.startswith("/?"):
                    raw = STUDIO_HTML.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(raw)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(raw)
                elif self.path == "/api/state":
                    self._send_json(200, session.state_payload())
                elif self.path == "/api/update-status":
                    self._send_json(200, session.update_status_payload())
                elif self.path == "/api/build-status":
                    with session._lock:
                        self._send_json(200, {
                            "running": session.build_running,
                            "progress": session.build_progress,
                            "message": session.build_message,
                            "error": session.build_error,
                            "log": session.build_log,
                        })
                else:
                    self._send_json(404, {"error": "Not found"})
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})

        def do_POST(self) -> None:  # noqa: N802
            try:
                body = self._read_json()
                if self.path == "/api/load-iso":
                    session.load_iso(body["iso_path"])
                    self._send_json(200, session.state_payload())
                elif self.path == "/api/browse-file":
                    init_d = os.path.dirname(session.iso_path) if session.iso_path else os.getcwd()
                    self._send_json(200, {"path": _open_native_dialog(body.get("kind", "iso"), init_d)})
                elif self.path == "/api/project":
                    session.apply_patch(body.get("patch", {}))
                    self._send_json(200, session.state_payload())
                elif self.path == "/api/reset-edits":
                    session.reset_edits(body.get("scope", "all"))
                    self._send_json(200, session.state_payload())
                elif self.path == "/api/apply-preset":
                    with session._lock:
                        raw_code = body.get("share_code") or body.get("preset_code")
                        if raw_code:
                            session.project = decode_project_code(raw_code)
                        if body.get("roll_seed"):
                            session.project.randomizer = replace(session.project.randomizer, seed=normalize_seed(""))
                        if "mode_preset" in body:
                            session.project.randomizer = apply_mode_preset(session.project.randomizer, body["mode_preset"])
                        if "difficulty_preset" in body:
                            session.project.difficulty = apply_difficulty_preset(body["difficulty_preset"], session.project.difficulty)
                        if "paint_theme_hex" in body:
                            import hashlib, random
                            rng = random.Random(int.from_bytes(hashlib.sha256(f"{session.project.randomizer.seed}::PAINT_PICK".encode()).digest()[:8], "big"))
                            pb = generate_paint_bytes(body["paint_theme_hex"], rng)
                            if pb:
                                session.project.starter_paint_hex = pb.hex()
                        if "clone_paint_theme" in body:
                            import hashlib, random
                            rng = random.Random(int.from_bytes(hashlib.sha256(f"{session.project.randomizer.seed}::CLONE_PAINT_PICK".encode()).digest()[:8], "big"))
                            pb = generate_paint_bytes(body["clone_paint_theme"], rng)
                            if pb:
                                session.project.experimental = validate_experimental_config(
                                    replace(session.project.experimental, clone_custom_paint_hex=pb.hex())
                                )
                        session.recompile()
                    self._send_json(200, session.state_payload())
                elif self.path == "/api/restore-project":
                    loaded = ModProject.from_dict(body.get("project") or {})
                    with session._lock:
                        session.project = loaded
                        session.recompile()
                    self._send_json(200, session.state_payload())
                elif self.path == "/api/check-update":
                    self._send_json(200, session.force_check_update())
                elif self.path == "/api/install-update":
                    if not (sys.platform == "win32" and getattr(sys, "frozen", False)):
                        raise ValueError("One-click update is only supported in the BigWhite.exe Windows app.")
                    with session._lock:
                        info = session.update_info
                    if info is None:
                        info = check_for_update(current_version=__version__, timeout=6.0)
                        if info is not None:
                            with session._lock:
                                session.update_info = info
                                session.update_checked = True
                    if info is None:
                        raise ValueError("No newer BigWhite release available.")
                    staged = download_update_binary(info, sys.executable)
                    launch_windows_swap_and_restart(staged, current_exe=sys.executable)
                    threading.Timer(0.35, lambda: os._exit(0)).start()
                    self._send_json(200, {"ok": True, "restarting": True, "tag_name": info.tag_name})
                elif self.path == "/api/hunt":
                    with session._lock:
                        if session.db is None:
                            raise ValueError("Load an ISO first")
                        best_res, _ = hunt_seeds(session.db, session.project.randomizer, mode=body.get("mode", "hardest"), trials=int(body.get("trials", 40)))
                        session.project.randomizer = best_res.config
                        session.recompile()
                    self._send_json(200, session.state_payload())
                elif self.path == "/api/save-project":
                    session.project.save_json(body["path"])
                    self._send_json(200, {"ok": True})
                elif self.path == "/api/load-project":
                    loaded = ModProject.load_json(body["path"])
                    with session._lock:
                        session.project = loaded
                        session.recompile()
                    self._send_json(200, session.state_payload())
                elif self.path == "/api/pack":
                    with session._lock:
                        if session.db is None:
                            raise ValueError("Load an ISO first")
                        pdir = body.get("out_dir") or os.path.join(os.path.dirname(session.iso_path), "BigWhite_Tournament_Pack")
                        csv_p, html_p = generate_tournament_pack(session.db, session.project.randomizer, count=int(body.get("count", 8)), out_dir=pdir, prefix=body.get("prefix", "RACE"), include_spoilers=False)
                    self._send_json(200, {"csv_path": csv_p, "html_path": html_p})
                elif self.path == "/api/build-iso":
                    with session._lock:
                        if session.db is None or session.compiled is None:
                            raise ValueError("Load a valid Silent Line ISO first")
                        if session.build_running:
                            raise ValueError("A build is already running")
                        iso_p = session.iso_path
                        out_p = body.get("out_iso", "")
                        if out_p and os.path.normcase(os.path.abspath(iso_p)) == os.path.normcase(os.path.abspath(out_p)):
                            raise ValueError("Output ISO cannot overwrite the clean input ISO")
                        db_ref = session.db
                        cp_ref = session.compiled
                        session.build_running = True
                        session.build_progress = 0.0
                        session.build_message = "Starting build..."
                        session.build_error = ""
                        session.build_log = ""

                    def _bg() -> None:
                        try:
                            def _cb(msg: str, frac: float) -> None:
                                with session._lock:
                                    session.build_message = msg
                                    session.build_progress = frac
                            final_iso, sp_p = build_compiled_iso(iso_p, out_p, db_ref, cp_ref, progress_cb=_cb)
                            with session._lock:
                                session.build_progress = 1.0
                                session.build_message = f"Complete: {os.path.basename(final_iso)}"
                                non_ac_line = (
                                    f"\nNon-AC Edits: {cp_ref.non_ac_edit_count} enemy types "
                                    f"({len(cp_ref.non_ac_sub_patches)} BND 10 sub-patches)"
                                    if cp_ref.non_ac_edit_count > 0
                                    else ""
                                )
                                session.build_log = (
                                    f"Patched ISO : {final_iso}\nSpoiler/Log : {sp_p}\n"
                                    f"Checksum    : {compute_placement_checksum(cp_ref.result)}{non_ac_line}"
                                )
                                session.build_running = False
                        except Exception as exc:
                            with session._lock:
                                session.build_error = str(exc)
                                session.build_message = f"Error: {exc}"
                                session.build_log = traceback.format_exc()
                                session.build_running = False

                    threading.Thread(target=_bg, daemon=True).start()
                    self._send_json(200, {"started": True})
                else:
                    self._send_json(404, {"error": "Unknown endpoint"})
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def run_studio_server(initial_iso: str = "", port: int = 0, open_browser: bool = True) -> int:
    """Launch Local Dark-Mode Web Studio and block until interrupted."""
    session = StudioSession(initial_iso=initial_iso)
    srv = make_studio_server(session, port=port)
    actual_port = srv.server_address[1]
    url = f"http://127.0.0.1:{actual_port}/"
    print(f"BigWhite Studio v{__version__} listening at {url}")
    if open_browser:
        threading.Timer(0.25, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0
