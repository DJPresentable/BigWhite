"""Comprehensive verification suite for BigWhite (Silent Line: Armored Core Editor & Randomizer)."""

from __future__ import annotations

import json
import os
import random
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from acsl_rando import __version__
from acsl_rando.analyzer import hunt_seeds
from acsl_rando.hints import HIDDEN_PART_HINTS, UNLOCK_3030_HINTS
from acsl_rando.iso_bnd import (
    ELF_VA_TO_FOFF_DELTA,
    EXPECTED_ELF_NAME,
    PATCHED_ELF_NAME,
    SECTOR_SIZE,
    SilentLineIso,
    copy_and_patch_iso,
)
from acsl_rando.logic import (
    _CURATED_BURIED_GODS,
    OP_INTENSIFY_KEY,
    RandomizerConfig,
    _is_legal_starter,
    randomize_game,
)
from acsl_rando.non_ac_enemies import (
    BIG_WHITE_ENEMY_IDX,
    BND_ENEMY_PARAM_ID,
    ENEMY_SUB0_OFF,
    ENEMY_SUB1_OFF,
    NonAcGlobalConfig,
    def_damage_pct,
)
from acsl_rando.mips_patch import (
    HOOK_REGISTER_REWARD_VA,
    HOOK_STARTER_STASH_VA,
    HOOK_VM_PICKUP_VA,
    MULTI_SHOP_TIERS_VA,
    ORIG_REG_REWARD_SITE_VA,
    ORIG_SHOP_TIER_ADDIU_VA,
    ORIG_SHOP_TIER_LBU_VA,
    ORIG_SHOP_TIER_LUI_VA,
    ORIG_SHOP_TIER_LW_VA,
    ORIG_SHOP_TIER_SLL_VA,
    ORIG_STARTER_INIT_RET_VA,
    ORIG_VM_PICKUP_SITE_VA,
    REMAP_TABLE_VA,
    STASH_TABLE_VA,
    build_patches,
)
from acsl_rando.paint import generate_paint_bytes
import threading
import urllib.request

from acsl_rando.difficulty import apply_difficulty_preset
from acsl_rando.experimental import (
    AI_CHAOS_MODES,
    VA_BLADE_SPD0,
    VA_BOOST_SUB,
    VA_FLAREHEAT,
    VA_GRAVITY,
    VA_JUMPSPD,
    VA_MIS_AVOID,
    VA_OBOOST_SPD0,
    VA_OW_GNDBLADE_MIN,
    VA_OW_MOVESPD_MIN,
    VA_P1_DAMAGERATE,
    VA_VS_DAMAGERATE,
    VA_WEPDST_CONS,
    ExperimentalConfig,
    build_experimental_elf_patches,
    mutate_opponent_ai_blocks,
)
from acsl_rando.html_spoiler import format_html_spoiler
from acsl_rando.pack import generate_tournament_pack
from acsl_rando.project import ModProject, compile_project
from acsl_rando.studio_server import StudioSession, build_compiled_iso, make_studio_server
from acsl_rando.updater import (
    build_clean_relaunch_env,
    build_windows_swap_script,
    check_for_update,
    cleanup_stale_staged_exe,
    download_update_binary,
    is_newer_version,
    launch_windows_swap_and_restart,
    parse_version,
)
from acsl_rando.parts_db import (
    ARENA_BIO_BND_START,
    ARENA_LADDER_COUNT,
    BALLISTICS_MODES,
    BND_ARENA_ROSTER_ID,
    BND_CATALOG_3026_ID,
    BND_CATALOG_ID,
    BND_MAIL_ID,
    BND_STARTER_ALT_ID,
    BND_STARTER_ID,
    BND_UNLOCK_ID,
    ECONOMY_MODES,
    FCS_CHAOS_MODES,
    MAIL_COUNT,
    MAIL_RECORD_SIZE,
    MANUFACTURERS,
    MODE_PRESETS,
    NAME_TAG_MODES,
    PAINT_THEMES,
    PHYSICS_MODES,
    POVERTY_EXTRA_SLOT_CAP,
    SHOP_CURVES,
    SHOP_DRIP_MODES,
    SHOP_TIER_BUF_SIZE,
    SHOP_TIER_PACES,
    SHOP_TIER_VAS,
    STARTER_ARCHETYPES,
    STARTER_LEG_TYPES,
    WEAPON_SHUFFLE_MODES,
    encode_shop_tier_table,
    load_database_from_iso,
    parse_shop_tier_table,
)
from acsl_rando.preset_code import (
    decode_preset_code,
    decode_project_code,
    encode_preset_code,
    encode_project_code,
)
from acsl_rando.presets import apply_mode_preset
from acsl_rando.spoiler import format_spoiler, write_json_spoiler, write_race_manifest


_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ISO_FILENAME = "Silent Line - Armored Core (USA).iso"
_ISO_CANDIDATES = (
    os.path.join(_REPO_ROOT, _ISO_FILENAME),
    os.path.join(os.path.dirname(_REPO_ROOT), _ISO_FILENAME),
    os.path.join(os.path.dirname(os.path.dirname(_REPO_ROOT)), _ISO_FILENAME),
)
ISO_PATH = os.environ.get("ACSL_ISO_PATH") or next(
    (p for p in _ISO_CANDIDATES if os.path.isfile(p)),
    _ISO_CANDIDATES[-1],
)
CLASSIC_EXE_PATH = os.environ.get("ACSL_CLASSIC_EXE_PATH", "")


def test_database_and_oth_extraction():
    db = load_database_from_iso(ISO_PATH)
    assert len(db.parts_by_key) == 428
    assert len(db.arena_ac_bnds) == 53, f"Expected 53 Arena ACs, got {len(db.arena_ac_bnds)}"
    assert len(db.mission_ac_bnds) == 31, f"Expected 31 Mission ACs, got {len(db.mission_ac_bnds)}"
    assert len(UNLOCK_3030_HINTS) == 27 and len(HIDDEN_PART_HINTS) == 67

    by_name = {p.name: p for p in db.parts_by_key.values()}
    assert by_name["CCM-00-STO"].core_op_slots == 12
    assert by_name["CCH-0V-IKS"].core_op_slots == 10
    assert by_name["OP-INTENSIFY"].op_slot_cost == 1
    assert by_name["OP-E-LAP"].op_slot_cost == 6
    assert by_name["CWG-RF-160"].weapon_ammo == 160 and by_name["CWG-RF-160"].weapon_damage == 350
    assert by_name["MWG-KARASAWA"].weapon_ammo == 50 and by_name["MWG-KARASAWA"].weapon_damage == 1600
    assert by_name["MLB-MOONLIGHT"].blade_en_drain == 2100
    assert by_name["CBT-00-UN1"].boost_power == 9800 and by_name["CBT-00-UN1"].boost_drain == 4340
    assert by_name["CLM-01-EDF"].move_speed == 280
    assert by_name["CGP-ROZ"].manufacturer == "crest"
    assert by_name["MWG-KARASAWA"].manufacturer == "mirage"
    assert by_name["KGP-ZXV1"].manufacturer == "kisaragi"
    assert by_name["RGI-KD99"].manufacturer == "kisaragi"

    print("[PASS] Database extraction: 428 parts, 53 Arena ACs, 31 Mission ACs, and OTH offsets verified")
    return db


def test_preset_codes():
    cfg = RandomizerConfig(
        seed="WILD_PRESET_99",
        en_margin=1400,
        shop_curve="starved",
        shuffle_unlock_modes=True,
        fast_unlocks=True,
        starter_stash_count=6,
        start_with_opi=True,
        starter_archetype="blade_dancer",
        manufacturer="crest",
        paint_theme="eva01",
        frame_chaos="wild",
        weapon_chaos="absurd",
        ammo_mode="chaos",
        economy_mode="poverty_chaos",
        op_slot_mode="chaos",
        randomize_arena_acs=True,
        randomize_arena_paint=True,
        randomize_mission_acs=True,
        no_spoiler=True,
        json_spoiler=True,
    )
    code = encode_preset_code(cfg)
    assert code.startswith("ACSLU3-")
    decoded = decode_preset_code(code)
    assert decoded == cfg
    # Legacy ACSLW2-... compatibility check
    legacy_code = "ACSLW2-" + code[len("ACSLU3-"):]
    assert decode_preset_code(legacy_code) == cfg
    print(f"[PASS] Preset code round-trip + legacy ACSLW2 compat verified ({len(code)} chars)")


def test_shop_curves_and_stash(db):
    all_keys = set(db.parts_by_key.keys())
    for curve in SHOP_CURVES:
        for rsq in (False, True):
            res = randomize_game(
                db,
                RandomizerConfig(
                    seed=f"CURVE_{curve}_{rsq}",
                    shop_curve=curve,
                    respect_shop_quantities=rsq,
                    starter_stash_count=8,
                    start_with_opi=True,
                    op_intensify_hidden_only=True,
                ),
            )
            ac = res.starter_ac
            sk = {p.key for p in ac.equipped_parts}
            st_k = {p.key for p in res.starter_stash}
            assert len(res.starter_stash) == 9  # 1 OP-INTENSIFY + 8 random stash
            assert OP_INTENSIFY_KEY in st_k
            assert not (sk & st_k)

            t0k = {p.key for p in res.shop_tiers[0]}
            t1k = {p.key for p in res.shop_tiers[1]}
            t2k = {p.key for p in res.shop_tiers[2]}
            uk = {p.key for _, p in res.unlock_3030_map}
            hk = {p.key for _, p in res.hidden_map}
            e2nd = {p.key for p in (ac.r_back, ac.l_back) if p is not None and p.is_single_back}
            assert (sk & t0k) == e2nd
            assert not (st_k & (t0k | t1k | t2k | uk | hk))
            six = [sk | st_k, t0k - e2nd, t1k, t2k, uk, hk]
            assert sum(len(s) for s in six) == 428 and set().union(*six) == all_keys
            for t in res.shop_tiers:
                assert len(encode_shop_tier_table([p.key for p in t])) == SHOP_TIER_BUF_SIZE
    print("[PASS] All 4 --shop-curve modes + Starter Stash (up to 9 parts) + 428 uniqueness verified")


def test_archetypes_manufacturers_and_legs(db):
    for arch in STARTER_ARCHETYPES:
        for i in range(5):
            res = randomize_game(
                db,
                RandomizerConfig(
                    seed=f"ARCH_{arch}_{i}",
                    starter_archetype=arch,
                    randomize_starter_extras=(arch == "full_arsenal"),
                ),
            )
            ac = res.starter_ac
            assert _is_legal_starter(ac, 1200, require_lockon_weapon=False, archetype=arch)
            if arch == "oops_all_rockets":
                assert ac.lockon_firearm_count == 0 and ac.weapon_count >= 2
            elif arch == "one_gun_wonder":
                assert ac.weapon_count == 1
            elif arch == "blade_dancer":
                assert ac.l_arm is not None and ac.l_arm.cat == 12 and ac.l_arm.sub == 1
            elif arch == "glass_cannon":
                assert ac.total_ap <= 8300
            elif arch == "juggernaut":
                assert ac.total_ap >= 9000
            elif arch == "full_arsenal":
                assert ac.inside is not None and ac.extension is not None

    for mfg in MANUFACTURERS:
        for i in range(5):
            res = randomize_game(db, RandomizerConfig(seed=f"MFG_{mfg}_{i}", manufacturer=mfg))
            assert _is_legal_starter(res.starter_ac, 1200)

    for leg_p in STARTER_LEG_TYPES:
        res = randomize_game(db, RandomizerConfig(seed=f"LEGS_{leg_p}", starter_leg_type=leg_p))
        assert res.starter_ac.legs.matches_leg_preset(leg_p)

    print("[PASS] All 7 starter archetypes, 4 manufacturers, and 9 leg presets verified")


