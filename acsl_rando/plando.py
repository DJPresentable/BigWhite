"""JSON Plandomizer loader and validator for pinned starter/shop/unlock placements."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Dict, List, Optional, Set, Tuple

from .parts_db import GamePartsDatabase, Part


STARTER_SLOT_NAMES: Tuple[str, ...] = (
    "head",
    "core",
    "arms",
    "legs",
    "booster",
    "fcs",
    "generator",
    "radiator",
    "inside",
    "extension",
    "r_back",
    "l_back",
    "r_arm",
    "l_arm",
)

_SLOT_NAME_TO_CAT: Dict[str, int] = {
    "head": 0,
    "core": 1,
    "arms": 2,
    "legs": 3,
    "booster": 4,
    "fcs": 5,
    "generator": 6,
    "radiator": 7,
    "inside": 8,
    "extension": 9,
    "r_back": 10,
    "l_back": 10,
    "r_arm": 11,
    "l_arm": 12,
}


@dataclass
class PlandoSpec:
    starter: Dict[str, Optional[Tuple[int, int]]] = field(default_factory=dict)
    starter_stash: List[Tuple[int, int]] = field(default_factory=list)
    tier0: List[Tuple[int, int]] = field(default_factory=list)
    tier1: List[Tuple[int, int]] = field(default_factory=list)
    tier2: List[Tuple[int, int]] = field(default_factory=list)
    unlock_3030: Dict[int, Tuple[int, int]] = field(default_factory=dict)
    hidden: Dict[Tuple[int, int], Tuple[int, int]] = field(default_factory=dict)


def _lookup_part(name: str, by_name: Dict[str, Part], expected_cat: Optional[int] = None) -> Part:
    clean = (name or "").strip()
    if clean not in by_name:
        raise ValueError(f"Plando references unknown part name: {name!r}")
    p = by_name[clean]
    if expected_cat is not None and p.cat != expected_cat:
        raise ValueError(
            f"Plando part {name!r} has wrong category ({p.cat_name}, expected category {expected_cat})"
        )
    return p


def load_plando(path: str, db: GamePartsDatabase) -> PlandoSpec:
    """Load and validate a Plandomizer JSON file against the Silent Line parts database."""
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    if not isinstance(raw, dict):
        raise ValueError("Plando JSON root must be an object")

    by_name: Dict[str, Part] = {p.name: p for p in db.parts_by_key.values()}
    spec = PlandoSpec()
    used_non_starter_pins: Set[Tuple[int, int]] = set()
    starter_pinned_keys: Set[Tuple[int, int]] = set()

    def claim_unique(p: Part, bucket_label: str) -> None:
        if p.key in starter_pinned_keys:
            raise ValueError(f"Plando conflict: {p.name} pinned in Starter AC and {bucket_label}")
        if p.key in used_non_starter_pins:
            raise ValueError(f"Plando conflict: {p.name} pinned in multiple non-starter locations (at {bucket_label})")
        used_non_starter_pins.add(p.key)

    if "starter" in raw and raw["starter"] is not None:
        st_raw = raw["starter"]
        if not isinstance(st_raw, dict):
            raise ValueError("Plando 'starter' must be an object mapping slot names to part names or null")
        for s_name, p_name in st_raw.items():
            key_l = s_name.strip().lower()
            if key_l not in _SLOT_NAME_TO_CAT:
                raise ValueError(f"Unknown plando starter slot: {s_name!r}")
            if p_name is None:
                spec.starter[key_l] = None
            else:
                p = _lookup_part(str(p_name), by_name, expected_cat=_SLOT_NAME_TO_CAT[key_l])
                if p.key in starter_pinned_keys:
                    raise ValueError(f"Plando duplicate starter part: {p.name}")
                starter_pinned_keys.add(p.key)
                spec.starter[key_l] = p.key

    for list_field in ("starter_stash", "tier0", "tier1", "tier2"):
        if list_field in raw and raw[list_field] is not None:
            lst = raw[list_field]
            if not isinstance(lst, list):
                raise ValueError(f"Plando '{list_field}' must be a list of part names")
            target = getattr(spec, list_field)
            for item in lst:
                p = _lookup_part(str(item), by_name)
                claim_unique(p, list_field)
                target.append(p.key)

    valid_rec_indices = {s.record_index for s in db.vanilla_unlock_3030}
    if "unlock_3030" in raw and raw["unlock_3030"] is not None:
        u_raw = raw["unlock_3030"]
        if not isinstance(u_raw, dict):
            raise ValueError("Plando 'unlock_3030' must be an object mapping record index -> part name")
        for rec_s, p_name in u_raw.items():
            rec_idx = int(rec_s)
            if rec_idx not in valid_rec_indices:
                raise ValueError(f"Plando invalid ID=3030 record_index: {rec_idx}")
            p = _lookup_part(str(p_name), by_name)
            claim_unique(p, f"unlock_3030[{rec_idx}]")
            spec.unlock_3030[rec_idx] = p.key

    valid_hidden_keys = {p.key for p in db.vanilla_hidden_parts}
    if "hidden" in raw and raw["hidden"] is not None:
        h_raw = raw["hidden"]
        if not isinstance(h_raw, dict):
            raise ValueError("Plando 'hidden' must be an object mapping vanilla hidden part name -> part name")
        for orig_name, new_name in h_raw.items():
            orig_p = _lookup_part(str(orig_name), by_name)
            if orig_p.key not in valid_hidden_keys:
                raise ValueError(f"Plando hidden key {orig_name!r} is not one of the 67 vanilla hidden parts")
            new_p = _lookup_part(str(new_name), by_name)
            claim_unique(new_p, f"hidden[{orig_name}]")
            spec.hidden[orig_p.key] = new_p.key

    return spec
