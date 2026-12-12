"""Build-matched, duplicate-free Arena AC names and bio descriptions (BND 7100..7140)."""

from __future__ import annotations

import hashlib
import random
from typing import Dict, List, Optional, Set, Tuple, TYPE_CHECKING

from .parts_db import ARENA_AC_B49_BASE, ARENA_BIO_BND_START, ARENA_LADDER_COUNT, GamePartsDatabase, Part

if TYPE_CHECKING:
    from .logic import StarterAcBuild


ARENA_BIO_TEXT_OFFSET = 52
ARENA_BIO_TEXT_SIZE = 262  # [52:314] in 376-byte BND 7100..7140
_ARENA_LINE_WIDTHS: Tuple[int, ...] = (16,) * 9 + (30,) * 3 + (27,)


def _ascii_clean(text: str) -> str:
    return text.encode("ascii", errors="replace").decode("ascii")


def format_arena_bio_text(text: str) -> bytes:
    """Wrap bio prose into Silent Line's 262-byte Arena bio field (9x16 + 3x30 + 27 + NUL)."""
    words = _ascii_clean(text).replace("\r", " ").replace("\n", " ").split()
    lines: List[str] = []
    w_idx = 0
    for width in _ARENA_LINE_WIDTHS:
        if w_idx >= len(words):
            break
        cur = ""
        while w_idx < len(words):
            word = words[w_idx]
            if not cur:
                cur = word[:width] if len(word) > width else word
                w_idx += 1
            elif len(cur) + 1 + len(word) <= width:
                cur = f"{cur} {word}"
                w_idx += 1
            else:
                break
        lines.append(cur)

    buf = bytearray()
    for idx, line in enumerate(lines):
        width = _ARENA_LINE_WIDTHS[idx]
        if idx < len(lines) - 1:
            buf.extend(line.ljust(width).encode("ascii"))
        else:
            buf.extend(line[:width].encode("ascii"))

    if len(buf) >= ARENA_BIO_TEXT_SIZE:
        buf = buf[: ARENA_BIO_TEXT_SIZE - 1]
    buf.extend(b"\x00" * (ARENA_BIO_TEXT_SIZE - len(buf)))
    return bytes(buf)


def _classify_weapon_role(parts: List[Part]) -> str:
    """Classify the dominant combat role of an AC's weapons."""
    labels = " ".join(f"{p.name} {p.type_label}".upper() for p in parts)
    if any(k in labels for k in ("KARASAWA", "LASER", "PLASMA", "PULSE", "ENERGY", "EO")):
        if any(k in labels for k in ("CANNON", "BAZOOKA", "GRENADE")):
            return "heavy_energy"
        return "energy"
    if any(k in labels for k in ("MISSILE", "ROCKET", "TORPEDO")):
        if any(k in labels for k in ("CANNON", "BAZOOKA", "GRENADE")):
            return "ordnance"
        return "missile"
    if any(k in labels for k in ("SNIPER", "RAIL")):
        return "sniper"
    if any(k in labels for k in ("CANNON", "BAZOOKA", "GRENADE", "SLUG")):
        return "cannon"
    if any(k in labels for k in ("BLADE",)) and sum(1 for p in parts if "BLADE" in p.type_label.upper()) >= 1:
        if any(k in labels for k in ("SHOTGUN", "HAND", "MACHINE")):
            return "cqc"
    if any(k in labels for k in ("SHOTGUN",)):
        return "cqc"
    if any(k in labels for k in ("MACHINE", "GATLING", "RIFLE")):
        return "ballistic"
    return "balanced"


_LEG_ADJECTIVES: Dict[str, Tuple[str, ...]] = {
    "light": ("Phantom", "Swift", "Silver", "Aero", "Nimble", "Shadow", "Flash", "Razor", "Gale", "Zephyr"),
    "mid": ("Vanguard", "Cobalt", "Crimson", "Apex", "Vector", "Strike", "Valiant", "Noble", "Rogue", "Tactical"),
    "heavy": ("Titan", "Obsidian", "Dread", "Goliath", "Colossus", "Juggernaut", "Bastion", "Atlas", "Brutal", "Armored"),
    "rj": ("Sky", "Talon", "Kestrel", "Valkyrie", "Falcon", "Vortex", "Tempest", "Strider", "Leap", "Hawk"),
    "quad": ("Arachnid", "Scorpion", "Turret", "Crossfire", "Quad", "Mantis", "Tripod", "Stabilized", "Tarantula", "Vector"),
    "tank": ("Iron", "Fortress", "Siege", "Bulwark", "Aegis", "Rampart", "Bunker", "Tread", "Monolith", "Citadel"),
    "hover": ("Prism", "Mirage", "Float", "Glider", "Wraith", "Nova", "Drift", "Skimmer", "Wave", "Arc"),
}

