"""MIPS EE instruction encoder, hidden-part & stash hooks, and binary patch builder."""

from __future__ import annotations

import struct
from typing import Dict, List, Optional, Tuple

from .arena_text import ARENA_BIO_TEXT_OFFSET, ARENA_BIO_TEXT_SIZE, format_arena_bio_text
from .iso_bnd import ELF_VA_TO_FOFF_DELTA, SilentLineIso
from .parts_db import (
    AI_BLOCK_OFF,
    AI_BLOCK_SIZE,
    ARENA_BIO_BND_START,
    ARENA_LADDER_COUNT,
    BND_ARENA_ROSTER_ID,
    BND_CATALOG_3026_ID,
    BND_CATALOG_ID,
    BND_MAIL_ID,
    BND_MISSION_INFO_ID,
    BND_STARTER_ALT_ID,
    BND_STARTER_ID,
    BND_UNLOCK_ID,
    CAT_NAMES,
    MAIL_COUNT,
    MAIL_RECORD_SIZE,
    MISSION_PAY_OFF,
    MISSION_REC_SIZE,
    SHOP_TIER_BUF_SIZE,
    SHOP_TIER_PACES,
    GamePartsDatabase,
    Part,
    SHOP_TIER_VAS,
    encode_packed_shop_tier_table,
    encode_shop_tier_table,
)


# Dead JP HDD installer printf string area in .rodata (2192 bytes unused: 0x00584810..0x005850A0)
REMAP_TABLE_VA = 0x00584810
REMAP_TABLE_MAX_BYTES = 480
STASH_TABLE_VA = 0x00584A00
STASH_TABLE_MAX_BYTES = 64
MULTI_SHOP_TIERS_VA = 0x00584A80
MULTI_SHOP_TIERS_MAX_BYTES = 0x005850A0 - MULTI_SHOP_TIERS_VA
MULTI_SHOP_TIERS_MAX = 40
ORIG_SHOP_TIER_SLL_VA = 0x0025A8A4
ORIG_SHOP_TIER_LUI_VA = 0x0025A8E0
ORIG_SHOP_TIER_ADDIU_VA = 0x0025A8E8
ORIG_SHOP_TIER_LW_VA = 0x0025A900
ORIG_SHOP_TIER_LBU_VA = 0x0025A904

# Dead JP HDD installer code cave StartInstlCpyStepCopyParts (952 bytes unused: 0x0019F0C8..0x0019F480)
CODE_CAVE_VA = 0x0019F0C8
HOOK_VM_PICKUP_VA = CODE_CAVE_VA                 # 0x0019F0C8
HOOK_REGISTER_REWARD_VA = CODE_CAVE_VA + 0x98    # 0x0019F160
HOOK_STARTER_STASH_VA = CODE_CAVE_VA + 0x108     # 0x0019F1D0

ORIG_VM_PICKUP_SITE_VA = 0x002AEF40
ORIG_VM_PICKUP_RETURN_VA = 0x002AEF84

ORIG_REG_REWARD_SITE_VA = 0x001861B0
ORIG_REG_REWARD_RETURN_VA = 0x001861B8

ORIG_STARTER_INIT_RET_VA = 0x0025A898
OWNED_PARTS_VA = 0x004D1E50
OWNED_PARTS_BACKUP_DELTA = 0x2220

# Fast Unlocks verified byte offsets & vanilla values inside ID=3030
_FAST_UNLOCK_ARENA_WINS: Dict[int, Tuple[int, int, int]] = {
    # rec_index: (rel_off, vanilla_val, fast_val)
    32: (32, 2, 1),
    33: (32, 6, 3),
    34: (32, 13, 6),
    35: (32, 20, 10),
}
_FAST_UNLOCK_CORP_MISSIONS: Dict[int, Tuple[int, int, int]] = {
    47: (36, 13, 5),
    48: (40, 10, 4),
    49: (44, 7, 3),
}
_SHOP_TIER_PACE_THRESHOLDS: Dict[str, Dict[int, Tuple[int, int, int]]] = {
    "vanilla": {45: (48, 10, 10), 46: (48, 23, 23)},
    "fast": {45: (48, 10, 4), 46: (48, 23, 10)},
    "instant": {45: (48, 10, 1), 46: (48, 23, 2)},
    "waves_5": {45: (48, 10, 4), 46: (48, 23, 8)},
    "waves_6": {45: (48, 10, 3), 46: (48, 23, 6)},
    "waves_6_fast": {45: (48, 10, 2), 46: (48, 23, 4)},
    "custom": {45: (48, 10, 2), 46: (48, 23, 4)},
}

# Register indices
ZERO = 0
V0, V1 = 2, 3
A0, A1, A2, A3 = 4, 5, 6, 7
T0, T1, T2, T3, T4, T5, T6 = 8, 9, 10, 11, 12, 13, 14
S0, S1, S3 = 16, 17, 19
GP = 28
RA = 31


def _nop() -> int:
    return 0


def _r_type(rs: int, rt: int, rd: int, sa: int, fn: int) -> int:
    return ((rs & 0x1F) << 21) | ((rt & 0x1F) << 16) | ((rd & 0x1F) << 11) | ((sa & 0x1F) << 6) | (fn & 0x3F)


def _i_type(op: int, rs: int, rt: int, imm: int) -> int:
    return ((op & 0x3F) << 26) | ((rs & 0x1F) << 21) | ((rt & 0x1F) << 16) | (imm & 0xFFFF)


def _j(target_va: int) -> int:
    return (2 << 26) | ((target_va >> 2) & 0x03FFFFFF)


def _jr(rs: int) -> int:
    return _r_type(rs, 0, 0, 0, 0x08)


def _lui(rt: int, imm: int) -> int:
    return _i_type(15, 0, rt, imm)


def _ori(rt: int, rs: int, imm: int) -> int:
    return _i_type(13, rs, rt, imm)


def _andi(rt: int, rs: int, imm: int) -> int:
    return _i_type(12, rs, rt, imm)


def _addiu(rt: int, rs: int, imm: int) -> int:
    return _i_type(9, rs, rt, imm)


