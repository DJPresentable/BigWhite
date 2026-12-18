<p align="left">
  <img src="assets/bigwhite.png" alt="BigWhite Pixel Icon" width="76" align="left" style="margin-right: 14px;" />
</p>

# BigWhite (`v4.7.0`) — *Silent Line: Armored Core* Editor, Difficulty Engine & Randomizer

<br clear="left"/>

> **Download the latest Windows app:** **[Download `BigWhite.exe` (Latest Release)](https://github.com/DJPresentable/BigWhite/releases/latest)**  
> *No Python, no command line, and no JSON editing required — just double-click `BigWhite.exe`.*

*(If Windows SmartScreen pops up on an unsigned `.exe`, click **More info** -> **Run anyway**, or build from source in 10 seconds below.)*

---

## Quick Start (3 Steps)

1. **Download & double-click `BigWhite.exe`** — the **Dark-Mode Web Studio** opens automatically in your browser.
2. **Pick your own clean USA *Silent Line: Armored Core* ISO** (`SLUS-20644`) using **Browse ISO** at the top. *(Your original ISO is never modified — BigWhite always writes a separate copy.)*
3. **Pick a preset, tweak difficulty or parts, and click `Build ISO`** — load the generated `.iso` into **PCSX2** or PS2 hardware and play!

- **Inline Descriptions, Searchable Guide & Hover Tooltips:** Toggle **Inline Info** right in the top bar to display full descriptions directly underneath every option (no hovering needed), click **`? Option Guide`** for a searchable full reference modal, or hover any control for tooltips + bottom help bar.
- **Automatic Updates:** `BigWhite.exe` automatically checks GitHub Releases on startup and installs newer versions seamlessly (or click the version badge in the top-left to check anytime; pass `--no-update-check` to skip).
- **PCSX2 Save Safety:** Patched ISOs automatically use disc ID `ACSL_RND.01` and volume label `BIGWHITE_<SEED>`, keeping memory-card saves and PCSX2 game settings separate from vanilla *Silent Line*.

---

## Share Everything With Friends in One Copy-Paste (`BIGWHITE-...`)

Want your friends or Discord lobby to race the **exact same randomizer seed, difficulty multipliers, and custom tweaks**?

- Copy your **Share Code (`BIGWHITE-...`)** on Tab 1 and paste it straight into Discord.
- Your friends paste that code into **Share Code -> Load Code** (zero files to pass around!).
- Backward-compatible with legacy `ACSLU3-...` and `ACSLW2-...` preset codes too.
- Your in-progress tweaks also **auto-save inside your browser** between sessions. (If you ever build a huge 428-part overhaul you want backed up to disk, Tab 8 has an optional **Save / Load Mod File** `.bwmod` option.)

---

## What You Can Edit & Randomize

BigWhite works either as a **Pure Editor** (on top of vanilla *Silent Line*), a **Full Randomizer**, or **Both Together** across **9 Studio Tabs**:

1. **Randomizer & Presets:** 9 curated Mode Presets (`custom`, `classic_wild`, **`rags_to_raven`**, `for_answer_turbo`, `souls_survival`, `musical_chairs`, `mecha_god_sandbox`, `discord_gauntlet`, `mystery_chaos`) — including the **`rags_to_raven`** preset (Poverty economy, random AC paint, `OP-INTENSIFY` hidden only, shuffled Arena ranks & ACs, Mission ACs, fast unlocks, balanced shop curve, vanilla enemy paint) — plus shop curves (`open` / `balanced` / `vanilla`), **Custom Shop Unlock Cadence & Wave Sizes** (`vanilla`, `fast`, `instant`, `waves_5`, `waves_6`, `waves_6_fast`, or **`custom`: Unlock Every `1..15` Missions & `1..100` Parts Per Wave** via relocated pointer-table ELF patch, with detailed **`BND 3009` in-game Global Cortex mails listing every unlocked part**), **Drip-Feed Shop Unlocks** (`every_mission`, `every_2_missions`, `double_drip` via `BND 3030`/`3009`), unlock modes & thresholds, part stats/ballistics/physics chaos, in-game stat tags, Arena rank shuffling, Seed Hunter, and Tournament Seed Packs.
2. **Difficulty & Enemies:** 5 presets (`story`, `standard`, `veteran`, `nightmare`, `custom`) + 8 live multipliers (**Player AP**, **Defenses**, **Weapon Damage**, **Ammo Cap**, **Ammo Cost**, **Mission Pay**, **Arena Prizes**, **Shop Prices**) plus **Enemy AC `OP-INTENSIFY` & AI Brain** overrides (`vanilla`, `none`, `all_opi`, `all_full_op`; `vanilla`, `shuffle_ai`, `rookie_ai`, `ace_ai`).
3. **Parts Editor (428 Playable Parts):** Visual inspector/editor for every Head, Core, Arms, Legs, Booster, FCS, Generator, Radiator, Inside, Extension, Weapon, and Optional Part — **including automatic Live Combat Weapon BND mirroring (`BND 45600 / 46600 / 47000 / 47300 / 48000`)** so weapon damage/ammo/range edits work inside actual missions and arena fights, not just the garage UI!
4. **Starter AC & Paint:** 14-slot loadout editor with live Leg Load / Core Load / EN Surplus legality meters, 80-byte RGB AC Paint picker + palette presets, and Starting Garage Stash builder (up to 12 bonus parts or starting `OP-INTENSIFY`).
5. **Arena & Opponents:** Edit all **41 Arena Ladder ranks** (Pilot Name, AC Name, Prize Money, Bio) and all **84 Opponent ACs** (53 Arena/EX + 31 Mission enemy ACs: 14-slot loadouts, Optional/OP-I bitmasks, and 5,120-byte AI swaps).
6. **Non-AC Enemies (`BND 10 sub[0]` & `sub[1]` — Big White, Bosses & MTs):** Full editor and quick-tuner for all non-AC combat units (Big White `I-C003-IN` `#46`, IBIS `#47`, Bio Weapons `#44`, New Tech Boss `#45`, Heavy MTs, Standard MTs, Helicopters, Drones, and Turrets):
   - **Damage Formula & Live Preview:** Edits signed **Energy Defense**, **Shell Defense**, and **Special/Directional Defense** (`-8` to `+7`, using `SLUS_206.44 @ 0x16D098`: `floor(base_dmg * (8 - def) / 8) + 1`, from `+7 = 12.5% dmg / 87.5% resist` down to `-8 = 200% dmg`) with live Effective AP readouts.
   - **Big White Quick-Tuner & Global Scaling:** One-click Big White presets (`Vanilla`, `Energy Wall +7`, `Energy Weak -6`, `Glass`, `Raid Boss`) plus global AP, Energy/Shell Defense shifts, seeded defense randomization, Weapon Damage, and Mobility scaling (automatically skipping protected/scripted invincible mission objects).
   - **Full Per-Enemy Inspector:** Edit AP (`1..65535`), all 3 defenses, Weapon 1 & Weapon 2 stats (`Damage`, `Heat`, `Ammo`, `Reload Frames`, `Velocity`, `Range` with shared weapon bank warnings), Mobility (`Forward/Strafe/Vertical Speed`, `Accel`, `Turn Speed`), and Hitbox size (`Radius`/`Height`).
7. **Missions & Progression:** Edit base payouts for all **34 Missions (`BND 2000`)**, visually reassign all **27 `ID=3030` Unlocks** (and `SHOP` vs `REWARD` mode, with dynamic `BND 3009` mail generation), **67 Hidden/Performance Parts**, and inspect Shop Tiers.
8. **Build & Export:** One-click ISO patcher with interactive dark-mode HTML Progress Tracker (`_spoiler.html`), spoiler text log (`_spoiler.txt`), Race Mode (`_race.txt`), and optional `.bwmod` file export/import.
9. **`⚠ Experimental Lab` (Opt-In — Gated Behind Master Safety Lock):** Completely separate, warning-wrapped lab for direct binary/engine mods (nothing applies unless explicitly unlocked):
   - **Live `SLUS_206.44` `.data` & `.rodata` Physics / Combat Floats:** Player Damage Taken (including hits from Big Whites, MTs & bosses), VS/Opponent Damage Rate, Heat Buildup, Turn Speed, Boost/Flight Speed, EN Recharge, Booster EN Drain, Knockback Force, Gravity & Fall Speed, Jump Impulse, Laser Blade Lunge Distance, Overboost Speed & Accel, Flare Chaos, AI Missile Avoidance, Weapon Breaking (`wepdst_cons`), and No Overweight Move/Boost/Blade Penalty.
   - **Enemy AI Brain Mutators (`ai_chaos_mode`):** `psycho_1f`, `rushdown_blade`, `coward_kite`, `lobotomy_drunk`, and `franken_ai` applied across all 84 opponent ACs (`53` Arena/EX + `31` Mission ACs) **plus** all 75 standalone AI BNDs (`5500..5655`).
   - **Clone Army (`clone_army_mode`):** Replace all 84 Arena/EX/Mission opponents with clones of your Starter AC (`player_clones`), Arena Rank #1 Champion `BND 4350` (`champion_clones`), or your own custom-built 14-slot AC + Paint + OP-I + AI Brain in the **Custom Enemy Clone Army Builder** (`custom_clone`).
   - **Heaven or Hell & Mission Bonus Scaling:** One-hit-KO `80.0` global damage rates (`heaven_or_hell`), plus `mission_bonus_mult` scaling all 81 non-zero `i32` bonus/penalty amounts across `BND 2200..2252` while preserving Shift-JIS label strings.
   - **Sandbox Chaos Switches:** Zero-Weight / 32,000 EN Sandbox, 4× Rapid-Fire Reload Cut (OTH + Live Combat BNDs), Cross-Pool 84-AC Chaos, and Illegal Starter Bypass.

---

## For Developers & CLI Users

### Running from Source
Requires Python 3.10+ (standard library only — zero external runtime dependencies):

```bash
# Launch the Dark-Mode Web Studio in your browser
python main.py

# Or run headless from the CLI
python main.py --iso "Silent Line - Armored Core (USA).iso" --mode-preset discord_gauntlet --difficulty-preset veteran

# Pure Editor mode from a Share Code
python main.py --iso "Silent Line - Armored Core (USA).iso" --share-code "BIGWHITE-..."
```

Run `python main.py --help` for all CLI flags (including legacy `--tkinter`).

### Running Tests
Set `ACSL_ISO_PATH` to your own clean USA *Silent Line* ISO and run the test suite:

```powershell
$env:ACSL_ISO_PATH = "C:\path\to\Silent Line - Armored Core (USA).iso"
python tests/test_randomizer.py
```

### Building `BigWhite.exe` Locally & Releasing on GitHub
```bash
pip install pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --icon assets/bigwhite.ico --name BigWhite main.py
```
Pushing any version tag (for example `git tag v4.4.1 && git push origin v4.4.1`) automatically triggers [`.github/workflows/release.yml`](.github/workflows/release.yml) to build and attach `BigWhite.exe` to a new GitHub Release.

---

## Legal Disclaimer
This project contains **zero copyrighted game assets, ISOs, ELF binaries, or BND data** from Sony Computer Entertainment or FromSoftware. You must provide your own legally obtained USA copy of *Silent Line: Armored Core* (`SLUS-20644`). Released under the [MIT License](LICENSE).