_ROLE_NOUNS: Dict[str, Tuple[str, ...]] = {
    "energy": ("Photon", "Prism", "Pulse", "Specter", "Beacon", "Arc", "Radiant", "Lancer", "Ion", "Spark"),
    "heavy_energy": ("Supernova", "Solaris", "Plasma", "Hyperion", "Reactor", "Meltdown", "Core", "Breaker", "Burst", "Flare"),
    "missile": ("Salvo", "Barrage", "Swarm", "Hornet", "Volley", "Hydra", "Storm", "Tempest", "Rain", "Harpy"),
    "ordnance": ("Arsenal", "Warhead", "Thunder", "Impact", "Cataclysm", "Bombard", "Hammer", "Blitz", "Crater", "Fury"),
    "sniper": ("Deadeye", "Longshot", "Needle", "Sentinel", "Vigil", "Hawk", "Rail", "Scope", "Sight", "Pierce"),
    "cannon": ("Howitzer", "Bastion", "Anvil", "Magnum", "Crusher", "Artillery", "Shell", "Mortar", "Sledge", "Impact"),
    "cqc": ("Fang", "Slasher", "Reaper", "Viper", "Brawler", "Claw", "Talon", "Dagger", "Blade", "Duelist"),
    "ballistic": ("Trigger", "Bullet", "Suppressor", "Riot", "Striker", "Lead", "Caliber", "Tracer", "Shredder", "Rapid"),
    "balanced": ("Knight", "Hunter", "Raven", "Pilot", "Gladiator", "Ranger", "Wolf", "Edge", "Phantom", "Ace"),
}

_LEG_CLASS_DESC: Dict[str, str] = {
    "light": "lightweight biped",
    "mid": "midweight biped",
    "heavy": "heavy biped",
    "rj": "reverse-joint",
    "quad": "quad-leg",
    "tank": "armored tank",
    "hover": "high-speed hover",
}

_STYLE_PHRASES: Dict[str, Tuple[str, ...]] = {
    "energy": (
        "focuses on high-output energy fire",
        "relies on rapid energy weapon pressure",
        "overwhelms targets with directed energy",
    ),
    "heavy_energy": (
        "pairs heavy ordnance with lethal energy bursts",
        "delivers devastating energy and cannon salvos",
        "combines plasma output with heavy firepower",
    ),
    "missile": (
        "saturates the arena with missile volleys",
        "keeps foes pinned under constant lock-on fire",
        "leans on relentless multi-lock missile barrages",
    ),
    "ordnance": (
        "unleashes explosive ordnance from every mount",
        "trades finesse for sheer explosive impact",
        "brings heavy missiles and cannons to bear",
    ),
    "sniper": (
        "picks off rivals with precision long-range fire",
        "controls sightlines with pinpoint accuracy",
        "punishes any mistake from across the arena",
    ),
    "cannon": (
        "punches through armor with heavy cannon shells",
        "relies on high-impact ballistic firepower",
        "breaks defenses with punishing shell damage",
    ),
    "cqc": (
        "closes the distance for aggressive CQC strikes",
        "rushes down opponents with lethal close-range gear",
        "pressures rivals in brutal close-quarters duels",
    ),
    "ballistic": (
        "maintains nonstop ballistic suppression",
        "grinds opponents down with steady gunfire",
        "combines reliable rifle and rapid-fire pressure",
    ),
    "balanced": (
        "adapts smoothly to any range in combat",
        "balances steady firepower with disciplined defense",
        "fights with a versatile all-range loadout",
    ),
}


def _pick_unique_ac_name(
    leg_type: str,
    role: str,
    rng: random.Random,
    used_names: Set[str],
    slot_idx: int,
) -> str:
    adjs = list(_LEG_ADJECTIVES.get(leg_type, _LEG_ADJECTIVES["mid"]))
    nouns = list(_ROLE_NOUNS.get(role, _ROLE_NOUNS["balanced"]))
    rng.shuffle(adjs)
    rng.shuffle(nouns)
    for a in adjs:
        for n in nouns:
            if a.lower() == n.lower():
                continue
            cand = f"{a} {n}"[:23].strip()
            if cand not in used_names:
                used_names.add(cand)
                return cand
    # Deterministic fallback across all adjective/noun pairs
    all_adjs = [a for pool in _LEG_ADJECTIVES.values() for a in pool]
    all_nouns = [n for pool in _ROLE_NOUNS.values() for n in pool]
    for a in all_adjs:
        for n in all_nouns:
            cand = f"{a} {n}"[:23].strip()
            if cand not in used_names:
                used_names.add(cand)
                return cand
    cand = f"Unit {slot_idx + 1:02d}"
    used_names.add(cand)
    return cand