def test_chaos_economies_and_paints(db):
    # Test all 50 chaos seeds with mild/wild/absurd + ammo chaos + op slot chaos
    for lvl in ("mild", "wild", "absurd"):
        for i in range(15):
            res = randomize_game(
                db,
                RandomizerConfig(
                    seed=f"CHAOS_{lvl}_{i}",
                    frame_chaos=lvl,
                    weapon_chaos=lvl,
                    ammo_mode="chaos",
                    op_slot_mode="chaos",
                ),
            )
            ac = res.starter_ac
            assert _is_legal_starter(ac, 1200)
            assert len(res.stat_highlights) > 0
            # Verify no conflicting offsets in stat_sub_patches
            for bid, lst in res.stat_sub_patches.items():
                offs = [o for o, _, _ in lst]
                assert len(offs) == len(set(offs)), f"Duplicate offset in BND {bid}"
            # Verify clamp invariants
            for p in res.effective_parts.values():
                if p.cat <= 12:
                    assert 10 <= p.weight <= 6500
                if p.cat in (0, 1, 2, 3):
                    assert 300 <= p.ap <= 9000
                if p.cat == 6:
                    assert 5200 <= p.en_output <= 18000
                if p.cat == 1:
                    assert 6 <= p.core_op_slots <= 20
                if p.cat == 13:
                    assert 1 <= p.op_slot_cost <= 5
                if p.weapon_block_rel >= 0 and p.weapon_reload > 0:
                    assert 2 <= p.weapon_reload <= 250

    for econ in ECONOMY_MODES:
        res = randomize_game(db, RandomizerConfig(seed="ECON_TEST", economy_mode=econ))
        ac = res.starter_ac
        if econ == "vanilla":
            assert res.price_overrides == {}
        elif econ in ("poverty", "poverty_chaos"):
            for slot_idx, part in ac.equipped_slot_parts:
                cap = db.vanilla_starter_slot_prices.get(slot_idx, POVERTY_EXTRA_SLOT_CAP)
                assert res.price_overrides.get(part.key, part.price) == min(part.price, cap) <= part.price
        elif econ == "dollar_store":
            assert all(v >= 500 or v == 0 for v in res.price_overrides.values())

    rng = random.Random(42)
    for theme in PAINT_THEMES:
        blk = generate_paint_bytes(theme, rng)
        if theme == "vanilla":
            assert blk is None
        else:
            assert blk is not None and len(blk) == 80

    print("[PASS] Stat/Weapon/Ammo/OpSlot Chaos, 6 Economy modes, and 10 Paint themes verified")


def test_plando_arena_hunter_and_race(db):
    # Plandomizer JSON test
    plando_obj = {
        "starter": {
            "head": "CHD-SKYEYE",
            "r_arm": "MWG-KARASAWA",
        },
        "starter_stash": ["CGP-ROZ"],
        "tier0": ["MBT-NI/GULL"],
        "tier2": ["MLB-MOONLIGHT"],
        "unlock_3030": {"31": "MGP-VE905"},
        "hidden": {"MHD-MX/BEE": "OP-INTENSIFY"},
    }
    with tempfile.TemporaryDirectory() as td:
        p_path = os.path.join(td, "test_plando.json")
        with open(p_path, "w", encoding="utf-8") as f:
            json.dump(plando_obj, f)

        res = randomize_game(db, RandomizerConfig(seed="PLANDO_SEED", plando_path=p_path))
        assert res.starter_ac.head.name == "CHD-SKYEYE"
        assert res.starter_ac.r_arm.name == "MWG-KARASAWA"
        assert [p.name for p in res.starter_stash] == ["CGP-ROZ"]
        assert any(p.name == "MBT-NI/GULL" for p in res.shop_tiers[0])
        assert any(p.name == "MLB-MOONLIGHT" for p in res.shop_tiers[2])
        assert any(s.record_index == 31 and p.name == "MGP-VE905" for s, p in res.unlock_3030_map)
        assert any(op.name == "MHD-MX/BEE" and np.name == "OP-INTENSIFY" for op, np in res.hidden_map)

        # Race manifest & JSON export checks
        race_txt = os.path.join(td, "race.txt")
        json_p = os.path.join(td, "spoiler.json")
        write_race_manifest(race_txt, res)
        write_json_spoiler(json_p, db, res)
        r_content = open(race_txt, encoding="utf-8").read()
        assert "RACE VERIFICATION MANIFEST" in r_content
        assert "MWG-KARASAWA" not in r_content and "OP-INTENSIFY" not in r_content
        j_data = json.load(open(json_p, encoding="utf-8"))
        assert j_data["difficulty"]["score"] == res.difficulty.score

    # Seed Hunter check
    hard_res, hard_rep = hunt_seeds(db, RandomizerConfig(shop_curve="starved"), mode="hardest", trials=30)
    easy_res, easy_rep = hunt_seeds(db, RandomizerConfig(shop_curve="open"), mode="easiest", trials=30)
    assert hard_rep.score > easy_rep.score

    # Arena + Mission AC Shuffling
    opp_res = randomize_game(
        db,
        RandomizerConfig(
            seed="ARENA_MISSION_TEST",
            randomize_arena_acs=True,
            randomize_arena_paint=True,
            randomize_mission_acs=True,
        ),
    )
    assert len(opp_res.arena_ladder_order) == ARENA_LADDER_COUNT
    assert len(opp_res.arena_ac_overrides) == 53
    assert len(opp_res.mission_ac_overrides) == 31
    for _bid, (donor_hdr, paint, donor_bid) in opp_res.arena_ac_overrides.items():
        assert len(paint) == 80
        if donor_hdr is not None:
            assert donor_hdr == db.raw_opponent_ac_headers[donor_bid]
    for _bid, (donor_hdr, paint, donor_bid) in opp_res.mission_ac_overrides.items():
        assert len(paint) == 80 and donor_hdr == db.raw_opponent_ac_headers[donor_bid]

    print(f"[PASS] Plando, Race Mode, JSON Spoiler, Seed Hunter ({hard_rep.score} vs {easy_rep.score}), and 53+31 Opponent ACs verified")


def test_curated_challenge_seed(db):
    seed = os.environ.get("BIGWHITE_CURATED_SEED", "").strip()
    if not seed:
        print("[SKIP] Curated challenge seed test (set BIGWHITE_CURATED_SEED to verify)")
        return
    res = randomize_game(db, RandomizerConfig(seed=seed, poverty_mode=True))
    res_lower = randomize_game(db, RandomizerConfig(seed=seed.lower(), poverty_mode=True))
    assert res_lower.starter_ac.slots == res.starter_ac.slots
    ac = res.starter_ac
    assert _is_legal_starter(ac, 1200)
    assert ac.head.name == "MHD-MX/BEE" and ac.core.name == "MCM-MX/002"
    assert ac.arms.name == "CAH-67-BOLD" and ac.legs.name == "MLM-MM/ORDER"
    assert ac.radiator.name == "RGI-KD99"
    assert ac.total_ap == 8458 and ac.en_surplus == 1249
    assert sum(res.price_overrides.get(p.key, p.price) for p in ac.equipped_parts) == 217_400
    assert not (_CURATED_BURIED_GODS & ({p.name for p in ac.equipped_parts} | {p.name for p in res.shop_tiers[0]} | {p.name for p in res.shop_tiers[1]}))
    print(f"[PASS] Curated challenge seed verified (Difficulty: {res.difficulty.score}/100 {res.difficulty.tier_label})")


def test_mega_end_to_end_iso_patch(db):
    clean_stat = os.stat(ISO_PATH)
    classic_stat = os.stat(CLASSIC_EXE_PATH) if os.path.isfile(CLASSIC_EXE_PATH) else None

    cfg = RandomizerConfig(
        seed="MEGA_WILD_E2E",
        shop_curve="open",
        shuffle_unlock_modes=True,
        fast_unlocks=True,
        starter_stash_count=5,
        start_with_opi=True,
        randomize_starter_extras=True,
        paint_theme="nineball",
        frame_chaos="wild",
        weapon_chaos="wild",
        ammo_mode="chaos",
        economy_mode="poverty_chaos",
        op_slot_mode="chaos",
        randomize_arena_acs=True,
        randomize_arena_paint=True,
        randomize_mission_acs=True,
        json_spoiler=True,
    )
    res = randomize_game(db, cfg)
    spoiler_txt = format_spoiler(db, res)
    assert "BIGWHITE SPOILER LOG" in spoiler_txt
    assert "STARTING GARAGE STASH" in spoiler_txt
    assert "STAT & WEAPON CHAOS HIGHLIGHTS" in spoiler_txt
    assert "SHUFFLED ARENA LADDER" in spoiler_txt
    assert "MISSION ENEMY ACs (31 ACs modified)" in spoiler_txt

    unlock_pairs = [(s.record_index, p) for s, p in res.unlock_3030_map]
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
        arena_bio_overrides=res.arena_bio_overrides,
        name_overrides=res.name_overrides,
    )

    with tempfile.TemporaryDirectory() as td:
        out_iso = os.path.join(td, "mega_wild.iso")
        out_sz, patched_bytes = copy_and_patch_iso(
            input_iso_path=ISO_PATH,
            output_iso_path=out_iso,
            elf_patches=elf_patches,
            bnd_patches=bnd_patches,
            bnd_sub_patches=bnd_sub_patches,
        )
        assert out_sz == clean_stat.st_size and patched_bytes > 0

        with SilentLineIso(out_iso) as piso:
            pelf = piso.read_elf()
            for ti, tier_va in enumerate(SHOP_TIER_VAS):
                assert sorted(parse_shop_tier_table(pelf, tier_va)) == sorted(p.key for p in res.shop_tiers[ti])

            # Verify remap table & all 3 hooks including Starter Stash hook
            rt_fo = REMAP_TABLE_VA - ELF_VA_TO_FOFF_DELTA
            assert pelf[rt_fo + len(res.hidden_map) * 4: rt_fo + (len(res.hidden_map) + 1) * 4] == b"\xFF\xFF\xFF\xFF"
            st_fo = STASH_TABLE_VA - ELF_VA_TO_FOFF_DELTA
            for idx, sp in enumerate(res.starter_stash):
                sc, spi, scnt, s0 = struct.unpack_from("4B", pelf, st_fo + idx * 4)
                assert (sc, spi) == sp.key and scnt == (2 if sp.is_single_back else 1) and s0 == 0
            assert pelf[st_fo + len(res.starter_stash) * 4: st_fo + (len(res.starter_stash) + 1) * 4] == b"\xFF\xFF\xFF\xFF"

            for site_va, hook_va in (
                (ORIG_VM_PICKUP_SITE_VA, HOOK_VM_PICKUP_VA),
                (ORIG_REG_REWARD_SITE_VA, HOOK_REGISTER_REWARD_VA),
                (ORIG_STARTER_INIT_RET_VA, HOOK_STARTER_STASH_VA),
            ):
                j_op, nop_op = struct.unpack_from("<2I", pelf, site_va - ELF_VA_TO_FOFF_DELTA)
                assert j_op == ((2 << 26) | (hook_va >> 2)) and nop_op == 0

            # Starter AC slots & Nine-Ball paint
            for bid in (BND_STARTER_ID, BND_STARTER_ALT_ID):
                pb = piso.read_bnd(bid)
                assert list(struct.unpack_from("<14H", pb, 0)) == res.starter_ac.slots
                assert pb[0x20:0x70] == res.starter_paint

            # ID=3030 parts, modes, and fast-unlock counts
            pb3030 = piso.read_bnd(BND_UNLOCK_ID)
            for slot, new_p in res.unlock_3030_map:
                off = slot.record_index * 0x40
                assert pb3030[off + 2] == new_p.cat + 1
                assert pb3030[off + 3] == new_p.pidx
                assert pb3030[off + 4] == res.unlock_3030_modes[slot.record_index]
            assert pb3030[32 * 0x40 + 32] == 1 and pb3030[35 * 0x40 + 32] == 10
            assert pb3030[47 * 0x40 + 36] == 5 and pb3030[48 * 0x40 + 40] == 4 and pb3030[49 * 0x40 + 44] == 3

            # Arena & Mission opponent ACs
            for ov_map in (res.arena_ac_overrides, res.mission_ac_overrides):
                for bid, (donor_hdr, opp_paint, donor_bid) in ov_map.items():
                    hdr = piso.read_bnd_slice(bid, 0, 0x80)
                    if donor_hdr is not None:
                        assert donor_hdr == db.raw_opponent_ac_headers[donor_bid]
                        assert hdr[:0x20] == donor_hdr[:0x20]
                        assert hdr[0x70:0x80] == donor_hdr[0x70:0x80]
                    assert hdr[0x20:0x70] == opp_paint

        # Reload FULL 428-part database from patched ISO and compare EVERY modified stat!
        reloaded = load_database_from_iso(out_iso)
        assert len(reloaded.parts_by_key) == 428
        for k, exp in res.effective_parts.items():
            got = reloaded.parts_by_key[k]
            assert got.price == res.price_overrides.get(k, exp.price)
            assert got.weight == exp.weight and got.en_drain == exp.en_drain
            assert got.ap == exp.ap and got.max_weight == exp.max_weight and got.max_leg_weight == exp.max_leg_weight
            assert got.en_output == exp.en_output and got.cooling == exp.cooling
            assert got.boost_power == exp.boost_power and got.move_speed == exp.move_speed
            assert got.core_op_slots == exp.core_op_slots and got.op_slot_cost == exp.op_slot_cost
            assert got.weapon_damage == exp.weapon_damage and got.weapon_ammo == exp.weapon_ammo
            assert got.weapon_reload == exp.weapon_reload and got.weapon_heat == exp.weapon_heat

    after_clean = os.stat(ISO_PATH)
    assert after_clean.st_size == clean_stat.st_size and after_clean.st_mtime_ns == clean_stat.st_mtime_ns
    if classic_stat is not None:
        after_classic = os.stat(CLASSIC_EXE_PATH)
        assert after_classic.st_size == classic_stat.st_size and after_classic.st_mtime_ns == classic_stat.st_mtime_ns

    print(f"[PASS] MEGA Wild compat E2E ISO + 428-part reload verified ({patched_bytes} bytes patched)")


