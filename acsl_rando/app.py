"""CLI, Web Studio launcher, and legacy Tkinter GUI for BigWhite (Silent Line Editor & Randomizer)."""

from __future__ import annotations

import argparse
from dataclasses import replace
import os
import sys
import threading
from typing import Optional

from . import __version__
from .analyzer import hunt_seeds
from .difficulty import (
    DIFFICULTY_PRESETS,
    ENEMY_AI_MODES,
    ENEMY_OPI_MODES,
    DifficultyConfig,
    apply_difficulty_preset,
    validate_difficulty_config,
)
from .html_spoiler import write_html_spoiler
from .iso_bnd import copy_and_patch_iso
from .logic import RandomizerConfig, RandomizerResult, normalize_seed, randomize_game
from .mips_patch import build_patches
from .pack import generate_tournament_pack
from .project import ModProject, compile_project
from .studio_server import build_compiled_iso, run_studio_server
from .updater import auto_update_on_startup, check_for_update
from .parts_db import (
    AMMO_MODES,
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
    SHOP_CURVES,
    SHOP_DRIP_MODES,
    SHOP_TIER_PACES,
    STARTER_ARCHETYPES,
    STARTER_LEG_TYPES,
    WEAPON_SHUFFLE_MODES,
    GamePartsDatabase,
    load_database_from_iso,
)
from .preset_code import decode_preset_code, decode_project_code, encode_preset_code, encode_project_code
from .presets import MODE_PRESET_DESCRIPTIONS, apply_mode_preset
from .spoiler import (
    compute_placement_checksum,
    write_json_spoiler,
    write_race_manifest,
    write_spoiler,
)


DEFAULT_ISO_FILENAME = "Silent Line - Armored Core (USA).iso"


def _default_iso_search_paths() -> list[str]:
    candidates: list[str] = []
    if getattr(sys, "frozen", False):
        candidates.append(os.path.join(os.path.dirname(sys.executable), DEFAULT_ISO_FILENAME))
    candidates.append(os.path.join(os.getcwd(), DEFAULT_ISO_FILENAME))
    return candidates


def find_default_iso() -> str:
    for p in _default_iso_search_paths():
        if os.path.isfile(p):
            return os.path.abspath(p)
    return ""


def default_output_path(iso_path: str, seed: str) -> str:
    folder = os.path.dirname(os.path.abspath(iso_path)) if iso_path else os.getcwd()
    safe_seed = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in seed) or "SEED"
    return os.path.join(folder, f"Silent Line - Armored Core (BigWhite - {safe_seed}).iso")


def default_spoiler_path(output_iso_path: str, no_spoiler: bool = False) -> str:
    base, _ = os.path.splitext(output_iso_path)
    return f"{base}_race.txt" if no_spoiler else f"{base}_spoiler.txt"


def default_json_spoiler_path(output_iso_path: str) -> str:
    base, _ = os.path.splitext(output_iso_path)
    return f"{base}_spoiler.json"


def default_html_spoiler_path(output_iso_path: str) -> str:
    base, _ = os.path.splitext(output_iso_path)
    return f"{base}_spoiler.html"


