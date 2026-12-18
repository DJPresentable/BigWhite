"""Compact shareable Code encoder/decoder for BigWhite (BIGWHITE- & legacy ACSLU3-/ACSLW2-)."""

from __future__ import annotations

import base64
from dataclasses import asdict
import json
import zlib
from typing import TYPE_CHECKING, Any, Dict

if TYPE_CHECKING:
    from .logic import RandomizerConfig
    from .project import ModProject


SHARE_PREFIX = "BIGWHITE-"
PRESET_PREFIX = "ACSLU3-"
LEGACY_PREFIXES = ("ACSLU3-", "ACSLW2-")


def encode_preset_code(config: "RandomizerConfig") -> str:
    """Serialize a RandomizerConfig into a short copy-pasteable ACSLU3-... preset code."""
    raw_dict = asdict(config)
    raw_dict.pop("plando_path", None)
    payload = json.dumps(raw_dict, separators=(",", ":"), sort_keys=True).encode("utf-8")
    compressed = zlib.compress(payload, level=9)
    b64 = base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")
    return f"{PRESET_PREFIX}{b64}"


def decode_preset_code(code: str) -> "RandomizerConfig":
    """Deserialize an ACSLU3-... (or legacy ACSLW2-...) preset code into a RandomizerConfig."""
    from .logic import RandomizerConfig

    text = (code or "").strip()
    if text.startswith(SHARE_PREFIX):
        return decode_project_code(text).randomizer

    matched = next((p for p in LEGACY_PREFIXES if text.startswith(p)), None)
    if matched is None:
        raise ValueError(f"Invalid preset code (expected '{SHARE_PREFIX}...' or '{PRESET_PREFIX}...')")
    body = text[len(matched):]
    pad_len = (-len(body)) % 4
    raw = base64.urlsafe_b64decode(body + ("=" * pad_len))
    data = json.loads(zlib.decompress(raw).decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Corrupted preset code payload")

    valid_fields = set(RandomizerConfig.__dataclass_fields__.keys()) - {"plando_path"}
    filtered = {k: v for k, v in data.items() if k in valid_fields}
    return RandomizerConfig(**filtered)


def encode_project_code(project: "ModProject") -> str:
    """Serialize an entire ModProject (Randomizer + Difficulty + Experimental + Editor tweaks) into BIGWHITE-..."""
    from .difficulty import DifficultyConfig
    from .experimental import ExperimentalConfig
    from .logic import RandomizerConfig
    from .non_ac_enemies import NonAcGlobalConfig

    def_r = asdict(RandomizerConfig())
    cur_r = asdict(project.randomizer)
    cur_r.pop("plando_path", None)
    def_r.pop("plando_path", None)
    r_diff = {k: v for k, v in cur_r.items() if k == "seed" or v != def_r.get(k)}

    compact: Dict[str, Any] = {"r": r_diff}
    if not project.randomize_enabled:
        compact["m"] = False

    def_d = asdict(DifficultyConfig())
    cur_d = asdict(project.difficulty)
    d_diff = {k: v for k, v in cur_d.items() if v != def_d.get(k)}
    if d_diff:
        compact["d"] = d_diff

    def_e = asdict(ExperimentalConfig())
    cur_e = asdict(project.experimental)
    e_diff = {k: v for k, v in cur_e.items() if v != def_e.get(k)}
    if project.experimental.enabled and e_diff:
        compact["ex"] = e_diff

    if project.part_edits:
        compact["pe"] = project.part_edits
    if project.starter_ac_slots is not None:
        compact["sa"] = project.starter_ac_slots
    if project.starter_paint_hex is not None:
        compact["sp"] = project.starter_paint_hex
    if project.starter_stash_keys is not None:
        compact["ss"] = project.starter_stash_keys
    if project.shop_tier_overrides is not None:
        compact["st"] = project.shop_tier_overrides
    if project.unlock_3030_overrides:
        compact["u3"] = project.unlock_3030_overrides
    if project.hidden_part_overrides:
        compact["hp"] = project.hidden_part_overrides
    if project.mission_pay_overrides:
        compact["mp"] = project.mission_pay_overrides
    if project.arena_pilot_overrides:
        compact["ap"] = project.arena_pilot_overrides
    if project.opponent_ac_overrides:
        compact["oa"] = project.opponent_ac_overrides

    def_ng = asdict(NonAcGlobalConfig())
    cur_ng = asdict(project.non_ac_global)
    ng_diff = {k: v for k, v in cur_ng.items() if v != def_ng.get(k)}
    if ng_diff:
        compact["ng"] = ng_diff
    if project.non_ac_overrides:
        compact["ne"] = project.non_ac_overrides

    payload = json.dumps(compact, separators=(",", ":"), sort_keys=True).encode("utf-8")
    compressed = zlib.compress(payload, level=9)
    b64 = base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")
    return f"{SHARE_PREFIX}{b64}"


def decode_project_code(code: str) -> "ModProject":
    """Deserialize BIGWHITE-... (or legacy ACSLU3-/ACSLW2-...) into a ModProject."""
    from .difficulty import DifficultyConfig, validate_difficulty_config
    from .experimental import ExperimentalConfig, validate_experimental_config
    from .logic import RandomizerConfig
    from .non_ac_enemies import NonAcGlobalConfig, validate_non_ac_global_config
    from .project import ModProject

    text = (code or "").strip()
    if text.startswith(SHARE_PREFIX):
        body = text[len(SHARE_PREFIX):]
        pad_len = (-len(body)) % 4
        raw = base64.urlsafe_b64decode(body + ("=" * pad_len))
        data = json.loads(zlib.decompress(raw).decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Corrupted BigWhite share code payload")

        r_raw = data.get("r") or {}
        valid_r = set(RandomizerConfig.__dataclass_fields__.keys()) - {"plando_path"}
        rcfg = RandomizerConfig(**{k: v for k, v in r_raw.items() if k in valid_r})

        d_raw = data.get("d") or {}
        valid_d = set(DifficultyConfig.__dataclass_fields__.keys())
        dcfg = validate_difficulty_config(
            DifficultyConfig(**{k: v for k, v in d_raw.items() if k in valid_d})
        )

        e_raw = data.get("ex") or {}
        valid_e = set(ExperimentalConfig.__dataclass_fields__.keys())
        ecfg = validate_experimental_config(
            ExperimentalConfig(**{k: v for k, v in e_raw.items() if k in valid_e})
        )

        ng_raw = data.get("ng") or {}
        valid_ng = set(NonAcGlobalConfig.__dataclass_fields__.keys())
        ngcfg = validate_non_ac_global_config(
            NonAcGlobalConfig(**{k: v for k, v in ng_raw.items() if k in valid_ng})
        )

        return ModProject(
            randomize_enabled=bool(data.get("m", True)),
            randomizer=rcfg,
            difficulty=dcfg,
            experimental=ecfg,
            non_ac_global=ngcfg,
            non_ac_overrides=dict(data.get("ne") or {}),
            part_edits=dict(data.get("pe") or {}),
            starter_ac_slots=list(data["sa"]) if data.get("sa") else None,
            starter_paint_hex=data.get("sp"),
            starter_stash_keys=list(data["ss"]) if data.get("ss") is not None else None,
            shop_tier_overrides=list(data["st"]) if data.get("st") is not None else None,
            unlock_3030_overrides=dict(data.get("u3") or {}),
            hidden_part_overrides=dict(data.get("hp") or {}),
            mission_pay_overrides={str(k): int(v) for k, v in (data.get("mp") or {}).items()},
            arena_pilot_overrides=dict(data.get("ap") or {}),
            opponent_ac_overrides=dict(data.get("oa") or {}),
        )

    if any(text.startswith(p) for p in LEGACY_PREFIXES):
        return ModProject(randomize_enabled=True, randomizer=decode_preset_code(text))

    raise ValueError(
        f"Invalid share code (expected '{SHARE_PREFIX}...', '{PRESET_PREFIX}...', or 'ACSLW2-...')"
    )