def _sltiu(rt: int, rs: int, imm: int) -> int:
    return _i_type(11, rs, rt, imm)


def _sltu(rd: int, rs: int, rt: int) -> int:
    return _r_type(rs, rt, rd, 0, 0x2B)


def _addu(rd: int, rs: int, rt: int) -> int:
    return _r_type(rs, rt, rd, 0, 0x21)


def _daddu(rd: int, rs: int, rt: int) -> int:
    return _r_type(rs, rt, rd, 0, 0x2D)


def _sll(rd: int, rt: int, sa: int) -> int:
    return _r_type(0, rt, rd, sa, 0x00)


def _srl(rd: int, rt: int, sa: int) -> int:
    return _r_type(0, rt, rd, sa, 0x02)


def _mult(rs: int, rt: int) -> int:
    return _r_type(rs, rt, 0, 0, 0x18)


def _mflo(rd: int) -> int:
    return _r_type(0, 0, rd, 0, 0x12)


def _lbu(rt: int, offset: int, rs: int) -> int:
    return _i_type(36, rs, rt, offset)


def _lw(rt: int, offset: int, rs: int) -> int:
    return _i_type(35, rs, rt, offset)


def _sb(rt: int, offset: int, rs: int) -> int:
    return _i_type(40, rs, rt, offset)


def _beq(rs: int, rt: int, pc_va: int, target_va: int) -> int:
    delta = (target_va - (pc_va + 4)) // 4
    if not (-0x8000 <= delta <= 0x7FFF):
        raise ValueError(f"Branch out of range: 0x{pc_va:X} -> 0x{target_va:X}")
    return _i_type(4, rs, rt, delta)


def _bne(rs: int, rt: int, pc_va: int, target_va: int) -> int:
    delta = (target_va - (pc_va + 4)) // 4
    if not (-0x8000 <= delta <= 0x7FFF):
        raise ValueError(f"Branch out of range: 0x{pc_va:X} -> 0x{target_va:X}")
    return _i_type(5, rs, rt, delta)


class MipsAsm:
    """Tiny relocatable MIPS assembler with label support."""

    def __init__(self, base_va: int):
        self.base_va = base_va
        self.ops: List[Tuple[str, object]] = []
        self.labels: Dict[str, int] = {}

    @property
    def cur_va(self) -> int:
        return self.base_va + len(self.ops) * 4

    def label(self, name: str) -> None:
        self.labels[name] = self.cur_va

    def emit(self, word: int) -> None:
        self.ops.append(("word", word))

    def beq(self, rs: int, rt: int, lbl: str) -> None:
        self.ops.append(("beq", (rs, rt, lbl)))

    def bne(self, rs: int, rt: int, lbl: str) -> None:
        self.ops.append(("bne", (rs, rt, lbl)))

    def b(self, lbl: str) -> None:
        self.beq(ZERO, ZERO, lbl)

    def assemble(self) -> bytes:
        words: List[int] = []
        for idx, (kind, payload) in enumerate(self.ops):
            pc = self.base_va + idx * 4
            if kind == "word":
                words.append(int(payload))
            elif kind == "beq":
                rs, rt, lbl = payload
                words.append(_beq(rs, rt, pc, self.labels[lbl]))
            elif kind == "bne":
                rs, rt, lbl = payload
                words.append(_bne(rs, rt, pc, self.labels[lbl]))
            else:
                raise ValueError(kind)
        return struct.pack(f"<{len(words)}I", *words)


def build_remap_table(hidden_map: List[Tuple[Part, Part]]) -> bytes:
    """Encode 4-byte records: [orig_cat, orig_pidx, new_cat | (0x80 if single_slot_back else 0), new_pidx]."""
    out = bytearray()
    for orig_part, new_part in hidden_map:
        cat_byte = new_part.cat | (0x80 if new_part.is_single_back else 0)
        out.extend(bytes((orig_part.cat, orig_part.pidx, cat_byte, new_part.pidx)))
    out.extend(b"\xFF\xFF\xFF\xFF")
    if len(out) > REMAP_TABLE_MAX_BYTES:
        raise ValueError(f"Remap table too large: {len(out)} > {REMAP_TABLE_MAX_BYTES}")
    return bytes(out)


def build_stash_table(stash_parts: List[Part]) -> bytes:
    """Encode 4-byte stash records: [cat, pidx, count, 0] terminated by 0xFFFFFFFF."""
    out = bytearray()
    for p in stash_parts:
        cnt = 2 if p.is_single_back else 1
        out.extend(bytes((p.cat, p.pidx, cnt, 0)))
    out.extend(b"\xFF\xFF\xFF\xFF")
    if len(out) > STASH_TABLE_MAX_BYTES:
        raise ValueError(f"Stash table too large: {len(out)} > {STASH_TABLE_MAX_BYTES}")
    return bytes(out)


def build_hook_vm_pickup() -> bytes:
    """Assemble hook_vm_pickup at 0x0019F0C8 (replaces 0x002AEF40..0x002AEF80)."""
    a = MipsAsm(HOOK_VM_PICKUP_VA)
    a.emit(_lw(A1, 8, S0))
    a.emit(_lw(A2, 16, S0))
    a.emit(_lw(A0, 24, S0))
    a.emit(_sltiu(A0, A0, 1))
    a.emit(_addiu(A3, ZERO, 1))
    a.emit(_addiu(T0, ZERO, 10))
    a.bne(A1, T0, "scan_init")
    a.emit(_nop())
    a.emit(_sltiu(T0, A2, 34))
    a.beq(T0, ZERO, "scan_init")
    a.emit(_nop())
    a.emit(_addiu(A3, ZERO, 2))

    a.label("scan_init")
    a.emit(_lui(T0, (REMAP_TABLE_VA >> 16) & 0xFFFF))
    a.emit(_ori(T0, T0, REMAP_TABLE_VA & 0xFFFF))
    a.emit(_addiu(T4, ZERO, 0x00FF))

    a.label("loop")
    a.emit(_lbu(T1, 0, T0))
    a.beq(T1, T4, "done")
    a.emit(_nop())
    a.bne(T1, A1, "next")
    a.emit(_lbu(T2, 1, T0))
    a.bne(T2, A2, "next")
    a.emit(_nop())
    a.emit(_lbu(T3, 2, T0))
    a.emit(_andi(A1, T3, 0x007F))
    a.emit(_lbu(A2, 3, T0))
    a.emit(_srl(A3, T3, 7))
    a.b("done")
    a.emit(_addiu(A3, A3, 1))

    a.label("next")
    a.b("loop")
    a.emit(_addiu(T0, T0, 4))

    a.label("done")
    a.emit(_addiu(T4, ZERO, 1000))
    a.emit(_mult(A1, T4))
    a.emit(_mflo(S1))
    a.emit(_addu(S1, S1, A2))
    a.emit(_daddu(A2, S1, ZERO))
    a.emit(_j(ORIG_VM_PICKUP_RETURN_VA))
    a.emit(_nop())
    return a.assemble()