def run_randomizer_pipeline(
    iso_path: str,
    output_iso_path: Optional[str],
    config: RandomizerConfig,
    dry_run: bool = False,
    progress_cb=None,
    cached_db: GamePartsDatabase | None = None,
) -> tuple[GamePartsDatabase, RandomizerResult, str, str]:
    if cached_db is not None and os.path.normcase(os.path.abspath(iso_path)) == os.path.normcase(cached_db.iso_path):
        db = cached_db
    else:
        if progress_cb:
            progress_cb("Reading part catalog, OTH stats, and Arena tables from ISO...", 0.02)
        db = load_database_from_iso(iso_path)

    res = randomize_game(db, config)
    out_iso = output_iso_path or default_output_path(iso_path, res.seed)
    spoiler_path = default_spoiler_path(out_iso, no_spoiler=res.config.no_spoiler)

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
        extra_shop_waves=res.extra_shop_waves,
        drip_shop_unlocks=res.drip_shop_unlocks,
        shop_wave_missions=res.shop_wave_missions,
    )

    if not dry_run:
        copy_and_patch_iso(
            input_iso_path=iso_path,
            output_iso_path=out_iso,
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
                write_json_spoiler(default_json_spoiler_path(out_iso), db, res)
            if res.config.html_spoiler:
                write_html_spoiler(default_html_spoiler_path(out_iso), db, res)

    return db, res, out_iso, spoiler_path


def _attach_parent_console_if_needed() -> None:
    if sys.platform == "win32" and (sys.stdout is None or sys.stderr is None):
        try:
            import ctypes
            if ctypes.windll.kernel32.AttachConsole(-1):
                sys.stdout = open("CONOUT$", "w", encoding="utf-8", buffering=1)
                sys.stderr = open("CONOUT$", "w", encoding="utf-8", buffering=1)
        except Exception:
            pass


def _format_cli_summary(res: RandomizerResult) -> str:
    ac = res.starter_ac
    cfg = res.config
    orig_val = sum(p.price for p in ac.equipped_parts)
    eff_val = sum(res.price_overrides.get(p.key, p.price) for p in ac.equipped_parts)
    diff_s = (
        f"Difficulty: {res.difficulty.score}/100 [{res.difficulty.tier_label}]"
        if res.difficulty
        else ""
    )
    parts_str = (
        f"Seed: {res.seed} | Preset: {cfg.mode_preset} | Checksum: {compute_placement_checksum(res)}\n"
        f"Preset Code: {encode_preset_code(cfg)}\n"
        f"{diff_s}\n"
        f"Starter ({cfg.starter_archetype}, Legs={cfg.starter_leg_type}, Mfg={cfg.manufacturer}, Paint={cfg.paint_theme}):\n"
        f"  Frame  : {ac.head.name} | {ac.core.name} | {ac.arms.name} | {ac.legs.name}\n"
        f"  Intern : Booster={ac.booster.name if ac.booster else '(None)'} | "
        f"FCS={ac.fcs.name} | Gen={ac.generator.name} | Rad={ac.radiator.name}\n"
    )
    if ac.inside is not None or ac.extension is not None:
        parts_str += (
            f"  Extras : Inside={ac.inside.name if ac.inside else '(None)'} | "
            f"Extension={ac.extension.name if ac.extension else '(None)'}\n"
        )
    parts_str += (
        f"  Armamnt: ({ac.arm_back_count} parts, {ac.weapon_count} wpn, {ac.lockon_firearm_count} lock-on) "
        f"R={ac.r_arm.name if ac.r_arm else 'None'}, L={ac.l_arm.name if ac.l_arm else 'None'}, "
        f"RB={ac.r_back.name if ac.r_back else 'None'}, LB={ac.l_back.name if ac.l_back else 'None'}\n"
        f"  Stats  : AP={ac.total_ap}, LegLoad={ac.leg_load}/{ac.legs.max_leg_weight}, "
        f"CoreLoad={ac.core_load}/{ac.core.max_weight}, "
        f"EN={ac.total_en_drain}/{ac.generator.en_output} (+{ac.en_surplus}), "
        f"Value={eff_val:,}c" + (f" (was {orig_val:,}c)" if res.price_overrides else "")
    )
    ultra_tags = []
    if cfg.physics_mode != "vanilla":
        ultra_tags.append(f"Physics={cfg.physics_mode}")
    if cfg.fcs_chaos != "off":
        ultra_tags.append(f"FCS={cfg.fcs_chaos}")
    if cfg.weapon_stat_shuffle != "off":
        ultra_tags.append(f"WpnShuffle={cfg.weapon_stat_shuffle}")
    if cfg.ballistics_mode != "off":
        ultra_tags.append(f"Ballistics={cfg.ballistics_mode}")
    if cfg.name_tag_mode != "off":
        ultra_tags.append(f"NameTags={cfg.name_tag_mode}")
    if cfg.shop_tier_pace != "vanilla":
        if cfg.shop_tier_pace == "custom":
            w_cnt = 1 + (1 if (res.shop_tiers[2] and res.shop_wave_missions[1] > 0) else 0) + len(res.extra_shop_waves)
            ultra_tags.append(
                f"TierPace=custom(every={cfg.shop_unlock_every}m,count={cfg.shop_unlock_count},{w_cnt}waves)"
            )
        else:
            ultra_tags.append(f"TierPace={cfg.shop_tier_pace}")
    if cfg.shop_drip_mode != "off":
        ultra_tags.append(f"ShopDrip={cfg.shop_drip_mode}")
    if cfg.shuffle_arena_ranks:
        ultra_tags.append("ArenaLadder=Shuffled")
    if ultra_tags:
        parts_str += "\n  Ultra  : " + " | ".join(ultra_tags)
    if res.starter_stash:
        parts_str += f"\n  Stash  : {', '.join(p.name for p in res.starter_stash)}"
    return parts_str


def run_cli(argv: list[str]) -> int:
    _attach_parent_console_if_needed()
    parser = argparse.ArgumentParser(
        prog="BigWhite",
        description=f"BigWhite v{__version__} — Silent Line: Armored Core Editor & Randomizer",
    )
    parser.add_argument("--iso", default=find_default_iso(), help="Path to clean Silent Line (USA) ISO")
    parser.add_argument("--out", default="", help="Output patched ISO path")
    parser.add_argument("--seed", default="", help="Seed string (random if omitted)")
    parser.add_argument("--share-code", default="", help="Decode full mod/settings/seed from BIGWHITE- (or ACSLU3-/ACSLW2-) code")
    parser.add_argument("--preset-code", default="", help="Alias for --share-code (BIGWHITE-/ACSLU3-/ACSLW2-)")
    parser.add_argument("--mode-preset", choices=MODE_PRESETS, default="custom", help="Curated Ultra game mode preset")
    parser.add_argument("--en-margin", type=int, default=1200, help="Minimum Starter AC EN surplus (default: 1200)")
    parser.add_argument("--starter-legs", choices=STARTER_LEG_TYPES, default="any", help="Force Starter AC leg type")
    parser.add_argument("--starter-archetype", choices=STARTER_ARCHETYPES, default="standard", help="Starter build archetype")
    parser.add_argument("--manufacturer", choices=MANUFACTURERS, default="any", help="Starter manufacturer bias")
    parser.add_argument("--paint-theme", choices=PAINT_THEMES, default="vanilla", help="Starter AC paint theme")
    parser.add_argument("--no-weapon-arms", action="store_true", help="Exclude Weapon Arms from Starter AC")
    parser.add_argument("--no-tank-hover", action="store_true", help="Exclude Tank & Hover legs from Starter AC")
    parser.add_argument("--require-lockon-weapon", action="store_true", help="Guarantee >= 1 ranged lock-on firearm")
    parser.add_argument("--randomize-starter-extras", action="store_true", help="Equip random Inside & Extension")
    parser.add_argument("--poverty-mode", action="store_true", help="Cap Starter AC prices <= vanilla starter")
    parser.add_argument("--randomize-prices", action="store_true", help="Randomize prices 0.25x-2.50x")
    parser.add_argument("--economy-mode", choices=ECONOMY_MODES, default="vanilla", help="Economy preset")
    parser.add_argument("--respect-shop-quantities", action="store_true", help="Enforce Shop Tier 0 minimums")
    parser.add_argument("--shop-curve", choices=SHOP_CURVES, default="vanilla", help="Shop Tier 0/1/2 size curve")
    parser.add_argument("--shop-tier-pace", choices=SHOP_TIER_PACES, default="vanilla", help="Tier unlock wave speed / multi-wave count")
    parser.add_argument("--shop-unlock-every", type=int, default=2, help="Missions between custom shop unlock waves (1..15, used with --shop-tier-pace custom)")
    parser.add_argument("--shop-unlock-count", type=int, default=10, help="Parts per custom shop unlock wave (1..100, used with --shop-tier-pace custom)")
    parser.add_argument("--shop-drip", choices=SHOP_DRIP_MODES, default="off", help="Drip-feed shop unlocks across missions")
    parser.add_argument("--weighted-tiers", action="store_true", help="Progression bias toward later tiers")
    parser.add_argument("--no-starter-back-2nd-copy", action="store_true", help="Disable 2nd Starter back copy in Tier 0")
    parser.add_argument("--op-intensify-hidden-only", action="store_true", help="OP-INTENSIFY strictly in Hidden slots")
    parser.add_argument("--shuffle-unlock-modes", action="store_true", help="Shuffle ID=3030 SHOP vs REWARD modes")
    parser.add_argument("--fast-unlocks", action="store_true", help="Lower grindy ID=3030 win/mission thresholds")
    parser.add_argument("--starter-stash", type=int, default=0, help="Bonus parts (0..12) granted at New Game")
    parser.add_argument("--start-with-opi", action="store_true", help="Grant OP-INTENSIFY in Starting Garage")
    parser.add_argument("--frame-chaos", choices=CHAOS_LEVELS, default="off", help="Randomize frame & internal stats")
    parser.add_argument("--weapon-chaos", choices=CHAOS_LEVELS, default="off", help="Randomize weapon damage/heat/reload")
    parser.add_argument("--fcs-chaos", choices=FCS_CHAOS_MODES, default="off", help="Randomize FCS locks, sight, range")
    parser.add_argument("--weapon-stat-shuffle", choices=WEAPON_SHUFFLE_MODES, default="off", help="Shuffle weapon stat profiles")
    parser.add_argument("--ballistics-mode", choices=BALLISTICS_MODES, default="off", help="Modify projectile speed & range")
    parser.add_argument("--physics-mode", choices=PHYSICS_MODES, default="vanilla", help="Combat speed / tempo physics preset")
    parser.add_argument("--name-tags", choices=NAME_TAG_MODES, default="off", help="In-game stat grade (+/-) or mystery names")
    parser.add_argument("--ammo-mode", choices=AMMO_MODES, default="vanilla", help="Modify weapon ammo capacity")
    parser.add_argument("--op-slot-mode", choices=OP_SLOT_MODES, default="vanilla", help="Modify Core & Optional slot costs")
    parser.add_argument("--randomize-arena-acs", action="store_true", help="Shuffle Arena & EX ACs across ranks (with matching names & bios)")
    parser.add_argument("--randomize-arena-paint", action="store_true", help="Randomize opponent AC paint schemes")
    parser.add_argument("--randomize-mission-acs", action="store_true", help="Shuffle 31 Mission enemy ACs among mission slots")
    parser.add_argument("--shuffle-arena-ranks", action="store_true", help="Shuffle 41-pilot Arena ladder order")
    parser.add_argument("--plando", default="", help="Path to JSON plandomizer file")
    parser.add_argument("--hunt-difficulty", choices=("off", "hardest", "easiest"), default="off", help="Auto-hunt hardest/easiest seed")
    parser.add_argument("--hunt-trials", type=int, default=50, help="Number of seeds to roll when hunting (default: 50)")
    parser.add_argument("--no-spoiler", action="store_true", help="Spoiler-free Race Mode (_race.txt only)")
    parser.add_argument("--json-spoiler", action="store_true", help="Also write machine-readable _spoiler.json")
    parser.add_argument("--html-spoiler", dest="html_spoiler", action="store_true", default=True, help="Write interactive HTML tracker (default: on)")
    parser.add_argument("--no-html-spoiler", dest="html_spoiler", action="store_false", help="Disable interactive HTML tracker")
    parser.add_argument("--pack-count", type=int, default=0, help="Generate N blind Tournament Pack seeds without patching ISO")
    parser.add_argument("--pack-dir", default="", help="Output directory for --pack-count Tournament Pack")
    parser.add_argument("--pack-prefix", default="RACE", help="Seed prefix for Tournament Pack (default: RACE)")
    parser.add_argument("--pack-spoilers", action="store_true", help="Also write spoiler .txt files inside Tournament Pack")
    parser.add_argument("--studio", action="store_true", help="Launch Local Dark-Mode Web Studio in browser")
    parser.add_argument("--tkinter", action="store_true", help="Launch legacy Tkinter desktop GUI")
    parser.add_argument("--port", type=int, default=0, help="Port for --studio web server (default: auto)")
    parser.add_argument("--project", default="", help="Load BigWhite Mod File (.bwmod / .json)")
    parser.add_argument("--no-randomize", action="store_true", help="Pure Editor mode (use vanilla progression baseline)")
    parser.add_argument("--difficulty-preset", choices=DIFFICULTY_PRESETS, default="standard", help="Global difficulty preset")
    parser.add_argument("--player-ap-mult", type=float, default=1.0, help="Player frame AP multiplier")
    parser.add_argument("--player-def-mult", type=float, default=1.0, help="Player shell/EN defense multiplier")
    parser.add_argument("--weapon-dmg-mult", type=float, default=1.0, help="Weapon & blade damage multiplier")
    parser.add_argument("--ammo-mult", type=float, default=1.0, help="Weapon ammo capacity multiplier")
    parser.add_argument("--ammo-cost-mult", type=float, default=1.0, help="Weapon ammo cost multiplier")
    parser.add_argument("--mission-pay-mult", type=float, default=1.0, help="Mission payout multiplier (BND 2000)")
    parser.add_argument("--arena-prize-mult", type=float, default=1.0, help="Arena prize money multiplier (BND 7100..7140)")
    parser.add_argument("--shop-price-mult", type=float, default=1.0, help="Shop part price multiplier")
    parser.add_argument("--enemy-ac-opi", choices=ENEMY_OPI_MODES, default="vanilla", help="Enemy AC OP-INTENSIFY override")
    parser.add_argument("--enemy-ac-ai", choices=ENEMY_AI_MODES, default="vanilla", help="Enemy AC AI brain override")
    parser.add_argument("--dry-run", action="store_true", help="Validate & print summary without writing ISO")
    parser.add_argument("--check-update", action="store_true", help="Check GitHub Releases for a newer BigWhite version and exit")
    parser.add_argument("--no-update-check", action="store_true", help="Skip automatic GitHub update check on launch")

    args = parser.parse_args(argv)
    if args.check_update:
        info = check_for_update(current_version=__version__, timeout=5.0)
        if info is None:
            print(f"BigWhite v{__version__} is up to date (or GitHub Releases could not be reached).")
        else:
            print(f"Update available: v{info.current_version} -> {info.tag_name} ({info.release_url})")
        return 0
    if args.tkinter:
        if not args.no_update_check and auto_update_on_startup(extra_args=argv):
            return 0
        return run_gui()
    if args.studio:
        if not args.no_update_check and auto_update_on_startup(extra_args=argv):
            return 0
        return run_studio_server(initial_iso=args.iso if (args.iso and os.path.isfile(args.iso)) else "", port=args.port)

    if not args.iso or not os.path.isfile(args.iso):
        print("Error: Could not find Silent Line ISO. Pass --iso <path>.", file=sys.stderr)
        return 2

    flag_set = {a.split("=", 1)[0] for a in argv if a.startswith("--")}
    raw_code = args.share_code or args.preset_code
    if args.project:
        project = ModProject.load_json(args.project)
        cfg = project.randomizer
        if args.seed:
            cfg = replace(cfg, seed=normalize_seed(args.seed))
            project.randomizer = cfg
    elif raw_code:
        project = decode_project_code(raw_code)
        if args.seed:
            project.randomizer = replace(project.randomizer, seed=normalize_seed(args.seed))
        if args.plando:
            project.randomizer = replace(project.randomizer, plando_path=args.plando)
        if args.no_randomize:
            project.randomize_enabled = False
        dov: dict[str, object] = {}
        for fl, dfld, val in (
            ("--player-ap-mult", "player_ap_mult", args.player_ap_mult),
            ("--player-def-mult", "player_def_mult", args.player_def_mult),
            ("--weapon-dmg-mult", "weapon_damage_mult", args.weapon_dmg_mult),
            ("--ammo-mult", "ammo_mult", args.ammo_mult),
            ("--ammo-cost-mult", "ammo_cost_mult", args.ammo_cost_mult),
            ("--mission-pay-mult", "mission_pay_mult", args.mission_pay_mult),
            ("--arena-prize-mult", "arena_prize_mult", args.arena_prize_mult),
            ("--shop-price-mult", "shop_price_mult", args.shop_price_mult),
            ("--enemy-ac-opi", "enemy_ac_opi", args.enemy_ac_opi),
            ("--enemy-ac-ai", "enemy_ac_ai", args.enemy_ac_ai),
        ):
            if fl in flag_set:
                dov[dfld] = val
        if "--difficulty-preset" in flag_set and not dov:
            project.difficulty = apply_difficulty_preset(args.difficulty_preset, project.difficulty)
        elif dov:
            project.difficulty = validate_difficulty_config(replace(project.difficulty, preset="custom", **dov))
    else:
        base_cfg = apply_mode_preset(RandomizerConfig(seed=normalize_seed(args.seed)), args.mode_preset)
        ov: dict[str, object] = {
            "plando_path": args.plando,
            "no_spoiler": args.no_spoiler,
            "json_spoiler": args.json_spoiler,
            "html_spoiler": args.html_spoiler,
        }
        explicit_map = {
            "--en-margin": ("en_margin", args.en_margin),
            "--starter-legs": ("starter_leg_type", args.starter_legs),
            "--starter-archetype": ("starter_archetype", args.starter_archetype),
            "--manufacturer": ("manufacturer", args.manufacturer),
            "--paint-theme": ("paint_theme", args.paint_theme),
            "--no-weapon-arms": ("allow_weapon_arms", False),
            "--no-tank-hover": ("allow_tank_hover", False),
            "--require-lockon-weapon": ("require_lockon_weapon", True),
            "--randomize-starter-extras": ("randomize_starter_extras", True),
            "--poverty-mode": ("poverty_mode", True),
            "--randomize-prices": ("randomize_prices", True),
            "--economy-mode": ("economy_mode", args.economy_mode),
            "--respect-shop-quantities": ("respect_shop_quantities", True),
            "--shop-curve": ("shop_curve", args.shop_curve),
            "--shop-tier-pace": ("shop_tier_pace", args.shop_tier_pace),
            "--shop-unlock-every": ("shop_unlock_every", args.shop_unlock_every),
            "--shop-unlock-count": ("shop_unlock_count", args.shop_unlock_count),
            "--shop-drip": ("shop_drip_mode", args.shop_drip),
            "--weighted-tiers": ("weighted_tiers", True),
            "--no-starter-back-2nd-copy": ("starter_back_second_copy", False),
            "--op-intensify-hidden-only": ("op_intensify_hidden_only", True),
            "--shuffle-unlock-modes": ("shuffle_unlock_modes", True),
            "--fast-unlocks": ("fast_unlocks", True),
            "--starter-stash": ("starter_stash_count", args.starter_stash),
            "--start-with-opi": ("start_with_opi", True),
            "--frame-chaos": ("frame_chaos", args.frame_chaos),
            "--weapon-chaos": ("weapon_chaos", args.weapon_chaos),
            "--fcs-chaos": ("fcs_chaos", args.fcs_chaos),
            "--weapon-stat-shuffle": ("weapon_stat_shuffle", args.weapon_stat_shuffle),
            "--ballistics-mode": ("ballistics_mode", args.ballistics_mode),
            "--physics-mode": ("physics_mode", args.physics_mode),
            "--name-tags": ("name_tag_mode", args.name_tags),
            "--ammo-mode": ("ammo_mode", args.ammo_mode),
            "--op-slot-mode": ("op_slot_mode", args.op_slot_mode),
            "--randomize-arena-acs": ("randomize_arena_acs", True),
            "--randomize-arena-paint": ("randomize_arena_paint", True),
            "--randomize-mission-acs": ("randomize_mission_acs", True),
            "--shuffle-arena-ranks": ("shuffle_arena_ranks", True),
        }
        for flag, (field_name, val) in explicit_map.items():
            if flag in flag_set:
                ov[field_name] = val
        cfg = replace(base_cfg, **ov)

        dcfg = apply_difficulty_preset(args.difficulty_preset)
        dov = {}
        for fl, dfld, val in (
            ("--player-ap-mult", "player_ap_mult", args.player_ap_mult),
            ("--player-def-mult", "player_def_mult", args.player_def_mult),
            ("--weapon-dmg-mult", "weapon_damage_mult", args.weapon_dmg_mult),
            ("--ammo-mult", "ammo_mult", args.ammo_mult),
            ("--ammo-cost-mult", "ammo_cost_mult", args.ammo_cost_mult),
            ("--mission-pay-mult", "mission_pay_mult", args.mission_pay_mult),
            ("--arena-prize-mult", "arena_prize_mult", args.arena_prize_mult),
            ("--shop-price-mult", "shop_price_mult", args.shop_price_mult),
            ("--enemy-ac-opi", "enemy_ac_opi", args.enemy_ac_opi),
            ("--enemy-ac-ai", "enemy_ac_ai", args.enemy_ac_ai),
        ):
            if fl in flag_set:
                dov[dfld] = val
        if dov:
            dcfg = validate_difficulty_config(replace(dcfg, preset="custom", **dov))

        project = ModProject(
            randomize_enabled=not args.no_randomize,
            randomizer=cfg,
            difficulty=dcfg,
        )

    if args.pack_count > 0:
        pack_out = args.pack_dir or os.path.join(os.path.dirname(os.path.abspath(args.iso)), "BigWhite_Tournament_Pack")
        print(f"Generating {args.pack_count}-seed Tournament Pack in {pack_out}...")
        cached_db = load_database_from_iso(args.iso)
        csv_p, html_p = generate_tournament_pack(
            cached_db,
            project.randomizer,
            count=args.pack_count,
            out_dir=pack_out,
            prefix=args.pack_prefix,
            include_spoilers=args.pack_spoilers,
        )
        print(f"CSV Sheet : {csv_p}")
        print(f"HTML Sheet: {html_p}")
        return 0

    def cli_progress(msg: str, frac: float) -> None:
        pct = int(round(frac * 100))
        print(f"[{pct:3d}%] {msg}")

    db = load_database_from_iso(args.iso)
    if args.hunt_difficulty != "off" and project.randomize_enabled:
        print(f"Hunting {args.hunt_difficulty} seed across {args.hunt_trials} rolls...")
        best_res, _rep = hunt_seeds(db, project.randomizer, mode=args.hunt_difficulty, trials=args.hunt_trials)
        project.randomizer = best_res.config

    cp = compile_project(db, project)
    res = cp.result
    out_iso = args.out or default_output_path(args.iso, res.seed)
    spoiler_path = default_spoiler_path(out_iso, no_spoiler=res.config.no_spoiler)
    if not args.dry_run:
        out_iso, spoiler_path = build_compiled_iso(args.iso, out_iso, db, cp, progress_cb=cli_progress)

    print()
    print(_format_cli_summary(res))
    print(f"Share Code  : {encode_project_code(project)}")
    if project.difficulty.preset != "standard" or any([
        abs(project.difficulty.player_ap_mult - 1.0) >= 1e-4,
        abs(project.difficulty.weapon_damage_mult - 1.0) >= 1e-4,
        abs(project.difficulty.mission_pay_mult - 1.0) >= 1e-4,
        project.difficulty.enemy_ac_opi != "vanilla",
        project.difficulty.enemy_ac_ai != "vanilla",
    ]):
        dc = project.difficulty
        print(
            f"  Diff   : Preset={dc.preset} | APx{dc.player_ap_mult} Dmgx{dc.weapon_damage_mult} "
            f"Payx{dc.mission_pay_mult} | EnemyOPI={dc.enemy_ac_opi} EnemyAI={dc.enemy_ac_ai}"
        )
    if args.dry_run:
        print("Dry run complete (no ISO written).")
    else:
        print(f"Patched ISO : {out_iso}")
        print(f"Manifest/Log: {spoiler_path}")
        if not res.config.no_spoiler and res.config.html_spoiler:
            print(f"HTML Tracker: {default_html_spoiler_path(out_iso)}")
    return 0


def run_gui() -> int:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title(f"BigWhite v{__version__} — Silent Line Editor & Randomizer")
    root.resizable(False, False)

    pad = {"padx": 8, "pady": 3}
    main_frame = ttk.Frame(root, padding=10)
    main_frame.grid(row=0, column=0, sticky="nsew")

    help_var = tk.StringVar(
        value="Tip: Hover over any option, dropdown, or button to see what it changes in-game."
    )
    preset_desc_var = tk.StringVar(value=MODE_PRESET_DESCRIPTIONS.get("custom", ""))

    class _ToolTip:
        """Lightweight hover tooltip + live status-bar help for Tkinter widgets."""

        def __init__(self, widget: tk.Widget, text: str) -> None:
            self.widget = widget
            self.text = text
            self._after_id: Optional[str] = None
            self._tip: Optional[tk.Toplevel] = None
            widget.bind("<Enter>", self._on_enter, add="+")
            widget.bind("<Leave>", self._on_leave, add="+")
            widget.bind("<ButtonPress>", self._on_leave, add="+")

        def _on_enter(self, _event=None) -> None:
            help_var.set(self.text)
            self._schedule()

        def _on_leave(self, _event=None) -> None:
            self._cancel()
            self._hide()

        def _schedule(self) -> None:
            self._cancel()
            self._after_id = self.widget.after(350, self._show)

        def _cancel(self) -> None:
            if self._after_id is not None:
                self.widget.after_cancel(self._after_id)
                self._after_id = None

        def _show(self) -> None:
            if self._tip is not None or not self.text:
                return
            x = self.widget.winfo_rootx() + 18
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
            tw = tk.Toplevel(self.widget)
            tw.wm_overrideredirect(True)
            tw.wm_geometry(f"+{x}+{y}")
            lbl = tk.Label(
                tw,
                text=self.text,
                justify="left",
                wraplength=420,
                background="#1f242d",
                foreground="#f0f6fc",
                relief="solid",
                borderwidth=1,
                padx=8,
                pady=5,
                font=("Segoe UI", 9),
            )
            lbl.pack()
            self._tip = tw

        def _hide(self) -> None:
            if self._tip is not None:
                self._tip.destroy()
                self._tip = None

    def add_tip(widget: tk.Widget, text: str) -> tk.Widget:
        _ToolTip(widget, text)
        return widget

    initial_iso = find_default_iso()
    initial_seed = normalize_seed("")
    db_cache: dict[str, GamePartsDatabase] = {}

    iso_var = tk.StringVar(value=initial_iso)
    out_var = tk.StringVar(value=default_output_path(initial_iso, initial_seed) if initial_iso else "")
    seed_var = tk.StringVar(value=initial_seed)
    preset_var = tk.StringVar(value="")
    mode_preset_var = tk.StringVar(value="custom")

    # Tab 1: Progression & Shop
    shop_curve_var = tk.StringVar(value="vanilla")
    shop_pace_var = tk.StringVar(value="vanilla")
    economy_var = tk.StringVar(value="vanilla")
    respect_shop_var = tk.BooleanVar(value=False)
    weighted_tiers_var = tk.BooleanVar(value=False)
    starter_back_2nd_var = tk.BooleanVar(value=True)
    opi_hidden_only_var = tk.BooleanVar(value=False)
    shuffle_modes_var = tk.BooleanVar(value=False)
    fast_unlocks_var = tk.BooleanVar(value=False)

    # Tab 2: Starter AC & Stash
    starter_legs_var = tk.StringVar(value="any")
    starter_arch_var = tk.StringVar(value="standard")
    mfg_var = tk.StringVar(value="any")
    paint_var = tk.StringVar(value="vanilla")
    stash_count_var = tk.StringVar(value="0")
    start_opi_var = tk.BooleanVar(value=False)
    allow_wa_var = tk.BooleanVar(value=True)
    allow_th_var = tk.BooleanVar(value=True)
    require_lockon_var = tk.BooleanVar(value=False)
    starter_extras_var = tk.BooleanVar(value=False)
    en_margin_var = tk.StringVar(value="1200")

    # Tab 3: Chaos & Physics
    frame_chaos_var = tk.StringVar(value="off")
    weapon_chaos_var = tk.StringVar(value="off")
    fcs_chaos_var = tk.StringVar(value="off")
    wpn_shuffle_var = tk.StringVar(value="off")
    ballistics_var = tk.StringVar(value="off")
    physics_var = tk.StringVar(value="vanilla")
    name_tags_var = tk.StringVar(value="off")
    ammo_mode_var = tk.StringVar(value="vanilla")
    op_slot_var = tk.StringVar(value="vanilla")

    # Tab 4: Opponents & Ladder
    arena_acs_var = tk.BooleanVar(value=False)
    arena_paint_var = tk.BooleanVar(value=False)
    mission_acs_var = tk.BooleanVar(value=False)
    shuffle_arena_var = tk.BooleanVar(value=False)

    # Tab 5: Tools, Presets & Packs
    plando_var = tk.StringVar(value="")
    no_spoiler_var = tk.BooleanVar(value=False)
    json_spoiler_var = tk.BooleanVar(value=False)
    html_spoiler_var = tk.BooleanVar(value=True)
    pack_count_var = tk.StringVar(value="8")
    pack_prefix_var = tk.StringVar(value="RACE")
    pack_dir_var = tk.StringVar(
        value=os.path.join(os.path.dirname(initial_iso), "ACSL_Tournament_Pack") if initial_iso else os.path.join(os.getcwd(), "ACSL_Tournament_Pack")
    )

    status_var = tk.StringVar(value="Ultra Edition ready. Clean ISO is NEVER modified.")
    progress_var = tk.DoubleVar(value=0.0)

    def sync_default_out(*_args) -> None:
        iso_p = iso_var.get().strip()
        seed_s = seed_var.get().strip() or "SEED"
        if iso_p:
            out_var.set(default_output_path(iso_p, seed_s))

    def collect_config(override_seed: Optional[str] = None) -> RandomizerConfig:
        try:
            en_m = int(en_margin_var.get().strip())
            if en_m < 0:
                raise ValueError
        except ValueError:
            raise ValueError("Minimum EN Surplus must be a non-negative integer.")
        try:
            st_n = max(0, min(12, int(stash_count_var.get().strip())))
        except ValueError:
            raise ValueError("Starter Stash count must be between 0 and 12.")

        seed_val = normalize_seed(override_seed if override_seed is not None else seed_var.get())
        seed_var.set(seed_val)
        econ = economy_var.get()
        return RandomizerConfig(
            seed=seed_val,
            en_margin=en_m,
            allow_weapon_arms=allow_wa_var.get(),
            allow_tank_hover=allow_th_var.get(),
            poverty_mode=(econ in ("poverty", "poverty_chaos")),
            respect_shop_quantities=respect_shop_var.get(),
            starter_back_second_copy=starter_back_2nd_var.get(),
            op_intensify_hidden_only=opi_hidden_only_var.get(),
            require_lockon_weapon=require_lockon_var.get(),
            randomize_starter_extras=starter_extras_var.get(),
            randomize_prices=(econ != "vanilla"),
            weighted_tiers=weighted_tiers_var.get(),
            starter_leg_type=starter_legs_var.get(),
            shop_curve=shop_curve_var.get(),
            shuffle_unlock_modes=shuffle_modes_var.get(),
            fast_unlocks=fast_unlocks_var.get(),
            starter_stash_count=st_n,
            start_with_opi=start_opi_var.get(),
            starter_archetype=starter_arch_var.get(),
            manufacturer=mfg_var.get(),
            paint_theme=paint_var.get(),
            frame_chaos=frame_chaos_var.get(),
            weapon_chaos=weapon_chaos_var.get(),
            ammo_mode=ammo_mode_var.get(),
            economy_mode=econ,
            op_slot_mode=op_slot_var.get(),
            randomize_arena_acs=arena_acs_var.get(),
            randomize_arena_paint=arena_paint_var.get(),
            randomize_mission_acs=mission_acs_var.get(),
            plando_path=plando_var.get().strip(),
            no_spoiler=no_spoiler_var.get(),
            json_spoiler=json_spoiler_var.get(),
            mode_preset=mode_preset_var.get(),
            fcs_chaos=fcs_chaos_var.get(),
            weapon_stat_shuffle=wpn_shuffle_var.get(),
            ballistics_mode=ballistics_var.get(),
            physics_mode=physics_var.get(),
            name_tag_mode=name_tags_var.get(),
            shop_tier_pace=shop_pace_var.get(),
            shuffle_arena_ranks=shuffle_arena_var.get(),
            html_spoiler=html_spoiler_var.get(),
        )

    def apply_config(cfg: RandomizerConfig) -> None:
        seed_var.set(cfg.seed)
        mode_preset_var.set(cfg.mode_preset)
        preset_desc_var.set(MODE_PRESET_DESCRIPTIONS.get(cfg.mode_preset, ""))
        shop_curve_var.set(cfg.shop_curve)
        shop_pace_var.set(cfg.shop_tier_pace)
        economy_var.set(cfg.economy_mode)
        respect_shop_var.set(cfg.respect_shop_quantities)
        weighted_tiers_var.set(cfg.weighted_tiers)
        starter_back_2nd_var.set(cfg.starter_back_second_copy)
        opi_hidden_only_var.set(cfg.op_intensify_hidden_only)
        shuffle_modes_var.set(cfg.shuffle_unlock_modes)
        fast_unlocks_var.set(cfg.fast_unlocks)
        stash_count_var.set(str(cfg.starter_stash_count))
        start_opi_var.set(cfg.start_with_opi)
        starter_legs_var.set(cfg.starter_leg_type)
        starter_arch_var.set(cfg.starter_archetype)
        mfg_var.set(cfg.manufacturer)
        paint_var.set(cfg.paint_theme)
        allow_wa_var.set(cfg.allow_weapon_arms)
        allow_th_var.set(cfg.allow_tank_hover)
        require_lockon_var.set(cfg.require_lockon_weapon)
        starter_extras_var.set(cfg.randomize_starter_extras)
        en_margin_var.set(str(cfg.en_margin))
        frame_chaos_var.set(cfg.frame_chaos)
        weapon_chaos_var.set(cfg.weapon_chaos)
        fcs_chaos_var.set(cfg.fcs_chaos)
        wpn_shuffle_var.set(cfg.weapon_stat_shuffle)
        ballistics_var.set(cfg.ballistics_mode)
        physics_var.set(cfg.physics_mode)
        name_tags_var.set(cfg.name_tag_mode)
        ammo_mode_var.set(cfg.ammo_mode)
        op_slot_var.set(cfg.op_slot_mode)
        arena_acs_var.set(cfg.randomize_arena_acs)
        arena_paint_var.set(cfg.randomize_arena_paint)
        mission_acs_var.set(cfg.randomize_mission_acs)
        shuffle_arena_var.set(cfg.shuffle_arena_ranks)
        no_spoiler_var.set(cfg.no_spoiler)
        json_spoiler_var.set(cfg.json_spoiler)
        html_spoiler_var.set(cfg.html_spoiler)
        sync_default_out()

    def browse_iso() -> None:
        path = filedialog.askopenfilename(title="Select Clean Silent Line (USA) ISO", filetypes=[("PS2 ISO", "*.iso"), ("All", "*.*")])
        if path:
            iso_var.set(path)
            sync_default_out()

    def browse_out() -> None:
        path = filedialog.asksaveasfilename(
            title="Save Ultra Randomized ISO As",
            defaultextension=".iso",
            initialfile=os.path.basename(out_var.get() or "Silent Line Ultra.iso"),
            initialdir=os.path.dirname(out_var.get() or iso_var.get() or os.getcwd()),
            filetypes=[("PS2 ISO", "*.iso")],
        )
        if path:
            out_var.set(path)

    def browse_plando() -> None:
        path = filedialog.askopenfilename(title="Select Plandomizer JSON", filetypes=[("JSON", "*.json"), ("All", "*.*")])
        if path:
            plando_var.set(path)

    def browse_pack_dir() -> None:
        path = filedialog.askdirectory(title="Select Tournament Pack Folder")
        if path:
            pack_dir_var.set(path)

    def roll_seed() -> None:
        seed_var.set(normalize_seed(""))
        sync_default_out()

    def apply_selected_preset() -> None:
        pname = mode_preset_var.get()
        cur_cfg = collect_config()
        new_cfg = apply_mode_preset(cur_cfg, pname)
        apply_config(new_cfg)
        desc = MODE_PRESET_DESCRIPTIONS.get(pname, "")
        preset_desc_var.set(desc)
        preset_var.set(encode_preset_code(new_cfg))
        status_var.set(f"Applied preset '{pname}': {desc}")

    def on_preset_combo_change(_event=None) -> None:
        pname = mode_preset_var.get()
        preset_desc_var.set(MODE_PRESET_DESCRIPTIONS.get(pname, ""))

    def copy_preset() -> None:
        try:
            code = encode_preset_code(collect_config())
            preset_var.set(code)
            root.clipboard_clear()
            root.clipboard_append(code)
            status_var.set("ACSLU3 preset code copied to clipboard!")
        except Exception as exc:
            messagebox.showerror("Preset Error", str(exc))

    def load_preset() -> None:
        try:
            cfg = decode_preset_code(preset_var.get())
            apply_config(cfg)
            status_var.set(f"Loaded preset code for seed {cfg.seed}.")
        except Exception as exc:
            messagebox.showerror("Invalid Preset Code", str(exc))

    # Top File, Mode Preset & Seed bar
    ttk.Label(main_frame, text="Clean ISO:").grid(row=0, column=0, sticky="w", **pad)
    add_tip(
        ttk.Entry(main_frame, textvariable=iso_var, width=60),
        "Path to your unmodified Silent Line: Armored Core (USA / SLUS-20644) ISO. Never modified in-place.",
    ).grid(row=0, column=1, sticky="ew", **pad)
    ttk.Button(main_frame, text="Browse...", command=browse_iso).grid(row=0, column=2, **pad)

    ttk.Label(main_frame, text="Output ISO:").grid(row=1, column=0, sticky="w", **pad)
    add_tip(
        ttk.Entry(main_frame, textvariable=out_var, width=60),
        "Destination path for the newly patched ISO (plus matching spoiler/tracker files alongside it).",
    ).grid(row=1, column=1, sticky="ew", **pad)
    ttk.Button(main_frame, text="Save As...", command=browse_out).grid(row=1, column=2, **pad)

    seed_row = ttk.Frame(main_frame)
    seed_row.grid(row=2, column=0, columnspan=3, sticky="ew", padx=8, pady=3)
    ttk.Label(seed_row, text="Seed:").pack(side="left")
    add_tip(
        ttk.Entry(seed_row, textvariable=seed_var, width=14),
        "Any text or hex seed. Identical Seed + settings produce the exact same randomized ISO.",
    ).pack(side="left", padx=5)
    add_tip(
        ttk.Button(seed_row, text="New Seed", command=roll_seed),
        "Roll a fresh random 8-character hex seed.",
    ).pack(side="left", padx=(0, 12))
    ttk.Label(seed_row, text="Mode Preset:").pack(side="left")
    preset_combo = ttk.Combobox(seed_row, textvariable=mode_preset_var, values=MODE_PRESETS, width=18, state="readonly")
    preset_combo.pack(side="left", padx=5)
    preset_combo.bind("<<ComboboxSelected>>", on_preset_combo_change)
    add_tip(
        preset_combo,
        "Curated one-click game modes (e.g. For Answer Turbo, Souls Survival, Musical Chairs). Click 'Apply Preset' to load.",
    )
    add_tip(
        ttk.Button(seed_row, text="Apply Preset", command=apply_selected_preset),
        "Overwrite all tabs with the selected curated Mode Preset (keeps your current Seed).",
    ).pack(side="left")

    ttk.Label(
        main_frame,
        textvariable=preset_desc_var,
        foreground="#3a5a8c",
        font=("Segoe UI", 8, "italic"),
    ).grid(row=3, column=0, columnspan=3, sticky="w", padx=10, pady=(0, 2))

    # 5-Tab Notebook
    nb = ttk.Notebook(main_frame)
    nb.grid(row=4, column=0, columnspan=3, sticky="ew", padx=8, pady=4)

    tab1 = ttk.Frame(nb, padding=8)
    tab2 = ttk.Frame(nb, padding=8)
    tab3 = ttk.Frame(nb, padding=8)
    tab4 = ttk.Frame(nb, padding=8)
    tab5 = ttk.Frame(nb, padding=8)
    nb.add(tab1, text="Progression & Shop")
    nb.add(tab2, text="Starter AC & Stash")
    nb.add(tab3, text="Chaos & Physics")
    nb.add(tab4, text="Opponents & Ladder")
    nb.add(tab5, text="Tools, Presets & Packs")

    # Tab 1: Progression & Shop
    t1_shop = ttk.LabelFrame(tab1, text="Shop Inventory, Tiers & Economy", padding=8)
    t1_shop.grid(row=0, column=0, sticky="ew", pady=(0, 6))
    t1_row0 = ttk.Frame(t1_shop)
    t1_row0.grid(row=0, column=0, sticky="w", pady=2)
    ttk.Label(t1_row0, text="Economy:").pack(side="left")
    add_tip(
        ttk.Combobox(t1_row0, textvariable=economy_var, values=ECONOMY_MODES, width=14, state="readonly"),
        "Controls part prices: vanilla, poverty (starter parts capped <= vanilla starter), chaos_prices (0.25x-2.5x), dollar_store (10% cost), or hyperinflation (1.5x-4x).",
    ).pack(side="left", padx=(5, 14))
    ttk.Label(t1_row0, text="Shop Curve:").pack(side="left")
    add_tip(
        ttk.Combobox(t1_row0, textvariable=shop_curve_var, values=SHOP_CURVES, width=10, state="readonly"),
        "Parts available per shop tier: vanilla, starved (45 in Tier 0), balanced (~100 per tier), or open (210 parts in Tier 0 from Mission 1).",
    ).pack(side="left", padx=(5, 14))
    ttk.Label(t1_row0, text="Tier Unlock Pace:").pack(side="left")
    add_tip(
        ttk.Combobox(t1_row0, textvariable=shop_pace_var, values=SHOP_TIER_PACES, width=9, state="readonly"),
        "Missions needed to unlock Shop Tier 1 & Tier 2: vanilla (10 / 23), fast (4 / 10), or instant (1 / 2).",
    ).pack(side="left", padx=5)
    ttk.Label(
        t1_shop,
        text="All 428 playable parts stay uniquely partitioned across Starter, Stash, Shop Tiers 0-2, Unlocks (ID=3030), and 67 Mission Secrets.",
        foreground="#555555",
        font=("Segoe UI", 8),
    ).grid(row=1, column=0, sticky="w", pady=(4, 0))

    t1_prog = ttk.LabelFrame(tab1, text="Progression & Unlock Rules (Mail & Mission Unlocks)", padding=8)
    t1_prog.grid(row=1, column=0, sticky="ew")
    add_tip(
        ttk.Checkbutton(t1_prog, text="Enforce Shop Tier 0 category minimums", variable=respect_shop_var),
        "Guarantees Tier 0 starts with at least 2-6 parts in each core category (weapons, legs, generators, boosters) even in starved runs.",
    ).grid(row=0, column=0, sticky="w", pady=2)
    add_tip(
        ttk.Checkbutton(t1_prog, text="Progression-Weighted Tiers (early -> late bias)", variable=weighted_tiers_var),
        "Biases high-price / late-game parts (like Karasawa, Moonlight, ROZ) toward later Shop Tiers, Unlocks, and Hidden slots.",
    ).grid(row=0, column=1, sticky="w", padx=12, pady=2)
    add_tip(
        ttk.Checkbutton(t1_prog, text="Starter Back Unit(s): 2nd copy in Shop Tier 0", variable=starter_back_2nd_var),
        "Places a buyable second copy of your Starter AC's single-slot back weapon(s) in Tier 0 so you can dual-equip them early.",
    ).grid(row=1, column=0, sticky="w", pady=2)
    add_tip(
        ttk.Checkbutton(t1_prog, text="OP-INTENSIFY in Mission Hidden / Performance only", variable=opi_hidden_only_var),
        "Locks OP-INTENSIFY out of Shop Tiers and Starter Stash so you must earn it from a hidden mission pickup or S-rank objective.",
    ).grid(row=1, column=1, sticky="w", padx=12, pady=2)
    add_tip(
        ttk.Checkbutton(t1_prog, text="Shuffle ID=3030 Unlock Modes (SHOP <-> REWARD)", variable=shuffle_modes_var),
        "Randomizes whether the 27 Arena/Rank/Corp milestone unlocks are gifted straight to your Garage (REWARD) or added to the Shop.",
    ).grid(row=2, column=0, sticky="w", pady=2)
    add_tip(
        ttk.Checkbutton(t1_prog, text="Fast Unlocks (reduce grindy Arena/Corp counts)", variable=fast_unlocks_var),
        "Cuts Arena milestone wins from 2/6/13/20 to 1/3/6/10 and Corporate mission thresholds from 13/10/7 to 5/4/3. Unlock mails announce exact randomized parts!",
    ).grid(row=2, column=1, sticky="w", padx=12, pady=2)

    # Tab 2: Starter AC & Stash
    t2_frame = ttk.LabelFrame(tab2, text="Starting AC Build & Legality Constraints", padding=8)
    t2_frame.grid(row=0, column=0, sticky="ew", pady=(0, 6))
    t2_row0 = ttk.Frame(t2_frame)
    t2_row0.grid(row=0, column=0, columnspan=2, sticky="w", pady=2)
    ttk.Label(t2_row0, text="Leg Type:").pack(side="left")
    add_tip(
        ttk.Combobox(t2_row0, textvariable=starter_legs_var, values=STARTER_LEG_TYPES, width=9, state="readonly"),
        "Force your Starting AC to use a specific leg class (biped, light, mid, heavy, rj, quad, tank, hover) or 'any'.",
    ).pack(side="left", padx=(4, 12))
    ttk.Label(t2_row0, text="Archetype:").pack(side="left")
    add_tip(
        ttk.Combobox(t2_row0, textvariable=starter_arch_var, values=STARTER_ARCHETYPES, width=16, state="readonly"),
        "Starter combat theme: standard, glass_cannon (<=8300 AP), juggernaut (>=9000 AP), blade_dancer, oops_all_rockets, one_gun_wonder, or full_arsenal.",
    ).pack(side="left", padx=(4, 12))
    ttk.Label(t2_row0, text="Corp Bias:").pack(side="left")
    add_tip(
        ttk.Combobox(t2_row0, textvariable=mfg_var, values=MANUFACTURERS, width=9, state="readonly"),
        "Bias Starter AC parts toward Crest, Mirage, or Kisaragi when legal parts exist.",
    ).pack(side="left", padx=4)

    add_tip(
        ttk.Checkbutton(t2_frame, text="Allow Weapon Arms", variable=allow_wa_var),
        "Permit Weapon Arms on your Starter AC (if rolled, Tier 0 guarantees >= 1 pair of normal Arms).",
    ).grid(row=1, column=0, sticky="w", pady=2)
    add_tip(
        ttk.Checkbutton(t2_frame, text="Allow Tank / Hover Legs (no booster)", variable=allow_th_var),
        "Permit Tank or Hover legs on your Starter AC (if rolled, Tier 0 guarantees >= 1 Booster and >= 1 standard Leg).",
    ).grid(row=1, column=1, sticky="w", padx=12, pady=2)
    add_tip(
        ttk.Checkbutton(t2_frame, text="Require reliable lock-on firearm", variable=require_lockon_var),
        "Guarantees your Starter AC has at least one lock-on ranged gun/missile (never blade/rocket-only).",
    ).grid(row=2, column=0, sticky="w", pady=2)
    add_tip(
        ttk.Checkbutton(t2_frame, text="Randomize Starter Inside & Extension", variable=starter_extras_var),
        "Equip random Inside and Extension parts on your Starter AC from Mission 1.",
    ).grid(row=2, column=1, sticky="w", padx=12, pady=2)

    t2_stash = ttk.LabelFrame(tab2, text="Starting Garage Stash, EN Margin & Paint", padding=8)
    t2_stash.grid(row=1, column=0, sticky="ew")
    t2_row1 = ttk.Frame(t2_stash)
    t2_row1.grid(row=0, column=0, sticky="w", pady=2)
    ttk.Label(t2_row1, text="Paint Theme:").pack(side="left")
    add_tip(
        ttk.Combobox(t2_row1, textvariable=paint_var, values=PAINT_THEMES, width=13, state="readonly"),
        "Apply a custom color scheme to your Starter AC (vanilla, random, gundam, nineball, eva01, white_glint, stealth, gold_royal, cyberpunk, military).",
    ).pack(side="left", padx=(5, 14))
    ttk.Label(t2_row1, text="Min EN Surplus:").pack(side="left")
    add_tip(
        ttk.Entry(t2_row1, textvariable=en_margin_var, width=7),
        "Minimum Generator EN Output minus total Starter AC EN Drain (default: 1200) so your AC always has healthy boost/energy regen.",
    ).pack(side="left", padx=(5, 14))
    ttk.Label(t2_row1, text="Garage Stash (0-12):").pack(side="left")
    add_tip(
        ttk.Spinbox(t2_row1, from_=0, to=12, textvariable=stash_count_var, width=4),
        "Grant 0-12 extra unequipped parts directly in your Garage at New Game via MIPS hook (removed from Shop/Hidden to preserve 428 uniqueness).",
    ).pack(side="left", padx=5)
    add_tip(
        ttk.Checkbutton(t2_stash, text="Start with OP-INTENSIFY in Garage Stash!", variable=start_opi_var),
        "Guarantees OP-INTENSIFY is placed directly into your Starting Garage at New Game.",
    ).grid(row=1, column=0, sticky="w", pady=(4, 0))

    # Tab 3: Chaos & Physics
    t3_stats = ttk.LabelFrame(tab3, text="Part Stat & Weapon Randomization (OTH Binary Patching)", padding=8)
    t3_stats.grid(row=0, column=0, sticky="ew", pady=(0, 6))
    ttk.Label(t3_stats, text="Frame Chaos:").grid(row=0, column=0, sticky="w", pady=3)
    add_tip(
        ttk.Combobox(t3_stats, textvariable=frame_chaos_var, values=CHAOS_LEVELS, width=13, state="readonly"),
        "Scales weight, AP, defenses, EN drain/output, cooling, booster power, and leg speed (mild: 0.8-1.25x, wild: 0.55-1.75x, absurd: 0.35-2.5x). Preserves EO cores.",
    ).grid(row=0, column=1, sticky="w", padx=6)
    ttk.Label(t3_stats, text="Weapon Chaos:").grid(row=0, column=2, sticky="w", padx=(14, 0), pady=3)
    add_tip(
        ttk.Combobox(t3_stats, textvariable=weapon_chaos_var, values=CHAOS_LEVELS, width=14, state="readonly"),
        "Randomizes weapon damage, heat, reload delay, ammo cost, and laser blade EN drain/length.",
    ).grid(row=0, column=3, sticky="w", padx=6)

    ttk.Label(t3_stats, text="FCS Chaos:").grid(row=1, column=0, sticky="w", pady=3)
    add_tip(
        ttk.Combobox(t3_stats, textvariable=fcs_chaos_var, values=FCS_CHAOS_MODES, width=13, state="readonly"),
        "Randomizes all 12 FCS parts' Max Lock Count, Lock Speed, Sight Width/Height, and Lock Range ('god_fcs' gives 12 locks, instant lock, 1500 range).",
    ).grid(row=1, column=1, sticky="w", padx=6)
    ttk.Label(t3_stats, text="Weapon Shuffle:").grid(row=1, column=2, sticky="w", padx=(14, 0), pady=3)
    add_tip(
        ttk.Combobox(t3_stats, textvariable=wpn_shuffle_var, values=WEAPON_SHUFFLE_MODES, width=14, state="readonly"),
        "Weapon Musical Chairs: swaps entire weapon stat profiles (damage, ammo, reload, velocity, range) between weapons while keeping 3D models intact!",
    ).grid(row=1, column=3, sticky="w", padx=6)

    t3_phys = ttk.LabelFrame(tab3, text="Combat Tempo, Ballistics, Naming & Ammo", padding=8)
    t3_phys.grid(row=1, column=0, sticky="ew")
    ttk.Label(t3_phys, text="Ballistics:").grid(row=0, column=0, sticky="w", pady=3)
    add_tip(
        ttk.Combobox(t3_phys, textvariable=ballistics_var, values=BALLISTICS_MODES, width=13, state="readonly"),
        "Scales projectile velocity and weapon range ('hitscan' boosts projectile speed 2.5x and range 1.6x; floating mines stay at 0.0).",
    ).grid(row=0, column=1, sticky="w", padx=6)
    ttk.Label(t3_phys, text="Physics Preset:").grid(row=0, column=2, sticky="w", padx=(14, 0), pady=3)
    add_tip(
        ttk.Combobox(t3_phys, textvariable=physics_var, values=PHYSICS_MODES, width=16, state="readonly"),
        "Global combat feel: for_answer_turbo (1.6x speed / 1.5x boost), heavy_armor (2x AP), rocket_tag (0.5x AP / 1.8x dmg), or low_en_drain (0.5x drain).",
    ).grid(row=0, column=3, sticky="w", padx=6)

    ttk.Label(t3_phys, text="In-Game Name Tags:").grid(row=1, column=0, sticky="w", pady=3)
    add_tip(
        ttk.Combobox(t3_phys, textvariable=name_tags_var, values=NAME_TAG_MODES, width=13, state="readonly"),
        "'stat_grades' appends ++/+/-/-- power grades to modified part names in-game; 'mystery' masks names as X001-VIPER codenames!",
    ).grid(row=1, column=1, sticky="w", padx=6)
    ttk.Label(t3_phys, text="Ammo / OP Slots:").grid(row=1, column=2, sticky="w", padx=(14, 0), pady=3)
    ap_row = ttk.Frame(t3_phys)
    ap_row.grid(row=1, column=3, sticky="w", padx=6)
    add_tip(
        ttk.Combobox(ap_row, textvariable=ammo_mode_var, values=AMMO_MODES, width=9, state="readonly"),
        "Weapon ammo multiplier: vanilla, scarcity (0.5x-0.75x), double (2x), triple (3x), or chaos (0.5x-2.5x).",
    ).pack(side="left", padx=(0, 4))
    add_tip(
        ttk.Combobox(ap_row, textvariable=op_slot_var, values=OP_SLOT_MODES, width=8, state="readonly"),
        "Core Optional slots & part slot costs: vanilla, cheap (cores get 20 slots, optional parts cost 1), or chaos.",
    ).pack(side="left")

    # Tab 4: Opponents & Ladder
    t4_opp = ttk.LabelFrame(tab4, text="Arena & Mission Opponent Shuffling", padding=8)
    t4_opp.grid(row=0, column=0, sticky="ew")
    add_tip(
        ttk.Checkbutton(t4_opp, text="Shuffle Arena & EX Opponent ACs (Names & Bios Match)", variable=arena_acs_var),
        "Shuffles the 41 Arena pilots (moving their AC, pilot name, AC name, and description together) and shuffles the 12 EX Arena ACs among EX slots.",
    ).grid(row=0, column=0, sticky="w", pady=4)
    add_tip(
        ttk.Checkbutton(t4_opp, text="Randomize Opponent Paint Colors", variable=arena_paint_var),
        "Applies unique randomized color schemes to all Arena & Mission opponent ACs.",
    ).grid(row=0, column=1, sticky="w", padx=12, pady=4)
    add_tip(
        ttk.Checkbutton(t4_opp, text="Shuffle 31 Mission Enemy ACs", variable=mission_acs_var),
        "Shuffles the 31 vanilla Mission enemy ACs across story/corporate mission encounter slots.",
    ).grid(row=1, column=0, sticky="w", pady=4)
    add_tip(
        ttk.Checkbutton(t4_opp, text="Shuffle Arena Ladder Ranks Only (41 Opponents)", variable=shuffle_arena_var),
        "Scrambles which Arena pilot holds Ranks E-10 through A-1 across BND 7000 & bios (BND 7100..7140) without shuffling EX Arena ACs.",
    ).grid(row=1, column=1, sticky="w", padx=12, pady=4)
    ttk.Label(
        t4_opp,
        text=(
            "• Arena opponents keep their authentic AC, pilot name, AC name, and bio together (e.g., if Little Bear moves to B-1, B-1 has Little Bear's AC, name, and bio).\n"
            "• EX Arena ACs shuffle cleanly among the 12 EX slots, and Mission enemy ACs shuffle among the 31 mission AC slots (zero duplicates)."
        ),
        foreground="#555555",
        font=("Segoe UI", 8),
        justify="left",
    ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))

    # Tab 5: Tools, Presets & Packs
    t5_share = ttk.LabelFrame(tab5, text="Shareable Preset Codes & Plandomizer", padding=8)
    t5_share.grid(row=0, column=0, sticky="ew", pady=(0, 5))
    pc_row = ttk.Frame(t5_share)
    pc_row.grid(row=0, column=0, sticky="ew", pady=2)
    ttk.Label(pc_row, text="Preset Code (ACSLU3-):").pack(side="left")
    add_tip(
        ttk.Entry(pc_row, textvariable=preset_var, width=32),
        "Paste an ACSLU3- (or legacy ACSLW2-) code here and click Load to copy someone else's exact Seed + all settings.",
    ).pack(side="left", padx=6)
    add_tip(ttk.Button(pc_row, text="Copy", command=copy_preset, width=6), "Encode current Seed + all 5 tabs into an ACSLU3- code and copy to clipboard.").pack(side="left", padx=2)
    add_tip(ttk.Button(pc_row, text="Load", command=load_preset, width=6), "Decode the pasted Preset Code and apply its Seed and settings to the GUI.").pack(side="left", padx=2)

    pl_row = ttk.Frame(t5_share)
    pl_row.grid(row=1, column=0, sticky="ew", pady=2)
    ttk.Label(pl_row, text="Plando JSON:").pack(side="left")
    add_tip(
        ttk.Entry(pl_row, textvariable=plando_var, width=42),
        "Optional JSON file pinning specific parts to your Starter, Stash, Shop Tiers, Unlocks, or Hidden slots.",
    ).pack(side="left", padx=6)
    ttk.Button(pl_row, text="Browse...", command=browse_plando).pack(side="left")

    t5_out = ttk.LabelFrame(tab5, text="Spoiler Logs, Interactive Tracker & Tournament Packs", padding=8)
    t5_out.grid(row=1, column=0, sticky="ew")
    sp_row = ttk.Frame(t5_out)
    sp_row.grid(row=0, column=0, sticky="w", pady=2)
    add_tip(
        ttk.Checkbutton(sp_row, text="Spoiler-Free Race Mode (_race.txt only)", variable=no_spoiler_var),
        "Suppresses all spoiler files and writes only a checksum manifest (_race.txt) so racers can verify identical seeds fairly.",
    ).pack(side="left", padx=(0, 10))
    add_tip(
        ttk.Checkbutton(sp_row, text="Interactive HTML Tracker (_spoiler.html)", variable=html_spoiler_var),
        "Writes a dark-mode searchable web tracker with stat diffs, Shuffled Arena Ladder viewer, and auto-saved checklists.",
    ).pack(side="left", padx=(0, 10))
    add_tip(
        ttk.Checkbutton(sp_row, text="JSON Export", variable=json_spoiler_var),
        "Also writes machine-readable _spoiler.json alongside the text spoiler.",
    ).pack(side="left")

    pk_row = ttk.Frame(t5_out)
    pk_row.grid(row=1, column=0, sticky="ew", pady=(4, 0))
    ttk.Label(pk_row, text="Tournament Pack:").pack(side="left")
    add_tip(
        ttk.Spinbox(pk_row, from_=1, to=50, textvariable=pack_count_var, width=4),
        "Number of blind race seeds (1-50) to roll into tournament_pack.csv and tournament_pack.html without patching ISOs.",
    ).pack(side="left", padx=4)
    ttk.Label(pk_row, text="Prefix:").pack(side="left")
    ttk.Entry(pk_row, textvariable=pack_prefix_var, width=8).pack(side="left", padx=4)
    ttk.Entry(pk_row, textvariable=pack_dir_var, width=22).pack(side="left", padx=4)
    ttk.Button(pk_row, text="Dir...", command=browse_pack_dir, width=5).pack(side="left", padx=2)
    pack_btn = ttk.Button(pk_row, text="Make Pack")
    add_tip(pack_btn, "Generate a blind multi-seed Tournament Pack (CSV + HTML sheet with Preset Codes & Checksums).")
    pack_btn.pack(side="left", padx=4)

    # Live Option Help Bar + Summary Box
    help_lbl = ttk.Label(
        main_frame,
        textvariable=help_var,
        foreground="#1f4b82",
        wraplength=700,
        font=("Segoe UI", 8),
    )
    help_lbl.grid(row=5, column=0, columnspan=3, sticky="w", padx=10, pady=(2, 0))

    summary_box = tk.Text(main_frame, width=88, height=9, state="disabled", font=("Consolas", 9))
    summary_box.grid(row=6, column=0, columnspan=3, padx=8, pady=5)

    def set_summary(text: str) -> None:
        summary_box.configure(state="normal")
        summary_box.delete("1.0", "end")
        summary_box.insert("1.0", text)
        summary_box.configure(state="disabled")

    set_summary(
        f"Silent Line: Armored Core Randomizer ULTRA EDITION v{__version__}\n"
        "Pick a one-click Mode Preset above OR customize all 5 tabs: Progression, Starter AC & Stash,\n"
        "FCS/Weapon/Ballistics Chaos, Build-Matched Arena Bios & Ranks, Dynamic Part-Unlock Mails,\n"
        "and Interactive Dark-Mode HTML Spoiler Trackers!\n\n"
        "Click 'Preview Seed' to roll & inspect any combo in < 1 second without copying the ISO."
    )

    pbar = ttk.Progressbar(main_frame, variable=progress_var, maximum=100.0)
    pbar.grid(row=7, column=0, columnspan=3, sticky="ew", padx=8, pady=2)
    ttk.Label(main_frame, textvariable=status_var).grid(row=8, column=0, columnspan=3, sticky="w", padx=8)

    btn_row = ttk.Frame(main_frame)
    btn_row.grid(row=9, column=0, columnspan=3, pady=6)
    preview_btn = ttk.Button(btn_row, text="Preview Seed")
    hunt_hard_btn = ttk.Button(btn_row, text="Hunt Hardest (60x)")
    hunt_easy_btn = ttk.Button(btn_row, text="Hunt Easiest (60x)")
    gen_btn = ttk.Button(btn_row, text="Generate Ultra ISO")
    add_tip(preview_btn, "Roll and analyze the current Seed + settings in <1s without writing an ISO.")
    add_tip(hunt_hard_btn, "Sample 60 random seeds with your current settings and pick the highest difficulty score.")
    add_tip(hunt_easy_btn, "Sample 60 random seeds with your current settings and pick the lowest difficulty score.")
    add_tip(gen_btn, "Copy the clean ISO to Output ISO and apply all randomizer patches, Arena bios, unlock mails, and trackers.")
    preview_btn.pack(side="left", padx=6, ipady=3)
    hunt_hard_btn.pack(side="left", padx=6, ipady=3)
    hunt_easy_btn.pack(side="left", padx=6, ipady=3)
    gen_btn.pack(side="left", padx=10, ipadx=12, ipady=4)

    all_action_btns = (preview_btn, hunt_hard_btn, hunt_easy_btn, gen_btn, pack_btn)

    def set_busy(busy: bool) -> None:
        st = "disabled" if busy else "normal"
        for b in all_action_btns:
            b.configure(state=st)

    def get_db_for_iso(iso_p: str) -> GamePartsDatabase:
        norm = os.path.normcase(os.path.abspath(iso_p))
        if norm not in db_cache:
            db_cache[norm] = load_database_from_iso(iso_p)
        return db_cache[norm]

    def run_preview_or_hunt(hunt_mode: str | None) -> None:
        iso_p = iso_var.get().strip()
        if not iso_p or not os.path.isfile(iso_p):
            messagebox.showerror("Missing ISO", "Please select a valid Silent Line - Armored Core (USA).iso file.")
            return
        try:
            cfg = collect_config()
        except ValueError as exc:
            messagebox.showerror("Invalid Option", str(exc))
            return

        set_busy(True)
        status_var.set("Analyzing seed..." if hunt_mode is None else f"Hunting {hunt_mode} seed across 60 rolls...")

        def worker() -> None:
            try:
                db = get_db_for_iso(iso_p)
                if hunt_mode is None:
                    res = randomize_game(db, cfg)
                else:
                    res, _ = hunt_seeds(db, cfg, mode=hunt_mode, trials=60)
                code = encode_preset_code(res.config)
                txt = _format_cli_summary(res)

                def ok() -> None:
                    seed_var.set(res.seed)
                    preset_var.set(code)
                    sync_default_out()
                    set_summary(txt)
                    status_var.set(
                        f"Preview ready: {res.seed} ({res.difficulty.tier_label} {res.difficulty.score}/100)"
                        if res.difficulty
                        else f"Preview ready: {res.seed}"
                    )
                    set_busy(False)

                root.after(0, ok)
            except Exception as exc:
                err = str(exc)
                root.after(0, lambda: (status_var.set(f"Error: {err}"), set_busy(False), messagebox.showerror("Error", err)))

        threading.Thread(target=worker, daemon=True).start()

    def on_make_pack() -> None:
        iso_p = iso_var.get().strip()
        if not iso_p or not os.path.isfile(iso_p):
            messagebox.showerror("Missing ISO", "Please select a valid Silent Line - Armored Core (USA).iso file.")
            return
        try:
            cfg = collect_config()
            cnt = max(1, min(50, int(pack_count_var.get().strip())))
        except ValueError as exc:
            messagebox.showerror("Invalid Option", str(exc))
            return
        pdir = pack_dir_var.get().strip() or os.path.join(os.path.dirname(iso_p), "ACSL_Tournament_Pack")
        pprefix = pack_prefix_var.get().strip() or "RACE"
        set_busy(True)
        status_var.set(f"Generating {cnt}-seed Tournament Pack...")

        def worker() -> None:
            try:
                db = get_db_for_iso(iso_p)
                csv_p, html_p = generate_tournament_pack(
                    db, cfg, count=cnt, out_dir=pdir, prefix=pprefix, include_spoilers=False
                )

                def ok() -> None:
                    status_var.set(f"Tournament Pack ({cnt} seeds) written to {pdir}")
                    set_summary(f"Tournament Pack Complete ({cnt} seeds)\n  CSV : {csv_p}\n  HTML: {html_p}")
                    set_busy(False)
                    messagebox.showinfo("Tournament Pack Ready", f"Created {cnt} seeds in:\n{pdir}\n\nOpen tournament_pack.html in your browser!")

                root.after(0, ok)
            except Exception as exc:
                err = str(exc)
                root.after(0, lambda: (status_var.set(f"Error: {err}"), set_busy(False), messagebox.showerror("Error", err)))

        threading.Thread(target=worker, daemon=True).start()

    def on_generate() -> None:
        iso_p = iso_var.get().strip()
        out_p = out_var.get().strip()
        if not iso_p or not os.path.isfile(iso_p):
            messagebox.showerror("Missing ISO", "Please select a valid Silent Line - Armored Core (USA).iso file.")
            return
        try:
            cfg = collect_config()
        except ValueError as exc:
            messagebox.showerror("Invalid Option", str(exc))
            return

        if not out_p:
            out_p = default_output_path(iso_p, cfg.seed)
            out_var.set(out_p)
        if os.path.normcase(os.path.abspath(iso_p)) == os.path.normcase(os.path.abspath(out_p)):
            messagebox.showerror("Invalid Output", "Output ISO path cannot overwrite the clean input ISO.")
            return

        set_busy(True)
        progress_var.set(0.0)

        def ui_progress(msg: str, frac: float) -> None:
            root.after(0, lambda m=msg, f=frac: (status_var.set(m), progress_var.set(f * 100.0)))

        def worker() -> None:
            try:
                db = get_db_for_iso(iso_p)
                _db, res, final_iso, spoiler_p = run_randomizer_pipeline(
                    iso_path=iso_p,
                    output_iso_path=out_p,
                    config=cfg,
                    dry_run=False,
                    progress_cb=ui_progress,
                    cached_db=db,
                )
                txt = _format_cli_summary(res) + f"\n  Output : {os.path.basename(final_iso)}\n  Log    : {os.path.basename(spoiler_p)}"
                if not res.config.no_spoiler and res.config.html_spoiler:
                    txt += f"\n  HTML   : {os.path.basename(default_html_spoiler_path(final_iso))}"
                code = encode_preset_code(res.config)

                def ok() -> None:
                    preset_var.set(code)
                    set_summary(txt)
                    status_var.set("BigWhite ISO & tracker generated successfully!")
                    set_busy(False)
                    messagebox.showinfo("BigWhite Complete", f"Created:\n{final_iso}\n\nLog:\n{spoiler_p}")

                root.after(0, ok)
            except Exception as exc:
                err = str(exc)
                root.after(0, lambda: (status_var.set(f"Error: {err}"), set_busy(False), messagebox.showerror("Error", err)))

        threading.Thread(target=worker, daemon=True).start()

    preview_btn.configure(command=lambda: run_preview_or_hunt(None))
    hunt_hard_btn.configure(command=lambda: run_preview_or_hunt("hardest"))
    hunt_easy_btn.configure(command=lambda: run_preview_or_hunt("easiest"))
    gen_btn.configure(command=on_generate)
    pack_btn.configure(command=on_make_pack)
    root.mainloop()
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args:
        return run_cli(args)
    if auto_update_on_startup():
        return 0
    return run_studio_server(initial_iso=find_default_iso(), port=0, open_browser=True)
