"""AC paint theme generator for Starter AC and Arena/Mission opponent ACs (80-byte color block)."""

from __future__ import annotations

import colorsys
import random
from typing import Dict, Optional, Tuple

from .parts_db import PAINT_THEMES


Rgb = Tuple[int, int, int]
Section5 = Tuple[Rgb, Rgb, Rgb, Rgb, Rgb]  # Base, Aid, Optional, Detail, Joint

# Classic & inspired Armored Core / mecha paint themes
_THEME_PALETTES: Dict[str, Section5] = {
    "gundam": (
        (228, 232, 238),  # Base: pearl white
        (28, 72, 178),    # Aid: cobalt blue
        (192, 32, 36),    # Optional: crimson
        (235, 192, 36),   # Detail: V-fin gold
        (64, 68, 76),     # Joint: gunmetal
    ),
    "nineball": (
        (178, 22, 26),    # Base: Nine-Ball crimson
        (28, 28, 32),     # Aid: obsidian black
        (225, 225, 228),  # Optional: silver white
        (235, 195, 42),   # Detail: amber gold
        (58, 58, 66),     # Joint: dark steel
    ),
    "eva01": (
        (106, 48, 156),   # Base: Unit-01 violet
        (56, 212, 72),    # Aid: neon slime green
        (28, 28, 38),     # Optional: charcoal
        (236, 132, 24),   # Detail: pylon orange
        (46, 46, 56),     # Joint: dark armor
    ),
    "white_glint": (
        (238, 240, 244),  # Base: porcelain white
        (206, 212, 220),  # Aid: cool off-white
        (92, 100, 114),   # Optional: slate
        (56, 198, 235),   # Detail: primal-armor cyan
        (52, 56, 64),     # Joint: graphite
    ),
    "stealth": (
        (24, 26, 30),     # Base: matte black
        (42, 46, 52),     # Aid: tactical charcoal
        (68, 74, 82),     # Optional: tungsten gray
        (210, 38, 42),    # Detail: crimson optics
        (18, 20, 24),     # Joint: black iron
    ),
    "gold_royal": (
        (214, 172, 48),   # Base: imperial gold
        (168, 122, 28),   # Aid: bronze gold
        (24, 34, 78),     # Optional: royal navy
        (238, 234, 218),  # Detail: ivory filigree
        (58, 52, 44),     # Joint: oiled bronze
    ),
    "cyberpunk": (
        (22, 18, 44),     # Base: midnight indigo
        (238, 36, 148),   # Aid: hot magenta
        (32, 224, 228),   # Optional: electric cyan
        (242, 226, 42),   # Detail: acid yellow
        (44, 40, 68),     # Joint: slate violet
    ),
    "military": (
        (78, 92, 58),     # Base: olive drab
        (134, 122, 86),   # Aid: desert khaki
        (54, 62, 44),     # Optional: forestshadow
        (206, 118, 28),   # Detail: hazard orange
        (44, 46, 40),     # Joint: parkerized steel
    ),
}


def _clamp_byte(v: int) -> int:
    return max(0, min(255, int(v)))


def _hsv_rgb(h: float, s: float, v: float) -> Rgb:
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))
    return _clamp_byte(round(r * 255)), _clamp_byte(round(g * 255)), _clamp_byte(round(b * 255))


def _jitter_rgb(rgb: Rgb, rng: random.Random, spread: int = 8) -> Rgb:
    return (
        _clamp_byte(rgb[0] + rng.randint(-spread, spread)),
        _clamp_byte(rgb[1] + rng.randint(-spread, spread)),
        _clamp_byte(rgb[2] + rng.randint(-spread, spread)),
    )


def _pack_section(sec: Section5) -> bytes:
    buf = bytearray()
    for r, g, b in sec:
        buf.extend((r, g, b))
    buf.append(0x00)
    return bytes(buf)


def generate_paint_bytes(theme: str, rng: random.Random) -> Optional[bytes]:
    """Generate an 80-byte paint block (General, Head, Core, Arms, Legs), or None for vanilla."""
    t = (theme or "vanilla").strip().lower()
    if t not in PAINT_THEMES:
        raise ValueError(f"Unknown paint_theme: {theme!r}")
    if t == "vanilla":
        return None

    if t == "random":
        h0 = rng.random()
        base = _hsv_rgb(h0, rng.uniform(0.35, 0.85), rng.uniform(0.32, 0.90))
        aid = _hsv_rgb(h0 + rng.choice((0.08, 0.33, 0.50)), rng.uniform(0.45, 0.90), rng.uniform(0.30, 0.92))
        opt = _hsv_rgb(h0 + rng.uniform(0.15, 0.85), rng.uniform(0.20, 0.80), rng.uniform(0.22, 0.88))
        det = _hsv_rgb(h0 + 0.50 + rng.uniform(-0.1, 0.1), rng.uniform(0.70, 1.0), rng.uniform(0.75, 0.98))
        jnt_v = rng.randint(36, 86)
        jnt = (jnt_v, jnt_v, _clamp_byte(jnt_v + rng.randint(-6, 10)))
        master: Section5 = (base, aid, opt, det, jnt)
        spread = 14
    else:
        master = _THEME_PALETTES[t]
        spread = 6

    out = bytearray()
    out.extend(_pack_section(master))
    for _part_idx in range(4):
        tweaked: Section5 = (
            _jitter_rgb(master[0], rng, spread),
            _jitter_rgb(master[1], rng, spread),
            _jitter_rgb(master[2], rng, spread),
            _jitter_rgb(master[3], rng, max(3, spread // 2)),
            master[4],
        )
        out.extend(_pack_section(tweaked))
    assert len(out) == 80
    return bytes(out)