def test_ultra_fcs_ballistics_physics_wpnshuffle_nametags(db):
    # 1. FCS Chaos (all modes including god_fcs)
    for fcs_m in FCS_CHAOS_MODES:
        res = randomize_game(db, RandomizerConfig(seed=f"FCS_{fcs_m}", fcs_chaos=fcs_m))
        fcs_parts = [p for p in res.effective_parts.values() if p.cat == 5]
        assert len(fcs_parts) == 12
        for fp in fcs_parts:
            if fcs_m == "god_fcs":
                assert fp.fcs_max_lock == 12 and fp.fcs_lock_speed == 1
                assert fp.fcs_sight_w == 85 and fp.fcs_sight_h == 70
                assert abs(fp.fcs_lock_range - 1500.0) < 1e-3
            elif fcs_m != "off":
                assert 1 <= fp.fcs_max_lock <= 12
                assert 1 <= fp.fcs_lock_speed <= 15
                assert 15 <= fp.fcs_sight_w <= 90 and 15 <= fp.fcs_sight_h <= 75
                assert 200.0 <= fp.fcs_lock_range <= 1800.0

    # 2. Weapon Musical Chairs (within_cat & full_chaos)
    for ws in WEAPON_SHUFFLE_MODES:
        res = randomize_game(db, RandomizerConfig(seed=f"WSHUF_{ws}", weapon_stat_shuffle=ws))
        if ws == "off":
            assert res.weapon_shuffle_map == {}
        else:
            assert len(res.weapon_shuffle_map) >= 100

    # 3. Ballistics Chaos + Hitscan (zeros must remain 0.0 on floating mines)
    for bm in BALLISTICS_MODES:
        res = randomize_game(db, RandomizerConfig(seed=f"BAL_{bm}", ballistics_mode=bm))
        fm = [p for p in res.effective_parts.values() if p.name == "CWI-FM-50"][0]
        assert fm.weapon_range == 0.0
        kar = [p for p in res.effective_parts.values() if p.name == "MWG-KARASAWA"][0]
        if bm == "hitscan":
            assert abs(kar.weapon_velocity - 9.0 * 2.5) < 1e-3
            assert abs(kar.weapon_range - 550.0 * 1.6) < 1e-3

    # 4. Physics Modes + EO Core ob_en_drain == 0 preservation
    for pm in PHYSICS_MODES:
        res = randomize_game(db, RandomizerConfig(seed=f"PHY_{pm}", physics_mode=pm))
        for p in res.effective_parts.values():
            orig = db.parts_by_key[p.key]
            if p.cat == 1 and orig.ob_en_drain == 0:
                assert p.ob_en_drain == 0
        if pm == "for_answer_turbo":
            leg_orig = [p for p in db.parts_by_cat[3]][0]
            leg_now = res.effective_parts[leg_orig.key]
            assert leg_now.move_speed > leg_orig.move_speed

    # 5. In-Game Name Tags (stat_grades & mystery)
    for nt in ("stat_grades", "mystery"):
        res = randomize_game(
            db,
            RandomizerConfig(
                seed=f"NT_{nt}",
                frame_chaos="wild",
                weapon_chaos="wild",
                name_tag_mode=nt,
            ),
        )
        assert len(res.name_overrides) > 50
        for _k, tag in res.name_overrides.items():
            assert 3 <= len(tag) <= 13 and tag.isascii()

    print("[PASS] Ultra FCS Chaos, Musical Chairs, Ballistics, Physics Presets, and Name Tags verified")


def test_ultra_presets_packs_and_html_spoiler(db):
    for mp in MODE_PRESETS:
        cfg = apply_mode_preset(RandomizerConfig(seed=f"PRE_{mp}"), mp)
        res = randomize_game(db, cfg)
        assert _is_legal_starter(res.starter_ac, cfg.en_margin, require_lockon_weapon=cfg.require_lockon_weapon, archetype=cfg.starter_archetype)

    assert "rags_to_raven" in MODE_PRESETS
    r2r_cfg = apply_mode_preset(RandomizerConfig(seed="R2R_VERIFY"), "rags_to_raven")
    assert r2r_cfg.economy_mode == "poverty" and r2r_cfg.poverty_mode is True
    assert r2r_cfg.paint_theme == "random"
    assert r2r_cfg.op_intensify_hidden_only is True
    assert r2r_cfg.shuffle_arena_ranks is True
    assert r2r_cfg.randomize_arena_acs is True
    assert r2r_cfg.randomize_mission_acs is True
    assert r2r_cfg.randomize_arena_paint is False
    assert r2r_cfg.weighted_tiers is True and r2r_cfg.shop_curve == "balanced"
    assert r2r_cfg.respect_shop_quantities is True and r2r_cfg.fast_unlocks is True
    assert r2r_cfg.shuffle_unlock_modes is True and r2r_cfg.require_lockon_weapon is True
    assert r2r_cfg.starter_back_second_copy is True and r2r_cfg.shop_tier_pace == "vanilla"
    assert r2r_cfg.starter_stash_count == 0 and r2r_cfg.randomize_starter_extras is False
    r2r_res = randomize_game(db, r2r_cfg)
    assert all(p_bytes is None for (_hdr, p_bytes, _d) in r2r_res.arena_ac_overrides.values())
    assert all(p_bytes is None for (_hdr, p_bytes, _d) in r2r_res.mission_ac_overrides.values())
    assert not any(p.key == OP_INTENSIFY_KEY for tier in r2r_res.shop_tiers for p in tier)

    cfg = apply_mode_preset(RandomizerConfig(seed="HTML_TRACKER_TEST"), "musical_chairs")
    res = randomize_game(db, cfg)
    html_str = format_html_spoiler(db, res)
    assert "Silent Line: Armored Core" in html_str and "localStorage" in html_str
    assert "ACSLU3-" in html_str

    with tempfile.TemporaryDirectory() as td:
        csv_p, html_p = generate_tournament_pack(db, cfg, count=4, out_dir=td, prefix="CUP", include_spoilers=False)
        assert os.path.isfile(csv_p) and os.path.isfile(html_p)
        csv_lines = open(csv_p, encoding="utf-8").read().strip().splitlines()
        assert len(csv_lines) == 5  # header + 4 seeds
        assert "CUP-01-" in csv_lines[1]

    print("[PASS] Mode Presets (including Rags to Raven), Dark-Mode HTML Tracker, and Tournament Pack generator verified")


def test_ultra_mega_end_to_end_iso_patch(db):
    clean_stat = os.stat(ISO_PATH)
    classic_stat = os.stat(CLASSIC_EXE_PATH) if os.path.isfile(CLASSIC_EXE_PATH) else None

    cfg = RandomizerConfig(
        seed="ULTRA_OMEGA_E2E",
        shop_curve="balanced",
        shop_tier_pace="fast",
        shuffle_unlock_modes=True,
        fast_unlocks=True,
        starter_stash_count=6,
        start_with_opi=True,
        paint_theme="cyberpunk",
        frame_chaos="wild",
        weapon_chaos="wild",
        fcs_chaos="wild",
        weapon_stat_shuffle="full_chaos",
        ballistics_mode="hitscan",
        physics_mode="for_answer_turbo",
        name_tag_mode="stat_grades",
        economy_mode="chaos_prices",
        op_slot_mode="chaos",
        randomize_arena_acs=True,
        randomize_arena_paint=True,
        randomize_mission_acs=True,
        shuffle_arena_ranks=True,
    )
    res = randomize_game(db, cfg)
    assert len(res.arena_ladder_order) == ARENA_LADDER_COUNT

    unlock_pairs = [(s.record_index, p) for s, p in res.unlock_3030_map]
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
    )

    with tempfile.TemporaryDirectory() as td:
        out_iso = os.path.join(td, "ultra_omega.iso")
        out_sz, patched_bytes = copy_and_patch_iso(
            input_iso_path=ISO_PATH,
            output_iso_path=out_iso,
            elf_patches=elf_patches,
            bnd_patches=bnd_patches,
            bnd_sub_patches=bnd_sub_patches,
            volume_label=f"BIGWHITE_{res.seed}",
        )
        assert out_sz == clean_stat.st_size and patched_bytes > 0

        with SilentLineIso(out_iso) as piso:
            # Verify custom PCSX2 ID & PVD Volume ID so PCSX2 distinguishes from vanilla
            assert PATCHED_ELF_NAME in piso.files and EXPECTED_ELF_NAME not in piso.files
            sc = piso.files["SYSTEM.CNF"]
            piso._fp.seek(sc.iso_offset)
            sc_text = piso._fp.read(sc.size).decode("ascii", errors="replace")
            assert f"cdrom0:\\{PATCHED_ELF_NAME};1" in sc_text and EXPECTED_ELF_NAME not in sc_text
            piso._fp.seek(16 * SECTOR_SIZE + 40)
            vol_id = piso._fp.read(32).decode("ascii", errors="replace").strip()
            assert vol_id.startswith("BIGWHITE_")

            # Verify Shop Tier Pace fast (rec 45 -> 4, rec 46 -> 10)
            pb3030 = piso.read_bnd(BND_UNLOCK_ID)
            assert pb3030[45 * 0x40 + 48] == 4
            assert pb3030[46 * 0x40 + 48] == 10

            # Verify Arena Ladder 7000 + 7100..7140 ranks & matching authentic pilot/name/bios
            pb7000 = piso.read_bnd(BND_ARENA_ROSTER_ID)
            for new_idx, orig_idx in enumerate(res.arena_ladder_order):
                expected_slice = db.raw_arena_7000[orig_idx * 0x38: (orig_idx + 1) * 0x38]
                assert pb7000[new_idx * 0x38: (new_idx + 1) * 0x38] == expected_slice
                pb_bio = piso.read_bnd(ARENA_BIO_BND_START + new_idx)
                orig_bio = db.raw_arena_bios[ARENA_BIO_BND_START + orig_idx]
                slot_bio = db.raw_arena_bios[ARENA_BIO_BND_START + new_idx]
                assert struct.unpack_from("<I", pb_bio, 48)[0] == new_idx + 1
                assert pb_bio[:48] == orig_bio[:48]
                assert pb_bio[52:320] == orig_bio[52:320]
                assert pb_bio[320:324] == slot_bio[320:324]
                assert pb_bio[324:] == orig_bio[324:]

            # Verify BND 3009 unlock mails on disk
            pb3009 = piso.read_bnd(BND_MAIL_ID)
            assert len(pb3009) == MAIL_COUNT * MAIL_RECORD_SIZE
            for slot, new_p in res.unlock_3030_map:
                mail_id = pb3030[slot.record_index * 0x40 + 5]
                mo = mail_id * MAIL_RECORD_SIZE
                eff_mode = res.unlock_3030_modes[slot.record_index]
                assert pb3009[mo + 4] == new_p.cat + 1
                assert pb3009[mo + 5] == new_p.pidx
                assert pb3009[mo + 6] == eff_mode
                body_str = pb3009[mo + 0x80: mo + MAIL_RECORD_SIZE].split(b"\x00", 1)[0].decode("ascii")
                disp = res.name_overrides.get(new_p.key, new_p.name)
                assert disp in body_str
                assert ("Garage" if eff_mode == 0 else "Shop") in body_str

        # Full reload EVEN AFTER stat_grades renamed BND 3000 + BND 3026 + OTH + chaos_prices!
        reloaded = load_database_from_iso(out_iso)
        assert len(reloaded.parts_by_key) == 428
        for k, exp in res.effective_parts.items():
            got = reloaded.parts_by_key[k]
            assert got.price == res.price_overrides.get(k, exp.price)
            assert got.fcs_max_lock == exp.fcs_max_lock
            assert got.fcs_lock_speed == exp.fcs_lock_speed
            assert abs(got.fcs_lock_range - exp.fcs_lock_range) < 1e-3
            assert got.ob_thrust == exp.ob_thrust and got.ob_en_drain == exp.ob_en_drain
            assert got.blade_length == exp.blade_length
            assert abs(got.weapon_velocity - exp.weapon_velocity) < 1e-3
            assert abs(got.weapon_range - exp.weapon_range) < 1e-3
            if k in res.name_overrides:
                assert got.name == res.name_overrides[k]

    # Ensure clean ISO and Classic exe are 100% untouched!
    after_clean = os.stat(ISO_PATH)
    assert after_clean.st_size == clean_stat.st_size and after_clean.st_mtime_ns == clean_stat.st_mtime_ns
    if classic_stat is not None:
        after_classic = os.stat(CLASSIC_EXE_PATH)
        assert after_classic.st_size == classic_stat.st_size and after_classic.st_mtime_ns == classic_stat.st_mtime_ns

    print(f"[PASS] ULTRA MEGA E2E ISO + 428-part OTH/NameTag/FCS/OB/Ballistics/ArenaLadder reload verified ({patched_bytes} bytes patched)")


