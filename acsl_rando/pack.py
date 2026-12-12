"""Tournament Seed Pack generator (CSV + blind dark-mode HTML race lobby sheet)."""

from __future__ import annotations

import csv
from dataclasses import replace
import html
import os
import secrets
from typing import Dict, List, Tuple

from .logic import RandomizerConfig, randomize_game
from .parts_db import GamePartsDatabase
from .preset_code import encode_preset_code
from .spoiler import compute_placement_checksum, write_spoiler


def generate_tournament_pack(
    db: GamePartsDatabase,
    base_config: RandomizerConfig,
    count: int,
    out_dir: str,
    prefix: str = "RACE",
    include_spoilers: bool = False,
) -> Tuple[str, str]:
    """Generate a ready-to-race seed pack (CSV + HTML lobby sheet) in seconds.

    Returns (csv_path, html_path).
    """
    n = max(1, min(50, int(count)))
    clean_prefix = "".join(ch for ch in (prefix or "RACE").upper() if ch.isalnum() or ch in ("-", "_"))[:12] or "RACE"
    os.makedirs(out_dir, exist_ok=True)

    rows: List[Dict[str, str]] = []
    for idx in range(1, n + 1):
        seed = f"{clean_prefix}-{idx:02d}-{secrets.token_hex(2).upper()}"
        cfg = replace(base_config, seed=seed)
        res = randomize_game(db, cfg)
        pcode = encode_preset_code(res.config)
        chk = compute_placement_checksum(res)
        diff = res.difficulty
        wpns = ", ".join(p.name for p in res.starter_ac.arm_back_parts if p.is_weapon) or "(None)"
        rows.append({
            "Match": f"#{idx:02d}",
            "Seed": seed,
            "PresetCode": pcode,
            "DifficultyScore": str(diff.score if diff else 0),
            "DifficultyLabel": diff.tier_label if diff else "UNKNOWN",
            "StarterLegs": res.starter_ac.legs.name,
            "StarterWeapons": wpns,
            "BlindHash": chk,
        })
        if include_spoilers:
            write_spoiler(os.path.join(out_dir, f"{seed}_spoiler.txt"), db, res)

    csv_path = os.path.join(out_dir, "tournament_pack.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "Match",
                "Seed",
                "PresetCode",
                "DifficultyScore",
                "DifficultyLabel",
                "StarterLegs",
                "StarterWeapons",
                "BlindHash",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    html_rows = "\n".join(
        f"<tr><td><b>{html.escape(r['Match'])}</b></td>"
        f"<td><code>{html.escape(r['Seed'])}</code></td>"
        f"<td><b>{html.escape(r['DifficultyScore'])}/100</b> ({html.escape(r['DifficultyLabel'])})</td>"
        f"<td>{html.escape(r['StarterLegs'])}</td>"
        f"<td>{html.escape(r['StarterWeapons'])}</td>"
        f"<td><code>{html.escape(r['BlindHash'])}</code></td>"
        f"<td><button onclick=\"navigator.clipboard?.writeText('{html.escape(r['PresetCode'], quote=True)}')\">Copy Code</button></td></tr>"
        for r in rows
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8" />
<title>Silent Line Tournament Pack ({n} Seeds)</title>
<style>
  body {{ margin:24px; background:#0d1117; color:#e6edf3; font-family:system-ui,sans-serif; font-size:14px; }}
  .wrap {{ max-width:1180px; margin:0 auto; background:#161b22; border:1px solid #30363d; border-radius:12px; padding:20px; }}
  h1 {{ margin:0 0 8px 0; font-size:20px; }}
  p {{ color:#8b949e; margin:0 0 16px 0; }}
  table {{ width:100%; border-collapse:collapse; }}
  th, td {{ padding:8px 10px; border-bottom:1px solid #21262d; text-align:left; }}
  th {{ color:#8b949e; font-size:12px; text-transform:uppercase; }}
  button {{ background:#21262d; color:#e6edf3; border:1px solid #30363d; border-radius:6px; padding:5px 10px; cursor:pointer; }}
  button:hover {{ border-color:#58a6ff; }}
</style></head><body><div class="wrap">
  <h1>BigWhite &mdash; Tournament Seed Pack ({n} Races)</h1>
  <p>Preset: <b>{html.escape(base_config.mode_preset)}</b> &bull; Physics: <b>{html.escape(base_config.physics_mode)}</b> &bull; Spoiled placements omitted for fair racing.</p>
  <table>
    <thead><tr><th>Race</th><th>Seed</th><th>Difficulty</th><th>Starter Legs</th><th>Starter Weapons</th><th>Blind Hash</th><th>Share</th></tr></thead>
    <tbody>{html_rows}</tbody>
  </table>
</div></body></html>
"""
    html_path = os.path.join(out_dir, "tournament_pack.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_doc)

    return csv_path, html_path
