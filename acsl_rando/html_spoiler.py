"""Interactive dark-mode single-file HTML spoiler log & progress tracker."""

from __future__ import annotations

import html
import json
from typing import Dict, List, Tuple

from .hints import get_hidden_part_hint, get_unlock_3030_hint
from .icon_data import ICON_32_DATA_URI
from .logic import RandomizerResult
from .parts_db import CAT_NAMES, GamePartsDatabase, Part
from .preset_code import encode_preset_code
from .spoiler import compute_placement_checksum


_FAST_UNLOCK_HINTS: Dict[int, str] = {
    32: "Arena: Defeat 1 opponent (Fast)",
    33: "Arena: Defeat 3 opponents (Fast)",
    34: "Arena: Defeat 6 opponents (Fast)",
    35: "Arena: Defeat 10 opponents (Fast)",
    47: "Corporate: Clear 5 Mirage missions (Fast)",
    48: "Corporate: Clear 4 Crest missions (Fast)",
    49: "Corporate: Clear 3 Kisaragi missions (Fast)",
}


def format_html_spoiler(db: GamePartsDatabase, res: RandomizerResult) -> str:
    """Render an interactive dark-mode single-file HTML spoiler & tracker."""
    ac = res.starter_ac
    cfg = res.config
    preset_code = encode_preset_code(cfg)
    checksum = compute_placement_checksum(res)
    diff = res.difficulty

    def disp_name(p: Part) -> str:
        tag = res.name_overrides.get(p.key)
        return f"{tag} ({p.name})" if tag and tag != p.name else p.name

    def esc(x: object) -> str:
        return html.escape(str(x), quote=True)

    # Build unified searchable progression rows
    prog_rows: List[Dict[str, str]] = []
    for tier_idx, tparts in enumerate(res.shop_tiers):
        tname = f"Shop Tier {tier_idx}"
        for p in sorted(tparts, key=lambda x: (x.cat, x.pidx)):
            eff_price = res.price_overrides.get(p.key, p.price)
            prog_rows.append({
                "id": f"t{tier_idx}:{p.cat}:{p.pidx}",
                "bucket": f"Tier {tier_idx}",
                "kind": "shop",
                "part": disp_name(p),
                "cat": p.cat_name,
                "orig": "-",
                "where": f"{tname} ({eff_price:,}c)",
            })
    for w_idx, w_mission, w_parts in getattr(res, "extra_shop_waves", ()):
        for p in sorted(w_parts, key=lambda x: (x.cat, x.pidx)):
            eff_price = res.price_overrides.get(p.key, p.price)
            prog_rows.append({
                "id": f"w{w_idx}:{p.cat}:{p.pidx}",
                "bucket": f"Wave {w_idx}",
                "kind": "shop",
                "part": disp_name(p),
                "cat": p.cat_name,
                "orig": "-",
                "where": f"Shop Wave {w_idx} - Mission {w_mission} ({eff_price:,}c)",
            })
    for d_rec, d_mission, p in getattr(res, "drip_shop_unlocks", ()):
        eff_price = res.price_overrides.get(p.key, p.price)
        prog_rows.append({
            "id": f"drip:{d_rec}:{p.cat}:{p.pidx}",
            "bucket": "Drip Shop",
            "kind": "shop",
            "part": disp_name(p),
            "cat": p.cat_name,
            "orig": "-",
            "where": f"[rec {d_rec}] After Mission {d_mission} ({eff_price:,}c)",
        })
    for slot, new_p in res.unlock_3030_map:
        orig = db.parts_by_key[(slot.orig_cat, slot.orig_pidx)]
        eff_mode = res.unlock_3030_modes.get(slot.record_index, slot.mode)
        mstr = "SHOP" if eff_mode != 0 else "REWARD"
        hint = (
            _FAST_UNLOCK_HINTS[slot.record_index]
            if (cfg.fast_unlocks and slot.record_index in _FAST_UNLOCK_HINTS)
            else get_unlock_3030_hint(slot.record_index)
        )
        prog_rows.append({
            "id": f"u3030:{slot.record_index}",
            "bucket": f"3030 {mstr}",
            "kind": "unlock",
            "part": disp_name(new_p),
            "cat": new_p.cat_name,
            "orig": orig.name,
            "where": f"[rec {slot.record_index}] {hint}",
        })
    for orig_p, new_p in res.hidden_map:
        prog_rows.append({
            "id": f"hid:{orig_p.cat}:{orig_p.pidx}",
            "bucket": "Hidden",
            "kind": "hidden",
            "part": disp_name(new_p),
            "cat": new_p.cat_name,
            "orig": orig_p.name,
            "where": get_hidden_part_hint(orig_p.key),
        })

    # Build Starter AC table HTML
    slot_labels = [
        ("Head", ac.head),
        ("Core", ac.core),
        ("Arms", ac.arms),
        ("Legs", ac.legs),
        ("Booster", ac.booster),
        ("FCS", ac.fcs),
        ("Generator", ac.generator),
        ("Radiator", ac.radiator),
        ("Inside", ac.inside),
        ("Extension", ac.extension),
        ("R-Back", ac.r_back),
        ("L-Back", ac.l_back),
        ("R-Arm", ac.r_arm),
        ("L-Arm", ac.l_arm),
    ]
    starter_rows_html = "\n".join(
        f"<tr><td>{esc(lbl)}</td><td><b>{esc(disp_name(p) if p else '(None)')}</b></td>"
        f"<td>{esc(p.cat_name if p else '-')}</td>"
        f"<td>{p.weight if p else 0}</td><td>{p.en_drain if p else 0}</td>"
        f"<td>{res.price_overrides.get(p.key, p.price) if p else 0:,}c</td></tr>"
        for lbl, p in slot_labels
    )

    stash_chips = (
        "".join(f"<span class='chip'>+ {esc(disp_name(p))} ({esc(p.cat_name)})</span>" for p in res.starter_stash)
        if res.starter_stash
        else "<span class='muted'>None</span>"
    )

    diff_card_html = ""
    if diff is not None:
        notes_li = "".join(f"<li>{esc(n)}</li>" for n in diff.notes)
        key_rows = "".join(
            f"<tr><td><code>{esc(k)}</code></td><td>{esc(v)}</td></tr>"
            for k, v in diff.key_part_locations.items()
        )
        diff_card_html = f"""
        <section class='card'>
          <div class='card-hd'><h2>Difficulty Breakdown</h2><span class='badge badge-diff'>{diff.score}/100 &middot; {esc(diff.tier_label)}</span></div>
          <div class='bars'>
            <div class='bar-row'><span>Starter ({diff.starter_score}/35)</span><div class='bar'><i style='width:{min(100, diff.starter_score*100//35)}%'></i></div></div>
            <div class='bar-row'><span>Tier 0 ({diff.tier0_score}/25)</span><div class='bar'><i style='width:{min(100, diff.tier0_score*100//25)}%'></i></div></div>
            <div class='bar-row'><span>Progression ({diff.progression_score}/25)</span><div class='bar'><i style='width:{min(100, diff.progression_score*100//25)}%'></i></div></div>
            <div class='bar-row'><span>Economy ({diff.economy_score}/15)</span><div class='bar'><i style='width:{min(100, diff.economy_score*100//15)}%'></i></div></div>
          </div>
          <ul class='notes'>{notes_li}</ul>
          <table class='compact'><thead><tr><th>Key Part</th><th>Location</th></tr></thead><tbody>{key_rows}</tbody></table>
        </section>
        """

    # Stat delta table (capped cleanly to modified parts)
    stat_rows_html = ""
    if res.stat_deltas:
        srows = []
        for k in sorted(res.stat_deltas.keys()):
            sd = res.stat_deltas[k]
            donor_badge = f" <span class='chip chip-accent'>&larr; {esc(sd.donor_name)}</span>" if sd.donor_name else ""
            dtag = esc(sd.display_name) if sd.display_name != sd.name else ""
            srows.append(
                f"<tr><td><b>{esc(sd.name)}</b></td><td>{dtag}</td><td>{esc(sd.cat_name)}</td>"
                f"<td>{donor_badge} {', '.join(esc(c) for c in sd.changes[:8])}</td></tr>"
            )
        stat_rows_html = f"""
        <section class='card'>
          <div class='card-hd'><h2>Stat Chaos, Ballistics &amp; Musical Chairs ({len(srows)} modified parts)</h2></div>
          <div class='tbl-wrap'><table class='compact'>
            <thead><tr><th>Original Part</th><th>In-Game Tag</th><th>Category</th><th>Modified Stats</th></tr></thead>
            <tbody>{''.join(srows)}</tbody>
          </table></div>
        </section>
        """

    ladder_html = ""
    if res.arena_ladder_summary:
        lrows = "".join(
            f"<tr><td>#{rk}</td><td><b>{esc(pilot)}</b></td><td>{esc(acn)}</td><td class='muted'>#{ork}</td></tr>"
            for rk, pilot, acn, ork in res.arena_ladder_summary
        )
        ladder_html = f"""
        <section class='card'>
          <div class='card-hd'><h2>Shuffled Arena Ladder ({len(res.arena_ladder_summary)} Opponents)</h2></div>
          <div class='tbl-wrap'><table class='compact'>
            <thead><tr><th>New Rank</th><th>Pilot</th><th>AC Name</th><th>Vanilla Rank</th></tr></thead>
            <tbody>{lrows}</tbody>
          </table></div>
        </section>
        """

    tracker_key = f"acsl_ultra_tracker_{checksum}"
    prog_json = json.dumps(prog_rows, ensure_ascii=True).replace("</", "<\\/")
    cat_options = "".join(f"<option value='{esc(c)}'>{esc(c)}</option>" for c in CAT_NAMES)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>BigWhite Tracker - {esc(res.seed)}</title>