def test_arena_and_mission_ac_shuffling(db):
    res = randomize_game(
        db,
        RandomizerConfig(
            seed="SHUFFLE_AC_TEST",
            randomize_arena_acs=True,
            randomize_mission_acs=True,
        ),
    )
    assert len(res.arena_ladder_order) == ARENA_LADDER_COUNT
    assert sorted(res.arena_ladder_order) == list(range(ARENA_LADDER_COUNT))

    # 12 EX Arena ACs must be a strict bijection of the 12 vanilla EX Arena AC headers
    ex_donors = [donor_bid for _bid, (hdr, _p, donor_bid) in res.arena_ac_overrides.items() if hdr is not None]
    assert len(ex_donors) == 12 and len(set(ex_donors)) == 12
    assert set(res.arena_ac_overrides.keys()) == set(ex_donors)

    # 31 Mission ACs must be a strict bijection of the 31 vanilla Mission AC headers
    m_donors = [donor_bid for _bid, (hdr, _p, donor_bid) in res.mission_ac_overrides.items() if hdr is not None]
    assert len(m_donors) == 31 and set(m_donors) == set(db.mission_ac_bnds)

    unlock_pairs = [(s.record_index, p) for s, p in res.unlock_3030_map]
    _elf, bnd_patches, bnd_sub_patches = build_patches(
        db=db,
        starter_slots=res.starter_ac.slots,
        shop_tiers=res.shop_tiers,
        unlock_3030_map=unlock_pairs,
        hidden_map=res.hidden_map,
        arena_ac_overrides=res.arena_ac_overrides,
        mission_ac_overrides=res.mission_ac_overrides,
        arena_ladder_order=res.arena_ladder_order,
    )
    b7000 = bnd_patches[BND_ARENA_ROSTER_ID]
    for new_idx, orig_idx in enumerate(res.arena_ladder_order):
        assert b7000[new_idx * 0x38: (new_idx + 1) * 0x38] == db.raw_arena_7000[orig_idx * 0x38: (orig_idx + 1) * 0x38]
        pb = bnd_patches[ARENA_BIO_BND_START + new_idx]
        orig_bio = db.raw_arena_bios[ARENA_BIO_BND_START + orig_idx]
        slot_bio = db.raw_arena_bios[ARENA_BIO_BND_START + new_idx]
        assert struct.unpack_from("<I", pb, 48)[0] == new_idx + 1
        assert pb[:48] == orig_bio[:48]
        assert pb[52:320] == orig_bio[52:320]
        assert pb[320:324] == slot_bio[320:324]

    for bid, (donor_hdr, _p, donor_bid) in res.arena_ac_overrides.items():
        assert bnd_sub_patches[bid] == [(0x00, db.raw_opponent_ac_headers[donor_bid])]
    for bid, (donor_hdr, _p, donor_bid) in res.mission_ac_overrides.items():
        assert bnd_sub_patches[bid] == [(0x00, db.raw_opponent_ac_headers[donor_bid])]

    print("[PASS] Shuffled Arena ladder (matched names & bios), 12 EX Arena ACs, and 31 Mission ACs verified")


def test_unlock_mail_messages(db):
    for nt_mode in ("off", "mystery"):
        res = randomize_game(
            db,
            RandomizerConfig(
                seed=f"MAIL_TEST_{nt_mode}",
                shuffle_unlock_modes=True,
                frame_chaos="wild" if nt_mode == "mystery" else "off",
                weapon_chaos="wild" if nt_mode == "mystery" else "off",
                name_tag_mode=nt_mode,
            ),
        )
        unlock_pairs = [(s.record_index, p) for s, p in res.unlock_3030_map]
        _elf, bnd_patches, _sub = build_patches(
            db=db,
            starter_slots=res.starter_ac.slots,
            shop_tiers=res.shop_tiers,
            unlock_3030_map=unlock_pairs,
            hidden_map=res.hidden_map,
            unlock_3030_modes=res.unlock_3030_modes,
            stat_sub_patches=res.stat_sub_patches,
            name_overrides=res.name_overrides,
        )
        b3030 = bnd_patches[BND_UNLOCK_ID]
        b3009 = bnd_patches[BND_MAIL_ID]
        assert len(b3009) == MAIL_COUNT * MAIL_RECORD_SIZE

        for slot, new_p in res.unlock_3030_map:
            off = slot.record_index * 0x40
            mail_id = b3030[off + 5]
            mo = mail_id * MAIL_RECORD_SIZE
            eff_mode = res.unlock_3030_modes[slot.record_index]
            assert b3009[mo + 4] == new_p.cat + 1
            assert b3009[mo + 5] == new_p.pidx
            assert b3009[mo + 6] == eff_mode
            assert b3009[mo + 8] == (2 if new_p.is_single_back else 1)

            body = b3009[mo + 0x80: mo + MAIL_RECORD_SIZE].split(b"\x00", 1)[0].decode("ascii")
            disp = res.name_overrides.get(new_p.key, new_p.name)
            assert disp in body, f"Missing {disp!r} in mail {mail_id}: {body!r}"
            assert ("Garage" if eff_mode == 0 else "Shop") in body
            orig_p = db.parts_by_key[(slot.orig_cat, slot.orig_pidx)]
            if orig_p.key != new_p.key and nt_mode == "off":
                assert orig_p.name not in body, f"Stale vanilla name {orig_p.name} left in mail {mail_id}"

    print("[PASS] Dynamic BND 3009 unlock mail messages (27 slots, Shop/Garage & mystery tags) verified")


def test_combat_weapon_bnd_mirroring(db):
    wpn_with_mirror = [p for p in db.parts_by_key.values() if p.combat_bnd_id >= 0]
    assert len(wpn_with_mirror) == 209, f"Expected 209 combat weapon BND mirrors, got {len(wpn_with_mirror)}"
    kar = next(p for p in db.parts_by_key.values() if p.name == "MWG-KARASAWA")
    mg300 = next(p for p in db.parts_by_key.values() if p.name == "CWG-MG-300")
    assert kar.combat_bnd_id == 46600 + kar.pidx
    assert abs(mg300.weapon_range - 410.0) < 1e-3 and abs(mg300.combat_orig_range - 330.0) < 1e-3
    assert len(db.missions) == 34 and len(db.raw_opponent_ai_blocks) == 84

    # Weapon damage + range change must emit patches to BOTH OTH BND and combat weapon BND
    proj = ModProject(
        randomize_enabled=False,
        difficulty=apply_difficulty_preset("standard"),
        part_edits={
            f"{kar.cat}:{kar.pidx}": {"weapon_damage": 2400, "weapon_range": 725.0},
            f"{mg300.cat}:{mg300.pidx}": {"weapon_range": 510.0},
        },
    )
    cp = compile_project(db, proj)
    assert kar.combat_bnd_id in cp.result.stat_sub_patches
    assert mg300.combat_bnd_id in cp.result.stat_sub_patches
    print(f"[PASS] Combat weapon BND mirroring (209 weapons, 34 missions, 84 AI blocks) verified")