def build_hook_register_reward() -> bytes:
    """Assemble hook_register_reward at 0x0019F160 (preserves a3, t0, t1, t2, gp, sp, ra)."""
    a = MipsAsm(HOOK_REGISTER_REWARD_VA)
    a.emit(_lui(T3, (REMAP_TABLE_VA >> 16) & 0xFFFF))
    a.emit(_ori(T3, T3, REMAP_TABLE_VA & 0xFFFF))
    a.emit(_addiu(V0, ZERO, 0x00FF))

    a.label("loop")
    a.emit(_lbu(T4, 0, T3))
    a.beq(T4, V0, "done")
    a.emit(_nop())
    a.bne(T4, A0, "next")
    a.emit(_lbu(T5, 1, T3))
    a.bne(T5, A1, "next")
    a.emit(_nop())
    a.emit(_lbu(T6, 2, T3))
    a.emit(_andi(A0, T6, 0x007F))
    a.emit(_lbu(A1, 3, T3))
    a.emit(_srl(A2, T6, 7))
    a.b("done")
    a.emit(_addiu(A2, A2, 1))

    a.label("next")
    a.b("loop")
    a.emit(_addiu(T3, T3, 4))

    a.label("done")
    a.emit(_lw(V1, -12744, GP))
    a.emit(_sltu(A3, ZERO, A3))
    a.emit(_j(ORIG_REG_REWARD_RETURN_VA))
    a.emit(_nop())
    return a.assemble()


def build_hook_starter_stash() -> bytes:
    """Assemble hook_starter_stash at 0x0019F1D0 (grants starting garage stash at New Game)."""
    a = MipsAsm(HOOK_STARTER_STASH_VA)
    a.emit(_lui(T0, (STASH_TABLE_VA >> 16) & 0xFFFF))
    a.emit(_ori(T0, T0, STASH_TABLE_VA & 0xFFFF))
    a.emit(_lui(T1, (OWNED_PARTS_VA >> 16) & 0xFFFF))
    a.emit(_ori(T1, T1, OWNED_PARTS_VA & 0xFFFF))
    a.emit(_addiu(T6, ZERO, 0x00FF))

    a.label("loop")
    a.emit(_lbu(T2, 0, T0))             # t2 = cat
    a.beq(T2, T6, "done")
    a.emit(_lbu(T3, 1, T0))             # delay slot: t3 = pidx
    a.emit(_lbu(T4, 2, T0))             # t4 = count
    a.emit(_sll(T2, T2, 8))             # cat * 256
    a.emit(_addu(T5, T2, T3))           # cat*256 + pidx
    a.emit(_addu(T5, T5, T1))           # &owned[cat][pidx]
    a.emit(_sb(T4, 0, T5))              # owned[cat][pidx] = count
    a.emit(_sb(T4, OWNED_PARTS_BACKUP_DELTA, T5))  # backup array at +0x2220
    a.b("loop")
    a.emit(_addiu(T0, T0, 4))           # delay slot

    a.label("done")
    a.emit(_jr(RA))
    a.emit(_nop())
    return a.assemble()


_UNLOCK_MAIL_INTROS: Dict[int, str] = {
    31: "Congratulations on your victory, you are now the<BR>Arena's top ranked pilot.",
    32: "Congratulations on your Arena progress, Raven.<BR>We have prepared recognition for your climb.",
    33: "Congratulations on advancing in the Arena, Raven.<BR>Your performance has earned a new reward.",
    34: "Congratulations on rising through the Arena ranks,<BR>Raven. A new reward has been prepared for you.",
    35: "Congratulations on your Arena victories, Raven.<BR>Please accept this reward for your progress.",
    36: "Congratulations on your first Arena victory, Raven.<BR>The Arena always welcomes promising new pilots.",
    38: "Congratulations on conquering the entire Arena,<BR>Raven. A reward has been prepared in recognition.",
    39: "Congratulations on dominating the Extra Arena,<BR>Raven. We have prepared a reward for your triumph.",
    40: "You fought well, Raven. I did not think you<BR>possessed such skill. Accept this token of respect.",
    47: "Mirage is pleased to inform you of a new addition<BR>to our corporate part line-up for your service.",
    48: "Crest is pleased to inform you of a new addition<BR>to our part line-up for those who serve our cause.",
    49: "In recognition of your work for our corporation,<BR>Kisaragi announces a new addition to our line-up.",
    51: "Congratulations on your new Raven rank. Improving<BR>your rank reflects well on Global Cortex.",
    52: "Congratulations on your new Raven rank. Your<BR>performance reflects well on our operation.",
    53: "Congratulations on your new Raven rank. Your<BR>battlefield results have earned recognition.",
    54: "Congratulations on attaining a high Raven rank.<BR>Your continued excellence is being rewarded.",
    55: "Congratulations on attaining an S ranking, Raven.<BR>Your elite performance deserves full recognition.",
    56: "There seems to be no end to what you can<BR>accomplish, Raven. Accept this mission reward.",
    57: "Your mission rankings are impeccable, Raven.<BR>No one before you has displayed such skill.",
    59: "Outstanding work, Raven. A pilot of your caliber<BR>deserves the very best equipment available.",
}


