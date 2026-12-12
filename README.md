<p align="left">
  <img src="assets/bigwhite.png" alt="BigWhite Pixel Icon" width="76" align="left" style="margin-right: 14px;" />
</p>

# BigWhite — *Silent Line: Armored Core* Editor, Difficulty Engine & Randomizer

<br clear="left"/>

> **Download the latest Windows app:** **[Download `BigWhite.exe` (Latest Release)](https://github.com/DJPresentable/BigWhite/releases/latest)**  
> *No Python, no command line, and no JSON editing required — just double-click `BigWhite.exe`.*

*(If Windows SmartScreen pops up on an unsigned `.exe`, click **More info** -> **Run anyway**, or build from source in 10 seconds below.)*

---

## Quick Start (3 Steps)

1. **Download & double-click `BigWhite.exe`** — the **Dark-Mode Web Studio** opens automatically in your browser.
2. **Pick your own clean USA *Silent Line: Armored Core* ISO** (`SLUS-20644`) using **Browse ISO** at the top. *(Your original ISO is never modified — BigWhite always writes a separate copy.)*
3. **Pick a preset, tweak difficulty or parts, and click `Build ISO`** — load the generated `.iso` into **PCSX2** or PS2 hardware and play!

- **Automatic Updates:** `BigWhite.exe` automatically checks GitHub Releases on startup and installs newer versions seamlessly (pass `--no-update-check` to skip).
- **PCSX2 Save Safety:** Patched ISOs automatically use disc ID `ACSL_RND.01` and volume label `BIGWHITE_<SEED>`, keeping memory-card saves and PCSX2 game settings separate from vanilla *Silent Line*.

---

## Share Everything With Friends in One Copy-Paste (`BIGWHITE-...`)

Want your friends or Discord lobby to race the **exact same randomizer seed, difficulty multipliers, and custom tweaks**?

- Copy your **Share Code (`BIGWHITE-...`)** on Tab 1 and paste it straight into Discord.
- Your friends paste that code into **Share Code -> Load Code** (zero files to pass around!).
- Backward-compatible with legacy `ACSLU3-...` and `ACSLW2-...` preset codes too.
- Your in-progress tweaks also **auto-save inside your browser** between sessions. (If you ever build a huge 428-part overhaul you want backed up to disk, Tab 7 has an optional **Save / Load Mod File** `.bwmod` option.)

---

## What You Can Edit & Randomize

BigWhite works either as a **Pure Editor** (on top of vanilla *Silent Line*), a **Full Randomizer**, or **Both Together** across 7 Studio Tabs:

1. **Randomizer & Presets:** 8 curated presets (`standard`, `discord_gauntlet`, `for_answer_turbo`, `musical_chairs`, `bullet_hell`, `balanced_chaos`, `full_chaos`, `mystery_hunt`), shop curves (`open` / `balanced` / `vanilla`), unlock modes & thresholds, part stats/ballistics/physics chaos, in-game stat tags, Arena rank shuffling, Seed Hunter, and Tournament Seed Packs.
2. **Difficulty & Enemies:** 5 presets (`story`, `standard`, `veteran`, `nightmare`, `custom`) + 8 live multipliers (**Player AP**, **Defenses**, **Weapon Damage**, **Ammo Cap**, **Ammo Cost**, **Mission Pay**, **Arena Prizes**, **Shop Prices**) plus **Enemy AC `OP-INTENSIFY` & AI Brain** overrides (`vanilla`, `none`, `all_opi`, `all_full_op`; `vanilla`, `shuffle_ai`, `rookie_ai`, `ace_ai`).
3. **Parts Editor (428 Playable Parts):** Visual inspector/editor for every Head, Core, Arms, Legs, Booster, FCS, Generator, Radiator, Inside, Extension, Weapon, and Optional Part — **including automatic Live Combat Weapon BND mirroring (`BND 45600 / 46600 / 47000 / 47300 / 48000`)** so weapon damage/ammo/range edits work inside actual missions and arena fights, not just the garage UI!
4. **Starter AC & Paint:** 14-slot loadout editor with live Leg Load / Core Load / EN Surplus legality meters, 80-byte RGB AC Paint picker + palette presets, and Starting Garage Stash builder (up to 12 bonus parts or starting `OP-INTENSIFY`).
5. **Arena & Opponents:** Edit all **41 Arena Ladder ranks** (Pilot Name, AC Name, Prize Money, Bio) and all **84 Opponent ACs** (53 Arena/EX + 31 Mission enemy ACs: 14-slot loadouts, Optional/OP-I bitmasks, and 5,120-byte AI swaps).
6. **Missions & Progression:** Edit base payouts for all **34 Missions (`BND 2000`)**, visually reassign all **27 `ID=3030` Unlocks** (and `SHOP` vs `REWARD` mode, with dynamic `BND 3009` mail generation), **67 Hidden/Performance Parts**, and inspect Shop Tiers.
7. **Build & Export:** One-click ISO patcher with interactive dark-mode HTML Progress Tracker (`_spoiler.html`), spoiler text log (`_spoiler.txt`), Race Mode (`_race.txt`), and optional `.bwmod` file export/import.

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
pyinstaller --noconfirm --clean --onefile --windowed --name BigWhite main.py
```
Pushing any version tag (for example `git tag v4.0.0 && git push origin v4.0.0`) automatically triggers [`.github/workflows/release.yml`](.github/workflows/release.yml) to build and attach `BigWhite.exe` to a new GitHub Release.

---

## Legal Disclaimer
This project contains **zero copyrighted game assets, ISOs, ELF binaries, or BND data** from Sony Computer Entertainment or FromSoftware. You must provide your own legally obtained USA copy of *Silent Line: Armored Core* (`SLUS-20644`). Released under the [MIT License](LICENSE).