def test_studio_difficulty_project_and_iso_e2e(db):
    clean_stat = os.stat(ISO_PATH)
    kar = next(p for p in db.parts_by_key.values() if p.name == "MWG-KARASAWA")
    custom_paint = bytes([0xAA, 0x22, 0xCC, 0x80] * 20).hex()

    proj = ModProject(
        randomize_enabled=True,
        randomizer=RandomizerConfig(
            seed="STUDIO_E2E",
            mode_preset="discord_gauntlet",
            shop_curve="balanced",
            randomize_arena_acs=True,
            randomize_mission_acs=True,
        ),
        difficulty=apply_difficulty_preset("nightmare"),
        part_edits={
            f"{kar.cat}:{kar.pidx}": {
                "name": "KARASAWA-EX",
                "price": 777777,
                "weapon_damage": 2500,
                "weapon_ammo": 75,
            }
        },
        starter_paint_hex=custom_paint,
        mission_pay_overrides={"1": 125000},
        arena_pilot_overrides={
            "0": {
                "pilot": "Ace Tester",
                "ac_name": "Studio Zero",
                "prize": 999999,
                "bio": "Custom Arena champion bio built inside Silent Line Studio.",
            }
        },
        opponent_ac_overrides={
            "4310": {"op_mask": [0xFFFF, 0x8000], "ai_donor_bnd": 4352}
        },
    )

    with tempfile.TemporaryDirectory() as td:
        proj_path = os.path.join(td, "test.acslproj.json")
        proj.save_json(proj_path)
        loaded_proj = ModProject.load_json(proj_path)
        assert loaded_proj.to_dict() == proj.to_dict()

        cp = compile_project(db, loaded_proj)
        assert cp.mission_pay_overrides[1] == 125000
        assert cp.arena_prize_overrides[0] == 999999
        assert cp.opponent_op_mask_overrides[4310] == (0xFFFF, 0x8000)
        assert cp.opponent_ai_overrides[4310] == db.raw_opponent_ai_blocks[4352]

        out_iso = os.path.join(td, "studio_e2e.iso")
        final_iso, sp_path = build_compiled_iso(ISO_PATH, out_iso, db, cp)
        assert os.path.isfile(final_iso) and os.path.isfile(sp_path)

        with SilentLineIso(final_iso) as piso:
            # Verify BND 2000 Mission 1 payout
            b2000 = piso.read_bnd(2000)
            assert struct.unpack_from("<I", b2000, db.missions[0].rec_off + 40)[0] == 125000

            # Verify BND 7100 Rank 1 prize money, pilot name, and custom bio
            b7100 = piso.read_bnd(7100)
            assert struct.unpack_from("<I", b7100, 320)[0] == 999999
            assert b7100[:24].split(b"\x00", 1)[0] == b"Ace Tester"
            assert b"Custom Arena" in b7100[52:314]

            # Verify Live Combat Weapon BND for MWG-KARASAWA
            cb = piso.read_bnd(kar.combat_bnd_id)
            assert struct.unpack_from("<H", cb, kar.combat_wb_off + 0x1A)[0] == 2500
            assert struct.unpack_from("<H", cb, kar.combat_wb_off + 0x04)[0] == 75

            # Verify Opponent BND 4310 OP-I bitmask & AI block on disk
            b4310 = piso.read_bnd(4310)
            assert struct.unpack_from("<2I", b4310, 0x70) == (0xFFFF, 0x8000)
            assert b4310[0x80:0x1480] == db.raw_opponent_ai_blocks[4352]

        reloaded = load_database_from_iso(final_iso)
        got_kar = reloaded.parts_by_key[kar.key]
        assert got_kar.name == "KARASAWA-EX" and got_kar.price == 777777
        assert got_kar.weapon_damage == 2500 and got_kar.weapon_ammo == 75

    after_clean = os.stat(ISO_PATH)
    assert after_clean.st_size == clean_stat.st_size and after_clean.st_mtime_ns == clean_stat.st_mtime_ns
    print("[PASS] Studio ModProject (.acslproj.json), Nightmare Difficulty, Combat BND, Mission/Arena/AI E2E ISO reload verified")


def test_bigwhite_share_code_roundtrip(db):
    kar = next(p for p in db.parts_by_key.values() if p.name == "MWG-KARASAWA")
    diff = apply_difficulty_preset("veteran")
    diff = type(diff)(
        **{
            **diff.__dict__,
            "preset": "custom",
            "player_ap_mult": 0.75,
            "weapon_damage_mult": 1.35,
            "enemy_ac_opi": "all_opi",
            "enemy_ac_ai": "ace_ai",
        }
    )
    proj = ModProject(
        randomize_enabled=False,
        randomizer=RandomizerConfig(seed="SHARE_TEST", mode_preset="custom", starter_leg_type="reverse"),
        difficulty=diff,
        part_edits={f"{kar.cat}:{kar.pidx}": {"weapon_damage": 2200, "name": "KARASAWA-BW"}},
        mission_pay_overrides={"1": 75000},
        arena_pilot_overrides={"0": {"pilot": "BigWhite", "prize": 500000}},
    )
    code = encode_project_code(proj)
    assert code.startswith("BIGWHITE-") and len(code) < 600
    decoded = decode_project_code(code)
    assert decoded.randomize_enabled is False
    assert decoded.randomizer.seed == "SHARE_TEST"
    assert decoded.randomizer.starter_leg_type == "reverse"
    assert decoded.difficulty.player_ap_mult == 0.75
    assert decoded.difficulty.weapon_damage_mult == 1.35
    assert decoded.difficulty.enemy_ac_opi == "all_opi"
    assert decoded.difficulty.enemy_ac_ai == "ace_ai"
    assert decoded.part_edits == proj.part_edits
    assert decoded.mission_pay_overrides == {"1": 75000}
    assert decoded.arena_pilot_overrides == proj.arena_pilot_overrides

    legacy_cfg = apply_mode_preset(RandomizerConfig(seed="LEG_CHECK"), "for_answer_turbo")
    legacy_code = encode_preset_code(legacy_cfg)
    legacy_proj = decode_project_code(legacy_code)
    assert legacy_proj.randomize_enabled is True
    assert legacy_proj.randomizer == legacy_cfg
    print(f"[PASS] BIGWHITE-... full-project Share Code round-trip ({len(code)} chars) + legacy ACSLU3 fallback verified")