def _wrap_mail_line(line: str, max_len: int = 46) -> List[str]:
    if len(line) <= max_len:
        return [line]
    words = line.split()
    out: List[str] = []
    cur = ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= max_len:
            cur = f"{cur} {w}"
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out


def _build_unlock_mail_body(
    rec_idx: int,
    part: Part,
    display_name: str,
    eff_mode: int,
) -> bytes:
    intro = _UNLOCK_MAIL_INTROS.get(
        rec_idx,
        "Part access requirements met. A new prototype<BR>unit has been authorized for your AC.",
    )
    clean_name = display_name.encode("ascii", errors="replace").decode("ascii").strip()
    if eff_mode == 0:
        qty = " (x2)" if part.is_single_back else ""
        detail_lines = [
            f"Reward: {clean_name} [{part.cat_name}]{qty}",
            "has been added to your Garage.",
        ]
    else:
        detail_lines = [
            f"Unlocked: {clean_name} [{part.cat_name}]",
            "is now available in the Shop.",
        ]
    wrapped: List[str] = []
    for dl in detail_lines:
        wrapped.extend(_wrap_mail_line(dl))
    body_str = f"{intro}<BR><BR>" + "<BR>".join(wrapped)
    raw = body_str.encode("ascii", errors="replace")
    max_body = MAIL_RECORD_SIZE - 0x80
    if len(raw) >= max_body:
        raw = raw[: max_body - 1]
    return raw + b"\x00" * (max_body - len(raw))


def _build_custom_mail_record(
    template_rec: bytes,
    cat_byte: int,
    pidx_byte: int,
    qty_byte: int,
    mission_num: int,
    subject: str,
    body_lines: List[str],
) -> bytes:
    """Populate a BND 3009 mail record cloned from a shop-unlock template (slot 45)."""
    rec = bytearray(template_rec)
    rec[0:16] = b"\x00" * 16
    rec[0] = 2
    rec[3] = 1
    rec[4] = cat_byte
    rec[5] = pidx_byte
    rec[6] = 1
    rec[8] = qty_byte
    struct.pack_into("<I", rec, 0x30, mission_num)

    subj_b = subject.encode("ascii", errors="replace")[:31]
    rec[0x40:0x60] = subj_b + b"\x00" * (32 - len(subj_b))
    sender_b = b"Global Cortex"
    rec[0x60:0x80] = sender_b + b"\x00" * (32 - len(sender_b))

    wrapped: List[str] = []
    for ln in body_lines:
        wrapped.extend(_wrap_mail_line(ln))
    body_b = "<BR>".join(wrapped).encode("ascii", errors="replace")
    max_body = MAIL_RECORD_SIZE - 0x80
    if len(body_b) >= max_body:
        body_b = body_b[: max_body - 1]
    rec[0x80:MAIL_RECORD_SIZE] = body_b + b"\x00" * (max_body - len(body_b))
    return bytes(rec)


def _build_shop_wave_mail_lines(
    wave_num: int,
    mission_num: int,
    wave_parts: List[Part],
    disp_names: Dict[Tuple[int, int], str],
) -> List[str]:
    """Format a shop-wave mail listing every unlocked part cleanly within 3,200 bytes."""
    sorted_parts = sorted(
        wave_parts,
        key=lambda p: (p.cat, disp_names.get(p.key, p.name), p.pidx),
    )
    max_body = MAIL_RECORD_SIZE - 0x80 - 64

    def _clean(p: Part) -> str:
        return disp_names.get(p.key, p.name).encode("ascii", errors="replace").decode("ascii").strip()

    header = (
        f"Following Mission {mission_num}, {len(sorted_parts)} parts unlocked "
        f"(Wave {wave_num}) in the AC Shop:"
    )
    bullet_lines = [header, ""] + [f"- {_clean(p)} [{p.cat_name}]" for p in sorted_parts]
    wrapped_bullets: List[str] = []
    for ln in bullet_lines:
        wrapped_bullets.extend(_wrap_mail_line(ln) if ln else [""])
    if len("<BR>".join(wrapped_bullets)) <= max_body:
        return bullet_lines

    by_cat: Dict[int, List[str]] = {}
    for p in sorted_parts:
        by_cat.setdefault(p.cat, []).append(_clean(p))
    cat_lines = [header, ""]
    for c in sorted(by_cat.keys()):
        cat_lines.append(f"{CAT_NAMES[c]}: {', '.join(by_cat[c])}")
    wrapped_cat: List[str] = []
    for ln in cat_lines:
        wrapped_cat.extend(_wrap_mail_line(ln) if ln else [""])
    if len("<BR>".join(wrapped_cat)) <= max_body:
        return cat_lines

    return [
        f"Mission {mission_num}: {len(sorted_parts)} Shop parts unlocked (Wave {wave_num}):",
        ", ".join(_clean(p) for p in sorted_parts),
    ]


