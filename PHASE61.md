# Pocket Dungeon Emulator Lab — Phase 6.1

## Deployment (GitHub Desktop)
1. Open GitHub Desktop, select `johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab`, confirm branch `main`, then click **Fetch origin** and **Pull origin** if offered.
2. Choose **Repository > Show in Explorer**. Extract this ZIP to a temporary directory first. Copy the contents (including hidden `.github`) into the repository root — not an extra wrapper directory. Keep existing files and do not delete anything from the repository. Older Phase 4–6 workflows and ROMs remain included and unchanged.
3. In GitHub Desktop review the changes, including `roms/PocketDungeon-Test012.4d.gbc`, `tests/phase61_visual.py`, `build/`, and `.github/workflows/visual-regression-phase61.yml`.
4. Commit to main with summary `Phase 6.1 - Test012.4d rendering optimization`, then click **Push origin**.
5. Open [Actions](https://github.com/johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab/actions). Select **Pocket Dungeon Phase 6.1 Rendering Regression**. It should run automatically for the new commit. Alternatively choose **Run workflow** on main.
6. Open the job. Download `pocket-dungeon-phase61-results` from **Artifacts**. Inspect `runtime/report.md`, `runtime/report.json`, PNG images and `routine-verification.json`. If a job fails, the artifact is still uploaded whenever results exist.
7. Do not treat a green static job or REVIEW/SKIP as a full visual pass. Report runtime failures, review items and manual observations.

## Local Windows PowerShell (offline after installing dependencies)
From the repository root, with Python 3.12 installed:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tests/phase61_visual.py --static-only
.\.venv\Scripts\python.exe build/verify_render_routines.py --dir roms --report test-results/phase61/routine-verification.json
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_phase61_helpers.py
.\.venv\Scripts\python.exe tests/phase61_visual.py
```

If the machine is offline before Python dependencies are installed, download PyBoy and dependency wheels for the target platform in advance on a connected machine using `python -m pip download -r requirements.txt -d wheels`. Transfer the wheels folder, then use `python -m pip install --no-index --find-links wheels -r requirements.txt`. The ROMs, checksum validation and isolated code verifier need no network and the latter two need only Python's standard library.

## Reproducibility
```
python build/build_test012_4d.py --base roms/PocketDungeon-Test012.4c.gbc --output roms/PocketDungeon-Test012.4d.gbc
```
The build script rejects any input other than the verified 4c SHA-256, checks expected patch bytes and unused regions, checks ROM headers/checksums, and emits a JSON patch map. No banking or cartridge-size change is needed.

## What is new
- Dedicated one-row background HUD with pink/red hearts and gold/weapon/armor/room counts. Legacy OAM HUD generation bypassed.
- Deterministic OAM output: hero and complete enemy groups prioritized, then sword/effects and loot. All emitted 8x8 sprites are budgeted to ten per scanline, max 40 entries. Optional sprites may be culled by priority in a crowded scene; gameplay objects are not deleted.
- Existing synchronized shadow OAM DMA at next VBlank retained. 16x16 hero/enemies; bosses stay 8x8. Three native poses per armor per down/up/right direction; left is mirrored.
- Game Over and Victory use bounded VBlank background writes without LCD power-off. Full room redraws and menus still use the legacy LCD-off transition.
- Candidate 4d added alongside reference 3a and previous 4c. Older comparisons stay unchanged; 6.1 runs all three and gates candidate-specific rendering improvements.
- 600 controlled **active** frames per ROM, directional walking, frame-counter cadence, OAM actor identity, scanline counters during boss encounters, player HP rather than enemy HP in stress logs, pixel-level paired hero transparency for every armor tier, menu restoration, controlled pillar and arena exit checks, boss meter change, terminal transitions, and five restart cycles.

## Validation scope
Static ROM checks and isolated emitted machine-code tests passed locally. PyBoy was not available locally; installing it in the restricted environment did not succeed. No 4d full-ROM execution or screenshots have been fabricated. The first GitHub Actions run is required to validate real emulation. The isolated verifier's simulated scanline counts and timing are not hardware or full game results. Controlled WRAM fixtures test rendering and collision, not unassisted combat, item purchases, dungeon completion or real hardware. The test suite gates failures, with REVIEW for legacy shortcomings or inconclusive samples. The first CI execution may uncover test or ROM defects.