def test_auto_updater_version_download_and_swap():
    from http.server import BaseHTTPRequestHandler, HTTPServer

    assert parse_version("v4.1.0") == (4, 1, 0)
    assert parse_version("4.0.0-studio") == (4, 0, 0)
    assert is_newer_version("v4.1.0", "4.0.0") is True
    assert is_newer_version("v4.0.0", "4.0.0") is False
    assert is_newer_version("v3.9.9", "4.0.0") is False

    valid_pe = b"MZ" + b"\x90" * 510
    bad_pe = b"<html>not an exe</html>"
    state = {"tag": "v9.9.9", "bin": valid_pe}

    class MockGH(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def do_GET(self):
            if self.path == "/releases/latest":
                payload = json.dumps({
                    "tag_name": state["tag"],
                    "html_url": "https://github.com/DJPresentable/BigWhite/releases/latest",
                    "draft": False,
                    "prerelease": False,
                    "assets": [{
                        "name": "BigWhite.exe",
                        "size": len(state["bin"]),
                        "browser_download_url": f"http://127.0.0.1:{srv.server_address[1]}/BigWhite.exe",
                    }],
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            elif self.path == "/BigWhite.exe":
                raw = state["bin"]
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            else:
                self.send_response(404)
                self.end_headers()

    srv = HTTPServer(("127.0.0.1", 0), MockGH)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        info = check_for_update(current_version=__version__, api_url=f"{base}/releases/latest", allow_local_host=True)
        assert info is not None and info.tag_name == "v9.9.9" and info.asset_size == len(valid_pe)

        with tempfile.TemporaryDirectory() as td:
            fake_exe = os.path.join(td, "BigWhite.exe")
            staged = download_update_binary(info, fake_exe, allow_local_host=True)
            assert os.path.isfile(staged) and open(staged, "rb").read() == valid_pe

            # Reject corrupt non-MZ payload and clean up staged file
            state["bin"] = bad_pe
            info_bad = check_for_update(current_version=__version__, api_url=f"{base}/releases/latest", allow_local_host=True)
            assert info_bad is not None
            try:
                download_update_binary(info_bad, fake_exe, allow_local_host=True)
                raise AssertionError("Expected ValueError on non-MZ payload")
            except ValueError:
                assert not os.path.isfile(staged)

        state["tag"] = f"v{__version__}"
        assert check_for_update(current_version=__version__, api_url=f"{base}/releases/latest", allow_local_host=True) is None
    finally:
        srv.shutdown()
        srv.server_close()

    cleaned = build_clean_relaunch_env({
        "SystemRoot": r"C:\Windows",
        "PATH": r"C:\Users\me\AppData\Local\Temp\_MEI12345;C:\Windows\System32",
        "Path": r"C:\Temp\_MEI9999\;C:\Windows",
        "_PYI_PARENT_PROCESS_LEVEL": "1",
        "_PYI_APPLICATION_HOME_DIR": r"C:\Temp\_MEI12345",
        "_PYI_ARCHIVE_FILE": r"C:\Apps\BigWhite.exe",
        "_PYI_SPLASH_IPC": "999",
        "_MEIPASS": r"C:\Temp\_MEI12345",
        "_MEIPASS2": r"C:\Temp\_MEI12345",
        "TCL_LIBRARY": r"C:\Temp\_MEI12345\_tcl_data",
        "TK_LIBRARY": r"C:\Temp\_MEI12345\_tk_data",
    })
    assert cleaned.get("SystemRoot") == r"C:\Windows"
    assert cleaned.get("PATH") == r"C:\Windows\System32"
    assert cleaned.get("Path") == r"C:\Windows"
    for bad_k in (
        "_PYI_PARENT_PROCESS_LEVEL",
        "_PYI_APPLICATION_HOME_DIR",
        "_PYI_ARCHIVE_FILE",
        "_PYI_SPLASH_IPC",
        "_MEIPASS",
        "_MEIPASS2",
        "TCL_LIBRARY",
        "TK_LIBRARY",
    ):
        assert bad_k not in cleaned

    script = build_windows_swap_script(1234, r"C:\Apps\BigWhite(4).exe", r"C:\Apps\BigWhite(4).exe.new", ["--studio"])
    assert "BIGWHITE_SKIP_UPDATE=1" in script and "move /Y" in script and 'start "" /D' in script
    assert ".old.1234" in script and "_PYI_PARENT_PROCESS_LEVEL=" in script
    assert "ping -n 2 127.0.0.1" in script and "ping -n 1" not in script
    assert "if (" not in script and "if not (" not in script

    if sys.platform == "win32":
        import shutil
        import subprocess
        import time

        with tempfile.TemporaryDirectory(prefix="bw_e2e_swap_") as td:
            cur = os.path.join(td, "BigWhite(4).exe")
            stg = f"{cur}.new"
            marker = os.path.join(td, "marker.json")
            shutil.copy2(sys.executable, cur)
            shutil.copy2(sys.executable, stg)

            lock_proc = subprocess.Popen(
                [cur, "-c", "import time; time.sleep(30)"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            saved_env = {
                k: os.environ.get(k)
                for k in (
                    "_PYI_PARENT_PROCESS_LEVEL",
                    "_PYI_APPLICATION_HOME_DIR",
                    "_PYI_ARCHIVE_FILE",
                    "_MEIPASS2",
                    "PATH",
                )
            }
            try:
                time.sleep(0.4)
                py_dir = os.path.dirname(sys.executable)
                cur_path = os.environ.get("PATH", "")
                if py_dir.lower() not in cur_path.lower():
                    os.environ["PATH"] = f"{py_dir};{cur_path}" if cur_path else py_dir
                os.environ["_PYI_PARENT_PROCESS_LEVEL"] = "1"
                os.environ["_PYI_APPLICATION_HOME_DIR"] = r"C:\fake\_MEI999"
                os.environ["_PYI_ARCHIVE_FILE"] = cur
                os.environ["_MEIPASS2"] = r"C:\fake\_MEI999"

                marker_lit = repr(marker)
                marker_script = (
                    "import json, os; "
                    f"open({marker_lit}, 'w', encoding='utf-8').write(json.dumps("
                    "{k: v for k, v in os.environ.items() if k.startswith(('_PYI_', '_MEIPASS', 'BIGWHITE_'))}))"
                )
                launch_windows_swap_and_restart(stg, current_exe=cur, extra_args=["-c", marker_script])

                deadline = time.monotonic() + 15.0
                while time.monotonic() < deadline and not os.path.isfile(marker):
                    time.sleep(0.2)
                assert os.path.isfile(marker), "Locked-EXE swap and relaunch did not run within 15s"
                data = json.loads(open(marker, "r", encoding="utf-8").read())
                assert data.get("BIGWHITE_SKIP_UPDATE") == "1", f"Expected BIGWHITE_SKIP_UPDATE=1, got {data}"
                leaked = [k for k in data if k.startswith(("_PYI_", "_MEIPASS"))]
                assert not leaked, f"PyInstaller env vars leaked to relaunched process: {leaked}"
                assert lock_proc.poll() is None, "Expected swap to succeed while old EXE stayed running"
            finally:
                for k, v in saved_env.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v
                if lock_proc.poll() is None:
                    lock_proc.terminate()
                    try:
                        lock_proc.wait(timeout=5)
                    except Exception:
                        lock_proc.kill()
                time.sleep(0.25)
                cleanup_stale_staged_exe(cur)
                leftovers = [f for f in os.listdir(td) if ".old" in f.lower() or f.lower().endswith(".new")]
                assert not leftovers, f"Stale update files left behind: {leftovers}"

    print("[PASS] Auto-updater version comparison, mock GitHub download + MZ validation, clean env, and locked-EXE swap verified")


def test_experimental_lab_elf_floats_and_e2e(db):
    clean_stat = os.stat(ISO_PATH)
    kar = next(p for p in db.parts_by_key.values() if p.name == "MWG-KARASAWA")
    roz = next(p for p in db.parts_by_key.values() if p.name == "CGP-ROZ")

    # Safety lock: enabled=False MUST emit 0 ELF patches even if sliders are modified!
    locked = ExperimentalConfig(enabled=False, p1_damage_taken_mult=3.0, weapon_break_mode="disabled")
    assert build_experimental_elf_patches(ISO_PATH, locked) == {}

    armed = ExperimentalConfig(
        enabled=True,
        p1_damage_taken_mult=2.0,
        weapon_break_mode="disabled",
        turn_speed_mult=1.5,
        boost_drain_mult=0.0,
        no_overweight_penalty=True,
        sandbox_unlimited_build=True,
        rapid_fire_weapons=True,
        cross_pool_ac_shuffle=True,
        allow_illegal_starter=True,
    )
    proj = ModProject(
        randomize_enabled=False,
        randomizer=RandomizerConfig(seed="EXP_E2E"),
        experimental=armed,
    )
    code = encode_project_code(proj)
    decoded = decode_project_code(code)
    assert decoded.experimental == armed

    cp = compile_project(db, decoded)
    assert cp.starter_is_legal is True
    assert len(cp.experimental_elf_patches) >= 5
    assert cp.result.effective_parts[kar.key].weight == 1
    assert cp.result.effective_parts[roz.key].en_output == 32000
    assert cp.result.effective_parts[kar.key].weapon_reload == max(1, kar.weapon_reload // 4)
    assert len(cp.result.arena_ac_overrides) == 53 and len(cp.result.mission_ac_overrides) == 31

    with tempfile.TemporaryDirectory() as td:
        out_iso = os.path.join(td, "exp_e2e.iso")
        final_iso, _sp = build_compiled_iso(ISO_PATH, out_iso, db, cp)
        with SilentLineIso(final_iso) as piso:
            eb = piso.elf_entry.iso_offset
            def read_elf_f(va: int) -> float:
                piso._fp.seek(eb + (va - ELF_VA_TO_FOFF_DELTA))
                return struct.unpack("<f", piso._fp.read(4))[0]

            assert abs(read_elf_f(VA_P1_DAMAGERATE) - 4.0) < 1e-4
            assert abs(read_elf_f(VA_WEPDST_CONS) - 999999.0) < 1e-1
            assert abs(read_elf_f(VA_BOOST_SUB) - 0.0) < 1e-6
            assert abs(read_elf_f(VA_OW_MOVESPD_MIN) - 1.0) < 1e-4

            # Verify rapid-fire reload cut in Live Combat Weapon BND
            cb = piso.read_bnd(kar.combat_bnd_id)
            got_reload = cb[kar.combat_wb_off + 0x10]
            assert got_reload == max(1, kar.weapon_reload // 4)

    after_clean = os.stat(ISO_PATH)
    assert after_clean.st_size == clean_stat.st_size and after_clean.st_mtime_ns == clean_stat.st_mtime_ns
    print("[PASS] Experimental Lab safety lock, SLUS_206.44 ELF float patching, Combat BND rapid-fire, and Share Code verified")


def test_v430_experimental_ai_physics_clones_and_bonus(db):
    assert len(db.raw_standalone_ai_bnds) == 75
    assert len(db.raw_mission_bonus_bnds) == 53

    # Verify all 5 AI chaos modes mutate opponent + 75 standalone AI blocks while keeping 5,120-byte size
    for ai_mode in AI_CHAOS_MODES:
        if ai_mode == "vanilla":
            continue
        cfg = ExperimentalConfig(enabled=True, ai_chaos_mode=ai_mode)
        opp_out, st_out = mutate_opponent_ai_blocks(db.raw_opponent_ai_blocks, db.raw_standalone_ai_bnds, cfg, "AI_TEST")
        assert len(opp_out) == 84 and len(st_out) == 75
        assert all(len(v) == 5120 for v in opp_out.values())
        assert all(len(v) == 5120 for v in st_out.values())
        assert any(opp_out[k] != db.raw_opponent_ai_blocks[k] for k in opp_out)
        assert any(st_out[k] != db.raw_standalone_ai_bnds[k] for k in st_out)

    # Verify Player Clones mode
    pclone_proj = ModProject(
        randomize_enabled=False,
        randomizer=RandomizerConfig(seed="PCLONE"),
        experimental=ExperimentalConfig(enabled=True, clone_army_mode="player_clones"),
    )
    pclone_cp = compile_project(db, pclone_proj)
    assert len(pclone_cp.result.arena_ac_overrides) == 53 and len(pclone_cp.result.mission_ac_overrides) == 31
    expected_starter_slots = struct.pack("<14H", *pclone_cp.result.starter_ac.slots)
    assert pclone_cp.result.arena_ac_overrides[4350][0][0:28] == expected_starter_slots
    assert pclone_cp.result.mission_ac_overrides[4250][0][0:28] == expected_starter_slots

    # End-to-end v4.3.0 Experimental Lab ISO patch verification
    v43_exp = ExperimentalConfig(
        enabled=True,
        gravity_mult=0.25,
        jump_mult=2.0,
        blade_lunge_mult=2.5,
        oboost_speed_mult=2.0,
        flare_chaos_mult=3.0,
        ai_missile_avoid_mult=2.5,
        no_overweight_penalty=True,
        heaven_or_hell=True,
        ai_chaos_mode="psycho_1f",
        clone_army_mode="champion_clones",
        mission_bonus_mult=2.0,
    )
    proj = ModProject(randomize_enabled=False, randomizer=RandomizerConfig(seed="V430_CHAOS"), experimental=v43_exp)
    decoded = decode_project_code(encode_project_code(proj))
    assert decoded.experimental == v43_exp

    cp = compile_project(db, decoded)
    assert len(cp.standalone_ai_overrides) == 75
    assert len(cp.mission_bonus_overrides) > 0

    with tempfile.TemporaryDirectory() as td:
        out_iso = os.path.join(td, "v430_exp.iso")
        final_iso, _sp = build_compiled_iso(ISO_PATH, out_iso, db, cp)
        with SilentLineIso(final_iso) as piso:
            eb = piso.elf_entry.iso_offset
            def read_elf_f(va: int) -> float:
                piso._fp.seek(eb + (va - ELF_VA_TO_FOFF_DELTA))
                return struct.unpack("<f", piso._fp.read(4))[0]

            assert abs(read_elf_f(VA_GRAVITY) - 0.01) < 1e-5
            assert abs(read_elf_f(VA_JUMPSPD) - 2.30) < 1e-4
            assert abs(read_elf_f(VA_BLADE_SPD0) - 7.50) < 1e-4
            assert abs(read_elf_f(VA_OBOOST_SPD0) - 8.00) < 1e-4
            assert abs(read_elf_f(VA_FLAREHEAT) - 54.0) < 1e-4
            assert abs(read_elf_f(VA_MIS_AVOID) - 375.0) < 1e-3
            assert abs(read_elf_f(VA_OW_GNDBLADE_MIN) - 1.0) < 1e-4
            assert abs(read_elf_f(VA_P1_DAMAGERATE) - 80.0) < 1e-3
            assert abs(read_elf_f(VA_VS_DAMAGERATE) - 80.0) < 1e-3

            # Verify Champion Clones stamped 4350 slots onto mission enemy 4250
            champ_slots = db.raw_opponent_ac_headers[4350][0:28]
            b4250 = piso.read_bnd(4250)
            assert b4250[0:28] == champ_slots

            # Verify standalone AI BND 5500 mutated (cooldown u16 @ +0x0A == 1 in psycho_1f)
            b5500 = piso.read_bnd(5500)
            assert len(b5500) == 5120
            assert struct.unpack_from("<H", b5500, 0x0A)[0] == 1

            # Verify BND 2200 mission bonus/penalty i32 scaling (2.0x) and Shift-JIS string preservation
            orig_2200 = db.raw_mission_bonus_bnds[2200]
            pat_2200 = piso.read_bnd(2200)
            assert len(pat_2200) == 1088
            assert pat_2200[576:] == orig_2200[576:]
            scaled_rows = 0
            for off in range(64, 576, 16):
                ov = struct.unpack_from("<i", orig_2200, off)[0]
                nv = struct.unpack_from("<i", pat_2200, off)[0]
                if ov != 0:
                    assert nv == ov * 2
                    scaled_rows += 1
            assert scaled_rows == 7

    print("[PASS] v4.3.0 Experimental Lab (.rodata gravity/jump/blade, OBoost, Flare, 5 AI Mutators + 75 AI BNDs, Clone Army, Heaven or Hell, BND 2200 bonus scaling) verified")


def test_v440_custom_clone_army_and_ui(db):
    starter_slots = tuple(db.vanilla_starter_slots)
    custom_slots = (
        starter_slots[0], starter_slots[1], starter_slots[2], starter_slots[3],
        starter_slots[4], starter_slots[5], starter_slots[6], starter_slots[7],
        0, 0, starter_slots[10], starter_slots[11], starter_slots[12], starter_slots[13],
    )
    custom_paint = generate_paint_bytes("nineball", random.Random(440))
    custom_paint_hex = custom_paint.hex()

    exp = ExperimentalConfig(
        enabled=True,
        clone_army_mode="custom_clone",
        clone_custom_slots=custom_slots,
        clone_custom_paint_hex=custom_paint_hex,
        clone_custom_opi="full_op",
        clone_custom_ai_donor=4350,
    )
    proj = ModProject(
        randomize_enabled=False,
        randomizer=RandomizerConfig(seed="V440_CUSTOM_CLONE"),
        experimental=exp,
    )
    decoded = decode_project_code(encode_project_code(proj))
    assert decoded.experimental == exp

    cp = compile_project(db, decoded)
    assert len(cp.result.arena_ac_overrides) == 53 and len(cp.result.mission_ac_overrides) == 31
    assert cp.opponent_op_mask_overrides[4250] == (0xFFFF, 0x8000)
    assert cp.opponent_op_mask_overrides[4310] == (0xFFFF, 0x8000)

    with tempfile.TemporaryDirectory() as td:
        out_iso = os.path.join(td, "v440_cclone.iso")
        final_iso, _sp = build_compiled_iso(ISO_PATH, out_iso, db, cp)
        expected_slots_bytes = struct.pack("<14H", *custom_slots)
        expected_opi_bytes = struct.pack("<2I", 0xFFFF, 0x8000)
        expected_ai_bytes = db.raw_opponent_ai_blocks[4350]
        with SilentLineIso(final_iso) as piso:
            for bid in (4250, 4310):
                b = piso.read_bnd(bid)
                assert b[0:28] == expected_slots_bytes
                assert b[0x20:0x70] == custom_paint
                assert b[0x70:0x78] == expected_opi_bytes
                assert b[0x80:0x1480] == expected_ai_bytes

    print("[PASS] v4.4.0 Custom Clone Army (custom 14 slots, paint, OP-I 0xFFFF, AI donor) Share Code & ISO verified")


def test_v450_multi_wave_and_drip_shop_unlocks(db):
    # Verify all 6 shop_tier_paces and all 4 shop_drip_modes preserve strict 428 uniqueness
    for pace in SHOP_TIER_PACES:
        for drip in SHOP_DRIP_MODES:
            cfg = RandomizerConfig(
                seed=f"V45_{pace}_{drip}",
                shop_curve="balanced",
                shop_tier_pace=pace,
                shop_drip_mode=drip,
                starter_back_second_copy=False,
                weighted_tiers=True,
            )
            res = randomize_game(db, cfg)
            assert _is_legal_starter(res.starter_ac, cfg.en_margin)
            all_keys = (
                {p.key for p in res.starter_ac.equipped_parts}
                | {p.key for p in res.starter_stash}
                | {p.key for tier in res.shop_tiers for p in tier}
                | {p.key for _w_i, _w_m, w_p in res.extra_shop_waves for p in w_p}
                | {p.key for _r_i, _d_m, p in res.drip_shop_unlocks}
                | {p.key for _s, p in res.unlock_3030_map}
                | {np.key for _op, np in res.hidden_map}
            )
            assert len(all_keys) == 428, f"Expected 428 unique parts for ({pace}, {drip}), got {len(all_keys)}"

    # End-to-end ISO patch with 6 bulk shop waves + double_drip (38 individual mission unlocks)
    cfg = RandomizerConfig(
        seed="V450_E2E_WAVES",
        shop_curve="balanced",
        shop_tier_pace="waves_6",
        shop_drip_mode="double_drip",
        weighted_tiers=True,
        starter_stash_count=4,
    )
    proj = ModProject(randomizer=cfg)
    decoded = decode_project_code(encode_project_code(proj))
    assert decoded.randomizer.shop_tier_pace == "waves_6"
    assert decoded.randomizer.shop_drip_mode == "double_drip"

    cp = compile_project(db, decoded)
    res = cp.result
    assert len(res.extra_shop_waves) == 3  # Waves 3, 4, 5 (M9, M13, M17)
    assert len(res.drip_shop_unlocks) == 38

    with tempfile.TemporaryDirectory() as td:
        out_iso = os.path.join(td, "v450_waves.iso")
        final_iso, _sp = build_compiled_iso(ISO_PATH, out_iso, db, cp)
        with SilentLineIso(final_iso) as piso:
            elf = piso.read_elf()
            # Verify 5 pointer-table relocated instructions at 0x25A8A4..0x25A904
            w_sll = struct.unpack_from("<I", elf, ORIG_SHOP_TIER_SLL_VA - ELF_VA_TO_FOFF_DELTA)[0]
            w_lui = struct.unpack_from("<I", elf, ORIG_SHOP_TIER_LUI_VA - ELF_VA_TO_FOFF_DELTA)[0]
            w_add = struct.unpack_from("<I", elf, ORIG_SHOP_TIER_ADDIU_VA - ELF_VA_TO_FOFF_DELTA)[0]
            w_lw = struct.unpack_from("<I", elf, ORIG_SHOP_TIER_LW_VA - ELF_VA_TO_FOFF_DELTA)[0]
            w_lbu = struct.unpack_from("<I", elf, ORIG_SHOP_TIER_LBU_VA - ELF_VA_TO_FOFF_DELTA)[0]
            assert w_sll == 0x00042080
            assert w_lui == 0x3C030058 and w_add == 0x24624A80
            assert w_lw == 0x8E730000 and w_lbu == 0x92640000

            # Read back all 6 packed shop tier tables via pointer table at MULTI_SHOP_TIERS_VA
            parsed_shop_keys = set()
            ptrs = struct.unpack_from("<6I", elf, MULTI_SHOP_TIERS_VA - ELF_VA_TO_FOFF_DELTA)
            for t_i in range(6):
                t_items = parse_shop_tier_table(elf, ptrs[t_i])
                expected_cnt = len({p.key for p in (res.shop_tiers[t_i] if t_i < 3 else res.extra_shop_waves[t_i - 3][2])})
                assert len(t_items) == expected_cnt
                parsed_shop_keys.update(t_items)

            # Verify BND 3030 waves (45, 46, 87, 88, 89) and 38 drip records (90..127)
            b3030 = piso.read_bnd(BND_UNLOCK_ID)
            for rec_i, exp_tier, exp_m in ((45, 1, 3), (46, 2, 6), (87, 3, 9), (88, 4, 13), (89, 5, 17)):
                off = rec_i * 0x40
                assert b3030[off] == 0 and b3030[off + 1] == 1
                assert b3030[off + 2] == 15 and b3030[off + 3] == exp_tier
                assert struct.unpack_from("<I", b3030, off + 48)[0] == exp_m

            for idx, (rec_i, exp_m, d_part) in enumerate(res.drip_shop_unlocks):
                assert rec_i == 90 + idx
                off = rec_i * 0x40
                assert b3030[off] == 0 and b3030[off + 1] == 1
                assert b3030[off + 2] == d_part.cat + 1 and b3030[off + 3] == d_part.pidx
                assert b3030[off + 4] == 1 and b3030[off + 5] == rec_i
                assert struct.unpack_from("<I", b3030, off + 48)[0] == exp_m

            # Verify BND 3009 detailed wave mails (45, 46, 87, 88, 89) & drip mails (90, 127)
            b3009 = piso.read_bnd(BND_MAIL_ID)
            for rec_i, w_parts in (
                (45, res.shop_tiers[1]),
                (46, res.shop_tiers[2]),
                (87, res.extra_shop_waves[0][2]),
                (88, res.extra_shop_waves[1][2]),
                (89, res.extra_shop_waves[2][2]),
            ):
                mo = rec_i * MAIL_RECORD_SIZE
                subj = b3009[mo + 0x40: mo + 0x60].split(b"\x00", 1)[0].decode("ascii")
                body = b3009[mo + 0x80: mo + MAIL_RECORD_SIZE].split(b"\x00", 1)[0].decode("ascii")
                assert "New Parts" in subj and "Shop" in body
                for wp in w_parts[:5]:
                    assert wp.name in body, f"Missing {wp.name} in Wave rec {rec_i} mail!"
            for rec_i in (90, 127):
                mo = rec_i * MAIL_RECORD_SIZE
                subj = b3009[mo + 0x40: mo + 0x60].split(b"\x00", 1)[0].decode("ascii")
                body = b3009[mo + 0x80: mo + 0x200].split(b"\x00", 1)[0].decode("ascii")
                assert len(subj) >= 5 and "Shop" in body

        # Vanilla 3-tier ISO must leave 0x25A8E0 untouched (lui v1, 0x004F)
        van_iso = os.path.join(td, "v450_vanilla_3tier.iso")
        van_cp = compile_project(db, ModProject(randomizer=RandomizerConfig(seed="VAN3", shop_tier_pace="fast", shop_drip_mode="every_mission")))
        final_van, _sp2 = build_compiled_iso(ISO_PATH, van_iso, db, van_cp)
        with SilentLineIso(final_van) as piso_v:
            elf_v = piso_v.read_elf()
            assert struct.unpack_from("<I", elf_v, ORIG_SHOP_TIER_LUI_VA - ELF_VA_TO_FOFF_DELTA)[0] == 0x3C03004F
            b3030_v = piso_v.read_bnd(BND_UNLOCK_ID)
            assert struct.unpack_from("<I", b3030_v, 90 * 0x40 + 48)[0] == 1

    print("[PASS] v4.5.0 Multi-Wave Shop Tiers (5/6 waves pointer-table ELF) and Drip-Feed Unlocks (BND 3030/3009) verified")


def test_v470_custom_shop_waves_and_mails(db):
    for every, cnt, drip in ((1, 12, "off"), (2, 15, "off"), (5, 100, "off"), (3, 8, "every_2_missions")):
        res = randomize_game(
            db,
            RandomizerConfig(
                seed=f"V470_{every}_{cnt}_{drip}",
                shop_curve="balanced",
                shop_tier_pace="custom",
                shop_unlock_every=every,
                shop_unlock_count=cnt,
                shop_drip_mode=drip,
                starter_stash_count=3,
            ),
        )
        all_keys = (
            {p.key for p in res.starter_ac.equipped_parts}
            | {p.key for p in res.starter_stash}
            | {p.key for tier in res.shop_tiers for p in tier}
            | {p.key for _wi, _wm, wp in res.extra_shop_waves for p in wp}
            | {p.key for _ri, _dm, p in res.drip_shop_unlocks}
            | {p.key for _s, p in res.unlock_3030_map}
            | {np.key for _op, np in res.hidden_map}
        )
        assert len(all_keys) == 428, f"428 uniqueness failed for ({every}, {cnt}, {drip}): {len(all_keys)}"

    # E2E ISO patch with 15 custom waves (every 2 missions, ~12 parts/wave)
    cfg = RandomizerConfig(
        seed="V470_CUSTOM_E2E",
        shop_curve="balanced",
        shop_tier_pace="custom",
        shop_unlock_every=2,
        shop_unlock_count=12,
        weighted_tiers=True,
    )
    proj = ModProject(randomizer=cfg)
    decoded = decode_project_code(encode_project_code(proj))
    assert decoded.randomizer.shop_tier_pace == "custom"
    assert decoded.randomizer.shop_unlock_every == 2
    assert decoded.randomizer.shop_unlock_count == 12

    cp = compile_project(db, decoded)
    res = cp.result
    total_waves = 2 + len(res.extra_shop_waves)  # Wave 1 + Wave 2 + extra waves
    assert total_waves >= 10, f"Expected >=10 custom waves, got {total_waves}"
    assert res.shop_wave_missions == (2, 4)

    with tempfile.TemporaryDirectory() as td:
        out_iso = os.path.join(td, "v470_custom_waves.iso")
        final_iso, _sp = build_compiled_iso(ISO_PATH, out_iso, db, cp)
        with SilentLineIso(final_iso) as piso:
            elf = piso.read_elf()
            num_tiers = 1 + total_waves  # Tier 0 + all waves
            ptrs = struct.unpack_from(f"<{num_tiers}I", elf, MULTI_SHOP_TIERS_VA - ELF_VA_TO_FOFF_DELTA)
            all_expected = [res.shop_tiers[0], res.shop_tiers[1], res.shop_tiers[2]] + [wp for _, _, wp in res.extra_shop_waves]
            for ti, exp_parts in enumerate(all_expected):
                parsed = parse_shop_tier_table(elf, ptrs[ti])
                assert set(parsed) == {p.key for p in exp_parts}

            b3030 = piso.read_bnd(BND_UNLOCK_ID)
            b3009 = piso.read_bnd(BND_MAIL_ID)
            wave_recs = [
                (45, res.shop_wave_missions[0], res.shop_tiers[1]),
                (46, res.shop_wave_missions[1], res.shop_tiers[2]),
            ] + [(84 + ti, wm, wp) for ti, wm, wp in res.extra_shop_waves]
            for rec_i, exp_m, w_parts in wave_recs:
                off = rec_i * 0x40
                assert struct.unpack_from("<I", b3030, off + 48)[0] == exp_m
                mo = rec_i * MAIL_RECORD_SIZE
                body = b3009[mo + 0x80: mo + MAIL_RECORD_SIZE].split(b"\x00", 1)[0].decode("ascii")
                for wp in w_parts:
                    assert wp.name in body, f"Part {wp.name} missing from BND 3009 slot {rec_i} mail body!"

    huge_res = randomize_game(
        db,
        RandomizerConfig(seed="V470_HUGE", shop_curve="open", shop_tier_pace="custom", shop_unlock_every=10, shop_unlock_count=100),
    )
    if not huge_res.shop_tiers[2]:
        assert huge_res.shop_wave_missions[1] == 0

    print(f"[PASS] v4.7.0 Custom Shop Cadence & Batch Size ({total_waves} waves packed pointer table + detailed BND 3009 unlock mails) verified")


def test_non_ac_enemy_editor(db):
    assert len(db.non_ac_enemies) == 128
    bw = db.non_ac_enemies[BIG_WHITE_ENEMY_IDX]
    assert bw.index == 46 and not bw.protected and bw.ap == 18800
    assert bw.shell_def == 3 and bw.en_def == 3
    assert bw.w0_damage == 300 and bw.w1_damage == 160
    assert bw.total_spawns >= 4 and any("Lawdas Factory" in m for m in bw.missions)
    assert abs(def_damage_pct(7) - 12.5) < 1e-6 and abs(def_damage_pct(-8) - 200.0) < 1e-6

    ibis = db.non_ac_enemies[47]
    bio = db.non_ac_enemies[44]
    sat = db.non_ac_enemies[57]
    assert ibis.ap == 37000 and bio.ap == 38500 and bio.shell_def == 5 and bio.en_def == 5
    assert sat.ap == 680 and sat.shell_def == 7 and sat.en_def == 7
    for prot_idx in (0, 6, 8, 9, 29, 50, 65, 66):
        assert db.non_ac_enemies[prot_idx].protected is True

    # Global scaling + Big White quick-tuner + manual shared-bank weapon & MT edit
    proj = ModProject(
        randomize_enabled=False,
        non_ac_global=NonAcGlobalConfig(
            ap_mult=1.5,
            en_def_shift=-2,
            shell_def_shift=1,
            wpn_dmg_mult=1.25,
            speed_mult=1.1,
            big_white_en_def=7,
            big_white_shell_def=-4,
            big_white_ap_mult=2.0,
        ),
        non_ac_overrides={
            "46": {"w0_damage": 777, "turn_speed": 0.05},
            "31": {"en_def": -6, "w0_damage": 444},  # shares bank 31 with #106
        },
    )
    cp = compile_project(db, proj)
    assert cp.non_ac_edit_count > 0
    bw_eff = cp.effective_non_ac[46]
    assert bw_eff.ap == 37600
    assert bw_eff.en_def == 7 and bw_eff.shell_def == -4
    assert bw_eff.w0_damage == 777 and abs(bw_eff.turn_speed - 0.05) < 1e-4

    # Protected objects must remain completely untouched by global scaling
    assert cp.effective_non_ac[6].ap == 60000 and cp.effective_non_ac[6].en_def == 100
    assert cp.effective_non_ac[8].ap == 60000 and cp.effective_non_ac[29].ap == 1

    # Shared weapon bank sync (#31 & #106 share bank 31)
    assert cp.effective_non_ac[31].en_def == -6
    assert cp.effective_non_ac[31].w0_damage == 444
    assert cp.effective_non_ac[106].w0_damage == 444

    # Verify non-overlapping sorted BND 10 sub-patches and build_patches verification
    prev_end = -1
    for off, old_b, new_b in cp.non_ac_sub_patches:
        assert off >= prev_end, f"Overlapping BND 10 patch at 0x{off:X}"
        assert len(old_b) == len(new_b) > 0 and old_b != new_b
        prev_end = off + len(new_b)

    res = cp.result
    unlock_pairs = [(s.record_index, p) for s, p in res.unlock_3030_map]
    _elf, _bnd, bnd_sub = build_patches(
        db=db,
        starter_slots=res.starter_ac.slots,
        shop_tiers=res.shop_tiers,
        unlock_3030_map=unlock_pairs,
        hidden_map=res.hidden_map,
        non_ac_sub_patches=cp.non_ac_sub_patches,
    )
    assert BND_ENEMY_PARAM_ID in bnd_sub

    # Reconstruct patched BND 10 slice and check exact verified offsets
    sub_map = dict(bnd_sub[BND_ENEMY_PARAM_ID])
    with SilentLineIso(ISO_PATH) as iso:
        b10_buf = bytearray(iso.read_bnd(BND_ENEMY_PARAM_ID))
    for roff, nb in bnd_sub[BND_ENEMY_PARAM_ID]:
        b10_buf[roff: roff + len(nb)] = nb
    bw_base = ENEMY_SUB0_OFF + 46 * 512
    assert struct.unpack_from("<H", b10_buf, bw_base + 4)[0] == 37600
    assert struct.unpack_from("<bb", b10_buf, bw_base + 66) == (-4, 7)
    assert struct.unpack_from("<H", b10_buf, ENEMY_SUB1_OFF + 46 * 256 + 0x1A)[0] == 777
    assert struct.unpack_from("<H", b10_buf, ENEMY_SUB1_OFF + 31 * 256 + 0x1A)[0] == 444

    # Share Code & JSON persistence round-trip
    code = encode_project_code(proj)
    assert code.startswith("BIGWHITE-")
    proj2 = decode_project_code(code)
    assert proj2.non_ac_global.big_white_en_def == 7
    assert proj2.non_ac_global.big_white_ap_mult == 2.0
    assert proj2.non_ac_overrides["46"]["w0_damage"] == 777
    j_copy = ModProject.from_dict(proj.to_dict())
    assert j_copy.non_ac_global == proj.non_ac_global and j_copy.non_ac_overrides == proj.non_ac_overrides

    print("[PASS] Non-AC Enemy Editor (BND 10 sub[0]/sub[1], Big White #46, MTs, shared weapon banks & Share Code) verified")


def test_studio_http_api(db):
    session = StudioSession(initial_iso=ISO_PATH, skip_update_check=True)
    srv = make_studio_server(session, port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        html_page = urllib.request.urlopen(f"{base}/").read().decode("utf-8")
        assert "BIGWHITE" in html_page and "data:image/png;base64," in html_page
        assert "bwTooltip" in html_page and "helpBar" in html_page and "TIP_MAP" in html_page
        assert "tab-exp" in html_page and "Experimental Lab" in html_page
        assert "exp_ai_chaos_mode" in html_page and "exp_heaven_or_hell" in html_page
        assert "btnToggleInlineHelp" in html_page and "btnOpenGuide" in html_page
        assert "optionGuideModal" in html_page and "customCloneCard" in html_page
        assert "show-inline-help" in html_page and "checkUpdatesNow" in html_page
        assert "r_shop_drip_mode" in html_page
        assert "r_shop_unlock_every" in html_page and "r_shop_unlock_count" in html_page
        assert "tab-nonac" in html_page and "nonAcInspectorBody" in html_page and "na_bw_en_def" in html_page

        upd = json.loads(urllib.request.urlopen(f"{base}/api/update-status").read().decode("utf-8"))
        assert upd["current_version"] == __version__ and upd["available"] is False and upd["checking"] is False

        state = json.loads(urllib.request.urlopen(f"{base}/api/state").read().decode("utf-8"))
        assert "rags_to_raven" in state["options"]["mode_presets"]
        assert len(state["options"]["shop_tier_paces"]) == 7 and "custom" in state["options"]["shop_tier_paces"]
        assert len(state["options"]["shop_drip_modes"]) == 4
        assert len(state["options"]["ai_chaos_modes"]) == 6
        assert len(state["options"]["clone_army_modes"]) == 4 and "custom_clone" in state["options"]["clone_army_modes"]
        assert len(state["options"]["clone_custom_opi_modes"]) == 4
        assert len(state["compiled"]["champion_slots"]) == 14 and len(state["compiled"]["champion_paint_hex"]) == 160
        assert len(state["parts"]) == 428 and len(state["missions"]) == 34 and len(state["arena_ladder"]) == 41
        assert len(state["non_ac_enemies"]) == 128
        assert state["non_ac_enemies"][0]["index"] == 46
        assert state["compiled"]["share_code"].startswith("BIGWHITE-")
        assert state["compiled"]["experimental_active"] is False

        def post_json(path: str, payload: dict) -> dict:
            req = urllib.request.Request(
                f"{base}{path}",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            return json.loads(urllib.request.urlopen(req).read().decode("utf-8"))

        st2 = post_json("/api/apply-preset", {"mode_preset": "for_answer_turbo", "difficulty_preset": "veteran"})
        assert st2["project"]["randomizer"]["mode_preset"] == "for_answer_turbo"
        assert st2["project"]["difficulty"]["preset"] == "veteran"

        st_exp = post_json("/api/project", {"patch": {"experimental": {"enabled": True, "p1_damage_taken_mult": 2.0}}})
        assert st_exp["compiled"]["experimental_active"] is True
        st_cc = post_json("/api/project", {"patch": {"experimental": {
            "enabled": True,
            "clone_army_mode": "custom_clone",
            "clone_custom_slots": list(db.vanilla_starter_slots),
            "clone_custom_opi": "full_op",
            "clone_custom_ai_donor": 4350,
        }}})
        assert st_cc["compiled"]["experimental_active"] is True
        assert st_cc["project"]["experimental"]["clone_army_mode"] == "custom_clone"
        st_cp = post_json("/api/apply-preset", {"clone_paint_theme": "nineball"})
        assert len(st_cp["project"]["experimental"]["clone_custom_paint_hex"]) == 160
        st_exp_rst = post_json("/api/reset-edits", {"scope": "experimental"})
        assert st_exp_rst["compiled"]["experimental_active"] is False

        st_na = post_json("/api/project", {"patch": {
            "non_ac_global": {"big_white_en_def": -6, "ap_mult": 1.2},
            "non_ac_overrides": {"46": {"w0_damage": 650}},
        }})
        bw_row = next(e for e in st_na["non_ac_enemies"] if e["index"] == 46)
        assert bw_row["en_def"] == -6 and bw_row["en_dmg_pct"] == 175.0 and bw_row["w0_damage"] == 650
        st_na_clr = post_json("/api/project", {"patch": {"clear_non_ac_enemy": 46}})
        assert "46" not in st_na_clr["project"]["non_ac_overrides"]
        st_na_rst = post_json("/api/reset-edits", {"scope": "non_ac"})
        assert st_na_rst["non_ac_edit_count"] == 0

        st_cw = post_json("/api/project", {"patch": {"randomizer": {
            "shop_tier_pace": "custom", "shop_unlock_every": 3, "shop_unlock_count": 15,
        }}})
        assert st_cw["project"]["randomizer"]["shop_tier_pace"] == "custom"
        assert st_cw["project"]["randomizer"]["shop_unlock_every"] == 3
        assert st_cw["project"]["randomizer"]["shop_unlock_count"] == 15

        st3 = post_json("/api/project", {"patch": {"mission_pay_overrides": {"1": 88000}}})
        assert st3["missions"][0]["eff_pay"] == 88000

        share_c = st3["compiled"]["share_code"]
        assert share_c.startswith("BIGWHITE-")
        post_json("/api/reset-edits", {"scope": "all"})
        st_from_code = post_json("/api/apply-preset", {"share_code": share_c})
        assert st_from_code["missions"][0]["eff_pay"] == 88000
        assert st_from_code["project"]["difficulty"]["preset"] == "veteran"

        st_restored = post_json("/api/restore-project", {"project": st3["project"]})
        assert st_restored["missions"][0]["eff_pay"] == 88000

        with tempfile.TemporaryDirectory() as td:
            pfile = os.path.join(td, "api_test.bwmod")
            assert post_json("/api/save-project", {"path": pfile})["ok"]
            st4 = post_json("/api/load-project", {"path": pfile})
            assert st4["missions"][0]["eff_pay"] == 88000
    finally:
        srv.shutdown()
        srv.server_close()
    print("[PASS] BigWhite Web Studio HTTP API (BIGWHITE- Share Codes, /api/restore-project, .bwmod save/load) verified")


if __name__ == "__main__":
    database = test_database_and_oth_extraction()
    test_preset_codes()
    test_shop_curves_and_stash(database)
    test_archetypes_manufacturers_and_legs(database)
    test_chaos_economies_and_paints(database)
    test_plando_arena_hunter_and_race(database)
    test_curated_challenge_seed(database)
    test_mega_end_to_end_iso_patch(database)
    test_ultra_fcs_ballistics_physics_wpnshuffle_nametags(database)
    test_ultra_presets_packs_and_html_spoiler(database)
    test_arena_and_mission_ac_shuffling(database)
    test_unlock_mail_messages(database)
    test_ultra_mega_end_to_end_iso_patch(database)
    test_combat_weapon_bnd_mirroring(database)
    test_studio_difficulty_project_and_iso_e2e(database)
    test_bigwhite_share_code_roundtrip(database)
    test_auto_updater_version_download_and_swap()
    test_experimental_lab_elf_floats_and_e2e(database)
    test_v430_experimental_ai_physics_clones_and_bonus(database)
    test_v440_custom_clone_army_and_ui(database)
    test_v450_multi_wave_and_drip_shop_unlocks(database)
    test_v470_custom_shop_waves_and_mails(database)
    test_non_ac_enemy_editor(database)
    test_studio_http_api(database)
    print("\nALL BIGWHITE TESTS PASSED!")