def build_patches(
    db: GamePartsDatabase,
    starter_slots: List[int],
    shop_tiers: Tuple[List[Part], List[Part], List[Part]],
    unlock_3030_map: List[Tuple[int, Part]],
    hidden_map: List[Tuple[Part, Part]],
    price_overrides: Dict[Tuple[int, int], int] | None = None,
    starter_stash: List[Part] | None = None,
    starter_paint: Optional[bytes] = None,
    unlock_3030_modes: Dict[int, int] | None = None,
    fast_unlocks: bool = False,
    stat_sub_patches: Dict[int, List[Tuple[int, bytes, bytes]]] | None = None,
    arena_ac_overrides: Dict[int, Tuple[Optional[bytes], Optional[bytes], int]] | None = None,
    mission_ac_overrides: Dict[int, Tuple[Optional[bytes], Optional[bytes], int]] | None = None,
    shop_tier_pace: str = "vanilla",
    arena_ladder_order: List[int] | None = None,
    arena_bio_overrides: Dict[int, Tuple[str, str]] | None = None,
    name_overrides: Dict[Tuple[int, int], str] | None = None,
    mission_pay_overrides: Dict[int, int] | None = None,
    arena_prize_overrides: Dict[int, int] | None = None,
    arena_pilot_name_overrides: Dict[int, str] | None = None,
    opponent_op_mask_overrides: Dict[int, Tuple[int, int]] | None = None,
    opponent_ai_overrides: Dict[int, bytes] | None = None,
    extra_elf_patches: Dict[int, bytes] | None = None,
    extra_bnd_patches: Dict[int, bytes] | None = None,
    extra_shop_waves: List[Tuple[int, int, List[Part]]] | None = None,
    drip_shop_unlocks: List[Tuple[int, int, Part]] | None = None,
    shop_wave_missions: Tuple[int, int] | None = None,
    non_ac_sub_patches: List[Tuple[int, bytes, bytes]] | None = None,
) -> Tuple[Dict[int, bytes], Dict[int, bytes], Dict[int, List[Tuple[int, bytes]]]]:
    """Construct verified ELF, full BND, and in-place BND sub-patches for Ultra Edition."""
    pace = (shop_tier_pace or "vanilla").strip().lower()
    if pace not in SHOP_TIER_PACES:
        raise ValueError(f"Unknown shop_tier_pace: {shop_tier_pace!r}")
    hook1 = build_hook_vm_pickup()
    hook2 = build_hook_register_reward()
    hook3 = build_hook_starter_stash()
    if HOOK_VM_PICKUP_VA + len(hook1) > HOOK_REGISTER_REWARD_VA:
        raise ValueError("hook_vm_pickup overlaps hook_register_reward!")
    if HOOK_REGISTER_REWARD_VA + len(hook2) > HOOK_STARTER_STASH_VA:
        raise ValueError("hook_register_reward overlaps hook_starter_stash!")
    if HOOK_STARTER_STASH_VA + len(hook3) > 0x0019F480:
        raise ValueError("hook_starter_stash overflows dead code cave!")

    remap_bytes = build_remap_table(hidden_map)

    # ELF patches keyed by ELF file offset
    elf_patches: Dict[int, bytes] = {}
    if extra_shop_waves:
        all_tiers: List[List[Part]] = [shop_tiers[0], shop_tiers[1], shop_tiers[2]]
        for idx, (tier_idx, _m_num, wave_parts) in enumerate(extra_shop_waves):
            expected_ti = 3 + idx
            if tier_idx != expected_ti or not (3 <= tier_idx < MULTI_SHOP_TIERS_MAX):
                raise ValueError(f"Invalid extra shop wave tier_idx {tier_idx} (expected {expected_ti})")
            all_tiers.append(wave_parts)

        num_tiers = len(all_tiers)
        ptr_table_size = num_tiers * 4
        packed_blobs = [encode_packed_shop_tier_table([p.key for p in tparts]) for tparts in all_tiers]
        blob = bytearray(ptr_table_size)
        cur_va = MULTI_SHOP_TIERS_VA + ptr_table_size
        for ti, pblob in enumerate(packed_blobs):
            struct.pack_into("<I", blob, ti * 4, cur_va)
            blob.extend(pblob)
            cur_va += len(pblob)
        if len(blob) > MULTI_SHOP_TIERS_MAX_BYTES:
            raise ValueError(
                f"Multi-wave shop tier table overflow: {len(blob)} > {MULTI_SHOP_TIERS_MAX_BYTES} bytes"
            )

        elf_patches[ORIG_SHOP_TIER_SLL_VA - ELF_VA_TO_FOFF_DELTA] = struct.pack(
            "<I", _r_type(0, A0, A0, 2, 0x00)
        )
        elf_patches[ORIG_SHOP_TIER_LUI_VA - ELF_VA_TO_FOFF_DELTA] = struct.pack(
            "<I", _lui(V1, (MULTI_SHOP_TIERS_VA >> 16) & 0xFFFF)
        )
        elf_patches[ORIG_SHOP_TIER_ADDIU_VA - ELF_VA_TO_FOFF_DELTA] = struct.pack(
            "<I", _addiu(V0, V1, MULTI_SHOP_TIERS_VA & 0xFFFF)
        )
        elf_patches[ORIG_SHOP_TIER_LW_VA - ELF_VA_TO_FOFF_DELTA] = struct.pack(
            "<I", _i_type(0x23, S3, S3, 0)
        )
        elf_patches[ORIG_SHOP_TIER_LBU_VA - ELF_VA_TO_FOFF_DELTA] = struct.pack(
            "<I", _i_type(0x24, S3, A0, 0)
        )
        elf_patches[MULTI_SHOP_TIERS_VA - ELF_VA_TO_FOFF_DELTA] = bytes(blob)
    else:
        for tier_idx, tier_parts in enumerate(shop_tiers):
            foff = SHOP_TIER_VAS[tier_idx] - ELF_VA_TO_FOFF_DELTA
            elf_patches[foff] = encode_shop_tier_table([p.key for p in tier_parts])

    elf_patches[REMAP_TABLE_VA - ELF_VA_TO_FOFF_DELTA] = remap_bytes
    elf_patches[HOOK_VM_PICKUP_VA - ELF_VA_TO_FOFF_DELTA] = hook1
    elf_patches[HOOK_REGISTER_REWARD_VA - ELF_VA_TO_FOFF_DELTA] = hook2
    elf_patches[ORIG_VM_PICKUP_SITE_VA - ELF_VA_TO_FOFF_DELTA] = struct.pack(
        "<2I", _j(HOOK_VM_PICKUP_VA), _nop()
    )
    elf_patches[ORIG_REG_REWARD_SITE_VA - ELF_VA_TO_FOFF_DELTA] = struct.pack(
        "<2I", _j(HOOK_REGISTER_REWARD_VA), _nop()
    )

    if starter_stash:
        elf_patches[STASH_TABLE_VA - ELF_VA_TO_FOFF_DELTA] = build_stash_table(starter_stash)
        elf_patches[HOOK_STARTER_STASH_VA - ELF_VA_TO_FOFF_DELTA] = hook3
        elf_patches[ORIG_STARTER_INIT_RET_VA - ELF_VA_TO_FOFF_DELTA] = struct.pack(
            "<2I", _j(HOOK_STARTER_STASH_VA), _nop()
        )

    # BND patches: ID=3002 & ID=3090 (Starter AC), ID=3030 (Progression Unlocks)
    if len(starter_slots) != 14:
        raise ValueError(f"Expected 14 starter slots, got {len(starter_slots)}")
    slots_bytes = struct.pack("<14H", *starter_slots)

    b3002 = bytearray(db.raw_starter_3002)
    b3002[0:28] = slots_bytes
    b3090 = bytearray(db.raw_starter_3090)
    b3090[0:28] = slots_bytes
    if starter_paint is not None:
        if len(starter_paint) != 80:
            raise ValueError(f"Expected 80-byte starter paint block, got {len(starter_paint)}")
        b3002[0x20:0x70] = starter_paint
        b3090[0x20:0x70] = starter_paint

    b3030 = bytearray(db.raw_unlock_3030)
    modes_map = unlock_3030_modes or {}
    for rec_idx, new_part in unlock_3030_map:
        off = rec_idx * 0x40
        b3030[off + 2] = new_part.cat + 1
        b3030[off + 3] = new_part.pidx
        b3030[off + 6] = 2 if new_part.is_single_back else 1
        if rec_idx in modes_map:
            b3030[off + 4] = modes_map[rec_idx]

    if fast_unlocks:
        for table in (_FAST_UNLOCK_ARENA_WINS, _FAST_UNLOCK_CORP_MISSIONS):
            for rec_idx, (rel, old_v, new_v) in table.items():
                pos = rec_idx * 0x40 + rel
                if b3030[pos] != old_v:
                    raise ValueError(f"Fast-unlock mismatch at rec {rec_idx}+{rel}: got {b3030[pos]}, expected {old_v}")
                b3030[pos] = new_v

    if shop_wave_missions is not None:
        w1_m, w2_m = int(shop_wave_missions[0]), int(shop_wave_missions[1])
        if w1_m > 0 and shop_tiers[1]:
            b3030[45 * 0x40 + 48] = w1_m
        else:
            b3030[45 * 0x40: 46 * 0x40] = b"\x00" * 0x40
        if w2_m > 0 and shop_tiers[2]:
            b3030[46 * 0x40 + 48] = w2_m
        else:
            b3030[46 * 0x40: 47 * 0x40] = b"\x00" * 0x40
    else:
        w1_m = _SHOP_TIER_PACE_THRESHOLDS[pace][45][2]
        w2_m = _SHOP_TIER_PACE_THRESHOLDS[pace][46][2]
        if pace != "vanilla":
            for rec_idx, (rel, old_v, new_v) in _SHOP_TIER_PACE_THRESHOLDS[pace].items():
                pos = rec_idx * 0x40 + rel
                if b3030[pos] != old_v:
                    raise ValueError(f"Shop tier pace mismatch at rec {rec_idx}+{rel}: got {b3030[pos]}, expected {old_v}")
                b3030[pos] = new_v

    used_extra_recs: set[int] = set()
    if extra_shop_waves:
        for tier_idx, mission_num, _wave_parts in extra_shop_waves:
            rec_idx = 84 + tier_idx
            if not (87 <= rec_idx < MAIL_COUNT):
                raise ValueError(f"Extra shop wave rec_idx out of range 87..127: {rec_idx}")
            used_extra_recs.add(rec_idx)
            off = rec_idx * 0x40
            b3030[off: off + 0x40] = b"\x00" * 0x40
            b3030[off + 1] = 1
            b3030[off + 2] = 15
            b3030[off + 3] = tier_idx
            b3030[off + 4] = 1
            b3030[off + 5] = rec_idx
            b3030[off + 6] = 0
            struct.pack_into("<I", b3030, off + 48, mission_num)

    if drip_shop_unlocks:
        for rec_idx, mission_num, d_part in drip_shop_unlocks:
            if not (87 <= rec_idx < MAIL_COUNT) or rec_idx in used_extra_recs:
                raise ValueError(f"Drip unlock rec_idx invalid or collides with wave slot: {rec_idx}")
            off = rec_idx * 0x40
            b3030[off: off + 0x40] = b"\x00" * 0x40
            b3030[off + 1] = 1
            b3030[off + 2] = d_part.cat + 1
            b3030[off + 3] = d_part.pidx
            b3030[off + 4] = 1
            b3030[off + 5] = rec_idx
            b3030[off + 6] = 2 if d_part.is_single_back else 1
            struct.pack_into("<I", b3030, off + 48, mission_num)

    bnd_patches: Dict[int, bytes] = {
        BND_STARTER_ID: bytes(b3002),
        BND_STARTER_ALT_ID: bytes(b3090),
        BND_UNLOCK_ID: bytes(b3030),
    }

    if db.raw_mail_3009 and len(db.raw_mail_3009) >= MAIL_COUNT * MAIL_RECORD_SIZE:
        b3009 = bytearray(db.raw_mail_3009)
        disp_names = name_overrides or {}
        tmpl_45 = bytes(b3009[45 * MAIL_RECORD_SIZE: 46 * MAIL_RECORD_SIZE])
        for rec_idx, new_part in unlock_3030_map:
            off = rec_idx * 0x40
            mail_id = b3030[off + 5]
            if mail_id >= MAIL_COUNT:
                continue
            eff_mode = modes_map.get(rec_idx, b3030[off + 4])
            mo = mail_id * MAIL_RECORD_SIZE
            b3009[mo + 4] = new_part.cat + 1
            b3009[mo + 5] = new_part.pidx
            b3009[mo + 6] = eff_mode
            b3009[mo + 8] = 2 if new_part.is_single_back else 1
            part_disp = disp_names.get(new_part.key, new_part.name)
            b3009[mo + 0x80: mo + MAIL_RECORD_SIZE] = _build_unlock_mail_body(
                rec_idx, new_part, part_disp, eff_mode
            )
        if w1_m > 0 and shop_tiers[1]:
            b3009[45 * MAIL_RECORD_SIZE: 46 * MAIL_RECORD_SIZE] = _build_custom_mail_record(
                tmpl_45,
                cat_byte=15,
                pidx_byte=1,
                qty_byte=0,
                mission_num=w1_m,
                subject="New Parts Available (Wave 1)",
                body_lines=_build_shop_wave_mail_lines(1, w1_m, shop_tiers[1], disp_names),
            )
        if w2_m > 0 and shop_tiers[2]:
            b3009[46 * MAIL_RECORD_SIZE: 47 * MAIL_RECORD_SIZE] = _build_custom_mail_record(
                tmpl_45,
                cat_byte=15,
                pidx_byte=2,
                qty_byte=0,
                mission_num=w2_m,
                subject="New Parts Available (Wave 2)",
                body_lines=_build_shop_wave_mail_lines(2, w2_m, shop_tiers[2], disp_names),
            )
        if extra_shop_waves:
            for tier_idx, mission_num, wave_parts in extra_shop_waves:
                rec_idx = 84 + tier_idx
                mo = rec_idx * MAIL_RECORD_SIZE
                b3009[mo: mo + MAIL_RECORD_SIZE] = _build_custom_mail_record(
                    tmpl_45,
                    cat_byte=15,
                    pidx_byte=tier_idx,
                    qty_byte=0,
                    mission_num=mission_num,
                    subject=f"New Parts Available (Wave {tier_idx})",
                    body_lines=_build_shop_wave_mail_lines(tier_idx, mission_num, wave_parts, disp_names),
                )
        if drip_shop_unlocks:
            for rec_idx, mission_num, d_part in drip_shop_unlocks:
                mo = rec_idx * MAIL_RECORD_SIZE
                p_disp = disp_names.get(d_part.key, d_part.name).encode("ascii", errors="replace").decode("ascii").strip()
                b3009[mo: mo + MAIL_RECORD_SIZE] = _build_custom_mail_record(
                    tmpl_45,
                    cat_byte=d_part.cat + 1,
                    pidx_byte=d_part.pidx,
                    qty_byte=(2 if d_part.is_single_back else 1),
                    mission_num=mission_num,
                    subject=f"Shop Restock (Mission {mission_num})",
                    body_lines=[
                        f"New shipment arrived after Mission {mission_num}:",
                        f"Unlocked: {p_disp} [{d_part.cat_name}] is now available in the Shop.",
                    ],
                )
        bnd_patches[BND_MAIL_ID] = bytes(b3009)

    if arena_ladder_order or arena_bio_overrides or arena_prize_overrides or arena_pilot_name_overrides:
        order = arena_ladder_order if arena_ladder_order else list(range(ARENA_LADDER_COUNT))
        if len(order) != ARENA_LADDER_COUNT:
            raise ValueError(
                f"Expected {ARENA_LADDER_COUNT} Arena ladder slots, got {len(order)}"
            )
        if not db.raw_arena_7000 or len(db.raw_arena_bios) < ARENA_LADDER_COUNT:
            raise ValueError("Database does not contain Arena roster/bio bytes")
        b7000 = bytearray(db.raw_arena_7000) if (arena_ladder_order or arena_pilot_name_overrides) else None
        for new_idx, orig_idx in enumerate(order):
            if b7000 is not None:
                src_slice = bytearray(db.raw_arena_7000[orig_idx * 0x38: (orig_idx + 1) * 0x38])
                if arena_pilot_name_overrides and orig_idx in arena_pilot_name_overrides:
                    pnm = arena_pilot_name_overrides[orig_idx].encode("ascii", errors="replace")[:23]
                    src_slice[0:24] = pnm + b"\x00" * (24 - len(pnm))
                b7000[new_idx * 0x38: (new_idx + 1) * 0x38] = src_slice

            bio_orig = db.raw_arena_bios[ARENA_BIO_BND_START + orig_idx]
            if len(bio_orig) < ARENA_BIO_TEXT_OFFSET + ARENA_BIO_TEXT_SIZE:
                raise ValueError(f"Arena bio BND {ARENA_BIO_BND_START + orig_idx} too short: {len(bio_orig)}")
            bio_new = bytearray(bio_orig)
            if arena_ladder_order:
                struct.pack_into("<I", bio_new, 48, new_idx + 1)
                slot_bio_orig = db.raw_arena_bios[ARENA_BIO_BND_START + new_idx]
                bio_new[320:324] = slot_bio_orig[320:324]
            if arena_pilot_name_overrides and orig_idx in arena_pilot_name_overrides:
                pnm = arena_pilot_name_overrides[orig_idx].encode("ascii", errors="replace")[:23]
                bio_new[0:24] = pnm + b"\x00" * (24 - len(pnm))
            if arena_bio_overrides and orig_idx in arena_bio_overrides:
                ac_name, bio_text = arena_bio_overrides[orig_idx]
                ac_bytes = ac_name.encode("ascii", errors="replace")[:23]
                bio_new[24:48] = ac_bytes + b"\x00" * (24 - len(ac_bytes))
                bio_new[ARENA_BIO_TEXT_OFFSET: ARENA_BIO_TEXT_OFFSET + ARENA_BIO_TEXT_SIZE] = (
                    format_arena_bio_text(bio_text)
                )
            if arena_prize_overrides and new_idx in arena_prize_overrides:
                struct.pack_into("<I", bio_new, 320, max(0, int(arena_prize_overrides[new_idx])))
            bnd_patches[ARENA_BIO_BND_START + new_idx] = bytes(bio_new)
        if b7000 is not None:
            bnd_patches[BND_ARENA_ROSTER_ID] = bytes(b7000)

    if mission_pay_overrides and db.raw_mission_2000:
        b2000 = bytearray(db.raw_mission_2000)
        by_idx = {m.index: m for m in db.missions}
        for midx, new_pay in mission_pay_overrides.items():
            if midx not in by_idx:
                raise ValueError(f"Unknown mission index {midx} in mission_pay_overrides")
            m = by_idx[midx]
            actual_old = struct.unpack_from("<I", b2000, m.rec_off + MISSION_PAY_OFF)[0]
            if actual_old != m.base_pay:
                raise ValueError(f"BND 2000 mission {midx} pay mismatch: {actual_old} vs {m.base_pay}")
            struct.pack_into("<I", b2000, m.rec_off + MISSION_PAY_OFF, max(0, int(new_pay)))
        bnd_patches[BND_MISSION_INFO_ID] = bytes(b2000)

    sub_by_id_off: Dict[Tuple[int, int], bytes] = {}

    def record_sub(bnd_id: int, rel_off: int, data: bytes) -> None:
        sub_by_id_off[(bnd_id, rel_off)] = data

    with SilentLineIso(db.iso_path) as iso:
        if price_overrides:
            b3000 = bytearray(db.raw_catalog_3000)
            b3026 = bytearray(db.raw_catalog_3026)
            for part_key, new_price in price_overrides.items():
                part = db.parts_by_key[part_key]
                old_3000 = struct.unpack_from("<I", b3000, part.cat3000_price_off)[0]
                if old_3000 != part.price:
                    raise ValueError(f"ID=3000 price mismatch for {part.name}: {old_3000} vs {part.price}")
                struct.pack_into("<I", b3000, part.cat3000_price_off, new_price)

                if part.lst3000_price_off >= 0:
                    old_lst = struct.unpack_from("<I", b3000, part.lst3000_price_off)[0]
                    if old_lst != part.price:
                        raise ValueError(f"ID=3000 LST price mismatch for {part.name}: {old_lst} vs {part.price}")
                    struct.pack_into("<I", b3000, part.lst3000_price_off, new_price)

                if part.cat3026_price_off < 0:
                    raise ValueError(f"Missing ID=3026 offset for {part.name}")
                old_3026 = struct.unpack_from("<I", b3026, part.cat3026_price_off)[0]
                if old_3026 != part.price:
                    raise ValueError(f"ID=3026 price mismatch for {part.name}: {old_3026} vs {part.price}")
                struct.pack_into("<I", b3026, part.cat3026_price_off, new_price)

                old_oth_bytes = iso.read_bnd_slice(part.bnd_id, part.oth_price_off, 4)
                old_oth = struct.unpack("<I", old_oth_bytes)[0]
                if old_oth != part.price:
                    raise ValueError(f"OTH price mismatch for {part.name}: {old_oth} vs {part.price}")
                record_sub(part.bnd_id, part.oth_price_off, struct.pack("<I", new_price))

            bnd_patches[BND_CATALOG_ID] = bytes(b3000)
            bnd_patches[BND_CATALOG_3026_ID] = bytes(b3026)

        if stat_sub_patches:
            mutable_full: Dict[int, bytearray] = {}
            for bid, entries in stat_sub_patches.items():
                if bid in bnd_patches and bid not in mutable_full:
                    mutable_full[bid] = bytearray(bnd_patches[bid])
                for rel_off, expected_old, new_bytes in entries:
                    actual_old = iso.read_bnd_slice(bid, rel_off, len(expected_old))
                    if actual_old != expected_old:
                        raise ValueError(
                            f"Stat sub-patch mismatch BND {bid}+0x{rel_off:X}: got {actual_old.hex()}, expected {expected_old.hex()}"
                        )
                    if bid in mutable_full:
                        mutable_full[bid][rel_off: rel_off + len(new_bytes)] = new_bytes
                    else:
                        record_sub(bid, rel_off, new_bytes)
            for bid, buf in mutable_full.items():
                bnd_patches[bid] = bytes(buf)

        if non_ac_sub_patches:
            for rel_off, expected_old, new_bytes in non_ac_sub_patches:
                actual_old = iso.read_bnd_slice(10, rel_off, len(expected_old))
                if actual_old != expected_old:
                    raise ValueError(
                        f"Non-AC sub-patch mismatch BND 10+0x{rel_off:X}: got {actual_old.hex()}, expected {expected_old.hex()}"
                    )
                record_sub(10, rel_off, new_bytes)

    op_ov = opponent_op_mask_overrides or {}
    handled_op_masks: set[int] = set()
    for ov_map in (arena_ac_overrides, mission_ac_overrides):
        if not ov_map:
            continue
        for bid, (donor_hdr, opp_paint, _donor_bid) in ov_map.items():
            if donor_hdr is not None:
                if len(donor_hdr) != 0x80:
                    raise ValueError(f"Expected 128-byte opponent AC header, got {len(donor_hdr)}")
                hdr = bytearray(donor_hdr)
                if opp_paint is not None:
                    if len(opp_paint) != 80:
                        raise ValueError(f"Expected 80-byte opponent paint, got {len(opp_paint)}")
                    hdr[0x20:0x70] = opp_paint
                if bid in op_ov:
                    struct.pack_into("<2I", hdr, 0x70, int(op_ov[bid][0]), int(op_ov[bid][1]))
                    handled_op_masks.add(bid)
                record_sub(bid, 0x00, bytes(hdr))
            elif opp_paint is not None:
                if len(opp_paint) != 80:
                    raise ValueError(f"Expected 80-byte opponent paint, got {len(opp_paint)}")
                record_sub(bid, 0x20, opp_paint)

    for bid, (m0, m1) in op_ov.items():
        if bid not in handled_op_masks:
            record_sub(bid, 0x70, struct.pack("<2I", int(m0), int(m1)))

    if opponent_ai_overrides:
        for bid, ai_bytes in opponent_ai_overrides.items():
            if len(ai_bytes) != AI_BLOCK_SIZE:
                raise ValueError(f"Expected {AI_BLOCK_SIZE}-byte AI block for BND {bid}, got {len(ai_bytes)}")
            record_sub(bid, AI_BLOCK_OFF, ai_bytes)

    bnd_sub_patches: Dict[int, List[Tuple[int, bytes]]] = {}
    for (bid, rel_off), data in sorted(sub_by_id_off.items()):
        bnd_sub_patches.setdefault(bid, []).append((rel_off, data))

    if extra_elf_patches:
        for foff, data in extra_elf_patches.items():
            if foff in elf_patches:
                raise ValueError(f"Colliding ELF patch at file offset 0x{foff:X}")
            elf_patches[foff] = data

    if extra_bnd_patches:
        for bid, data in extra_bnd_patches.items():
            if bid in bnd_patches:
                raise ValueError(f"Colliding BND patch for ID {bid}")
            bnd_patches[bid] = data

    return elf_patches, bnd_patches, bnd_sub_patches
