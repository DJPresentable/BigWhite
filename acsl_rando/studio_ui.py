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
    margin:0; padding-bottom:44px; background:var(--bg); color:var(--text);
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
  .field[data-tip] > label, .checks label[data-tip], .slider-row[data-tip] > label {
    cursor:help; text-decoration:underline dotted rgba(143,155,179,.45); text-underline-offset:3px;
  }
  .field[data-tip]:hover > label, .checks label[data-tip]:hover, .slider-row[data-tip]:hover > label {
    color:#c9d9f0;
  }
  .toast {
    position:fixed; bottom:46px; right:18px; background:#1c273d; color:#fff;
    border:1px solid var(--accent); padding:10px 14px; border-radius:9px; display:none; z-index:50; box-shadow:0 8px 24px rgba(0,0,0,.45);
  }
  .bw-tooltip {
    position:fixed; left:0; top:0; z-index:200; pointer-events:none; max-width:390px;
    background:#192338; color:#f0f6fc; border:1px solid var(--accent); border-radius:8px;
    padding:8px 11px; font-size:12.5px; line-height:1.42; box-shadow:0 10px 28px rgba(0,0,0,.58);
    opacity:0; transform:translateY(3px); transition:opacity .12s ease, transform .12s ease;
  }
  .bw-tooltip.show { opacity:1; transform:translateY(0); }
  .helpbar {
    position:fixed; left:0; right:0; bottom:0; z-index:30;
    background:rgba(11,15,23,.97); backdrop-filter:blur(8px);
    border-top:1px solid var(--border); padding:7px 18px;
    font-size:12.5px; color:#a9c7f5; display:flex; align-items:center; gap:9px;
    white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
  }
  .helpbar span:last-child { overflow:hidden; text-overflow:ellipsis; }
  .tab-btn.tab-exp { color:#ffb86c; border-color:rgba(248,81,73,.35); }
  .tab-btn.tab-exp.armed { background:#4c151b; border-color:#f85149; color:#ffd4d1; }
  .danger-banner {
    background:linear-gradient(135deg,#3b1116,#261218); border:2px solid #f85149; border-radius:11px; padding:16px;
  }
  .danger-banner h3 { margin:0 0 8px 0; color:#ff8b85; font-size:16px; }
  .danger-banner ul { margin:6px 0 12px 18px; padding:0; color:#f6d0cd; font-size:13px; }
  .danger-banner li { margin-bottom:4px; }
  .exp-unlock-box {
    display:inline-flex; align-items:center; gap:8px; background:#14090c; border:1px solid #f85149;
    padding:8px 12px; border-radius:8px; cursor:pointer; color:#fff;
  }
  .exp-locked { opacity:.50; filter:grayscale(.3); transition:opacity .15s; }
  .exp-locked input, .exp-locked select, .exp-locked button { pointer-events:none; }
  .exp-warn-tag {
    font-size:10.5px; font-weight:700; padding:1px 6px; border-radius:5px;
    background:#7f1d1d66; color:#fca5a5; border:1px solid #f8514966; margin-left:4px;
  }
  body.show-inline-help .field[data-tip]::after,
  body.show-inline-help .checks label[data-tip]::after,
  body.show-inline-help .slider-row[data-tip]::after {
    content: attr(data-tip);
    display: block;
    font-size: 11px;
    line-height: 1.35;
    color: #8faad4;
    margin-top: 2px;
  }
  body.show-inline-help .checks label[data-tip] { flex-wrap:wrap; max-width:340px; align-items:flex-start; }
  body.show-inline-help .checks label[data-tip]::after { flex-basis:100%; padding-left:22px; }
  body.show-inline-help .slider-row[data-tip]::after { grid-column: 1 / -1; margin-top:0; margin-bottom:4px; }
  .guide-modal-backdrop {
    position:fixed; inset:0; background:rgba(5,8,15,.82); z-index:300;
    display:none; align-items:center; justify-content:center; padding:20px;
  }
  .guide-modal-backdrop.open { display:flex; }
  .guide-modal {
    background:var(--card); border:1px solid var(--border); border-radius:12px;
    width:min(960px,96vw); max-height:86vh; display:flex; flex-direction:column; padding:18px; gap:12px;
    box-shadow:0 18px 50px rgba(0,0,0,.65);
  }
  .guide-list { overflow:auto; display:grid; gap:10px; padding-right:4px; }
  .guide-item { background:#0c111b; border:1px solid var(--border); border-radius:8px; padding:10px 12px; }
  .guide-item b { color:var(--accent); font-size:13px; }
</style>
</head>
<body>
<header class="topbar">
  <div class="bar-group">
    <div class="brand"><img src="__ICON_64__" alt="Big White" width="30" height="30" style="border-radius:6px;border:1px solid #2a354d;image-rendering:pixelated;" /> BIGWHITE <span class="sub" style="font-weight:500;">Silent Line Studio</span> <span class="pill" id="verPill" onclick="checkUpdatesNow()" style="cursor:pointer;">v4.7.0</span></div>
    <select id="engineModeSel" onchange="toggleRandomizeMode()">
      <option value="1">Mode: Randomizer + Editor</option>
      <option value="0">Mode: Pure Editor (Vanilla Base)</option>
    </select>
    <span class="pill" id="legalPill">No ISO loaded</span>
  </div>
  <div class="bar-group">
    <input type="text" id="isoPathInp" placeholder="Pick your clean Silent Line (USA).iso" style="width:300px;" />
    <button id="btnBrowseIso" onclick="browseFile('iso','isoPathInp')">Browse ISO</button>
    <button id="btnLoadIso" onclick="loadIsoFromInput()">Load ISO</button>
    <button id="btnResetAll" class="danger" onclick="resetEdits('all')">Reset All Edits</button>
    <button id="btnToggleInlineHelp" onclick="toggleInlineHelp()">Inline Info: OFF</button>
    <button id="btnOpenGuide" onclick="openOptionGuide()">? Option Guide</button>
    <button id="btnGoBuild" class="primary" onclick="goTab('build')">Build ISO &rarr;</button>
  </div>
</header>

<nav class="tabs" id="tabBar">
  <button class="tab-btn active" data-tab="rando" onclick="goTab('rando')">1. Randomizer &amp; Presets</button>
  <button class="tab-btn" data-tab="diff" onclick="goTab('diff')">2. Difficulty &amp; Enemies</button>
  <button class="tab-btn" data-tab="parts" onclick="goTab('parts')">3. Parts Editor (428)</button>
  <button class="tab-btn" data-tab="starter" onclick="goTab('starter')">4. Starter AC &amp; Paint</button>
  <button class="tab-btn" data-tab="arena" onclick="goTab('arena')">5. Arena &amp; Opponents</button>
  <button class="tab-btn" data-tab="nonac" onclick="goTab('nonac')">6. Non-AC Enemies</button>
  <button class="tab-btn" data-tab="prog" onclick="goTab('prog')">7. Missions &amp; Progression</button>
  <button class="tab-btn" data-tab="build" onclick="goTab('build')">8. Build &amp; Export</button>
  <button class="tab-btn tab-exp" id="tabBtnExp" data-tab="exp" onclick="goTab('exp')">&#9888; 9. Experimental Lab</button>
</nav>

<main class="main">
  <div class="banner" id="updateBanner" style="display:none;">
    <span id="updateBannerMsg">A new version of BigWhite is available!</span>
    <div class="bar-group">
      <button class="primary" id="btnInstallUpdate" onclick="installUpdateNow()">Install &amp; Restart</button>
      <a id="updateReleaseLink" href="#" target="_blank" rel="noopener"><button type="button">Release Notes</button></a>
      <button onclick="document.getElementById('updateBanner').style.display='none'">Dismiss</button>
    </div>
  </div>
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
        <button id="btnNewSeed" style="margin-top:16px;" onclick="rollNewSeed()">New Seed</button>
        <div class="field"><label>Curated Mode Preset</label>
          <select id="modePresetSel" onchange="updateModePresetDesc()"></select>
        </div>
        <button id="btnApplyModePreset" class="primary" style="margin-top:16px;" onclick="applyModePresetClick()">Apply Mode Preset</button>
        <div class="field" style="flex:1;min-width:240px;"><label>Share Code (BIGWHITE-...)</label><input type="text" id="shareCodeInp" style="width:100%;" /></div>
        <button id="btnCopyCode" style="margin-top:16px;" onclick="copyShareCode()">Copy Code</button>
        <button id="btnLoadCode" style="margin-top:16px;" onclick="importShareCode()">Load Code</button>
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
          <div class="field"><label>Unlock Every N Missions</label><input type="number" min="1" max="15" id="r_shop_unlock_every" onchange="pushCustomShopSchedule()" /></div>
          <div class="field"><label>Parts Per Unlock Wave</label><input type="number" min="1" max="100" id="r_shop_unlock_count" onchange="pushCustomShopSchedule()" /></div>
          <div class="field"><label>Shop Drip-Feed</label><select id="r_shop_drip_mode" onchange="pushRandoSel(this,'shop_drip_mode')"></select></div>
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
          <button id="btnHuntHard" onclick="runHunter('hardest')">Hunt Hardest (40x)</button>
          <button id="btnHuntEasy" onclick="runHunter('easiest')">Hunt Easiest (40x)</button>
        </div>
        <hr style="border:none;border-top:1px solid var(--border);margin:14px 0;" />
        <h3>Tournament Seed Pack Generator</h3>
        <div class="bar-group">
          <input type="number" id="packCountInp" value="8" min="1" max="50" style="width:70px;" />
          <input type="text" id="packPrefixInp" value="RACE" style="width:90px;" />
          <input type="text" id="packDirInp" placeholder="Pack output folder" style="flex:1;min-width:160px;" />
          <button id="btnMakePack" onclick="makeTournamentPack()">Make Pack</button>
        </div>
      </div>
    </div>
  </section>

  <!-- TAB 2: DIFFICULTY & ENEMIES -->
  <section class="tab-pane" id="tab-diff">
    <div class="grid2">
      <div class="card">
        <h3>Global Difficulty Scaling <span class="pill" id="diffPresetPill">standard</span></h3>
        <div class="bar-group" style="margin-bottom:8px;">
          <select id="diffPresetSel" onchange="updateDiffPresetDesc()"></select>
          <button id="btnApplyDiffPreset" class="primary" onclick="applyDiffPresetClick()">Apply Difficulty Preset</button>
          <button id="btnApplyDiffSliders" onclick="applyCustomDifficulty()">Apply Sliders</button>
        </div>
        <div class="sub" id="diffPresetDesc" style="margin-bottom:10px;"></div>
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

  <!-- TAB 6: NON-AC ENEMIES (BIG WHITE, BOSSES & MTs) -->
  <section class="tab-pane" id="tab-nonac">
    <div class="card">
      <h3>Non-AC Enemy Defense Formula &amp; Editor Guide <span class="pill" id="nonAcModPill">0 Modified</span></h3>
      <div style="background:#0c111b;border:1px solid var(--border);border-radius:8px;padding:10px 12px;margin-bottom:10px;">
        <div style="margin-bottom:6px;">
          <b>Exact Damage Taken Formula (<code>SLUS_206.44 @ 0x16D098</code>):</b>
          <code>Final Damage = floor(Base Damage &times; (8 &minus; def) / 8) + 1</code> &mdash; clamped to <b>&minus;8 .. +7</b>.
        </div>
        <div class="bar-group" style="gap:6px;">
          <span class="pill pill-bad">+7 = 12.5% dmg (87.5% Resist)</span>
          <span class="pill pill-warn">+5 = 37.5% dmg (62.5% Resist)</span>
          <span class="pill pill-warn">+3 = 62.5% dmg [Vanilla Big White]</span>
          <span class="pill">0 = 100% (Neutral)</span>
          <span class="pill pill-good">-4 = 150% dmg (+50% Weak)</span>
          <span class="pill pill-good">-8 = 200% dmg (2&times; Weakness)</span>
        </div>
      </div>
      <div class="grid3">
        <div class="step-box">
          <b>Hull, Defenses &amp; Effective AP</b>
          <div class="sub"><b>AP</b> (<code>1..65535</code>), <b>Shell Def</b>, <b>Energy Def</b>, and <b>Special/Directional Def</b> (<code>-8..+7</code>) in <code>BND 10 sub[0]</code>. Positive values tank hits (+7 = 8&times; effective AP); negative values multiply incoming damage (down to &minus;8 = 0.5&times; effective AP).</div>
        </div>
        <div class="step-box">
          <b>Enemy Weapons (<code>BND 10 sub[1]</code>)</b>
          <div class="sub">Every unit reads up to 2 weapon slots (<b>W1 &amp; W2</b>) by weapon bank ID: Damage, Heat, Ammo, <b>Reload Frames</b> (lower = faster fire rate!), Projectile Velocity &amp; Range. Units that share a weapon bank show peers automatically.</div>
        </div>
        <div class="step-box">
          <b>Mobility, Hitbox &amp; Protected Objects</b>
          <div class="sub">Tune forward/strafe/vertical speeds, turn speed (rad/frame), and hitbox radius/height. Invincible/scripted mission objects (<code>60,000 AP / +100 def</code> or <code>1 AP</code> triggers) are auto-excluded from global tuning and hidden by default.</div>
        </div>
      </div>
    </div>

    <div class="grid2">
      <div class="card">
        <h3>Big White (#46 Massive MT I-C003-IN) Quick-Tuner <span class="pill pill-warn" id="bwStatsPill">AP 18,800 | +3/+3</span></h3>
        <div class="sub" id="bwLiveSummary" style="margin-bottom:10px;">Load an ISO to tune Big White directly.</div>
        <div class="form-grid">
          <div class="field">
            <label>Big White Energy Def</label>
            <select id="na_bw_en_def" onchange="pushNonAcGlobalPatch()">
              <option value="">(Follow Global / Vanilla +3)</option>
              <option value="-8">-8 (200% Dmg - Melts to EN)</option>
              <option value="-6">-6 (175% Dmg - Very Weak)</option>
              <option value="-4">-4 (150% Dmg - Weak)</option>
              <option value="-2">-2 (125% Dmg)</option>
              <option value="0">0 (100% - Neutral)</option>
              <option value="1">+1 (87.5% Dmg)</option>
              <option value="2">+2 (75.0% Dmg)</option>
              <option value="3">+3 (62.5% Dmg - Vanilla)</option>
              <option value="5">+5 (37.5% Dmg - Heavy)</option>
              <option value="7">+7 (12.5% Dmg - Energy Wall)</option>
            </select>
          </div>
          <div class="field">
            <label>Big White Shell Def</label>
            <select id="na_bw_shell_def" onchange="pushNonAcGlobalPatch()">
              <option value="">(Follow Global / Vanilla +3)</option>
              <option value="-8">-8 (200% Dmg - Fragile)</option>
              <option value="-6">-6 (175% Dmg)</option>
              <option value="-4">-4 (150% Dmg)</option>
              <option value="-2">-2 (125% Dmg)</option>
              <option value="0">0 (100% - Neutral)</option>
              <option value="1">+1 (87.5% Dmg)</option>
              <option value="2">+2 (75.0% Dmg)</option>
              <option value="3">+3 (62.5% Dmg - Vanilla)</option>
              <option value="5">+5 (37.5% Dmg)</option>
              <option value="7">+7 (12.5% Dmg - Shell Wall)</option>
            </select>
          </div>
          <div class="field">
            <label>Big White AP Multiplier</label>
            <input type="number" id="na_bw_ap_mult" min="0.1" max="3.5" step="0.1" value="1.0" onchange="pushNonAcGlobalPatch()" />
          </div>
        </div>
        <div class="bar-group" style="margin-top:10px;">
          <button id="btnBwVanilla" onclick="applyBigWhitePreset(null,null,1.0)">Vanilla (+3/+3)</button>
          <button id="btnBwEnWall" onclick="applyBigWhitePreset(7,null,1.0)">Energy Wall (EN +7)</button>
          <button id="btnBwEnWeak" onclick="applyBigWhitePreset(-6,null,1.0)">Energy Weak (EN -6)</button>
          <button id="btnBwGlass" onclick="applyBigWhitePreset(-4,-4,0.5)">Glass (0.5x AP, -4/-4)</button>
          <button id="btnBwRaid" class="danger" onclick="applyBigWhitePreset(6,5,2.0)">Raid Boss (2x AP, +5/+6)</button>
        </div>
      </div>

      <div class="card">
        <h3>Global Non-AC Combat Scaling <span class="sub">Skips Protected Scripted Objects</span></h3>
        <div id="nonAcSlidersWrap"></div>
        <div class="checks" style="margin-top:8px;">
          <label><input type="checkbox" id="na_randomize_defenses" onchange="pushNonAcGlobalPatch()" /> Randomize Non-AC Defenses (Seeded -6..+6 per enemy type)</label>
        </div>
        <div class="bar-group" style="margin-top:10px;">
          <button id="btnApplyNonAcGlobal" class="primary" onclick="pushNonAcGlobalPatch()">Apply Global Non-AC Scaling</button>
          <button id="btnResetNonAc" class="danger" onclick="resetEdits('non_ac')">Reset All Non-AC Edits</button>
        </div>
      </div>
    </div>

    <div class="split-main">
      <div class="card">
        <h3>All Non-AC Enemies (<code>BND 10</code>) <span class="sub" id="nonAcCountLbl">0 shown</span></h3>
        <div class="bar-group" style="margin-bottom:8px;">
          <input type="search" id="nonAcSearchInp" placeholder="Search enemy name, #ID, or mission..." style="flex:1;min-width:180px;" oninput="renderNonAcTable()" />
          <select id="nonAcCatFilter" onchange="renderNonAcTable()">
            <option value="all_combat">All Active Combat Units</option>
            <option value="boss">Bosses &amp; Massive Units</option>
            <option value="heavy_mt">Heavy MTs</option>
            <option value="mt">Standard MTs</option>
            <option value="aerial">Aerial / Drones / Choppers</option>
            <option value="turret">Turrets &amp; Batteries</option>
            <option value="modified">Modified Only</option>
            <option value="all">Everything (incl. Hidden)</option>
          </select>
        </div>
        <div class="checks" style="margin:0 0 8px 0;">
          <label><input type="checkbox" id="nonAcShowProtected" onchange="renderNonAcTable()" /> Show Protected / Scripted Objects (60k AP / Invincible)</label>
          <label><input type="checkbox" id="nonAcShowUnused" onchange="renderNonAcTable()" /> Show Unused Table Slots</label>
        </div>
        <div class="tbl-wrap">
          <table>
            <thead><tr><th>ID</th><th>Enemy &amp; Missions</th><th>AP</th><th>Shell Def</th><th>Energy Def</th><th>W1 / W2 Dmg</th></tr></thead>
            <tbody id="nonAcTblBody"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h3>Non-AC Enemy Inspector <button id="btnResetSelNonAc" class="danger" onclick="resetSelectedNonAc()">Reset Enemy</button></h3>
        <div id="nonAcInspectorBody" class="sub">Select Big White (#46), any boss, or any MT on the left to inspect and edit all stats.</div>
      </div>
    </div>
  </section>

  <!-- TAB 7: MISSIONS & PROGRESSION -->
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

  <!-- TAB 8: BUILD & EXPORT -->
  <section class="tab-pane" id="tab-build">
    <div class="danger-banner" id="buildExpWarnBanner" style="display:none;padding:10px 14px;">
      <span><b>&#9888; EXPERIMENTAL LAB ARMED:</b> This build modifies live <code>SLUS_206.44</code> engine floats / sandbox cheats. Use a separate PCSX2 memory card slot and test carefully!</span>
    </div>
    <div class="card">
      <h3>Build Patched ISO &amp; Export Trackers</h3>
      <div class="bar-group" style="margin-bottom:10px;">
        <div class="field" style="flex:1;"><label>Output ISO Path</label><input type="text" id="outIsoInp" style="width:100%;" /></div>
        <button id="btnSaveOut" style="margin-top:16px;" onclick="browseFile('out','outIsoInp')">Save As...</button>
        <button id="btnBuildIso" class="primary" style="margin-top:16px;padding:8px 18px;" onclick="startBuildIso()">Generate Patched ISO</button>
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
        <button id="btnSaveMod" onclick="saveProjectDialog()">Save Mod File</button>
        <button id="btnLoadMod" onclick="loadProjectDialog()">Load Mod File</button>
      </div>
      <div class="sub">Most players just copy-paste a <b>BIGWHITE-... Share Code</b> on Tab 1. Only save a <code>.bwmod</code> file if you're building a massive overhaul mod to archive locally.</div>
    </div>
  </section>

  <!-- TAB 9: EXPERIMENTAL LAB -->
  <section class="tab-pane" id="tab-exp">
    <div class="danger-banner">
      <h3>&#9888; WARNING: EXPERIMENTAL ENGINE &amp; SANDBOX FEATURES &mdash; USE AT YOUR OWN RISK</h3>
      <ul>
        <li><b>Direct Engine Modification:</b> Patches live <code>SLUS_206.44</code> combat, physics, heat, and weapon-destruction floats directly in memory/binary and unlocks limit-breaking sandbox cheats.</li>
        <li><b>Stability &amp; Softlock Risks:</b> Extreme speed/knockback multipliers, disabled weapon breaking, or illegal zero-weight builds can cause physics wall-clipping, broken mission scripts, or PCSX2 crashes.</li>
        <li><b>Save Separation:</b> Always use a dedicated PCSX2 save slot / savestate when testing Experimental builds. Your clean base ISO is still never modified.</li>
        <li><b>Non-AC Stage Swaps (Big Whites / MTs in <code>BND 4001..4040</code>):</b> Cross-stage model swaps are intentionally excluded due to PS2 RAM crashes &mdash; however <b>Player Damage Taken</b> below directly scales hits from <b>Big Whites, MTs, bosses, and ACs</b>!</li>
      </ul>
      <div class="bar-group">
        <label class="exp-unlock-box" id="expUnlockLbl">
          <input type="checkbox" id="exp_enabled" onchange="pushExpUpdate()" />
          <b>I UNDERSTAND THE RISKS &mdash; Unlock &amp; Enable Experimental Features for this ISO</b>
        </label>
        <button id="btnResetExp" class="danger" onclick="resetEdits('experimental')">Reset All Experimental Options</button>
      </div>
    </div>

    <div class="grid2" id="expControlsGrid">
      <div class="card">
        <h3>Live <code>SLUS_206.44</code> Engine Physics &amp; Combat Floats <span class="pill pill-bad">RAW ELF</span></h3>
        <div id="expSlidersWrap"></div>
        <div class="form-grid" style="margin-top:10px;">
          <div class="field"><label>Weapon Breaking (wepdst_cons)</label>
            <select id="exp_weapon_break_mode" onchange="pushExpUpdate()"></select>
          </div>
        </div>
        <div class="checks" style="margin-top:10px;">
          <label><input type="checkbox" id="exp_no_overweight_penalty" onchange="pushExpUpdate()" /> No Overweight Move/Boost/Blade Penalty <span class="exp-warn-tag">ELF FLOAT</span></label>
        </div>
        <div class="bar-group" style="margin-top:12px;">
          <button id="btnApplyExp" class="danger" onclick="pushExpUpdate()">Apply Experimental Engine Settings</button>
        </div>
      </div>

      <div class="card">
        <h3>Enemy AI Mutators, Clone Army &amp; Sandbox Chaos <span class="pill pill-warn">UNSAFE</span></h3>
        <div class="form-grid" style="margin-bottom:12px;">
          <div class="field"><label>Enemy AI Brain Mutator (84 ACs + 75 AI BNDs)</label>
            <select id="exp_ai_chaos_mode" onchange="pushExpUpdate()"></select>
          </div>
          <div class="field"><label>Clone Army Mode (All 84 Opponents)</label>
            <select id="exp_clone_army_mode" onchange="pushExpUpdate()"></select>
          </div>
        </div>
        <div class="checks" style="flex-direction:column;gap:12px;">
          <label><input type="checkbox" id="exp_heaven_or_hell" onchange="pushExpUpdate()" /> Heaven or Hell (80.0 Global Damage Rate &mdash; 1-Hit KO Chaos!) <span class="exp-warn-tag">LETHAL</span></label>
          <label><input type="checkbox" id="exp_sandbox_unlimited_build" onchange="pushExpUpdate()" /> Zero-Weight / 32,000 EN Sandbox <span class="exp-warn-tag">CHEAT</span></label>
          <label><input type="checkbox" id="exp_rapid_fire_weapons" onchange="pushExpUpdate()" /> 4x Rapid-Fire Reload Cut (OTH + Live Combat BNDs) <span class="exp-warn-tag">OP / CHAOS</span></label>
          <label><input type="checkbox" id="exp_cross_pool_ac_shuffle" onchange="pushExpUpdate()" /> Cross-Pool 84-AC Chaos (Mix Arena Aces &harr; Mission ACs) <span class="exp-warn-tag">SOFTLOCK RISK</span></label>
          <label><input type="checkbox" id="exp_allow_illegal_starter" onchange="pushExpUpdate()" /> Bypass Starter AC Legality Guard <span class="exp-warn-tag">UNCHECKED BUILD</span></label>
        </div>
        <p class="sub" style="margin-top:14px;">
          Every slider &amp; switch here stays <b>completely inactive (1.0x / OFF)</b> unless the master unlock checkbox above is checked.
        </p>
      </div>
    </div>

    <div class="card" id="customCloneCard" style="display:none;margin-top:14px;">
      <h3>Custom Enemy Clone Army Builder (All 84 Opponents) <span class="pill pill-warn">CLONE STUDIO</span></h3>
      <p class="sub" style="margin:0 0 10px 0;">Design a custom 14-part AC (plus Paint, OP-INTENSIFY, and AI Brain). When <b>Clone Army Mode = custom_clone</b>, all 53 Arena/EX + 31 Mission enemy ACs become clones of this AC!</p>
      <div class="bar-group" style="margin-bottom:10px;">
        <button id="btnCcCopyStarter" onclick="copyStarterToCustomClone()">Copy Starter AC</button>
        <button id="btnCcCopyChamp" onclick="copyChampToCustomClone()">Copy Champion #1 (4350)</button>
        <select id="ccCopyOppSel" style="min-width:220px;"></select>
        <button id="btnCcCopyOpp" onclick="copyOppToCustomClone()">Copy Opponent</button>
        <button id="btnCcRandomize" onclick="randomizeCustomClone()">Randomize Build</button>
      </div>
      <div class="card" id="customCloneStats" style="background:#0c111b;margin-bottom:12px;padding:10px;"></div>
      <div class="form-grid" id="customCloneSlotsGrid"></div>
      <div class="grid2" style="margin-top:12px;">
        <div>
          <h4 style="margin:0 0 8px 0;color:#fff;font-size:13.5px;">Clone AC Paint Scheme</h4>
          <div class="swatch-grid" id="customClonePaintGrid"></div>
          <div class="bar-group" style="margin-top:10px;">
            <button class="primary" onclick="saveCustomClonePaint()">Save Clone Paint</button>
            <select id="ccPaintThemeSel"></select>
            <button onclick="applyCustomClonePaintTheme()">Apply Theme</button>
          </div>
        </div>
        <div>
          <h4 style="margin:0 0 8px 0;color:#fff;font-size:13.5px;">Clone OP-INTENSIFY &amp; AI Brain</h4>
          <div class="form-grid">
            <div class="field"><label>Clone Army OP-I</label>
              <select id="exp_clone_custom_opi" onchange="saveCustomClone()"></select>
            </div>
            <div class="field"><label>Clone Army AI Brain</label>
              <select id="exp_clone_custom_ai_donor" onchange="saveCustomClone()"></select>
            </div>
          </div>
          <div class="bar-group" style="margin-top:12px;">
            <button class="primary" onclick="saveCustomClone()">Save Custom Clone Army</button>
          </div>
        </div>
      </div>
    </div>
  </section>
</main>

<div class="guide-modal-backdrop" id="optionGuideModal" onclick="if(event.target===this)closeOptionGuide()">
  <div class="guide-modal" role="dialog" aria-label="Option Guide">
    <div class="bar-group" style="justify-content:space-between;">
      <h3 style="margin:0;color:#fff;">BigWhite Complete Option &amp; Preset Guide</h3>
      <button onclick="closeOptionGuide()">Close (Esc)</button>
    </div>
    <input type="search" id="guideSearchInp" placeholder="Search presets, sliders, Experimental Lab, enemy AI, stats..." oninput="renderOptionGuide()" style="width:100%;" />
    <div class="guide-list" id="optionGuideList"></div>
  </div>
</div>

<div class="toast" id="toastBox"></div>
<div class="bw-tooltip" id="bwTooltip" role="tooltip"></div>
<footer class="helpbar" id="helpBar"><span class="pill">TIP</span> <span id="helpBarText">Hover over any option, dropdown, slider, or button to see what it changes in-game.</span></footer>

<script>
const AUTOSAVE_KEY = 'bigwhite_autosave_v4';
let ST = null;
let selPartKey = null;
let selArenaRank = 0;
let selOppBid = null;
let selNonAcIdx = 46;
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
  checkWebUpdateBanner();
}
function _showUpdateBanner(u) {
  document.getElementById('updateBannerMsg').textContent = `New BigWhite ${u.tag_name} is available (currently v${u.current_version}).`;
  document.getElementById('updateReleaseLink').href = u.release_url || '#';
  document.getElementById('btnInstallUpdate').style.display = u.frozen ? 'inline-block' : 'none';
  document.getElementById('updateBanner').style.display = 'flex';
}
async function checkWebUpdateBanner(attempt = 0) {
  try {
    const u = await api('/api/update-status');
    if (!u) return;
    if (u.checking && attempt < 15) {
      setTimeout(() => checkWebUpdateBanner(attempt + 1), 500);
      return;
    }
    if (u.available) _showUpdateBanner(u);
  } catch (e) {}
}
async function checkUpdatesNow() {
  try {
    toast('Checking GitHub Releases for updates...');
    const u = await api('/api/check-update', {});
    if (u && u.available) {
      _showUpdateBanner(u);
      toast(`Update available: ${u.tag_name}`);
    } else {
      toast(`BigWhite v${(u && u.current_version) || (ST && ST.version) || ''} is up to date!`);
    }
  } catch (e) { toast(e.message); }
}
async function installUpdateNow() {
  const btn = document.getElementById('btnInstallUpdate');
  if (btn) {
    btn.disabled = true;
    btn.textContent = 'Downloading...';
  }
  try {
    toast('Downloading update & restarting BigWhite...');
    await api('/api/install-update', {});
    document.getElementById('updateBannerMsg').textContent = 'Update installed! Restarting BigWhite.exe (a new tab will open shortly)...';
    if (btn) btn.textContent = 'Restarting...';
  } catch (e) {
    if (btn) {
      btn.disabled = false;
      btn.textContent = 'Install & Restart';
    }
    toast(e.message);
  }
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
  updateModePresetDesc();
  document.getElementById('seedInp').value = ST.compiled.seed;
  document.getElementById('shareCodeInp').value = ST.compiled.share_code || ST.compiled.preset_code || '';
  document.getElementById('qsStep1').classList.toggle('done', !!ST.iso_path);
  document.getElementById('diffScoreBadge').textContent = ST.compiled.difficulty_label ? ('Difficulty: ' + ST.compiled.difficulty_score + '/100 [' + ST.compiled.difficulty_label + ']') : 'Score: -';

  ['shop_curve','shop_tier_pace','shop_drip_mode','economy_mode','starter_leg_type','starter_archetype','manufacturer','paint_theme',
   'frame_chaos','weapon_chaos','fcs_chaos','weapon_stat_shuffle','ballistics_mode','physics_mode','name_tag_mode','ammo_mode','op_slot_mode'].forEach(k => {
    const mapKey = {
      shop_curve:'shop_curves', shop_tier_pace:'shop_tier_paces', shop_drip_mode:'shop_drip_modes', economy_mode:'economy_modes',
      starter_leg_type:'starter_leg_types', starter_archetype:'starter_archetypes', manufacturer:'manufacturers',
      paint_theme:'paint_themes', frame_chaos:'chaos_levels', weapon_chaos:'chaos_levels', fcs_chaos:'fcs_chaos_modes',
      weapon_stat_shuffle:'weapon_shuffle_modes', ballistics_mode:'ballistics_modes', physics_mode:'physics_modes',
      name_tag_mode:'name_tag_modes', ammo_mode:'ammo_modes', op_slot_mode:'op_slot_modes'
    }[k];
    fillSelect('r_' + k, opts[mapKey], rc[k]);
  });
  document.getElementById('r_en_margin').value = rc.en_margin;
  document.getElementById('r_starter_stash_count').value = rc.starter_stash_count;
  const uEvery = document.getElementById('r_shop_unlock_every');
  const uCount = document.getElementById('r_shop_unlock_count');
  if (uEvery) {
    uEvery.value = rc.shop_unlock_every !== undefined ? rc.shop_unlock_every : 2;
    uEvery.closest('.field').style.opacity = rc.shop_tier_pace === 'custom' ? '1' : '0.68';
  }
  if (uCount) {
    uCount.value = rc.shop_unlock_count !== undefined ? rc.shop_unlock_count : 10;
    uCount.closest('.field').style.opacity = rc.shop_tier_pace === 'custom' ? '1' : '0.68';
  }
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
  renderExperimentalTab();
  renderPartsTable();
  renderPartInspector();
  renderStarterTab();
  renderArenaLadder();
  renderOpponentsTable();
  renderOppInspector();
  renderNonAcTab();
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
function pushCustomShopSchedule() {
  const every = parseInt(document.getElementById('r_shop_unlock_every')?.value || '2', 10);
  const count = parseInt(document.getElementById('r_shop_unlock_count')?.value || '10', 10);
  pushRandoPatch({shop_tier_pace: 'custom', shop_unlock_every: every, shop_unlock_count: count});
}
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
const DIFF_SLIDER_TIPS = {
  player_ap_mult: 'Scales Armor Points (AP) across all Head, Core, Arm, and Leg parts (0.25x to 3.0x). Lower = deadlier hits.',
  player_def_mult: 'Scales Shell Defense and Energy Defense across all frame parts (0.25x to 3.0x).',
  weapon_damage_mult: 'Scales weapon & laser blade damage in BOTH Garage OTH and Live Combat Weapon BNDs (note: opponent ACs share AC weapon tables).',
  ammo_mult: 'Scales magazine/ammo capacity across firearms, missiles, and inside weapons in BOTH Garage OTH and Live Combat BNDs.',
  ammo_cost_mult: 'Scales credit cost per round fired (up to 4.0x) across both Garage OTH and Live Combat BNDs.',
  mission_pay_mult: 'Multiplies base mission payout rewards across all 34 missions in BND 2000.',
  arena_prize_mult: 'Multiplies Arena prize money across all 41 Arena ladder ranks (BND 7100..7140).',
  shop_price_mult: 'Multiplies purchase price of all parts in the Shop ( stacks cleanly with Economy presets).',
};
function updateModePresetDesc() {
  if (!ST) return;
  const mp = document.getElementById('modePresetSel').value;
  document.getElementById('modePresetDesc').textContent = ST.options.mode_preset_descriptions[mp] || '';
}
function updateDiffPresetDesc() {
  if (!ST) return;
  const dp = document.getElementById('diffPresetSel').value;
  document.getElementById('diffPresetDesc').textContent = ST.options.difficulty_preset_descriptions[dp] || '';
}
function renderDifficultyTab() {
  const dc = ST.project.difficulty;
  fillSelect('diffPresetSel', ST.options.difficulty_presets, dc.preset);
  updateDiffPresetDesc();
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
    `<div class="slider-row" data-tip="${esc(DIFF_SLIDER_TIPS[k] || '')}">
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

// Experimental Lab tab
const EXP_SLIDER_TIPS = {
  p1_damage_taken_mult: 'Scales global p1_damagerate ELF float (vanilla 2.0): multiplies damage Player 1 takes from ALL sources including Big Whites, MTs, bosses, and ACs!',
  vs_damage_mult: 'Scales global vs_damagerate ELF float (vanilla 3.6): alters enemy/VS incoming weapon damage rate.',
  heat_buildup_mult: 'Scales p1_heatrate & vs_heatrate ELF floats: 0.0x disables combat heat buildup; higher values cause instant overheating!',
  turn_speed_mult: 'Scales prog_turn_stdspd ELF float: speeds up or slows down AC turning rotation speed globally.',
  boost_speed_mult: 'Scales dash_maxspd, flymv_maxspd, and flyup_maxspd ELF floats (WARNING: >2.0x may clip into walls!).',
  en_regen_mult: 'Scales prog_boostadd_rate ELF float: speeds up or slows down capacitor EN recharge rate globally.',
  boost_drain_mult: 'Scales prog_boostsub_rate ELF float: 0.0x grants INFINITE boost energy; higher values drain EN much faster.',
  knockback_mult: 'Scales dmgreact2frame & reactspdstep ELF floats: 0.0x disables hitstun knockback; higher values launch ACs across arenas.',
  gravity_mult: 'Scales SLUS_206.44 .rodata gravity (0.04) & fall_maxspd (1.48): 0.15x = moon physics, 3.0x = crushing heavy gravity!',
  jump_mult: 'Scales SLUS_206.44 .rodata jumpspd (1.15) & dashjumpspd (0.55): launches ACs sky-high on grounded jumps.',
  blade_lunge_mult: 'Scales SLUS_206.44 .rodata blade_spd0 (3.0) & blade_brk (0.3/mult): extends melee dash lunge distance & velocity!',
  oboost_speed_mult: 'Scales SLUS_206.44 oboost_spd0 (4.0), oboost_acc (0.05), & maxscale (0.8): supersonic Overboost cruising!',
  flare_chaos_mult: 'Scales flare_damagerate (0.03), flareheat (18.0), & flaretime (120.0): turns Exceed Orbit/flares into nukes or zero.',
  ai_missile_avoid_mult: 'Scales AI mis_avoid ELF float (vanilla 150.0): 0.0x disables AI dodging, 5.0x makes ACs violently juke missiles!',
  mission_bonus_mult: 'Scales all 81 non-zero i32 bonus/penalty amounts across BND 2200..2252 (objective bonuses, collateral fines, wingman costs).',
};
function renderExperimentalTab() {
  const ec = ST.project.experimental || {};
  const armed = !!ST.compiled.experimental_active;
  document.getElementById('tabBtnExp').classList.toggle('armed', armed);
  document.getElementById('buildExpWarnBanner').style.display = armed ? 'block' : 'none';
  document.getElementById('exp_enabled').checked = !!ec.enabled;
  document.getElementById('expControlsGrid').classList.toggle('exp-locked', !ec.enabled);
  fillSelect('exp_weapon_break_mode', ST.options.weapon_break_modes || ['vanilla','disabled','fragile_2x','glass_5x'], ec.weapon_break_mode || 'vanilla');
  fillSelect('exp_ai_chaos_mode', ST.options.ai_chaos_modes || ['vanilla','psycho_1f','rushdown_blade','coward_kite','lobotomy_drunk','franken_ai'], ec.ai_chaos_mode || 'vanilla');
  fillSelect('exp_clone_army_mode', ST.options.clone_army_modes || ['off','player_clones','champion_clones','custom_clone'], ec.clone_army_mode || 'off');
  ['no_overweight_penalty','heaven_or_hell','sandbox_unlimited_build','rapid_fire_weapons','cross_pool_ac_shuffle','allow_illegal_starter'].forEach(k => {
    const el = document.getElementById('exp_' + k);
    if (el) el.checked = !!ec[k];
  });
  const sliders = [
    ['p1_damage_taken_mult', 'Player Damage Taken (Big Whites+All)', 0.10, 5.0, 0.05],
    ['vs_damage_mult', 'VS / Opponent Damage Rate', 0.10, 5.0, 0.05],
    ['heat_buildup_mult', 'Combat Heat Buildup', 0.0, 4.0, 0.05],
    ['turn_speed_mult', 'Global Turn Speed', 0.50, 3.0, 0.05],
    ['boost_speed_mult', 'Global Boost / Flight Speed', 0.50, 3.0, 0.05],
    ['en_regen_mult', 'Capacitor EN Recharge', 0.25, 5.0, 0.05],
    ['boost_drain_mult', 'Booster EN Drain (0=Inf)', 0.0, 3.0, 0.05],
    ['knockback_mult', 'Hitstun / Knockback Force', 0.0, 3.0, 0.05],
    ['gravity_mult', 'Gravity & Fall Speed (.rodata)', 0.15, 3.0, 0.05],
    ['jump_mult', 'Jump & Dash-Jump Impulse', 0.50, 3.0, 0.05],
    ['blade_lunge_mult', 'Laser Blade Lunge Distance', 0.50, 4.0, 0.05],
    ['oboost_speed_mult', 'Overboost Speed & Accel', 0.50, 3.5, 0.05],
    ['flare_chaos_mult', 'Flare / Heat Chaos Mult', 0.0, 5.0, 0.05],
    ['ai_missile_avoid_mult', 'AI Missile Dodge Sensitivity', 0.0, 5.0, 0.05],
    ['mission_bonus_mult', 'Mission Bonus / Penalty Mult', 0.0, 5.0, 0.05],
  ];
  document.getElementById('expSlidersWrap').innerHTML = sliders.map(([k,lbl,mn,mx,st]) => {
    const val = ec[k] !== undefined ? ec[k] : 1.0;
    return `<div class="slider-row" data-tip="${esc(EXP_SLIDER_TIPS[k] || '')}">
      <label>${esc(lbl)}</label>
      <input type="range" id="es_${k}" min="${mn}" max="${mx}" step="${st}" value="${val}" oninput="document.getElementById('ev_${k}').value=this.value" />
      <input type="number" id="ev_${k}" min="${mn}" max="${mx}" step="${st}" value="${val}" onchange="document.getElementById('es_${k}').value=this.value" />
    </div>`;
  }).join('');
  renderCustomCloneEditor();
}

function _getCloneSlotsOrDefault(ec) {
  if (ec && Array.isArray(ec.clone_custom_slots) && ec.clone_custom_slots.length === 14) {
    return ec.clone_custom_slots.slice();
  }
  const ch = ST && ST.compiled && Array.isArray(ST.compiled.champion_slots) && ST.compiled.champion_slots.length === 14
    ? ST.compiled.champion_slots
    : null;
  if (ch && ch.some(x => x > 0)) return ch.slice();
  return (ST && ST.compiled && ST.compiled.starter && Array.isArray(ST.compiled.starter.slots))
    ? ST.compiled.starter.slots.slice()
    : new Array(14).fill(0);
}

function _getClonePaintOrDefault(ec) {
  if (ec && ec.clone_custom_paint_hex && ec.clone_custom_paint_hex.length === 160) {
    return ec.clone_custom_paint_hex;
  }
  if (ST && ST.compiled && ST.compiled.champion_paint_hex && ST.compiled.champion_paint_hex.length === 160) {
    return ST.compiled.champion_paint_hex;
  }
  return (ST && ST.compiled && ST.compiled.starter_paint_hex) || '00'.repeat(80);
}

function renderCustomCloneEditor() {
  const card = document.getElementById('customCloneCard');
  if (!card || !ST) return;
  const ec = ST.project.experimental || {};
  const show = (ec.clone_army_mode || 'off') === 'custom_clone';
  card.style.display = show ? 'block' : 'none';
  card.classList.toggle('exp-locked', !ec.enabled);
  if (!show) return;

  const oppSel = document.getElementById('ccCopyOppSel');
  if (oppSel && ST.opponents) {
    const prev = oppSel.value;
    oppSel.innerHTML = ST.opponents.map(o => `<option value="${o.bnd_id}">BND ${o.bnd_id}: ${esc(o.label)}</option>`).join('');
    if (prev) oppSel.value = prev;
  }

  const slotNames = ['Head','Core','Arms','Legs','Booster','FCS','Generator','Radiator','Inside','Extension','R-Back','L-Back','R-Arm','L-Arm'];
  const slotToCat = [0,1,2,3,4,5,6,7,8,9,10,10,11,12];
  const req = new Set([0,1,2,3,5,6,7]);
  const slots = _getCloneSlotsOrDefault(ec);

  let ap = 0, wt = 0, en = 0, maxLeg = 0, maxCore = 0, enOut = 0;
  const partMap = {};
  for (const p of ST.parts) partMap[p.cat + ':' + p.pidx] = p;
  for (let si = 0; si < 14; si++) {
    const pidx = slots[si];
    if (!pidx) continue;
    const pt = partMap[slotToCat[si] + ':' + pidx];
    if (!pt) continue;
    ap += pt.ap || 0;
    wt += pt.weight || 0;
    en += pt.en_drain || 0;
    if (si === 1) maxCore = pt.max_weight || 0;
    if (si === 3) maxLeg = pt.max_leg_weight || 0;
    if (si === 6) enOut = pt.en_output || 0;
  }
  const headPt = slots[0] ? partMap['0:' + slots[0]] : null;
  const armPt = slots[2] ? partMap['2:' + slots[2]] : null;
  const legPt = slots[3] ? partMap['3:' + slots[3]] : null;
  const coreLoad = wt - (legPt ? legPt.weight || 0 : 0);
  const legLoad = wt - (legPt ? legPt.weight || 0 : 0);
  const _armWt = armPt ? armPt.weight || 0 : 0;
  const _hdWt = headPt ? headPt.weight || 0 : 0;
  const enSurplus = enOut - en;

  const statsEl = document.getElementById('customCloneStats');
  if (statsEl) {
    statsEl.innerHTML = `<div class="grid3">
      <div><b>Total AP:</b> ${ap}</div>
      <div><b>Total Weight:</b> ${legLoad} / Leg Cap ${maxLeg} ${maxLeg && legLoad > maxLeg ? '<span class="pill pill-bad">OVERWT</span>' : ''}</div>
      <div><b>EN Balance:</b> ${en} / ${enOut} (Surplus ${enSurplus >= 0 ? '+' : ''}${enSurplus}) ${enSurplus < 0 ? '<span class="pill pill-bad">EN DEF</span>' : ''}</div>
    </div>`;
  }

  document.getElementById('customCloneSlotsGrid').innerHTML = slotNames.map((nm, si) => {
    const cat = slotToCat[si];
    const cands = ST.parts.filter(p => p.cat === cat);
    const cur = slots[si];
    const optHtml = (req.has(si) ? '' : '<option value="0">(None)</option>') + cands.map(p => `<option value="${p.pidx}" ${p.pidx===cur?'selected':''}>${esc(p.display_name)}</option>`).join('');
    return `<div class="field"><label>${esc(nm)}</label><select id="cc_s_${si}" onchange="saveCustomClone()">${optHtml}</select></div>`;
  }).join('');

  const phex = _getClonePaintOrDefault(ec);
  const swLabels = [['Base',0],['Optional',12],['Detail',24],['Joint',36],['Weapon',48]];
  document.getElementById('customClonePaintGrid').innerHTML = swLabels.map(([lbl, off]) => {
    const hexCol = '#' + phex.slice(off*2, off*2 + 6);
    return `<div class="swatch"><span class="sub">${lbl}</span><input type="color" id="cc_sw_${off}" value="${hexCol}" /></div>`;
  }).join('');
  fillSelect('ccPaintThemeSel', ST.options.paint_themes.filter(t => t !== 'vanilla'), 'nineball');
  fillSelect('exp_clone_custom_opi', ST.options.clone_custom_opi_modes || ['keep','none','opi','full_op'], ec.clone_custom_opi || 'keep');

  const aiSel = document.getElementById('exp_clone_custom_ai_donor');
  if (aiSel) {
    const aiOpts = '<option value="0">(Keep Opponent / AI Mutator)</option>' +
      (ST.opponents || []).filter(x => x.has_ai).map(x => `<option value="${x.bnd_id}">BND ${x.bnd_id}: ${esc(x.label)}</option>`).join('');
    aiSel.innerHTML = aiOpts;
    aiSel.value = String(ec.clone_custom_ai_donor || 0);
  }
}

function _buildCustomClonePaintHex(baseHex) {
  const bytes = [];
  for (let i = 0; i < baseHex.length; i += 2) bytes.push(parseInt(baseHex.slice(i, i + 2), 16));
  [0, 12, 24, 36, 48].forEach(off => {
    const hxEl = document.getElementById('cc_sw_' + off);
    if (!hxEl) return;
    const hx = hxEl.value;
    bytes[off] = parseInt(hx.slice(1,3), 16);
    bytes[off+1] = parseInt(hx.slice(3,5), 16);
    bytes[off+2] = parseInt(hx.slice(5,7), 16);
  });
  return bytes.map(b => b.toString(16).padStart(2,'0')).join('');
}

async function saveCustomClone(extraPatch) {
  const ec = (ST && ST.project && ST.project.experimental) || {};
  const slots = [];
  for (let i = 0; i < 14; i++) {
    const el = document.getElementById('cc_s_' + i);
    slots.push(el ? parseInt(el.value || '0', 10) : 0);
  }
  const opiEl = document.getElementById('exp_clone_custom_opi');
  const aiEl = document.getElementById('exp_clone_custom_ai_donor');
  const patch = Object.assign({
    enabled: !!document.getElementById('exp_enabled').checked,
    clone_army_mode: 'custom_clone',
    clone_custom_slots: slots,
    clone_custom_paint_hex: _getClonePaintOrDefault(ec),
    clone_custom_opi: opiEl ? opiEl.value : (ec.clone_custom_opi || 'keep'),
    clone_custom_ai_donor: aiEl ? parseInt(aiEl.value || '0', 10) : (ec.clone_custom_ai_donor || 0),
  }, extraPatch || {});
  await pushProjectPatch({experimental: patch});
  toast('Updated Custom Clone Army AC');
}

async function saveCustomClonePaint() {
  const ec = (ST && ST.project && ST.project.experimental) || {};
  const paintHex = _buildCustomClonePaintHex(_getClonePaintOrDefault(ec));
  await saveCustomClone({clone_custom_paint_hex: paintHex});
}

async function applyCustomClonePaintTheme() {
  const theme = document.getElementById('ccPaintThemeSel').value;
  ST = await api('/api/apply-preset', {clone_paint_theme: theme});
  saveAutoSave();
  renderAll();
  toast('Applied clone paint theme: ' + theme);
}

async function copyStarterToCustomClone() {
  if (!ST || !ST.compiled || !ST.compiled.starter) return;
  await saveCustomClone({
    clone_custom_slots: ST.compiled.starter.slots.slice(),
    clone_custom_paint_hex: ST.compiled.starter_paint_hex || '',
  });
}

async function copyChampToCustomClone() {
  if (!ST || !ST.compiled) return;
  await saveCustomClone({
    clone_custom_slots: (ST.compiled.champion_slots || []).slice(),
    clone_custom_paint_hex: ST.compiled.champion_paint_hex || '',
    clone_custom_ai_donor: 4350,
  });
}

async function copyOppToCustomClone() {
  const sel = document.getElementById('ccCopyOppSel');
  if (!sel || !ST || !ST.opponents) return;
  const bid = parseInt(sel.value, 10);
  const opp = ST.opponents.find(x => x.bnd_id === bid);
  if (!opp) return;
  await saveCustomClone({
    clone_custom_slots: opp.slots.slice(),
    clone_custom_ai_donor: opp.has_ai ? opp.bnd_id : 0,
  });
}

async function randomizeCustomClone() {
  if (!ST || !ST.parts) return;
  const slotToCat = [0,1,2,3,4,5,6,7,8,9,10,10,11,12];
  const req = new Set([0,1,2,3,5,6,7]);
  const pick = arr => arr[Math.floor(Math.random() * arr.length)];
  const slots = slotToCat.map((cat, si) => {
    const cands = ST.parts.filter(p => p.cat === cat);
    if (!cands.length) return 0;
    if (!req.has(si) && si !== 12 && si !== 4 && Math.random() < 0.25) return 0;
    return pick(cands).pidx;
  });
  await saveCustomClone({clone_custom_slots: slots});
}

async function pushExpUpdate() {
  const ec = (ST && ST.project && ST.project.experimental) || {};
  const keys = [
    'p1_damage_taken_mult','vs_damage_mult','heat_buildup_mult','turn_speed_mult',
    'boost_speed_mult','en_regen_mult','boost_drain_mult','knockback_mult',
    'gravity_mult','jump_mult','blade_lunge_mult','oboost_speed_mult',
    'flare_chaos_mult','ai_missile_avoid_mult','mission_bonus_mult',
  ];
  const exp = {
    enabled: !!document.getElementById('exp_enabled').checked,
    weapon_break_mode: document.getElementById('exp_weapon_break_mode').value,
    ai_chaos_mode: document.getElementById('exp_ai_chaos_mode').value,
    clone_army_mode: document.getElementById('exp_clone_army_mode').value,
    clone_custom_slots: Array.isArray(ec.clone_custom_slots) ? ec.clone_custom_slots.slice() : [],
    clone_custom_paint_hex: ec.clone_custom_paint_hex || '',
    clone_custom_opi: ec.clone_custom_opi || 'keep',
    clone_custom_ai_donor: ec.clone_custom_ai_donor || 0,
    no_overweight_penalty: !!document.getElementById('exp_no_overweight_penalty').checked,
    heaven_or_hell: !!document.getElementById('exp_heaven_or_hell').checked,
    sandbox_unlimited_build: !!document.getElementById('exp_sandbox_unlimited_build').checked,
    rapid_fire_weapons: !!document.getElementById('exp_rapid_fire_weapons').checked,
    cross_pool_ac_shuffle: !!document.getElementById('exp_cross_pool_ac_shuffle').checked,
    allow_illegal_starter: !!document.getElementById('exp_allow_illegal_starter').checked,
  };
  keys.forEach(k => {
    const el = document.getElementById('ev_' + k);
    if (el) exp[k] = parseFloat(el.value || '1.0');
  });
  await pushProjectPatch({experimental: exp});
  toast(exp.enabled ? 'Updated Experimental Lab settings' : 'Experimental Lab locked (0 patches emitted)');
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
      <label data-tip="Gives this opponent OP-INTENSIFY functions (mobile back cannons, blade waves, faster radar/boost)."><input type="checkbox" id="op_has_opi" ${o.has_opi?'checked':''} /> Enable OP-INTENSIFY (Bit 15)</label>
      <label data-tip="Unlocks all 10 OP-INTENSIFY enhancement bits (0xFFFF) on this opponent AC."><input type="checkbox" id="op_full_enh" ${o.op_mask[0]===65535?'checked':''} /> Full 10 OP-I Enhancements (0xFFFF)</label>
    </div>
    <div class="field" data-tip="Copy the 5,120-byte combat AI brain (movement, dodging, aggression, weapon usage) from another Arena or Mission opponent." style="margin-bottom:10px;"><label>Copy AI Brain From Opponent</label><select id="op_ai_donor">${aiOpts}</select></div>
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

// Non-AC Enemy Editor tab
const NONAC_SLIDER_TIPS = {
  ap_mult: 'Scales Armor Points (AP) across all active non-protected MTs, bosses, helicopters, and turrets (0.1x to 5.0x).',
  shell_def_shift: 'Shifts Shell Defense across all active non-protected enemies (-15 to +15, clamped -8..+7). Positive = tankier vs kinetic weapons.',
  en_def_shift: 'Shifts Energy Defense across all active non-protected enemies (-15 to +15, clamped -8..+7). Negative = vulnerable to lasers/plasma.',
  wpn_dmg_mult: 'Scales Weapon 1 & Weapon 2 damage in BND 10 sub[1] across active non-protected enemies (0.1x to 5.0x).',
  speed_mult: 'Scales turn speed, forward/strafe acceleration, and max movement/vertical speeds across active non-protected enemies (0.25x to 3.0x).',
};
function _nonAcDefPct(d) {
  const clamped = Math.max(-8, Math.min(7, parseInt(d || 0, 10)));
  return Math.round(((8 - clamped) / 8) * 1000) / 10;
}
function _nonAcEffAp(ap, d) {
  const clamped = Math.max(-8, Math.min(7, parseInt(d || 0, 10)));
  return Math.round((ap * 8) / (8 - clamped));
}
function _defBadge(d) {
  const pct = _nonAcDefPct(d);
  const sign = d > 0 ? '+' : '';
  const cls = d >= 4 ? 'pill-bad' : (d >= 1 ? 'pill-warn' : (d <= -1 ? 'pill-good' : ''));
  return `<span class="pill ${cls}">${sign}${d} (${pct}%)</span>`;
}
function renderNonAcTab() {
  const ng = (ST && ST.project && ST.project.non_ac_global) || {};
  const list = (ST && ST.non_ac_enemies) || [];
  const modCount = (ST && ST.compiled && ST.non_ac_edit_count) || (ST && ST.non_ac_edit_count) || list.filter(e => e.modified).length;
  const modPill = document.getElementById('nonAcModPill');
  if (modPill) {
    modPill.textContent = modCount + ' Modified';
    modPill.className = 'pill ' + (modCount > 0 ? 'pill-warn' : '');
  }

  const bw = list.find(e => e.index === 46);
  const bwPill = document.getElementById('bwStatsPill');
  const bwSum = document.getElementById('bwLiveSummary');
  if (bw && bwPill && bwSum) {
    const sSign = bw.shell_def > 0 ? '+' : '';
    const eSign = bw.en_def > 0 ? '+' : '';
    bwPill.textContent = `AP ${bw.ap.toLocaleString()} | SH ${sSign}${bw.shell_def} / EN ${eSign}${bw.en_def}`;
    const effEnAp = _nonAcEffAp(bw.ap, bw.en_def).toLocaleString();
    const effShAp = _nonAcEffAp(bw.ap, bw.shell_def).toLocaleString();
    bwSum.innerHTML = `<b>Active Big White:</b> AP <b>${bw.ap.toLocaleString()}</b> &bull; vs Energy: <b>${bw.en_dmg_pct}% dmg</b> (~${effEnAp} eff. AP) &bull; vs Shell: <b>${bw.shell_dmg_pct}% dmg</b> (~${effShAp} eff. AP)<br><span class="sub">Spawns: ${esc(bw.missions.join(', '))}</span>`;
  } else if (bwPill && bwSum) {
    bwPill.textContent = 'No ISO';
    bwSum.textContent = 'Load an ISO to inspect and tune Big White (#46).';
  }

  const bwEnEl = document.getElementById('na_bw_en_def');
  if (bwEnEl) bwEnEl.value = (ng.big_white_en_def === null || ng.big_white_en_def === undefined) ? '' : String(ng.big_white_en_def);
  const bwShEl = document.getElementById('na_bw_shell_def');
  if (bwShEl) bwShEl.value = (ng.big_white_shell_def === null || ng.big_white_shell_def === undefined) ? '' : String(ng.big_white_shell_def);
  const bwApEl = document.getElementById('na_bw_ap_mult');
  if (bwApEl) bwApEl.value = ng.big_white_ap_mult !== undefined ? ng.big_white_ap_mult : 1.0;
  const rndEl = document.getElementById('na_randomize_defenses');
  if (rndEl) rndEl.checked = !!ng.randomize_defenses;

  const sliders = [
    ['ap_mult', 'Global Enemy AP Mult', 0.1, 5.0, 0.1],
    ['en_def_shift', 'Global Energy Def Shift', -8, 8, 1],
    ['shell_def_shift', 'Global Shell Def Shift', -8, 8, 1],
    ['wpn_dmg_mult', 'Global Weapon Dmg Mult', 0.1, 5.0, 0.1],
    ['speed_mult', 'Global Mobility / Speed', 0.25, 3.0, 0.05],
  ];
  const sw = document.getElementById('nonAcSlidersWrap');
  if (sw) {
    sw.innerHTML = sliders.map(([k, lbl, mn, mx, st]) => {
      const val = ng[k] !== undefined ? ng[k] : (k.includes('shift') ? 0 : 1.0);
      return `<div class="slider-row" data-tip="${esc(NONAC_SLIDER_TIPS[k] || '')}">
        <label>${esc(lbl)}</label>
        <input type="range" id="nas_${k}" min="${mn}" max="${mx}" step="${st}" value="${val}" oninput="document.getElementById('nav_${k}').value=this.value" />
        <input type="number" id="nav_${k}" min="${mn}" max="${mx}" step="${st}" value="${val}" onchange="document.getElementById('nas_${k}').value=this.value" />
      </div>`;
    }).join('');
  }

  renderNonAcTable();
  renderNonAcInspector();
}
async function pushNonAcGlobalPatch() {
  const bwEnRaw = document.getElementById('na_bw_en_def').value;
  const bwShRaw = document.getElementById('na_bw_shell_def').value;
  const patch = {
    ap_mult: parseFloat(document.getElementById('nav_ap_mult')?.value || '1.0'),
    en_def_shift: parseInt(document.getElementById('nav_en_def_shift')?.value || '0', 10),
    shell_def_shift: parseInt(document.getElementById('nav_shell_def_shift')?.value || '0', 10),
    wpn_dmg_mult: parseFloat(document.getElementById('nav_wpn_dmg_mult')?.value || '1.0'),
    speed_mult: parseFloat(document.getElementById('nav_speed_mult')?.value || '1.0'),
    randomize_defenses: !!document.getElementById('na_randomize_defenses')?.checked,
    big_white_en_def: bwEnRaw === '' ? null : parseInt(bwEnRaw, 10),
    big_white_shell_def: bwShRaw === '' ? null : parseInt(bwShRaw, 10),
    big_white_ap_mult: parseFloat(document.getElementById('na_bw_ap_mult')?.value || '1.0'),
  };
  await pushProjectPatch({non_ac_global: patch});
  toast('Updated Non-AC global & Big White settings');
}
async function applyBigWhitePreset(enDef, shellDef, apMult) {
  await pushProjectPatch({non_ac_global: {
    big_white_en_def: enDef,
    big_white_shell_def: shellDef,
    big_white_ap_mult: apMult,
  }});
  toast('Applied Big White preset!');
}
function renderNonAcTable() {
  const tbody = document.getElementById('nonAcTblBody');
  const cntLbl = document.getElementById('nonAcCountLbl');
  if (!tbody || !ST) return;
  const list = ST.non_ac_enemies || [];
  const q = (document.getElementById('nonAcSearchInp')?.value || '').trim().toLowerCase();
  const cat = document.getElementById('nonAcCatFilter')?.value || 'all_combat';
  const showProt = !!document.getElementById('nonAcShowProtected')?.checked;
  const showUnused = !!document.getElementById('nonAcShowUnused')?.checked;

  const filtered = list.filter(e => {
    if (!showProt && e.protected && cat !== 'all') return false;
    if (!showUnused && e.total_spawns === 0 && cat !== 'all') return false;
    if (cat === 'all_combat' && (e.protected || e.total_spawns === 0)) return false;
    else if (cat === 'modified' && !e.modified) return false;
    else if (!['all_combat', 'modified', 'all'].includes(cat) && e.category !== cat) return false;
    if (q) {
      const hay = (e.index + ' ' + e.name + ' ' + e.category + ' ' + e.missions.join(' ')).toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (cntLbl) cntLbl.textContent = filtered.length + ' shown / ' + list.length + ' total';
  tbody.innerHTML = filtered.map(e => {
    const modBadge = e.modified ? ' <span class="pill pill-warn">MOD</span>' : '';
    const protBadge = e.protected ? ' <span class="pill pill-bad">SCRIPTED</span>' : '';
    const mPreview = e.missions.length ? e.missions.slice(0, 2).join(', ') + (e.missions.length > 2 ? ` (+${e.missions.length - 2})` : '') : 'Unused';
    const wSum = (e.w0_damage || e.w1_damage) ? `${e.w0_damage} (${e.w0_type.slice(0,2)}) / ${e.w1_damage} (${e.w1_type.slice(0,2)})` : '-';
    return `<tr class="click-row ${selNonAcIdx===e.index?'sel-row':''}" onclick="selectNonAcEnemy(${e.index})">
      <td>#${e.index}</td>
      <td><b>${esc(e.name)}</b>${modBadge}${protBadge}<div class="sub">${esc(mPreview)}</div></td>
      <td>${e.ap.toLocaleString()}</td>
      <td>${_defBadge(e.shell_def)}</td>
      <td>${_defBadge(e.en_def)}</td>
      <td>${esc(wSum)}</td>
    </tr>`;
  }).join('') || '<tr><td colspan="6" class="sub">No matching non-AC enemies (load ISO or adjust filters).</td></tr>';
}
function selectNonAcEnemy(idx) {
  selNonAcIdx = idx;
  renderNonAcTable();
  renderNonAcInspector();
}
function _updateNonAcLiveDefPreview() {
  const apEl = document.getElementById('ne_ap');
  const sdEl = document.getElementById('ne_shell_def');
  const edEl = document.getElementById('ne_en_def');
  const box = document.getElementById('nonAcEffPreview');
  if (!apEl || !sdEl || !edEl || !box) return;
  const ap = parseInt(apEl.value || '1', 10);
  const sd = Math.max(-8, Math.min(7, parseInt(sdEl.value || '0', 10)));
  const ed = Math.max(-8, Math.min(7, parseInt(edEl.value || '0', 10)));
  box.innerHTML = `<b>Live Damage Preview:</b> Shell takes <b>${_nonAcDefPct(sd)}%</b> (~${_nonAcEffAp(ap, sd).toLocaleString()} eff. AP) &bull; Energy takes <b>${_nonAcDefPct(ed)}%</b> (~${_nonAcEffAp(ap, ed).toLocaleString()} eff. AP)`;
}
function renderNonAcInspector() {
  const wrap = document.getElementById('nonAcInspectorBody');
  if (!wrap || !ST) return;
  const list = ST.non_ac_enemies || [];
  let e = list.find(x => x.index === selNonAcIdx);
  if (!e && list.length) { e = list[0]; selNonAcIdx = e.index; }
  if (!e) { wrap.innerHTML = '<span class="sub">Load an ISO to inspect non-AC enemies.</span>'; return; }

  const v = e.vanilla || {};
  const peerWarn = (e.shared_weapon_bank_peers && e.shared_weapon_bank_peers.length)
    ? `<div style="background:#1c2512;border:1px solid #d2992266;border-radius:7px;padding:7px 10px;margin-bottom:10px;font-size:12px;"><b>Shared Weapon Bank #${e.weapon_bank_idx}:</b> Editing Weapon 1/2 here also updates peers: ${e.shared_weapon_bank_peers.map(p => '#' + p).join(', ')}.</div>`
    : '';
  const protWarn = e.protected
    ? `<div class="danger-banner" style="padding:8px 10px;margin-bottom:10px;"><b>&#9888; Protected Scripted Object:</b> Vanilla triggers/invincible props (e.g. 60,000 AP / +100 def) are excluded from global tuning. Manual edits may break mission scripts!</div>`
    : '';

  const fld = (id, lbl, val, step, mn, mx, tip, vanVal) => {
    const vanNote = (vanVal !== undefined && vanVal !== val) ? ` <span class="sub">(van: ${vanVal})</span>` : '';
    return `<div class="field" data-tip="${esc(tip)}"><label>${esc(lbl)}${vanNote}</label><input type="number" id="ne_${id}" value="${val}" step="${step}" min="${mn}" max="${mx}" oninput="_updateNonAcLiveDefPreview()" /></div>`;
  };

  wrap.innerHTML = `
    <div style="margin-bottom:8px;">
      <b>#${e.index} &mdash; ${esc(e.name)}</b>
      <span class="pill">${esc(e.category)}</span>
      ${e.modified ? '<span class="pill pill-warn">MODIFIED</span>' : ''}
      <div class="sub" style="margin-top:3px;">Behavior ID: ${e.behavior_id} &bull; Weapon Bank: ${e.weapon_bank_idx} &bull; Spawns (${e.total_spawns}): ${esc(e.missions.join(', ') || 'None')}</div>
    </div>
    ${protWarn}${peerWarn}
    <div id="nonAcEffPreview" style="background:#0c111b;border:1px solid var(--border);border-radius:7px;padding:7px 10px;margin-bottom:10px;font-size:12.5px;"></div>
    <h4 style="margin:6px 0;color:#fff;font-size:13px;">Hull &amp; Defenses</h4>
    <div class="form-grid" style="margin-bottom:10px;">
      ${fld('ap','Armor Points (AP)',e.ap,100,1,65535,'Enemy hit points (u16, 1..65535).',v.ap)}
      ${fld('en_def','Energy Def (-8..+7)',e.en_def,1,-8,7,'Energy damage multiplier byte (-8=200% dmg, 0=100%, +3=62.5%, +7=12.5%).',v.en_def)}
      ${fld('shell_def','Shell Def (-8..+7)',e.shell_def,1,-8,7,'Kinetic/Shell damage multiplier byte (-8=200% dmg, 0=100%, +7=12.5%).',v.shell_def)}
      ${fld('special_def','Special/Armor Def (-8..+7)',e.special_def,1,-8,7,'Secondary defense multiplier used by special hit states/weakpoints (-8..+7).',v.special_def)}
    </div>
    <h4 style="margin:6px 0;color:#fff;font-size:13px;">Weapon 1 (${esc(e.w0_type)}) &amp; Weapon 2 (${esc(e.w1_type)})</h4>
    <div class="grid2" style="margin-bottom:10px;gap:10px;">
      <div style="background:#0c111b;border:1px solid var(--border);border-radius:8px;padding:8px;">
        <div class="sub" style="margin-bottom:6px;"><b>Weapon 1</b> &bull; ${esc(e.w0_type)}</div>
        <div class="form-grid">
          ${fld('w0_damage','W1 Damage',e.w0_damage,10,0,65535,'Base damage per hit (u16).',v.w0_damage)}
          ${fld('w0_heat','W1 Heat',e.w0_heat,5,0,65535,'Heat inflicted per hit (u16).')}
          ${fld('w0_ammo','W1 Ammo',e.w0_ammo,1,0,65535,'Ammo count before weapon exhaustion/reload (u16).')}
          ${fld('w0_reload','W1 Reload Frames',e.w0_reload,1,0,255,'Delay in frames between shots (0..255). Lower = faster fire rate!')}
          ${fld('w0_velocity','W1 Velocity',e.w0_velocity,0.1,0,100,'Projectile speed (float).')}
          ${fld('w0_range','W1 Range',e.w0_range,10,0,5000,'Weapon effective range (float).')}
        </div>
      </div>
      <div style="background:#0c111b;border:1px solid var(--border);border-radius:8px;padding:8px;">
        <div class="sub" style="margin-bottom:6px;"><b>Weapon 2</b> &bull; ${esc(e.w1_type)}</div>
        <div class="form-grid">
          ${fld('w1_damage','W2 Damage',e.w1_damage,10,0,65535,'Base damage per hit (u16).',v.w1_damage)}
          ${fld('w1_heat','W2 Heat',e.w1_heat,5,0,65535,'Heat inflicted per hit (u16).')}
          ${fld('w1_ammo','W2 Ammo',e.w1_ammo,1,0,65535,'Ammo count (u16).')}
          ${fld('w1_reload','W2 Reload Frames',e.w1_reload,1,0,255,'Delay in frames between shots (0..255). Lower = faster fire rate!')}
          ${fld('w1_velocity','W2 Velocity',e.w1_velocity,0.1,0,100,'Projectile speed (float).')}
          ${fld('w1_range','W2 Range',e.w1_range,10,0,5000,'Weapon effective range (float).')}
        </div>
      </div>
    </div>
    <h4 style="margin:6px 0;color:#fff;font-size:13px;">Mobility &amp; Hitbox</h4>
    <div class="form-grid">
      ${fld('max_fwd_speed','Max Forward Speed',e.max_fwd_speed,0.05,0,10,'Top ground/hover forward speed (float).',v.max_fwd_speed)}
      ${fld('fwd_accel','Forward Accel',e.fwd_accel,0.05,0,5,'Forward acceleration rate (float).')}
      ${fld('max_strafe_speed','Max Strafe / Air Speed',e.max_strafe_speed,0.05,0,10,'Top strafe / aerial cruising speed (float).',v.max_strafe_speed)}
      ${fld('strafe_accel','Strafe Accel',e.strafe_accel,0.05,0,5,'Strafe acceleration rate (float).')}
      ${fld('max_vert_speed','Max Vertical Speed',e.max_vert_speed,0.05,0,10,'Vertical climb/hover speed cap (float).')}
      ${fld('turn_speed','Turn Speed',e.turn_speed,0.002,0,0.5,'Rotation speed in radians/frame (float).')}
      ${fld('hitbox_radius','Hitbox Radius',e.hitbox_radius,0.5,0,100,'Collision sphere radius (float).')}
      ${fld('hitbox_height','Hitbox Height',e.hitbox_height,0.5,0,100,'Collision height (float).')}
    </div>
    <div class="bar-group" style="margin-top:12px;">
      <button class="primary" onclick="saveNonAcInspector(${e.index})">Save Enemy #${e.index}</button>
    </div>`;
  _updateNonAcLiveDefPreview();
}
async function saveNonAcInspector(idx) {
  const ed = {};
  document.querySelectorAll('[id^="ne_"]').forEach(el => {
    const fk = el.id.slice(3);
    ed[fk] = (el.step && el.step.includes('.')) ? parseFloat(el.value || '0') : parseInt(el.value || '0', 10);
  });
  await pushProjectPatch({non_ac_overrides: {[String(idx)]: ed}});
  toast('Saved Enemy #' + idx + ' edits!');
}
async function resetSelectedNonAc() {
  if (selNonAcIdx === null || selNonAcIdx === undefined) return;
  await pushProjectPatch({clear_non_ac_enemy: selNonAcIdx});
  toast('Cleared manual overrides for Enemy #' + selNonAcIdx);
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

const DEFAULT_HELP_TEXT = 'Hover over any option, dropdown, slider, or button to see what it changes in-game.';
const TIP_MAP = {
  engineModeSel: 'Randomizer + Editor randomizes parts/tiers/opponents then layers your edits on top. Pure Editor keeps vanilla progression and only applies your Difficulty & manual edits.',
  verPill: 'Click to check GitHub Releases for a newer BigWhite version.',
  legalPill: 'Live starter build legality check (checks Head/Core/Arms/Legs/FCS/Gen/Rad, Weight, EN Surplus >= threshold, and Booster for non-Tank/Hover legs).',
  isoPathInp: 'Path to your unmodified Silent Line: Armored Core (USA / SLUS-20644) ISO. Never modified in-place.',
  btnBrowseIso: 'Pick your clean USA Silent Line ISO from disk (original file is never altered).',
  btnLoadIso: 'Parse all 428 parts, OTH stat blocks, combat weapon BNDs, 34 missions, 41 Arena ranks, and 84 opponent ACs from the ISO.',
  btnResetAll: 'Clear all manual part, starter, difficulty, mission, and opponent overrides back to default (also clears browser auto-save).',
  btnToggleInlineHelp: 'Show or hide inline help descriptions directly underneath every option, slider, and checkbox (no hovering needed!).',
  btnOpenGuide: 'Open the full searchable Option & Preset Guide modal listing every mode preset, randomizer rule, difficulty slider, and Experimental Lab setting.',
  btnGoBuild: 'Jump straight to Tab 8 (Build & Export) to write your patched ISO and trackers.',
  seedInp: 'Any text or hex seed. Identical Seed + settings produce the exact same randomized ISO.',
  btnNewSeed: 'Roll a fresh random 8-character hex seed.',
  modePresetSel: 'Curated one-click game modes (e.g. Rags to Raven, Discord Gauntlet, For Answer Turbo, Musical Chairs). Select one to preview, then click Apply Mode Preset.',
  btnApplyModePreset: 'Apply the selected Mode Preset across Tab 1 options while keeping your current Seed.',
  shareCodeInp: 'Paste a BIGWHITE-... (or legacy ACSLU3-/ACSLW2-) Share Code here and click Load Code to copy someone else\'s exact setup + custom edits (zero files needed!).',
  btnCopyCode: 'Encode your entire setup (Seed, Randomizer options, Difficulty sliders, and all custom edits) into one copy-pasteable BIGWHITE-... code.',
  btnLoadCode: 'Decode the pasted BIGWHITE-... / ACSLU3- / ACSLW2- Share Code and apply it immediately.',
  r_shop_curve: 'Parts available per shop tier: vanilla, starved (45 in Tier 0), balanced (~100 per tier), or open (210 parts in Tier 0 from Mission 1).',
  r_shop_tier_pace: 'Controls how often bulk Shop waves unlock (every wave now sends an in-game Global Cortex mail listing every unlocked part!): vanilla (M10 / M23), fast (M4 / M10), instant (M1 / M2), waves_5, waves_6, waves_6_fast, or custom (uses Unlock Every N Missions & Parts Per Unlock Wave).',
  r_shop_unlock_every: 'Custom Shop Wave cadence (1-15 missions between bulk shop restocks). Editing this automatically sets Shop Tier Pace = custom. Each wave triggers an in-game mail listing every newly unlocked part!',
  r_shop_unlock_count: 'Custom Shop Wave batch size (1-100 parts per bulk unlock wave). Editing this automatically sets Shop Tier Pace = custom (remaining parts fold into the final wave so all 428 parts remain obtainable).',
  r_shop_drip_mode: 'Drip-feeds individual Shop unlocks after missions using free BND 3030/3009 slots: off, every_mission (1 part/mission M1-M30), every_2_missions (1 part every 2 missions), or double_drip (2 parts/mission M1-M19)!',
  r_economy_mode: 'Controls part prices: vanilla, poverty (starter parts capped <= vanilla starter), chaos_prices (0.25x-2.5x), dollar_store (10% cost), or hyperinflation (1.5x-4x).',
  r_starter_leg_type: 'Force your Starting AC to use a specific leg class (biped, light, mid, heavy, rj, quad, tank, hover) or any.',
  r_starter_archetype: 'Starter combat theme: standard, glass_cannon (<=8300 AP), juggernaut (>=9000 AP), blade_dancer, oops_all_rockets, one_gun_wonder, or full_arsenal.',
  r_manufacturer: 'Bias Starter AC parts toward Crest, Mirage, or Kisaragi when legal parts exist.',
  r_paint_theme: 'Apply a curated color scheme to your Starter AC (vanilla, random, gundam, nineball, eva01, white_glint, stealth, gold_royal, cyberpunk, military).',
  r_en_margin: 'Minimum Generator EN Output minus total Starter AC EN Drain (default: 1200) so your AC always has healthy boost/energy regen.',
  r_starter_stash_count: 'Grant 0-12 extra unequipped parts directly in your Garage at New Game via MIPS hook (removed from Shop/Hidden to preserve 428 uniqueness).',
  r_frame_chaos: 'Scales weight, AP, defenses, EN drain/output, cooling, booster power, and leg speed (mild: 0.8-1.25x, wild: 0.55-1.75x, absurd: 0.35-2.5x). Preserves EO cores.',
  r_weapon_chaos: 'Randomizes weapon damage, heat, reload delay, ammo cost, and laser blade EN drain/length (mirrored to both Garage OTH and live combat BNDs).',
  r_fcs_chaos: 'Randomizes all 12 FCS parts\' Max Lock Count, Lock Speed, Sight Width/Height, and Lock Range (god_fcs gives 12 locks, instant lock, 1500 range).',
  r_weapon_stat_shuffle: 'Weapon Musical Chairs: swaps entire weapon stat profiles (damage, ammo, reload, velocity, range) between weapons while keeping 3D models intact.',
  r_ballistics_mode: 'Scales projectile velocity and weapon range (hitscan boosts projectile speed 2.5x and range 1.6x; floating mines stay at 0.0).',
  r_physics_mode: 'Global combat feel: for_answer_turbo (1.6x speed / 1.5x boost), heavy_armor (2x AP), rocket_tag (0.5x AP / 1.8x dmg), or low_en_drain (0.5x drain).',
  r_name_tag_mode: 'stat_grades appends ++/+/-/-- power grades to modified part names in-game; mystery masks names as X001-VIPER codenames.',
  r_ammo_mode: 'Weapon ammo multiplier: vanilla, scarcity (0.5x-0.75x), double (2x), triple (3x), or chaos (0.5x-2.5x).',
  r_op_slot_mode: 'Core Optional slots & part slot costs: vanilla, cheap (cores get 20 slots, optional parts cost 1), or chaos.',
  c_respect_shop_quantities: 'Guarantees Tier 0 starts with at least 2-6 parts in each core category (weapons, legs, generators, boosters) even in starved runs.',
  c_weighted_tiers: 'Biases high-price / late-game parts (like Karasawa, Moonlight, ROZ) toward later Shop Tiers, Unlocks, and Hidden slots.',
  c_starter_back_second_copy: 'Places a buyable second copy of your Starter AC\'s single-slot back weapon(s) in Tier 0 so you can dual-equip them early.',
  c_op_intensify_hidden_only: 'Locks OP-INTENSIFY out of Shop Tiers and Starter Stash so you must earn it from a hidden mission pickup or S-rank objective.',
  c_shuffle_unlock_modes: 'Randomizes whether the 27 Arena/Rank/Corp milestone unlocks are gifted straight to your Garage (REWARD) or added to the Shop.',
  c_fast_unlocks: 'Cuts Arena milestone wins from 2/6/13/20 to 1/3/6/10 and Corporate thresholds from 13/10/7 to 5/4/3. Unlock mails announce exact randomized parts!',
  c_start_with_opi: 'Guarantees OP-INTENSIFY is placed directly into your Starting Garage at New Game.',
  c_require_lockon_weapon: 'Guarantees your Starter AC has at least one lock-on ranged gun/missile (never blade/rocket-only).',
  c_randomize_starter_extras: 'Equip random Inside and Extension parts on your Starter AC from Mission 1.',
  c_randomize_arena_acs: 'Shuffles the 41 Arena pilots (keeping AC, pilot name, AC name, and bio matched) and shuffles the 12 EX Arena ACs among EX slots.',
  c_randomize_arena_paint: 'Applies unique randomized color schemes to all Arena & Mission opponent ACs.',
  c_randomize_mission_acs: 'Shuffles the 31 vanilla Mission enemy ACs across story/corporate mission encounter slots.',
  c_shuffle_arena_ranks: 'Scrambles which Arena pilot holds Ranks E-21 through A-1 across BND 7000 & bios (BND 7100..7140) without shuffling EX Arena ACs.',
  btnHuntHard: 'Sample 40 random seeds with your current settings and automatically select the highest difficulty score.',
  btnHuntEasy: 'Sample 40 random seeds with your current settings and automatically select the lowest difficulty score.',
  packCountInp: 'Number of blind race seeds (1-50) to roll into tournament_pack.csv and tournament_pack.html without patching ISOs.',
  packPrefixInp: 'Short prefix for generated tournament race seeds (e.g. RACE -> RACE-01-XXXX).',
  packDirInp: 'Output folder for the Tournament Pack CSV and HTML lobby sheet.',
  btnMakePack: 'Generate a blind multi-seed Tournament Pack (CSV + HTML lobby sheet with Share Codes & Checksums).',
  diffPresetSel: 'Difficulty preset: story (easier/richer), standard (vanilla), veteran (tougher + enemy OP-I), or nightmare (0.65x AP, 2x ammo cost, Full OP-I + Ace AI on all enemy ACs).',
  btnApplyDiffPreset: 'Overwrite all difficulty multipliers and Enemy OP-I/AI settings with the selected preset.',
  btnApplyDiffSliders: 'Apply the custom slider values and Enemy AC OP-I/AI dropdowns below.',
  d_enemy_ac_opi: 'Globally override OP-INTENSIFY on all 84 Enemy ACs (53 Arena/EX + 31 Mission): vanilla, none, all_opi (unlocked OP-I), or all_full_op (all 10 enhancements).',
  d_enemy_ac_ai: 'Globally swap the 5,120-byte combat AI brain across all 84 Enemy ACs: vanilla, shuffle_ai, rookie_ai (early Arena), or ace_ai (top-rank Arena aces).',
  partSearchInp: 'Filter all 428 playable parts by name, part type, or model code.',
  partCatFilter: 'Filter the parts table to a specific category (Head, Core, Arms, Legs, R-Arm, L-Arm, Back, etc.).',
  partModOnly: 'Show only parts you have manually edited on Tab 3.',
  outIsoInp: 'Destination path for the newly patched ISO (plus matching spoiler/tracker files alongside it).',
  btnSaveOut: 'Choose a custom filename and folder for the generated ISO.',
  btnBuildIso: 'Copy your clean ISO to Output ISO and apply all randomizer, difficulty, part, mission, Arena, and opponent patches.',
  c_html_spoiler: 'Writes a dark-mode searchable web tracker (_spoiler.html) with stat diffs, Arena Ladder viewer, and auto-saved checklists.',
  c_json_spoiler: 'Also writes machine-readable _spoiler.json alongside the text spoiler log.',
  c_no_spoiler: 'Suppresses all spoiler logs and writes only a checksum manifest (_race.txt) so racers can verify identical seeds fairly.',
  btnSaveMod: 'Save your current BigWhite setup & manual edits to a local .bwmod file.',
  btnLoadMod: 'Load a previously saved .bwmod (or legacy .acslproj.json) file from disk.',
  tabBtnExp: 'WARNING: Separate Experimental Lab for direct SLUS_206.44 ELF float mods & limit-breaking sandbox cheats. Use at your own risk!',
  expUnlockLbl: 'Master safety lock: nothing on this tab touches your ISO until you check this box.',
  btnResetExp: 'Immediately turn OFF and reset every Experimental Lab slider and switch back to vanilla 1.0x.',
  exp_weapon_break_mode: 'Patches SLUS_206.44 wepdst_cons threshold (vanilla 250.0): disabled prevents arms/weapons from ever breaking; glass_5x breaks at 50 damage.',
  exp_ai_chaos_mode: 'Mutates ALL 84 opponent AC AI blocks AND all 75 standalone AI BNDs (5500..5655): psycho_1f (1-frame reflexes & max aggro), rushdown_blade (close-range charge), coward_kite (max spacing/evasion), lobotomy_drunk (scrambled), or franken_ai (spliced AI brains).',
  exp_clone_army_mode: 'CLONE ARMY: Replaces all 84 Arena/EX/Mission opponent AC builds & paint with your Starter AC (player_clones), Rank #1 Champion BND 4350 (champion_clones), or a custom AC you design below (custom_clone)!',
  exp_clone_custom_opi: 'Overrides OP-INTENSIFY on every opponent AC in Custom Clone Army mode: keep, none, opi (Bit 15 unlocked), or full_op (0xFFFF all 10 enhancements).',
  exp_clone_custom_ai_donor: 'Copies a 5,120-byte opponent AI brain onto all 84 Clone Army opponents (layers cleanly under AI Brain Mutator if active).',
  exp_heaven_or_hell: 'HEAVEN OR HELL: Overrides BOTH p1_damagerate & vs_damagerate to 80.0 (40x damage)! Every shot is lethal for both you and enemies!',
  exp_no_overweight_penalty: 'Sets ow_movespeed_rate_min, ow_oboomove_rate_min, & ow_gndblade_speed_rate_min ELF floats to 1.0 so overweight ACs suffer zero penalty.',
  btnApplyExp: 'Write and verify the active Experimental Lab ELF floats and sandbox overrides.',
  exp_sandbox_unlimited_build: 'CHEAT: Sets all part weights to 1 and all Generator EN outputs to 32,000 so you can equip ANY broken heavy combination!',
  exp_rapid_fire_weapons: 'CHAOS: Cuts reload frames to 1/4 across BOTH Garage OTH and Live Combat Weapon BNDs (affects enemy ACs too!).',
  exp_cross_pool_ac_shuffle: 'WARNING: Shuffles ALL 84 Arena/EX + Mission AC builds in one combined pool — Arena bosses can appear in early missions and vice versa (softlock risk!).',
  exp_allow_illegal_starter: 'Bypasses overweight / EN-deficit legality checks when exporting custom starters. Combined with No Overweight or Sandbox cheats.',
  na_bw_en_def: 'Directly override Big White (#46 I-C003-IN) Energy Defense (-8=200% dmg, 0=100%, +3=Vanilla 62.5%, +7=12.5% Energy Wall). Uses SLUS_206.44 formula floor(dmg*(8-d)/8)+1.',
  na_bw_shell_def: 'Directly override Big White (#46 I-C003-IN) Shell/Kinetic Defense (-8=200% dmg, +3=Vanilla 62.5%, +7=12.5% Shell Wall).',
  na_bw_ap_mult: 'Multiply Big White (#46) base AP (18,800) by 0.1x to 3.5x (e.g., 0.5x = 9,400 AP, 2.0x = 37,600 AP).',
  btnBwVanilla: 'Reset Big White (#46) quick-tuner overrides back to vanilla/global (18,800 AP, +3 Shell Def, +3 Energy Def).',
  btnBwEnWall: 'Set Big White Energy Defense to +7 (12.5% damage taken = 87.5% Energy Resistance wall!).',
  btnBwEnWeak: 'Set Big White Energy Defense to -6 (175% damage taken from laser rifles, plasma cannons, and blades).',
  btnBwGlass: 'Set Big White to 0.5x AP (9,400) and -4/-4 defenses (150% damage taken from all weapons).',
  btnBwRaid: 'Set Big White to 2.0x AP (37,600), +5 Shell Def (37.5%), and +6 Energy Def (25.0% dmg) for an endurance boss fight!',
  na_randomize_defenses: 'Seed-deterministically rolls Shell Defense and Energy Defense (-6 to +6) across every active non-protected MT, chopper, turret, and boss.',
  btnApplyNonAcGlobal: 'Apply Global Non-AC AP, Energy/Shell Defense shifts, Weapon Damage, Mobility, and Big White quick-tuner settings.',
  btnResetNonAc: 'Clear ALL Non-AC global multipliers, Big White quick-tuner settings, and individual enemy overrides.',
  btnResetSelNonAc: 'Clear manual overrides for the currently selected Non-AC enemy (global scaling will still apply if active).',
  nonAcCatFilter: 'Filter Non-AC enemies by combat role (Bosses, Heavy MTs, Standard MTs, Aerial/Drones, Turrets) or show only modified units.',
  nonAcShowProtected: 'Show protected scripted mission objects/triggers (e.g. 60,000 AP / +100 def walls & 1 AP objectives). Always skipped by global tuning.',
  nonAcShowUnused: 'Show unused slots in the 128-entry BND 10 sub[0] table that never spawn in missions M01..M40.',
};

function applyStaticTips() {
  for (const [id, tip] of Object.entries(TIP_MAP)) {
    const el = document.getElementById(id);
    if (!el) continue;
    el.setAttribute('data-tip', tip);
    const wrap = el.closest('.field, label');
    if (wrap && wrap !== el && !wrap.hasAttribute('data-tip')) {
      wrap.setAttribute('data-tip', tip);
    }
  }
}

(function initTooltips() {
  const tipEl = document.getElementById('bwTooltip');
  const helpEl = document.getElementById('helpBarText');
  let curTarget = null;
  let showTimer = null;
  let lastX = 0;
  let lastY = 0;

  function placeTip(x, y, target) {
    if (!x && !y && target) {
      const r = target.getBoundingClientRect();
      x = r.left + 14;
      y = r.bottom + 8;
    }
    const pad = 12;
    const tw = tipEl.offsetWidth || 280;
    const th = tipEl.offsetHeight || 60;
    let left = x + 14;
    let top = y + 18;
    if (left + tw + pad > window.innerWidth) left = Math.max(pad, x - tw - 12);
    if (top + th + 48 > window.innerHeight) top = Math.max(pad, y - th - 14);
    tipEl.style.left = Math.round(left) + 'px';
    tipEl.style.top = Math.round(top) + 'px';
  }

  function hideTip(resetBar) {
    clearTimeout(showTimer);
    showTimer = null;
    tipEl.classList.remove('show');
    if (resetBar) helpEl.textContent = DEFAULT_HELP_TEXT;
  }

  document.addEventListener('mouseover', e => {
    const t = e.target && e.target.closest ? e.target.closest('[data-tip]') : null;
    if (!t) return;
    if (t === curTarget) return;
    curTarget = t;
    const txt = t.getAttribute('data-tip') || '';
    if (!txt) return;
    helpEl.textContent = txt;
    lastX = e.clientX;
    lastY = e.clientY;
    clearTimeout(showTimer);
    tipEl.classList.remove('show');
    showTimer = setTimeout(() => {
      if (!curTarget) return;
      tipEl.textContent = txt;
      tipEl.classList.add('show');
      placeTip(lastX, lastY, curTarget);
    }, 170);
  });

  document.addEventListener('mousemove', e => {
    if (!curTarget) return;
    lastX = e.clientX;
    lastY = e.clientY;
    if (tipEl.classList.contains('show')) placeTip(lastX, lastY, curTarget);
  });

  document.addEventListener('mouseout', e => {
    if (!curTarget) return;
    const rel = e.relatedTarget && e.relatedTarget.closest ? e.relatedTarget.closest('[data-tip]') : null;
    if (rel === curTarget) return;
    if (!rel) {
      curTarget = null;
      hideTip(true);
    }
  });

  document.addEventListener('focusin', e => {
    const t = e.target && e.target.closest ? e.target.closest('[data-tip]') : null;
    if (!t) return;
    const txt = t.getAttribute('data-tip') || '';
    if (txt) helpEl.textContent = txt;
  });
  document.addEventListener('mousedown', () => hideTip(false));
  window.addEventListener('scroll', () => hideTip(false), true);
  applyStaticTips();
})();

const INLINE_HELP_KEY = 'bigwhite_inline_help_v4';
function toggleInlineHelp(forceState) {
  let on = !document.body.classList.contains('show-inline-help');
  if (typeof forceState === 'boolean') on = forceState;
  document.body.classList.toggle('show-inline-help', on);
  const btn = document.getElementById('btnToggleInlineHelp');
  if (btn) {
    btn.textContent = on ? 'Inline Info: ON' : 'Inline Info: OFF';
    btn.classList.toggle('primary', on);
  }
  try { localStorage.setItem(INLINE_HELP_KEY, on ? '1' : '0'); } catch (e) {}
}

function openOptionGuide() {
  document.getElementById('optionGuideModal').classList.add('open');
  renderOptionGuide();
  const s = document.getElementById('guideSearchInp');
  if (s) s.focus();
}
function closeOptionGuide() {
  document.getElementById('optionGuideModal').classList.remove('open');
}
function renderOptionGuide() {
  const q = (document.getElementById('guideSearchInp')?.value || '').trim().toLowerCase();
  const rows = [];
  const addSec = (group, title, desc) => {
    if (q && !(group + ' ' + title + ' ' + desc).toLowerCase().includes(q)) return;
    rows.push(`<div class="guide-item"><div class="sub">${esc(group)}</div><b>${esc(title)}</b><div style="margin-top:3px;color:#cdd9ed;font-size:12.5px;">${esc(desc)}</div></div>`);
  };
  if (ST && ST.options) {
    Object.entries(ST.options.mode_preset_descriptions || {}).forEach(([k, v]) => addSec('Mode Presets (Tab 1)', k, v));
    Object.entries(ST.options.difficulty_preset_descriptions || {}).forEach(([k, v]) => addSec('Difficulty Presets (Tab 2)', k, v));
  }
  Object.entries(DIFF_SLIDER_TIPS || {}).forEach(([k, v]) => addSec('Difficulty Multipliers (Tab 2)', k, v));
  Object.entries(NONAC_SLIDER_TIPS || {}).forEach(([k, v]) => addSec('Non-AC Enemy Editor (Tab 6)', k, v));
  Object.entries(EXP_SLIDER_TIPS || {}).forEach(([k, v]) => addSec('Experimental Lab Sliders (Tab 9)', k, v));
  Object.entries(TIP_MAP || {}).forEach(([id, v]) => {
    const grp = id.startsWith('exp_') || id.startsWith('btnResetExp') || id.startsWith('btnApplyExp') || id === 'tabBtnExp' || id === 'expUnlockLbl'
      ? 'Experimental Lab (Tab 9)'
      : (id.startsWith('na_') || id.includes('Bw') || id.includes('NonAc') ? 'Non-AC Enemy Editor (Tab 6)'
        : (id.startsWith('d_') || id.includes('Diff') ? 'Difficulty & Enemies (Tab 2)' : 'Studio Controls & Randomizer'));
    addSec(grp, id, v);
  });
  document.getElementById('optionGuideList').innerHTML = rows.join('') || '<div class="sub">No matching options found.</div>';
}

document.addEventListener('keydown', e => { if (e.key === 'Escape') closeOptionGuide(); });
try {
  if (localStorage.getItem(INLINE_HELP_KEY) === '1') toggleInlineHelp(true);
} catch (e) {}

refreshState().catch(e => toast('Init error: ' + e.message));
</script>
</body>
</html>
"""

STUDIO_HTML = _RAW_STUDIO_HTML.replace("__ICON_32__", ICON_32_DATA_URI).replace("__ICON_64__", ICON_64_DATA_URI)
