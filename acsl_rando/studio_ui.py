"""Single-file Dark-Mode Web Studio HTML/CSS/JS bundle for BigWhite."""

from __future__ import annotations

from .icon_data import ICON_32_DATA_URI, ICON_64_DATA_URI


_RAW_STUDIO_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>BigWhite &mdash; Silent Line Editor, Difficulty &amp; Randomizer</title>
<link rel="icon" type="image/png" href="__ICON_32__" />
<style>
  :root {
    --bg:#0b0f17; --bg2:#111723; --card:#161e2e; --card2:#1c263b;
    --border:#2a354d; --text:#e6edf7; --muted:#8f9bb3;
    --accent:#58a6ff; --accent2:#7c3aed; --good:#3fb950; --warn:#d29922; --bad:#f85149;
  }
  * { box-sizing:border-box; }
  body {
    margin:0; background:var(--bg); color:var(--text);
    font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; font-size:13.5px; line-height:1.45;
  }
  .topbar {
    position:sticky; top:0; z-index:20;
    background:rgba(11,15,23,.96); backdrop-filter:blur(8px);
    border-bottom:1px solid var(--border); padding:10px 18px;
    display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between;
  }
  .brand { font-size:17px; font-weight:800; letter-spacing:.02em; color:#fff; display:flex; align-items:center; gap:8px; }
  .pill {
    font-size:11px; font-weight:700; padding:2px 8px; border-radius:999px;
    background:#1f6feb33; color:var(--accent); border:1px solid #388bfd55;
  }
  .pill-good { background:#23863633; color:var(--good); border-color:#3fb95066; }
  .pill-bad { background:#da363333; color:var(--bad); border-color:#f8514966; }
  .pill-warn { background:#9e6a0333; color:var(--warn); border-color:#d2992266; }
  .bar-group { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
  input[type=text], input[type=number], input[type=search], select, textarea {
    background:#0c111b; color:var(--text); border:1px solid var(--border);
    border-radius:7px; padding:6px 9px; font-size:13px; font-family:inherit;
  }
  input:focus, select:focus, textarea:focus { outline:none; border-color:var(--accent); }
  button {
    background:#212b40; color:var(--text); border:1px solid var(--border);
    border-radius:7px; padding:6px 12px; cursor:pointer; font-weight:600; font-size:13px;
  }
  button:hover { border-color:var(--accent); color:#fff; }
  button.primary { background:linear-gradient(135deg,#2563eb,#1d4ed8); border-color:#3b82f6; color:#fff; }
  button.primary:hover { filter:brightness(1.12); }
  button.danger { background:#3b1820; border-color:#7f1d1d; color:#fda4af; }
  .tabs {
    display:flex; flex-wrap:wrap; gap:6px; padding:10px 18px;
    background:var(--bg2); border-bottom:1px solid var(--border);
  }
  .tab-btn {
    background:transparent; border:1px solid transparent; color:var(--muted); padding:7px 14px; border-radius:8px;
  }
  .tab-btn.active { background:var(--card2); border-color:var(--border); color:#fff; }
  .main { max-width:1440px; margin:0 auto; padding:18px; display:grid; gap:16px; }
  .tab-pane { display:none; gap:16px; }
  .tab-pane.active { display:grid; }
  .grid2 { display:grid; grid-template-columns:repeat(auto-fit,minmax(420px,1fr)); gap:16px; }
  .grid3 { display:grid; grid-template-columns:repeat(auto-fit,minmax(290px,1fr)); gap:14px; }
  .split-main { display:grid; grid-template-columns:minmax(0,1.4fr) minmax(360px,1fr); gap:16px; align-items:start; }
  @media (max-width:980px) { .split-main { grid-template-columns:1fr; } }
  .card {
    background:var(--card); border:1px solid var(--border); border-radius:11px; padding:16px;
  }
  .card h3 { margin:0 0 10px 0; font-size:15px; color:#fff; display:flex; justify-content:space-between; align-items:center; gap:8px; }
  .sub { color:var(--muted); font-size:12px; }
  .form-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:10px; }
  .field { display:flex; flex-direction:column; gap:4px; }
  .field label { font-size:11.5px; color:var(--muted); font-weight:600; text-transform:uppercase; letter-spacing:.03em; }
  .checks { display:flex; flex-wrap:wrap; gap:10px 18px; margin-top:8px; }
  .checks label { display:flex; align-items:center; gap:6px; cursor:pointer; font-size:13px; }
  .tbl-wrap { max-height:500px; overflow:auto; border:1px solid var(--border); border-radius:8px; }
  table { width:100%; border-collapse:collapse; }
  th, td { padding:6px 8px; border-bottom:1px solid #1f293d; text-align:left; font-size:12.5px; }
  th { position:sticky; top:0; background:#0f1521; color:var(--muted); font-size:11px; text-transform:uppercase; z-index:2; }
  tr.click-row { cursor:pointer; }
  tr.click-row:hover { background:#1d2840; }
  tr.sel-row { background:#223254 !important; }
  .meter { height:9px; background:#0c111b; border:1px solid var(--border); border-radius:999px; overflow:hidden; margin-top:4px; }
  .meter > i { display:block; height:100%; background:linear-gradient(90deg,var(--accent),var(--good)); transition:width .15s; }
  .meter.bad > i { background:var(--bad); }
  .slider-row { display:grid; grid-template-columns:165px 1fr 68px; gap:10px; align-items:center; margin-bottom:8px; }
  .swatch-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(110px,1fr)); gap:10px; }
  .swatch { background:#0c111b; border:1px solid var(--border); border-radius:8px; padding:8px; display:flex; flex-direction:column; gap:6px; align-items:center; }
  .swatch input[type=color] { width:100%; height:34px; border:none; background:none; cursor:pointer; }
  .logbox {
    background:#090d14; border:1px solid var(--border); border-radius:8px; padding:10px;
    font-family:ui-monospace,Consolas,monospace; font-size:12px; color:#b8c7e0; white-space:pre-wrap; max-height:220px; overflow:auto;
  }
  .banner {
    background:linear-gradient(135deg,#17233a,#1b2842); border:1px solid #388bfd66; border-radius:10px;
    padding:10px 14px; display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px;
  }
  .steps-strip { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:10px; margin-bottom:12px; }
  .step-box { background:#0c111b; border:1px solid var(--border); border-radius:8px; padding:10px 12px; font-size:12.5px; }
  .step-box.done { border-color:#3fb95066; }
  .toast {
    position:fixed; bottom:18px; right:18px; background:#1c273d; color:#fff;
    border:1px solid var(--accent); padding:10px 14px; border-radius:9px; display:none; z-index:50; box-shadow:0 8px 24px rgba(0,0,0,.45);
  }
</style>
</head>
<body>
<header class="topbar">
  <div class="bar-group">
    <div class="brand"><img src="__ICON_64__" alt="Big White" width="30" height="30" style="border-radius:6px;border:1px solid #2a354d;image-rendering:pixelated;" /> BIGWHITE <span class="sub" style="font-weight:500;">Silent Line Studio</span> <span class="pill" id="verPill">v4.0.0</span></div>
    <select id="engineModeSel" onchange="toggleRandomizeMode()">
      <option value="1">Mode: Randomizer + Editor</option>
      <option value="0">Mode: Pure Editor (Vanilla Base)</option>
    </select>
    <span class="pill" id="legalPill">No ISO loaded</span>
  </div>
  <div class="bar-group">
    <input type="text" id="isoPathInp" placeholder="Pick your clean Silent Line (USA).iso" style="width:300px;" />
    <button onclick="browseFile('iso','isoPathInp')">Browse ISO</button>
    <button onclick="loadIsoFromInput()">Load ISO</button>
    <button class="danger" onclick="resetEdits('all')">Reset All Edits</button>
    <button class="primary" onclick="goTab('build')">Build ISO &rarr;</button>
  </div>
</header>

<nav class="tabs" id="tabBar">
  <button class="tab-btn active" data-tab="rando" onclick="goTab('rando')">1. Randomizer &amp; Presets</button>
  <button class="tab-btn" data-tab="diff" onclick="goTab('diff')">2. Difficulty &amp; Enemies</button>
  <button class="tab-btn" data-tab="parts" onclick="goTab('parts')">3. Parts Editor (428)</button>
  <button class="tab-btn" data-tab="starter" onclick="goTab('starter')">4. Starter AC &amp; Paint</button>
  <button class="tab-btn" data-tab="arena" onclick="goTab('arena')">5. Arena &amp; Opponents</button>
  <button class="tab-btn" data-tab="prog" onclick="goTab('prog')">6. Missions &amp; Progression</button>
  <button class="tab-btn" data-tab="build" onclick="goTab('build')">7. Build &amp; Export</button>
</nav>

<main class="main">
  <div class="banner" id="restoreBanner" style="display:none;">
    <span>Welcome back! You have auto-saved tweaks from your previous BigWhite session in this browser.</span>
    <div class="bar-group">
      <button class="primary" onclick="restoreAutoSave()">Restore Last Session</button>
      <button onclick="discardAutoSave()">Start Fresh</button>
    </div>
  </div>

  <!-- TAB 1: RANDOMIZER & PRESETS -->
  <section class="tab-pane active" id="tab-rando">
    <div class="card">
      <h3>Quick Start &amp; Share Codes <span class="pill" id="diffScoreBadge">Score: -</span></h3>
      <div class="steps-strip">
        <div class="step-box" id="qsStep1"><b>1. Pick Clean ISO</b><div class="sub">Click <b>Browse ISO</b> at the top &amp; choose your USA Silent Line ISO (original file is never changed).</div></div>
        <div class="step-box" id="qsStep2"><b>2. Pick &amp; Tweak</b><div class="sub">Choose a Mode / Difficulty Preset or edit parts, starter AC, missions &amp; opponents across tabs.</div></div>
        <div class="step-box" id="qsStep3"><b>3. Build ISO</b><div class="sub">Open <b>Build &amp; Export</b> and generate your patched ISO for PCSX2 or hardware.</div></div>
      </div>
      <div class="bar-group" style="margin-bottom:8px;">
        <div class="field"><label>Seed</label><input type="text" id="seedInp" style="width:150px;" onchange="pushRandoPatch({seed:this.value})" /></div>
        <button style="margin-top:16px;" onclick="rollNewSeed()">New Seed</button>
        <div class="field"><label>Curated Mode Preset</label>
          <select id="modePresetSel"></select>
        </div>
        <button class="primary" style="margin-top:16px;" onclick="applyModePresetClick()">Apply Mode Preset</button>
        <div class="field" style="flex:1;min-width:240px;"><label>Share Code (BIGWHITE-...)</label><input type="text" id="shareCodeInp" style="width:100%;" /></div>
        <button style="margin-top:16px;" onclick="copyShareCode()">Copy Code</button>
        <button style="margin-top:16px;" onclick="importShareCode()">Load Code</button>
      </div>
      <div class="sub" id="modePresetDesc"></div>
      <div class="sub" style="margin-top:4px;">One Share Code packs your seed, randomizer options, difficulty sliders, and custom edits &mdash; paste it straight into Discord (zero files needed).</div>
    </div>

    <div class="grid2">
      <div class="card">
        <h3>Progression &amp; Chaos Options</h3>
        <div class="form-grid">
          <div class="field"><label>Shop Curve</label><select id="r_shop_curve" onchange="pushRandoSel(this,'shop_curve')"></select></div>
          <div class="field"><label>Shop Tier Pace</label><select id="r_shop_tier_pace" onchange="pushRandoSel(this,'shop_tier_pace')"></select></div>
          <div class="field"><label>Economy Mode</label><select id="r_economy_mode" onchange="pushRandoSel(this,'economy_mode')"></select></div>
          <div class="field"><label>Starter Legs</label><select id="r_starter_leg_type" onchange="pushRandoSel(this,'starter_leg_type')"></select></div>
          <div class="field"><label>Starter Archetype</label><select id="r_starter_archetype" onchange="pushRandoSel(this,'starter_archetype')"></select></div>
          <div class="field"><label>Manufacturer Bias</label><select id="r_manufacturer" onchange="pushRandoSel(this,'manufacturer')"></select></div>
          <div class="field"><label>Paint Theme</label><select id="r_paint_theme" onchange="pushRandoSel(this,'paint_theme')"></select></div>
          <div class="field"><label>Min EN Surplus</label><input type="number" id="r_en_margin" onchange="pushRandoNum(this,'en_margin')" /></div>
          <div class="field"><label>Starter Stash (0-12)</label><input type="number" min="0" max="12" id="r_starter_stash_count" onchange="pushRandoNum(this,'starter_stash_count')" /></div>
          <div class="field"><label>Frame Chaos</label><select id="r_frame_chaos" onchange="pushRandoSel(this,'frame_chaos')"></select></div>
          <div class="field"><label>Weapon Chaos</label><select id="r_weapon_chaos" onchange="pushRandoSel(this,'weapon_chaos')"></select></div>
          <div class="field"><label>FCS Chaos</label><select id="r_fcs_chaos" onchange="pushRandoSel(this,'fcs_chaos')"></select></div>
          <div class="field"><label>Weapon Musical Chairs</label><select id="r_weapon_stat_shuffle" onchange="pushRandoSel(this,'weapon_stat_shuffle')"></select></div>
          <div class="field"><label>Ballistics Mode</label><select id="r_ballistics_mode" onchange="pushRandoSel(this,'ballistics_mode')"></select></div>
          <div class="field"><label>Physics Tempo</label><select id="r_physics_mode" onchange="pushRandoSel(this,'physics_mode')"></select></div>
          <div class="field"><label>In-Game Name Tags</label><select id="r_name_tag_mode" onchange="pushRandoSel(this,'name_tag_mode')"></select></div>
          <div class="field"><label>Ammo Mode</label><select id="r_ammo_mode" onchange="pushRandoSel(this,'ammo_mode')"></select></div>
          <div class="field"><label>OP Slot Mode</label><select id="r_op_slot_mode" onchange="pushRandoSel(this,'op_slot_mode')"></select></div>
        </div>
        <div class="checks">
          <label><input type="checkbox" id="c_respect_shop_quantities" onchange="pushRandoChk(this,'respect_shop_quantities')" /> Tier 0 Category Minimums</label>
          <label><input type="checkbox" id="c_weighted_tiers" onchange="pushRandoChk(this,'weighted_tiers')" /> Weighted Tiers</label>
          <label><input type="checkbox" id="c_starter_back_second_copy" onchange="pushRandoChk(this,'starter_back_second_copy')" /> Starter Back 2nd Copy</label>
          <label><input type="checkbox" id="c_op_intensify_hidden_only" onchange="pushRandoChk(this,'op_intensify_hidden_only')" /> OP-I Hidden Only</label>
          <label><input type="checkbox" id="c_shuffle_unlock_modes" onchange="pushRandoChk(this,'shuffle_unlock_modes')" /> Shuffle 3030 Modes</label>
          <label><input type="checkbox" id="c_fast_unlocks" onchange="pushRandoChk(this,'fast_unlocks')" /> Fast Unlocks</label>
          <label><input type="checkbox" id="c_start_with_opi" onchange="pushRandoChk(this,'start_with_opi')" /> Start w/ OP-INTENSIFY</label>
          <label><input type="checkbox" id="c_require_lockon_weapon" onchange="pushRandoChk(this,'require_lockon_weapon')" /> Require Lock-On Gun</label>
          <label><input type="checkbox" id="c_randomize_starter_extras" onchange="pushRandoChk(this,'randomize_starter_extras')" /> Random Extras</label>
          <label><input type="checkbox" id="c_randomize_arena_acs" onchange="pushRandoChk(this,'randomize_arena_acs')" /> Shuffle Arena/EX ACs</label>
          <label><input type="checkbox" id="c_randomize_arena_paint" onchange="pushRandoChk(this,'randomize_arena_paint')" /> Random Opponent Paint</label>
          <label><input type="checkbox" id="c_randomize_mission_acs" onchange="pushRandoChk(this,'randomize_mission_acs')" /> Shuffle 31 Mission ACs</label>
          <label><input type="checkbox" id="c_shuffle_arena_ranks" onchange="pushRandoChk(this,'shuffle_arena_ranks')" /> Shuffle Arena Ranks</label>
        </div>
      </div>

      <div class="card">
        <h3>Live Compiled Starter &amp; Tools</h3>
        <div class="logbox" id="starterSummaryBox">Waiting for ISO...</div>
        <div class="bar-group" style="margin-top:12px;">
          <button onclick="runHunter('hardest')">Hunt Hardest (40x)</button>
          <button onclick="runHunter('easiest')">Hunt Easiest (40x)</button>
        </div>
        <hr style="border:none;border-top:1px solid var(--border);margin:14px 0;" />
        <h3>Tournament Seed Pack Generator</h3>
        <div class="bar-group">
          <input type="number" id="packCountInp" value="8" min="1" max="50" style="width:70px;" />
          <input type="text" id="packPrefixInp" value="RACE" style="width:90px;" />
          <input type="text" id="packDirInp" placeholder="Pack output folder" style="flex:1;min-width:160px;" />
          <button onclick="makeTournamentPack()">Make Pack</button>
        </div>
      </div>
    </div>
  </section>

  <!-- TAB 2: DIFFICULTY & ENEMIES -->
  <section class="tab-pane" id="tab-diff">
    <div class="grid2">
      <div class="card">
        <h3>Global Difficulty Scaling <span class="pill" id="diffPresetPill">standard</span></h3>
        <div class="bar-group" style="margin-bottom:12px;">
          <select id="diffPresetSel"></select>
          <button class="primary" onclick="applyDiffPresetClick()">Apply Difficulty Preset</button>
          <button onclick="applyCustomDifficulty()">Apply Sliders</button>
        </div>
        <div id="diffSlidersWrap"></div>
        <div class="form-grid" style="margin-top:10px;">
          <div class="field"><label>Enemy AC OP-INTENSIFY</label>
            <select id="d_enemy_ac_opi" onchange="applyCustomDifficulty()"></select>
          </div>
          <div class="field"><label>Enemy AC AI Brain</label>
            <select id="d_enemy_ac_ai" onchange="applyCustomDifficulty()"></select>
          </div>
        </div>
      </div>
      <div class="card">
        <h3>Enemy Architecture &amp; Coverage Notes</h3>
        <p class="sub">
          <b>Live Combat Mirroring:</b> Weapon damage, ammo, reload, heat, ammo cost, velocity, and range edits automatically patch <b>both</b> Garage OTH files and Silent Line's in-mission weapon tables (<code>BND 45600 / 46600 / 47000 / 47300 / 48000</code>).
        </p>
        <p class="sub">
          <b>53 Arena/EX + 31 Mission ACs:</b> Supports full 14-part loadout editing, paint editing, Optional Parts &amp; <code>OP-INTENSIFY</code> bitmask control (<code>0x70..0x77</code>), and 5,120-byte AI profile swapping (<code>0x80..0x1480</code>).
        </p>
        <p class="sub">
          <b>Non-AC Enemies (Big Whites, MTs, Bosses):</b> Use per-stage model bundles (<code>BND 4001..4059</code>) and mission scripts (<code>BND 5001..5399</code>). Tune difficulty via <b>Weapon Damage / Player AP / Player Defense / Ammo Cost / Mission Pay</b> multipliers so every encounter scales safely without PS2 RAM crashes.
        </p>
      </div>
    </div>
  </section>

  <!-- TAB 3: PARTS EDITOR (428) -->
  <section class="tab-pane" id="tab-parts">
    <div class="split-main">
      <div class="card">
        <h3>All 428 Playable Parts <span class="sub" id="partsCountLbl">428</span></h3>
        <div class="bar-group" style="margin-bottom:10px;">
          <input type="search" id="partSearchInp" placeholder="Search name, type, or model..." style="flex:1;" oninput="renderPartsTable()" />
          <select id="partCatFilter" onchange="renderPartsTable()"><option value="-1">All Categories</option></select>
          <label style="display:flex;gap:5px;align-items:center;"><input type="checkbox" id="partModOnly" onchange="renderPartsTable()" /> Edited Only</label>
        </div>
        <div class="tbl-wrap">
          <table>
            <thead><tr><th>Cat</th><th>Name</th><th>Price</th><th>Wt</th><th>EN</th><th>Key Stat</th></tr></thead>
            <tbody id="partsTblBody"></tbody>
          </table>
        </div>
      </div>
      <div class="card">
        <h3>Part Inspector <button class="danger" onclick="resetSelectedPart()">Reset Part</button></h3>
        <div id="partInspectorBody" class="sub">Click any part on the left to inspect or edit all OTH &amp; Combat BND values.</div>
      </div>
    </div>
  </section>

  <!-- TAB 4: STARTER AC & PAINT -->
  <section class="tab-pane" id="tab-starter">
    <div class="grid2">
      <div class="card">
        <h3>Starter AC Loadout (14 Slots) <button class="danger" onclick="resetEdits('starter')">Reset Starter</button></h3>
        <div id="starterLegalityMeters" style="margin-bottom:12px;"></div>
        <div class="form-grid" id="starterSlotsGrid"></div>
      </div>
      <div class="card">
        <h3>Starter Paint (80-Byte RGB) &amp; Garage Stash</h3>
        <div class="swatch-grid" id="starterPaintGrid"></div>
        <div class="bar-group" style="margin-top:10px;">
          <select id="starterPaintPresetSel"></select>
          <button onclick="applyStarterPaintTheme()">Apply Paint Theme</button>
          <button class="primary" onclick="saveStarterPaint()">Save Custom RGB</button>
        </div>
        <hr style="border:none;border-top:1px solid var(--border);margin:14px 0;" />
        <h3>Starting Garage Stash (<span id="stashLenLbl">0</span>/12)</h3>
        <div class="bar-group" style="margin-bottom:8px;">
          <select id="stashAddSel" style="flex:1;"></select>
          <button onclick="addStashPart()">+ Add Part</button>
        </div>
        <div id="stashListWrap" style="display:flex;flex-wrap:wrap;gap:6px;"></div>
      </div>
    </div>
  </section>

  <!-- TAB 5: ARENA & OPPONENTS -->
  <section class="tab-pane" id="tab-arena">
    <div class="bar-group">
      <button class="primary" onclick="showArenaSub('ladder')">41 Arena Ladder Pilots (BND 7000 / 7100..7140)</button>
      <button onclick="showArenaSub('opponents')">84 Opponent AC Editor (53 Arena/EX + 31 Mission)</button>
      <button class="danger" onclick="resetEdits('arena')">Reset Ladder Edits</button>
      <button class="danger" onclick="resetEdits('opponents')">Reset Opponent Edits</button>
    </div>

    <div id="arenaLadderSub" class="split-main">
      <div class="card">
        <h3>Arena Ladder (#1 A-1 to #41 E-21)</h3>
        <div class="tbl-wrap">
          <table>
            <thead><tr><th>Rank</th><th>Pilot</th><th>AC Name</th><th>Prize</th><th>Orig Rank</th></tr></thead>
            <tbody id="arenaLadderBody"></tbody>
          </table>
        </div>
      </div>
      <div class="card">
        <h3>Pilot &amp; Bio Inspector</h3>
        <div id="arenaPilotInspector" class="sub">Select any rank row to edit Pilot Name, AC Name, Prize Money, and Bio text.</div>
      </div>
    </div>

    <div id="arenaOpponentsSub" class="split-main" style="display:none;">
      <div class="card">
        <h3>All 84 Opponent ACs</h3>
        <div class="bar-group" style="margin-bottom:8px;">
          <input type="search" id="oppSearchInp" placeholder="Search pilot, AC, or BND ID..." style="flex:1;" oninput="renderOpponentsTable()" />
        </div>
        <div class="tbl-wrap">
          <table>
            <thead><tr><th>BND</th><th>Group / Label</th><th>Head / Core / Legs</th><th>OP-I</th></tr></thead>
            <tbody id="oppTblBody"></tbody>
          </table>
        </div>
      </div>
      <div class="card">
        <h3>Opponent AC Loadout, OP-I &amp; AI</h3>
        <div id="oppInspectorBody" class="sub">Select any Arena/EX or Mission AC on the left.</div>
      </div>
    </div>
  </section>

  <!-- TAB 6: MISSIONS & PROGRESSION -->
  <section class="tab-pane" id="tab-prog">
    <div class="grid2">
      <div class="card">
        <h3>34 Missions Base Payout (BND 2000) <button class="danger" onclick="resetEdits('missions')">Reset Missions</button></h3>
        <div class="tbl-wrap">
          <table>
            <thead><tr><th>Idx</th><th>Mission Title</th><th>Vanilla Pay</th><th>Effective Pay (Editable)</th></tr></thead>
            <tbody id="missionsBody"></tbody>
          </table>
        </div>
      </div>
      <div class="card">
        <h3>Unlocks (27), Hidden Parts (67) &amp; Shop Tiers</h3>
        <div class="bar-group" style="margin-bottom:8px;">
          <select id="progViewSel" onchange="renderProgressionEditor()">
            <option value="unlocks">ID=3030 Progression Unlocks (27)</option>
            <option value="hidden">Mission Hidden / Performance (67)</option>
            <option value="t0">Shop Tier 0</option>
            <option value="t1">Shop Tier 1</option>
            <option value="t2">Shop Tier 2</option>
          </select>
          <input type="search" id="progSearchInp" placeholder="Search..." style="flex:1;" oninput="renderProgressionEditor()" />
        </div>
        <div class="tbl-wrap">
          <table>
            <thead><tr><th>Slot / Vanilla</th><th>Target Part</th><th>Details</th></tr></thead>
            <tbody id="progTblBody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <!-- TAB 7: BUILD & EXPORT -->
  <section class="tab-pane" id="tab-build">
    <div class="card">
      <h3>Build Patched ISO &amp; Export Trackers</h3>
      <div class="bar-group" style="margin-bottom:10px;">
        <div class="field" style="flex:1;"><label>Output ISO Path</label><input type="text" id="outIsoInp" style="width:100%;" /></div>
        <button style="margin-top:16px;" onclick="browseFile('out','outIsoInp')">Save As...</button>
        <button class="primary" style="margin-top:16px;padding:8px 18px;" onclick="startBuildIso()">Generate Patched ISO</button>
      </div>
      <div class="checks" style="margin-bottom:12px;">
        <label><input type="checkbox" id="c_html_spoiler" onchange="pushRandoChk(this,'html_spoiler')" /> Interactive HTML Tracker (_spoiler.html)</label>
        <label><input type="checkbox" id="c_json_spoiler" onchange="pushRandoChk(this,'json_spoiler')" /> JSON Spoiler Export (_spoiler.json)</label>
        <label><input type="checkbox" id="c_no_spoiler" onchange="pushRandoChk(this,'no_spoiler')" /> Spoiler-Free Race Mode (_race.txt only)</label>
      </div>
      <div class="meter" style="height:14px;"><i id="buildBarFill" style="width:0%;"></i></div>
      <div class="sub" id="buildStatusLbl" style="margin:6px 0 10px 0;">Ready.</div>
      <div class="logbox" id="buildLogBox">Patch notes: Outputs use PCSX2 disc ID ACSL_RND.01 + Volume Label BIGWHITE_&lt;SEED&gt; so saves/entries stay separated from vanilla Silent Line. Your clean ISO is never modified.</div>
    </div>

    <div class="card">
      <h3>Optional: Save or Load a Mod File (.bwmod)</h3>
      <div class="bar-group" style="margin-bottom:8px;">
        <button onclick="saveProjectDialog()">Save Mod File</button>
        <button onclick="loadProjectDialog()">Load Mod File</button>
      </div>
      <div class="sub">Most players just copy-paste a <b>BIGWHITE-... Share Code</b> on Tab 1. Only save a <code>.bwmod</code> file if you're building a massive overhaul mod to archive locally.</div>
    </div>
  </section>
</main>

<div class="toast" id="toastBox"></div>

<script>
const AUTOSAVE_KEY = 'bigwhite_autosave_v4';
let ST = null;
let selPartKey = null;
let selArenaRank = 0;
let selOppBid = null;
let buildPollTimer = null;

function saveAutoSave() {
  try {
    if (ST && ST.project) localStorage.setItem(AUTOSAVE_KEY, JSON.stringify(ST.project));
  } catch (e) {}
}
function checkAutoSaveBanner() {
  try {
    const raw = localStorage.getItem(AUTOSAVE_KEY);
    if (!raw || !ST || !ST.project) return;
    if (raw !== JSON.stringify(ST.project)) {
      document.getElementById('restoreBanner').style.display = 'flex';
    }
  } catch (e) {}
}
async function restoreAutoSave() {
  try {
    const raw = localStorage.getItem(AUTOSAVE_KEY);
    if (!raw) return;
    ST = await api('/api/restore-project', {project: JSON.parse(raw)});
    document.getElementById('restoreBanner').style.display = 'none';
    renderAll();
    toast('Restored your last BigWhite session!');
  } catch (e) { toast(e.message); }
}
function discardAutoSave() {
  try { localStorage.removeItem(AUTOSAVE_KEY); } catch (e) {}
  document.getElementById('restoreBanner').style.display = 'none';
  toast('Started a fresh session');
}

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
}

function toast(msg) {
  const el = document.getElementById('toastBox');
  el.textContent = msg;
  el.style.display = 'block';
  clearTimeout(el._t);
  el._t = setTimeout(() => { el.style.display = 'none'; }, 3000);
}

async function api(url, body=null) {
  const opts = body === null ? {method:'GET'} : {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)};
  const r = await fetch(url, opts);
  const data = await r.json();
  if (!r.ok || data.error) throw new Error(data.error || ('HTTP ' + r.status));
  return data;
}

function goTab(name) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
  document.querySelectorAll('.tab-pane').forEach(p => p.classList.toggle('active', p.id === 'tab-' + name));
}

function fillSelect(id, opts, val) {
  const sel = document.getElementById(id);
  if (!sel) return;
  sel.innerHTML = opts.map(o => `<option value="${esc(o)}">${esc(o)}</option>`).join('');
  if (val !== undefined) sel.value = val;
}

async function refreshState() {
  ST = await api('/api/state');
  renderAll();
  checkAutoSaveBanner();
}

function renderAll() {
  if (!ST) return;
  document.getElementById('verPill').textContent = 'v' + ST.version;
  document.getElementById('isoPathInp').value = ST.iso_path || '';
  if (!document.getElementById('outIsoInp').value || document.getElementById('outIsoInp').dataset.auto === '1') {
    document.getElementById('outIsoInp').value = ST.default_out_iso || '';
    document.getElementById('outIsoInp').dataset.auto = '1';
  }
  const proj = ST.project;
  document.getElementById('engineModeSel').value = proj.randomize_enabled ? '1' : '0';

  const lp = document.getElementById('legalPill');
  if (ST.compiled.starter_is_legal && ST.compiled.warnings.length === 0) {
    lp.className = 'pill pill-good'; lp.textContent = 'Build Legal';
  } else {
    lp.className = 'pill pill-bad'; lp.textContent = ST.compiled.warnings[0] || 'Warning';
  }

  // Dropdown options from schema
  const opts = ST.options;
  const rc = proj.randomizer;
  fillSelect('modePresetSel', opts.mode_presets, rc.mode_preset);
  document.getElementById('modePresetDesc').textContent = opts.mode_preset_descriptions[rc.mode_preset] || '';
  document.getElementById('seedInp').value = ST.compiled.seed;
  document.getElementById('shareCodeInp').value = ST.compiled.share_code || ST.compiled.preset_code || '';
  document.getElementById('qsStep1').classList.toggle('done', !!ST.iso_path);
  document.getElementById('diffScoreBadge').textContent = ST.compiled.difficulty_label ? ('Difficulty: ' + ST.compiled.difficulty_score + '/100 [' + ST.compiled.difficulty_label + ']') : 'Score: -';

  ['shop_curve','shop_tier_pace','economy_mode','starter_leg_type','starter_archetype','manufacturer','paint_theme',
   'frame_chaos','weapon_chaos','fcs_chaos','weapon_stat_shuffle','ballistics_mode','physics_mode','name_tag_mode','ammo_mode','op_slot_mode'].forEach(k => {
    const mapKey = {
      shop_curve:'shop_curves', shop_tier_pace:'shop_tier_paces', economy_mode:'economy_modes',
      starter_leg_type:'starter_leg_types', starter_archetype:'starter_archetypes', manufacturer:'manufacturers',
      paint_theme:'paint_themes', frame_chaos:'chaos_levels', weapon_chaos:'chaos_levels', fcs_chaos:'fcs_chaos_modes',
      weapon_stat_shuffle:'weapon_shuffle_modes', ballistics_mode:'ballistics_modes', physics_mode:'physics_modes',
      name_tag_mode:'name_tag_modes', ammo_mode:'ammo_modes', op_slot_mode:'op_slot_modes'
    }[k];
    fillSelect('r_' + k, opts[mapKey], rc[k]);
  });
  document.getElementById('r_en_margin').value = rc.en_margin;
  document.getElementById('r_starter_stash_count').value = rc.starter_stash_count;
  ['respect_shop_quantities','weighted_tiers','starter_back_second_copy','op_intensify_hidden_only',
   'shuffle_unlock_modes','fast_unlocks','start_with_opi','require_lockon_weapon','randomize_starter_extras',
   'randomize_arena_acs','randomize_arena_paint','randomize_mission_acs','shuffle_arena_ranks',
   'html_spoiler','json_spoiler','no_spoiler'].forEach(k => {
    const el = document.getElementById('c_' + k);
    if (el) el.checked = !!rc[k];
  });

  document.getElementById('starterSummaryBox').textContent = ST.compiled.summary_text;

  // Category filter
  const cf = document.getElementById('partCatFilter');
  if (cf.options.length <= 1) {
    ST.options.cat_names.forEach((cn, idx) => {
      const op = document.createElement('option'); op.value = idx; op.textContent = cn; cf.appendChild(op);
    });
  }

  renderDifficultyTab();
  renderPartsTable();
  renderPartInspector();
  renderStarterTab();
  renderArenaLadder();
  renderOpponentsTable();
  renderOppInspector();
  renderMissionsTab();
  renderProgressionEditor();
}

async function pushProjectPatch(patch) {
  try {
    const res = await api('/api/project', {patch});
    ST = res;
    saveAutoSave();
    renderAll();
  } catch (e) { toast('Error: ' + e.message); }
}

function toggleRandomizeMode() {
  pushProjectPatch({randomize_enabled: document.getElementById('engineModeSel').value === '1'});
}
function pushRandoPatch(obj) { pushProjectPatch({randomizer: obj}); }
function pushRandoSel(el, k) { pushRandoPatch({[k]: el.value}); }
function pushRandoNum(el, k) { pushRandoPatch({[k]: parseInt(el.value || '0', 10)}); }
function pushRandoChk(el, k) { pushRandoPatch({[k]: !!el.checked}); }
async function rollNewSeed() {
  ST = await api('/api/apply-preset', {roll_seed: true});
  saveAutoSave();
  renderAll();
}
async function applyModePresetClick() {
  ST = await api('/api/apply-preset', {mode_preset: document.getElementById('modePresetSel').value});
  saveAutoSave();
  renderAll();
  toast('Applied mode preset: ' + document.getElementById('modePresetSel').value);
}
function copyShareCode() {
  navigator.clipboard?.writeText(document.getElementById('shareCodeInp').value);
  toast('BigWhite Share Code copied!');
}
async function importShareCode() {
  try {
    ST = await api('/api/apply-preset', {share_code: document.getElementById('shareCodeInp').value});
    saveAutoSave();
    renderAll();
    toast('Loaded BigWhite Share Code!');
  } catch (e) { toast(e.message); }
}
async function resetEdits(scope) {
  ST = await api('/api/reset-edits', {scope});
  if (scope === 'all') {
    try { localStorage.removeItem(AUTOSAVE_KEY); } catch (e) {}
    document.getElementById('restoreBanner').style.display = 'none';
  } else {
    saveAutoSave();
  }
  renderAll();
  toast('Reset ' + scope + ' overrides');
}

async function browseFile(kind, targetInpId) {
  try {
    const r = await api('/api/browse-file', {kind});
    if (r.path) {
      document.getElementById(targetInpId).value = r.path;
      if (kind === 'iso') await loadIsoFromInput();
    }
  } catch (e) { toast(e.message); }
}
async function loadIsoFromInput() {
  try {
    ST = await api('/api/load-iso', {iso_path: document.getElementById('isoPathInp').value});
    renderAll();
    toast('Loaded ISO cleanly');
  } catch (e) { toast(e.message); }
}
async function saveProjectDialog() {
  try {
    const b = await api('/api/browse-file', {kind:'save_proj'});
    if (!b.path) return;
    await api('/api/save-project', {path: b.path});
    toast('Saved mod file to ' + b.path);
  } catch (e) { toast(e.message); }
}
async function loadProjectDialog() {
  try {
    const b = await api('/api/browse-file', {kind:'open_proj'});
    if (!b.path) return;
    ST = await api('/api/load-project', {path: b.path});
    saveAutoSave();
    renderAll();
    toast('Loaded mod file!');
  } catch (e) { toast(e.message); }
}

// Difficulty tab
function renderDifficultyTab() {
  const dc = ST.project.difficulty;
  fillSelect('diffPresetSel', ST.options.difficulty_presets, dc.preset);
  fillSelect('d_enemy_ac_opi', ST.options.enemy_opi_modes, dc.enemy_ac_opi);
  fillSelect('d_enemy_ac_ai', ST.options.enemy_ai_modes, dc.enemy_ac_ai);
  document.getElementById('diffPresetPill').textContent = dc.preset;
  const sliders = [
    ['player_ap_mult', 'Player Frame AP', 0.25, 3.0, 0.05],
    ['player_def_mult', 'Player Defenses', 0.25, 3.0, 0.05],
    ['weapon_damage_mult', 'Weapon Damage', 0.25, 3.0, 0.05],
    ['ammo_mult', 'Weapon Ammo Cap', 0.25, 3.0, 0.05],
    ['ammo_cost_mult', 'Ammo Shot Cost', 0.10, 4.0, 0.05],
    ['mission_pay_mult', 'Mission Payouts', 0.25, 4.0, 0.05],
    ['arena_prize_mult', 'Arena Prize Money', 0.25, 4.0, 0.05],
    ['shop_price_mult', 'Shop Part Prices', 0.10, 4.0, 0.05],
  ];
  document.getElementById('diffSlidersWrap').innerHTML = sliders.map(([k,lbl,mn,mx,st]) =>
    `<div class="slider-row">
      <label>${esc(lbl)}</label>
      <input type="range" id="ds_${k}" min="${mn}" max="${mx}" step="${st}" value="${dc[k]}" oninput="document.getElementById('dv_${k}').value=this.value" />
      <input type="number" id="dv_${k}" min="${mn}" max="${mx}" step="${st}" value="${dc[k]}" onchange="document.getElementById('ds_${k}').value=this.value" />
    </div>`
  ).join('');
}
async function applyDiffPresetClick() {
  ST = await api('/api/apply-preset', {difficulty_preset: document.getElementById('diffPresetSel').value});
  saveAutoSave();
  renderAll();
  toast('Difficulty preset applied');
}
async function applyCustomDifficulty() {
  const keys = ['player_ap_mult','player_def_mult','weapon_damage_mult','ammo_mult','ammo_cost_mult','mission_pay_mult','arena_prize_mult','shop_price_mult'];
  const diff = {preset: 'custom', enemy_ac_opi: document.getElementById('d_enemy_ac_opi').value, enemy_ac_ai: document.getElementById('d_enemy_ac_ai').value};
  keys.forEach(k => diff[k] = parseFloat(document.getElementById('dv_' + k).value || '1.0'));
  await pushProjectPatch({difficulty: diff});
  toast('Updated difficulty scaling');
}

// Parts tab
function renderPartsTable() {
  const q = document.getElementById('partSearchInp').value.trim().toLowerCase();
  const cf = parseInt(document.getElementById('partCatFilter').value, 10);
  const mo = document.getElementById('partModOnly').checked;
  const edits = ST.project.part_edits || {};
  document.getElementById('partsCountLbl').textContent = Object.keys(edits).length + ' manually edited / ' + ST.parts.length + ' total';

  const rows = [];
  for (const p of ST.parts) {
    if (cf >= 0 && p.cat !== cf) continue;
    const isEd = !!edits[p.key];
    if (mo && !isEd) continue;
    if (q && !(p.name + ' ' + p.display_name + ' ' + p.type_label + ' ' + p.model).toLowerCase().includes(q)) continue;
    let keyStat = p.ap ? ('AP ' + p.ap) : (p.weapon_damage ? ('Dmg ' + p.weapon_damage) : (p.en_output ? ('Out ' + p.en_output) : (p.cooling ? ('Cool ' + p.cooling) : (p.boost_power ? ('Thr ' + p.boost_power) : p.type_label))));
    const tag = isEd ? ' <span class="pill pill-warn">EDITED</span>' : '';
    rows.push(`<tr class="click-row ${selPartKey===p.key?'sel-row':''}" onclick="selectPart('${p.key}')">
      <td>${esc(p.cat_name)}</td><td><b>${esc(p.display_name)}</b>${tag}</td><td>${p.price.toLocaleString()}c</td><td>${p.weight}</td><td>${p.en_drain}</td><td>${esc(keyStat)}</td>
    </tr>`);
  }
  document.getElementById('partsTblBody').innerHTML = rows.join('');
}

function selectPart(k) { selPartKey = k; renderPartsTable(); renderPartInspector(); }

function renderPartInspector() {
  const wrap = document.getElementById('partInspectorBody');
  const p = ST.parts.find(x => x.key === selPartKey);
  if (!p) { wrap.innerHTML = '<span class="sub">Select a part from the table to inspect or edit stats.</span>'; return; }

  const fields = [['name','Name (max 13 ASCII)','text'],['price','Price (c)','int'],['weight','Weight','int'],['en_drain','EN Drain','int']];
  if ([0,1,2,3].includes(p.cat)) fields.push(['ap','AP','int'],['shell_def','Shell Def','int'],['en_def','EN Def','int'],['part_cooling','Cooling','int']);
  if (p.cat === 1) fields.push(['max_weight','Max Arm Wt','int'],['core_op_slots','OP Slots (max 20)','int'],['ob_thrust','OB Thrust','int'],['ob_en_drain','OB EN Drain','int']);
  if (p.cat === 3) fields.push(['max_leg_weight','Max Leg Load','int'],['move_speed','Move Speed','int']);
  if (p.cat === 4) fields.push(['boost_power','Boost Thrust','int'],['boost_drain','Boost Drain','int']);
  if (p.cat === 5) fields.push(['fcs_max_lock','Max Locks','int'],['fcs_lock_speed','Lock Speed','int'],['fcs_sight_w','Sight Width','int'],['fcs_sight_h','Sight Height','int'],['fcs_lock_range','Lock Range','float']);
  if (p.cat === 6) fields.push(['en_output','EN Output','int'],['max_charge','Max Charge','int']);
  if (p.cat === 7) fields.push(['cooling','Cooling','int'],['forced_cooling','Forced Cool','int']);
  if (p.cat === 13) fields.push(['op_slot_cost','Slot Cost','int']);
  if (p.cat === 12 && p.sub === 1) fields.push(['weapon_damage','Blade Dmg','int'],['blade_en_drain','Blade EN Drain','int'],['blade_length','Blade Length','int']);
  else if (p.has_weapon_block) fields.push(['weapon_damage','Damage','int'],['weapon_ammo','Ammo','int'],['weapon_ammo_cost','Ammo Cost','int'],['weapon_reload','Reload Frames','int'],['weapon_heat','Heat','int'],['weapon_velocity','Velocity','float'],['weapon_range','Range','float']);

  wrap.innerHTML = `<div style="margin-bottom:8px;"><b>${esc(p.name)}</b> (${esc(p.cat_name)} &bull; ${esc(p.type_label)})</div>
    <div class="form-grid">` + fields.map(([fk,fl,ft]) =>
      `<div class="field"><label>${esc(fl)}</label><input type="${ft==='text'?'text':'number'}" ${ft==='float'?'step="0.1"':''} id="pe_${fk}" value="${esc(fk==='name'?p.display_name:p[fk])}" /></div>`
    ).join('') + `</div>
    <div class="bar-group" style="margin-top:12px;"><button class="primary" onclick="savePartInspector('${p.key}')">Save Part Edits</button></div>`;
}

async function savePartInspector(pk) {
  const ed = {};
  document.querySelectorAll('[id^="pe_"]').forEach(el => {
    const fk = el.id.slice(3);
    if (fk === 'name') ed[fk] = el.value;
    else if (el.step === '0.1') ed[fk] = parseFloat(el.value || '0');
    else ed[fk] = parseInt(el.value || '0', 10);
  });
  await pushProjectPatch({part_edits: {[pk]: ed}});
  toast('Saved part edits!');
}
async function resetSelectedPart() {
  if (!selPartKey) return;
  const pe = Object.assign({}, ST.project.part_edits || {});
  delete pe[selPartKey];
  await pushProjectPatch({replace_part_edits: pe});
  toast('Reset part to compiled baseline');
}

// Starter AC & Paint tab
function renderStarterTab() {
  const sc = ST.compiled.starter;
  const pct = (v, m) => Math.min(100, Math.max(0, Math.round(v * 100 / Math.max(1, m))));
  document.getElementById('starterLegalityMeters').innerHTML = `
    <div class="grid3">
      <div><b>Total AP:</b> ${sc.total_ap}</div>
      <div><b>Leg Load:</b> ${sc.leg_load} / ${sc.max_leg_weight}<div class="meter ${sc.leg_load>sc.max_leg_weight?'bad':''}"><i style="width:${pct(sc.leg_load,sc.max_leg_weight)}%"></i></div></div>
      <div><b>Core Load:</b> ${sc.core_load} / ${sc.max_core_weight}<div class="meter ${sc.core_load>sc.max_core_weight?'bad':''}"><i style="width:${pct(sc.core_load,sc.max_core_weight)}%"></i></div></div>
      <div><b>EN Drain:</b> ${sc.total_en_drain} / ${sc.en_output} (Surplus ${sc.en_surplus >= 0 ? '+' : ''}${sc.en_surplus})<div class="meter ${sc.en_surplus<0?'bad':''}"><i style="width:${pct(sc.total_en_drain,sc.en_output)}%"></i></div></div>
    </div>`;

  const slotNames = ['Head','Core','Arms','Legs','Booster','FCS','Generator','Radiator','Inside','Extension','R-Back','L-Back','R-Arm','L-Arm'];
  const slotToCat = [0,1,2,3,4,5,6,7,8,9,10,10,11,12];
  const req = new Set([0,1,2,3,5,6,7]);
  document.getElementById('starterSlotsGrid').innerHTML = slotNames.map((nm, si) => {
    const cat = slotToCat[si];
    const cands = ST.parts.filter(p => p.cat === cat);
    const curVal = sc.slots[si];
    const optHtml = (req.has(si) ? '' : '<option value="0">(None)</option>') + cands.map(p => `<option value="${p.pidx}" ${p.pidx===curVal?'selected':''}>${esc(p.display_name)}</option>`).join('');
    return `<div class="field"><label>${esc(nm)}</label><select onchange="updateStarterSlot(${si}, parseInt(this.value,10))">${optHtml}</select></div>`;
  }).join('');

  // Paint swatches (5 main palette colors at offsets 0, 12, 24, 36, 48 in 80-byte paint block)
  const phex = ST.compiled.starter_paint_hex;
  const swLabels = [['Base',0],['Optional',12],['Detail',24],['Joint',36],['Weapon',48]];
  document.getElementById('starterPaintGrid').innerHTML = swLabels.map(([lbl, off]) => {
    const hexCol = '#' + phex.slice(off*2, off*2 + 6);
    return `<div class="swatch"><span class="sub">${lbl}</span><input type="color" id="sw_${off}" value="${hexCol}" /></div>`;
  }).join('');
  fillSelect('starterPaintPresetSel', ST.options.paint_themes.filter(t => t !== 'vanilla'), 'cyberpunk');

  // Stash
  const addSel = document.getElementById('stashAddSel');
  if (addSel.options.length === 0) {
    addSel.innerHTML = ST.parts.map(p => `<option value="${p.key}">${esc(p.display_name)} (${esc(p.cat_name)})</option>`).join('');
  }
  const stKeys = ST.compiled.starter_stash_keys;
  document.getElementById('stashLenLbl').textContent = stKeys.length;
  document.getElementById('stashListWrap').innerHTML = stKeys.map((ks, idx) => {
    const pt = ST.parts.find(p => p.key === ks);
    return `<span class="pill">${esc(pt ? pt.display_name : ks)} <a href="#" style="color:#fff;margin-left:4px;" onclick="removeStashIdx(${idx});return false;">&times;</a></span>`;
  }).join('') || '<span class="sub">No stash parts</span>';
}

async function updateStarterSlot(si, pidx) {
  const slots = ST.compiled.starter.slots.slice();
  slots[si] = pidx;
  await pushProjectPatch({starter_ac_slots: slots});
}
function _buildPaintHexFromSwatches(baseHex) {
  const bytes = [];
  for (let i = 0; i < baseHex.length; i += 2) bytes.push(parseInt(baseHex.slice(i, i + 2), 16));
  [0, 12, 24, 36, 48].forEach(off => {
    const hx = document.getElementById('sw_' + off).value;
    bytes[off] = parseInt(hx.slice(1,3), 16);
    bytes[off+1] = parseInt(hx.slice(3,5), 16);
    bytes[off+2] = parseInt(hx.slice(5,7), 16);
  });
  return bytes.map(b => b.toString(16).padStart(2,'0')).join('');
}
async function saveStarterPaint() {
  await pushProjectPatch({starter_paint_hex: _buildPaintHexFromSwatches(ST.compiled.starter_paint_hex)});
  toast('Updated custom starter paint!');
}
async function applyStarterPaintTheme() {
  const theme = document.getElementById('starterPaintPresetSel').value;
  ST = await api('/api/apply-preset', {paint_theme_hex: theme});
  saveAutoSave();
  renderAll();
  toast('Applied paint theme: ' + theme);
}
async function addStashPart() {
  const cur = ST.compiled.starter_stash_keys.slice();
  const k = document.getElementById('stashAddSel').value;
  if (cur.length >= 12) return toast('Max 12 Garage Stash parts');
  if (!cur.includes(k)) cur.push(k);
  await pushProjectPatch({starter_stash_keys: cur});
}
async function removeStashIdx(i) {
  const cur = ST.compiled.starter_stash_keys.slice();
  cur.splice(i, 1);
  await pushProjectPatch({starter_stash_keys: cur});
}

// Arena & Opponents tab
function showArenaSub(sub) {
  document.getElementById('arenaLadderSub').style.display = sub === 'ladder' ? 'grid' : 'none';
  document.getElementById('arenaOpponentsSub').style.display = sub === 'opponents' ? 'grid' : 'none';
}
function renderArenaLadder() {
  document.getElementById('arenaLadderBody').innerHTML = ST.arena_ladder.map(r =>
    `<tr class="click-row ${selArenaRank===r.rank_idx?'sel-row':''}" onclick="selectArenaRank(${r.rank_idx})">
      <td>#${r.rank_1based}</td><td><b>${esc(r.pilot)}</b></td><td>${esc(r.ac_name)}</td><td>${r.prize.toLocaleString()}c</td><td class="sub">#${r.orig_rank_1based}</td>
    </tr>`
  ).join('');
  renderArenaPilotInspector();
}
function selectArenaRank(idx) { selArenaRank = idx; renderArenaLadder(); }
function renderArenaPilotInspector() {
  const row = ST.arena_ladder.find(r => r.rank_idx === selArenaRank);
  if (!row) return;
  document.getElementById('arenaPilotInspector').innerHTML = `
    <div class="field" style="margin-bottom:8px;"><label>Pilot Name</label><input type="text" id="ap_pilot" value="${esc(row.pilot)}" /></div>
    <div class="field" style="margin-bottom:8px;"><label>AC Name</label><input type="text" id="ap_ac_name" value="${esc(row.ac_name)}" /></div>
    <div class="field" style="margin-bottom:8px;"><label>Prize Money (c)</label><input type="number" id="ap_prize" value="${row.prize}" /></div>
    <div class="field" style="margin-bottom:8px;"><label>Bio Description</label><textarea id="ap_bio" rows="5">${esc(row.bio)}</textarea></div>
    <button class="primary" onclick="saveArenaPilot(${row.rank_idx})">Save Pilot Rank #${row.rank_1based}</button>`;
}
async function saveArenaPilot(idx) {
  await pushProjectPatch({arena_pilot_overrides: {[String(idx)]: {
    pilot: document.getElementById('ap_pilot').value,
    ac_name: document.getElementById('ap_ac_name').value,
    prize: parseInt(document.getElementById('ap_prize').value || '0', 10),
    bio: document.getElementById('ap_bio').value,
  }}});
  toast('Saved Arena Rank #' + (idx + 1));
}

function renderOpponentsTable() {
  const q = document.getElementById('oppSearchInp').value.trim().toLowerCase();
  document.getElementById('oppTblBody').innerHTML = ST.opponents.filter(o =>
    !q || (o.bnd_id + ' ' + o.label + ' ' + o.summary).toLowerCase().includes(q)
  ).map(o => `<tr class="click-row ${selOppBid===o.bnd_id?'sel-row':''}" onclick="selectOpponent(${o.bnd_id})">
    <td>${o.bnd_id}</td><td><b>${esc(o.label)}</b></td><td>${esc(o.summary)}</td><td>${o.has_opi ? '<span class="pill pill-warn">OP-I</span>' : '-'}</td>
  </tr>`).join('');
}
function selectOpponent(bid) { selOppBid = bid; renderOpponentsTable(); renderOppInspector(); }
function renderOppInspector() {
  const wrap = document.getElementById('oppInspectorBody');
  const o = ST.opponents.find(x => x.bnd_id === selOppBid);
  if (!o) { wrap.innerHTML = '<span class="sub">Select any opponent AC on the left.</span>'; return; }
  const slotNames = ['Head','Core','Arms','Legs','Booster','FCS','Generator','Radiator','Inside','Extension','R-Back','L-Back','R-Arm','L-Arm'];
  const slotToCat = [0,1,2,3,4,5,6,7,8,9,10,10,11,12];
  const req = new Set([0,1,2,3,5,6,7]);
  const aiOpts = '<option value="">(Keep current AI)</option>' + ST.opponents.filter(x => x.has_ai).map(x => `<option value="${x.bnd_id}">BND ${x.bnd_id}: ${esc(x.label)}</option>`).join('');
  wrap.innerHTML = `<div style="margin-bottom:8px;"><b>BND ${o.bnd_id}</b> &mdash; ${esc(o.label)}</div>
    <div class="checks" style="margin-bottom:10px;">
      <label><input type="checkbox" id="op_has_opi" ${o.has_opi?'checked':''} /> Enable OP-INTENSIFY (Bit 15)</label>
      <label><input type="checkbox" id="op_full_enh" ${o.op_mask[0]===65535?'checked':''} /> Full 10 OP-I Enhancements (0xFFFF)</label>
    </div>
    <div class="field" style="margin-bottom:10px;"><label>Copy AI Brain From Opponent</label><select id="op_ai_donor">${aiOpts}</select></div>
    <div class="form-grid">` + slotNames.map((nm, si) => {
      const cands = ST.parts.filter(p => p.cat === slotToCat[si]);
      const cur = o.slots[si];
      const opts = (req.has(si) ? '' : '<option value="0">(None)</option>') + cands.map(p => `<option value="${p.pidx}" ${p.pidx===cur?'selected':''}>${esc(p.name)}</option>`).join('');
      return `<div class="field"><label>${nm}</label><select id="op_s_${si}">${opts}</select></div>`;
    }).join('') + `</div>
    <div class="bar-group" style="margin-top:12px;"><button class="primary" onclick="saveOpponent(${o.bnd_id}, ${o.op_mask[0]}, ${o.op_mask[1]})">Save Opponent BND ${o.bnd_id}</button></div>`;
}
async function saveOpponent(bid, m0, m1) {
  const slots = [];
  for (let i = 0; i < 14; i++) slots.push(parseInt(document.getElementById('op_s_' + i).value, 10));
  const hasOpi = document.getElementById('op_has_opi').checked;
  const fullEnh = document.getElementById('op_full_enh').checked;
  const newM0 = fullEnh ? 0xFFFF : (m0 === 0xFFFF && !fullEnh ? 0 : m0);
  const newM1 = hasOpi ? (m1 | 0x8000) : (m1 & ~0x8000);
  const donor = document.getElementById('op_ai_donor').value;
  const ov = {slots, op_mask:[newM0, newM1]};
  if (donor) ov.ai_donor_bnd = parseInt(donor, 10);
  await pushProjectPatch({opponent_ac_overrides: {[String(bid)]: ov}});
  toast('Saved Opponent BND ' + bid);
}

// Missions & Progression tab
function renderMissionsTab() {
  document.getElementById('missionsBody').innerHTML = ST.missions.map(m =>
    `<tr><td>${m.index}</td><td><b>${esc(m.title)}</b></td><td>${m.base_pay.toLocaleString()}c</td>
      <td><input type="number" style="width:115px;" value="${m.eff_pay}" onchange="saveMissionPay(${m.index}, this.value)" /></td></tr>`
  ).join('');
}
async function saveMissionPay(idx, val) {
  await pushProjectPatch({mission_pay_overrides: {[String(idx)]: parseInt(val || '0', 10)}});
  toast('Updated mission #' + idx + ' payout');
}

function renderProgressionEditor() {
  const view = document.getElementById('progViewSel').value;
  const q = document.getElementById('progSearchInp').value.trim().toLowerCase();
  const tbody = document.getElementById('progTblBody');
  const partOpts = curK => ST.parts.map(p => `<option value="${p.key}" ${p.key===curK?'selected':''}>${esc(p.display_name)} (${esc(p.cat_name)})</option>`).join('');

  if (view === 'unlocks') {
    tbody.innerHTML = ST.progression.unlocks.filter(u => !q || (u.orig_name + ' ' + u.target_name + ' ' + u.hint).toLowerCase().includes(q)).map(u =>
      `<tr><td>[rec ${u.record_index}] ${esc(u.orig_name)}</td>
        <td><select onchange="saveUnlock(${u.record_index}, this.value, ${u.mode})">${partOpts(u.target_key)}</select></td>
        <td><select onchange="saveUnlock(${u.record_index}, '${u.target_key}', parseInt(this.value,10))">
          <option value="0" ${u.mode===0?'selected':''}>REWARD (Garage)</option>
          <option value="1" ${u.mode!==0?'selected':''}>SHOP</option>
        </select> <span class="sub">${esc(u.hint)}</span></td></tr>`
    ).join('');
  } else if (view === 'hidden') {
    tbody.innerHTML = ST.progression.hidden.filter(h => !q || (h.orig_name + ' ' + h.target_name + ' ' + h.hint).toLowerCase().includes(q)).map(h =>
      `<tr><td>${esc(h.orig_name)}</td>
        <td><select onchange="saveHidden('${h.orig_key}', this.value)">${partOpts(h.target_key)}</select></td>
        <td class="sub">${esc(h.hint)}</td></tr>`
    ).join('');
  } else {
    const list = ST.progression[view] || [];
    tbody.innerHTML = list.filter(item => !q || (item.name + ' ' + item.cat_name).toLowerCase().includes(q)).map(item =>
      `<tr><td>${esc(item.cat_name)}</td><td><b>${esc(item.name)}</b></td><td>${item.price.toLocaleString()}c</td></tr>`
    ).join('');
  }
}
async function saveUnlock(recIdx, partKey, mode) {
  await pushProjectPatch({unlock_3030_overrides: {[String(recIdx)]: {part_key: partKey, mode: mode}}});
  toast('Updated unlock rec ' + recIdx);
}
async function saveHidden(origKey, targetKey) {
  await pushProjectPatch({hidden_part_overrides: {[origKey]: targetKey}});
  toast('Updated hidden slot ' + origKey);
}

// Seed hunter / Pack / Build
async function runHunter(mode) {
  toast('Hunting ' + mode + ' seed across 40 rolls...');
  ST = await api('/api/hunt', {mode, trials: 40});
  saveAutoSave();
  renderAll();
  toast('Selected ' + mode + ' seed: ' + ST.compiled.seed);
}
async function makeTournamentPack() {
  try {
    const res = await api('/api/pack', {
      count: parseInt(document.getElementById('packCountInp').value || '8', 10),
      prefix: document.getElementById('packPrefixInp').value || 'RACE',
      out_dir: document.getElementById('packDirInp').value || '',
    });
    toast('Created pack: ' + res.html_path);
  } catch (e) { toast(e.message); }
}

async function startBuildIso() {
  const out_iso = document.getElementById('outIsoInp').value.trim();
  try {
    await api('/api/build-iso', {out_iso});
    if (buildPollTimer) clearInterval(buildPollTimer);
    buildPollTimer = setInterval(async () => {
      try {
        const b = await api('/api/build-status');
        document.getElementById('buildBarFill').style.width = Math.round((b.progress || 0) * 100) + '%';
        document.getElementById('buildStatusLbl').textContent = b.message || '';
        if (b.log) document.getElementById('buildLogBox').textContent = b.log;
        if (!b.running) {
          clearInterval(buildPollTimer);
          toast(b.error ? ('Build failed: ' + b.error) : 'ISO built successfully!');
        }
      } catch (e) { clearInterval(buildPollTimer); }
    }, 350);
  } catch (e) { toast(e.message); }
}

refreshState().catch(e => toast('Init error: ' + e.message));
</script>
</body>
</html>
"""

STUDIO_HTML = _RAW_STUDIO_HTML.replace("__ICON_32__", ICON_32_DATA_URI).replace("__ICON_64__", ICON_64_DATA_URI)