<link rel="icon" type="image/png" href="{ICON_32_DATA_URI}" />
<style>
  :root {{
    --bg:#0d1117; --card:#161b22; --border:#30363d; --text:#e6edf3;
    --muted:#8b949e; --accent:#58a6ff; --good:#3fb950; --warn:#d29922; --bad:#f85149;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:24px; background:var(--bg); color:var(--text); font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; font-size:14px; line-height:1.45; }}
  .wrap {{ max-width:1280px; margin:0 auto; display:grid; gap:18px; }}
  .hero {{ background:linear-gradient(135deg,#161b22,#1c2536); border:1px solid var(--border); border-radius:12px; padding:20px; display:flex; flex-wrap:wrap; justify-content:space-between; gap:16px; align-items:center; }}
  .hero h1 {{ margin:0 0 6px 0; font-size:22px; color:#fff; }}
  .meta {{ display:flex; flex-wrap:wrap; gap:10px; align-items:center; color:var(--muted); font-size:13px; }}
  .code-box {{ background:#0d1117; border:1px solid var(--border); padding:6px 10px; border-radius:8px; font-family:ui-monospace,Consolas,monospace; color:var(--accent); max-width:440px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
  button {{ background:#21262d; color:var(--text); border:1px solid var(--border); border-radius:8px; padding:7px 12px; cursor:pointer; font-weight:600; }}
  button:hover {{ border-color:var(--accent); color:#fff; }}
  .grid2 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(360px,1fr)); gap:18px; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:18px; }}
  .card-hd {{ display:flex; justify-content:space-between; align-items:center; gap:10px; margin-bottom:12px; flex-wrap:wrap; }}
  .card-hd h2 {{ margin:0; font-size:17px; color:#fff; }}
  .badge {{ background:#1f6feb33; color:var(--accent); border:1px solid #388bfd66; border-radius:999px; padding:4px 10px; font-size:12px; font-weight:700; }}
  .badge-diff {{ background:#f8514922; color:#ff7b72; border-color:#f8514955; }}
  .chip {{ display:inline-block; background:#21262d; border:1px solid var(--border); border-radius:999px; padding:3px 9px; margin:2px; font-size:12px; }}
  .chip-accent {{ border-color:var(--accent); color:var(--accent); }}
  .muted {{ color:var(--muted); }}
  table {{ width:100%; border-collapse:collapse; }}
  th, td {{ text-align:left; padding:7px 9px; border-bottom:1px solid #21262d; }}
  th {{ color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.04em; background:#0d1117; position:sticky; top:0; }}
  .compact td, .compact th {{ padding:5px 8px; font-size:13px; }}
  .tbl-wrap {{ max-height:460px; overflow:auto; border:1px solid #21262d; border-radius:8px; }}
  .bars {{ display:grid; gap:8px; margin-bottom:12px; }}
  .bar-row {{ display:grid; grid-template-columns:150px 1fr; align-items:center; gap:10px; font-size:12px; color:var(--muted); }}
  .bar {{ height:8px; background:#0d1117; border-radius:999px; overflow:hidden; border:1px solid #21262d; }}
  .bar > i {{ display:block; height:100%; background:linear-gradient(90deg,var(--accent),var(--good)); }}
  .controls {{ display:flex; flex-wrap:wrap; gap:10px; margin-bottom:12px; align-items:center; }}
  input[type=search], select {{ background:#0d1117; color:var(--text); border:1px solid var(--border); border-radius:8px; padding:8px 10px; font-size:13px; }}
  input[type=search] {{ flex:1 1 240px; }}
  .row-done {{ opacity:.45; text-decoration:line-through; }}
  .pill-shop {{ color:var(--accent); font-weight:700; }}
  .pill-unlock {{ color:var(--warn); font-weight:700; }}
  .pill-hidden {{ color:var(--good); font-weight:700; }}
  .notes {{ margin:0 0 12px 18px; padding:0; color:var(--muted); }}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div>
      <h1>Silent Line: Armored Core &mdash; BigWhite Tracker</h1>
      <div class="meta">
        <span>Seed: <b>{esc(res.seed)}</b></span>
        <span>&bull; Preset: <b>{esc(cfg.mode_preset)}</b></span>
        <span>&bull; Physics: <b>{esc(cfg.physics_mode)}</b></span>
        <span>&bull; Checksum: <code>{esc(checksum)}</code></span>
      </div>
    </div>
    <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
      <div class="code-box" id="pcode" title="{esc(preset_code)}">{esc(preset_code)}</div>
      <button onclick="copyPreset()">Copy Preset Code</button>
    </div>
  </header>

  <div class="grid2">
    <section class="card">
      <div class="card-hd">
        <h2>Starting AC</h2>
        <span class="badge">AP {ac.total_ap} &middot; EN +{ac.en_surplus} &middot; Leg {ac.leg_load}/{ac.legs.max_leg_weight}</span>
      </div>
      <table class="compact">
        <thead><tr><th>Slot</th><th>Part</th><th>Cat</th><th>Wt</th><th>EN</th><th>Price</th></tr></thead>
        <tbody>{starter_rows_html}</tbody>
      </table>
      <div style="margin-top:12px;"><b>Garage Stash ({len(res.starter_stash)}):</b> {stash_chips}</div>
    </section>
    {diff_card_html}
  </div>

  <section class="card">
    <div class="card-hd">
      <h2>Interactive Progression Search &amp; Checklist</h2>
      <span class="badge" id="progCount">Loading...</span>
    </div>
    <div class="controls">
      <input type="search" id="q" placeholder="Search part name, codename, mission hint, category..." oninput="renderProg()" />
      <select id="bucketFilter" onchange="renderProg()">
        <option value="all">All Buckets</option>
        <option value="shop">Shop Tiers</option>
        <option value="unlock">ID=3030 Unlocks</option>
        <option value="hidden">67 Hidden Parts</option>
      </select>
      <select id="catFilter" onchange="renderProg()">
        <option value="all">All Categories</option>
        {cat_options}
      </select>
      <label style="display:flex;gap:6px;align-items:center;cursor:pointer;">
        <input type="checkbox" id="hideDone" onchange="renderProg()" /> Hide Checked
      </label>
      <button onclick="resetTracker()">Reset Checks</button>
    </div>
    <div class="tbl-wrap">
      <table>
        <thead><tr><th style="width:42px;">Got</th><th>Bucket</th><th>Part</th><th>Category</th><th>Vanilla Slot</th><th>Location / Hint</th></tr></thead>
        <tbody id="progBody"></tbody>
      </table>
    </div>
  </section>

  {stat_rows_html}
  {ladder_html}
</div>
<script>
const ROWS = {prog_json};
const TRACK_KEY = {json.dumps(tracker_key)};
let checked = {{}};
try {{ checked = JSON.parse(localStorage.getItem(TRACK_KEY) || "{{}}") || {{}}; }} catch(e) {{ checked = {{}}; }}

function saveChecked() {{
  try {{ localStorage.setItem(TRACK_KEY, JSON.stringify(checked)); }} catch(e) {{}}
}}

function copyPreset() {{
  const txt = document.getElementById("pcode").textContent;
  navigator.clipboard?.writeText(txt);
}}

function toggleRow(id) {{
  if (checked[id]) delete checked[id]; else checked[id] = 1;
  saveChecked();
  renderProg();
}}

function resetTracker() {{
  checked = {{}};
  saveChecked();
  renderProg();
}}

function escHtml(s) {{
  return String(s).replace(/[&<>\"']/g, m => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[m]));
}}

function renderProg() {{
  const q = document.getElementById("q").value.trim().toLowerCase();
  const bf = document.getElementById("bucketFilter").value;
  const cf = document.getElementById("catFilter").value;
  const hd = document.getElementById("hideDone").checked;
  const tbody = document.getElementById("progBody");

  let hidTotal = 0, hidGot = 0, unlTotal = 0, unlGot = 0, vis = 0;
  const htmlParts = [];
  for (const r of ROWS) {{
    const isDone = !!checked[r.id];
    if (r.kind === "hidden") {{ hidTotal++; if (isDone) hidGot++; }}
    if (r.kind === "unlock") {{ unlTotal++; if (isDone) unlGot++; }}
    if (bf !== "all" && r.kind !== bf) continue;
    if (cf !== "all" && r.cat !== cf) continue;
    if (hd && isDone) continue;
    if (q) {{
      const hay = (r.bucket + " " + r.part + " " + r.cat + " " + r.orig + " " + r.where).toLowerCase();
      if (!hay.includes(q)) continue;
    }}
    vis++;
    const cls = r.kind === "hidden" ? "pill-hidden" : (r.kind === "unlock" ? "pill-unlock" : "pill-shop");
    htmlParts.push(
      `<tr class="${{isDone ? 'row-done' : ''}}">` +
      `<td><input type="checkbox" ${{isDone ? 'checked' : ''}} onchange="toggleRow('${{escHtml(r.id)}}')" /></td>` +
      `<td class="${{cls}}">${{escHtml(r.bucket)}}</td>` +
      `<td><b>${{escHtml(r.part)}}</b></td>` +
      `<td>${{escHtml(r.cat)}}</td>` +
      `<td class="muted">${{escHtml(r.orig)}}</td>` +
      `<td>${{escHtml(r.where)}}</td></tr>`
    );
  }}
  tbody.innerHTML = htmlParts.join("");
  document.getElementById("progCount").textContent =
    `Showing ${{vis}}/${{ROWS.length}} | Hidden: ${{hidGot}}/${{hidTotal}} | 3030: ${{unlGot}}/${{unlTotal}}`;
}}
renderProg();
</script>
</body>
</html>
"""


def write_html_spoiler(path: str, db: GamePartsDatabase, res: RandomizerResult) -> None:
    content = format_html_spoiler(db, res)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