def generate_arena_identities(
    db: GamePartsDatabase,
    arena_ac_overrides: Dict[int, Tuple[List[int], Optional[bytes], "StarterAcBuild"]],
    seed: str,
    name_overrides: Dict[Tuple[int, int], str] | None = None,
) -> Dict[int, Tuple[str, str]]:
    """Generate unique, build-matched AC names & bios for all 41 regular Arena slots.

    Returns mapping: orig_slot_idx (0..40) -> (ac_name, bio_text).
    """
    if not arena_ac_overrides or not db.raw_arena_7000 or len(db.raw_arena_bios) < ARENA_LADDER_COUNT:
        return {}

    digest = hashlib.sha256(f"{seed}::ARENA_TEXT".encode("utf-8")).digest()
    rng = random.Random(int.from_bytes(digest[:8], "big"))

    def disp(p: Part) -> str:
        raw = (name_overrides or {}).get(p.key, p.name)
        return _ascii_clean(raw)

    used_names: Set[str] = set()
    used_descs: Set[str] = set()
    out: Dict[int, Tuple[str, str]] = {}

    for orig_idx in range(ARENA_LADDER_COUNT):
        b49 = db.raw_arena_7000[orig_idx * 0x38 + 49]
        ac_bnd_id = ARENA_AC_B49_BASE + b49
        override = arena_ac_overrides.get(ac_bnd_id)
        if not override or override[2] is None:
            continue
        ac = override[2]
        bio_raw = db.raw_arena_bios.get(ARENA_BIO_BND_START + orig_idx, b"")
        pilot = (
            bio_raw[:24].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
            or f"Pilot {orig_idx + 1}"
        )

        leg_type = ac.legs.leg_archetype or "mid"
        leg_desc = _LEG_CLASS_DESC.get(leg_type, "custom AC")
        weapons = [p for p in ac.arm_back_parts if p.is_weapon] or list(ac.arm_back_parts)
        role = _classify_weapon_role(weapons)
        ac_name = _pick_unique_ac_name(leg_type, role, rng, used_names, orig_idx)

        # Pick 2-3 representative weapon names from the actual randomized build
        wpn_names: List[str] = []
        for wp in (ac.r_arm, ac.r_back, ac.l_arm, ac.l_back):
            if wp is not None:
                dn = disp(wp)
                if dn not in wpn_names:
                    wpn_names.append(dn)
        if not wpn_names and ac.arms.is_weapon_arms:
            wpn_names.append(disp(ac.arms))

        if len(wpn_names) >= 3:
            gear_clause = f"armed with {wpn_names[0]}, {wpn_names[1]}, and {wpn_names[2]}"
        elif len(wpn_names) == 2:
            gear_clause = f"equipped with {wpn_names[0]} and {wpn_names[1]}"
        elif len(wpn_names) == 1:
            gear_clause = f"relying on its {wpn_names[0]}"
        else:
            gear_clause = "tuned for tactical combat"

        style_opts = _STYLE_PHRASES.get(role, _STYLE_PHRASES["balanced"])
        style = rng.choice(style_opts)
        ap = ac.total_ap
        if ap >= 9000:
            armor_note = f"Built for endurance at {ap} AP"
        elif ap <= 7300:
            armor_note = f"Lightly armored at {ap} AP"
        else:
            armor_note = f"Rated at {ap} AP"

        extra_parts: List[str] = []
        if ac.core.ob_en_drain == 0 and ac.core.ob_thrust > 0:
            extra_parts.append("an EO core")
        if ac.extension is not None:
            extra_parts.append(disp(ac.extension))
        if ac.inside is not None:
            extra_parts.append(disp(ac.inside))

        templates = [
            f"{pilot} pilots {ac_name}, a {leg_desc} {gear_clause}. This frame {style}. {armor_note}.",
            f"A {leg_desc} piloted by {pilot}, {ac_name} {style}, {gear_clause}. {armor_note}.",
            f"{pilot}'s {ac_name} pairs a {leg_desc} chassis with {wpn_names[0] if wpn_names else 'custom gear'}. {armor_note}; it {style}.",
        ]
        if extra_parts:
            templates.append(
                f"{pilot} fields {ac_name}, a {leg_desc} {gear_clause} plus {extra_parts[0]}. {armor_note}."
            )

        rng.shuffle(templates)
        chosen_bio = templates[0]
        for cand_bio in templates:
            if cand_bio not in used_descs:
                chosen_bio = cand_bio
                break
        if chosen_bio in used_descs:
            chosen_bio = f"{pilot} commands {ac_name} (#{orig_idx + 1}), a {leg_desc} {gear_clause}. {armor_note}."
        used_descs.add(chosen_bio)
        out[orig_idx] = (ac_name, chosen_bio)

    return out
