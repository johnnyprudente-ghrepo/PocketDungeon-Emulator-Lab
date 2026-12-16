# Phase 6.2 — Visual polish regression

## Deploy to existing PocketDungeon-Emulator-Lab
1. Fetch/pull main in GitHub Desktop; Repository > Show in Explorer.
2. Extract the ZIP to a temporary directory. Copy its contents (including `.github`) into the repository root. Do not delete older workflows or ROMs.
3. Keep the Phase 6.1 `.gitignore` correction (`!/build/` and `!/build/*.py` at the end). If absent, add it. Confirm all new build scripts appear in Changes.
4. Commit `Phase 6.2 - Test012.4e visual polish` and Push origin.
5. Open https://github.com/johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab/actions and locate **Pocket Dungeon Phase 6.2 Visual Polish Regression**. Run manually if needed.
6. Download `pocket-dungeon-phase62-results` from the run. Reports and PNGs are in `runtime/`, static results in `static/`, and isolated verification in `routines.json`.

## Local reproduction
From repository root (Python 3.12 recommended):
```
python build/build_test012_4e.py --base roms/PocketDungeon-Test012.4d.gbc --output roms/PocketDungeon-Test012.4e.gbc
python build/verify_render_routines_4e.py --dir roms --report verification/routine-verification-4e.json
python tests/phase62_visual.py --static-only --output verification/phase62-static
python -m pip install -r requirements.txt
python tests/phase62_visual.py --output test-results/phase62/runtime
```
The workflow also compares rebuilt ROM bytes against the committed ROM. Dependencies are unchanged from the successful Phase 6.1 run. No remote changes were made during packaging.

## Acceptance gates and limitations
- 600 controlled active gameplay frames per ROM, directional movement and animation, four armor masks, boss identities, navigation, collision, meter updates, menus, terminal transitions and restarts are inherited from Phase 6.1.
- New paired boss-HUD OBJ on/off test, menu dominant-color contrast (4.5:1 threshold), entry/exit blank-frame comparison, combat scanline budget, and effect tuple retention diagnostics.
- Relative movement must be within one pixel of baseline and input latency must not exceed baseline. A valid paired HUD fixture is required for a conclusive result; otherwise REVIEW. Effect tuple diagnostics are REVIEW, not proof of actual pixels or guaranteed loot coverage.
- Natural room transition blanking is REVIEW: isolated upload routine is faster, but ordinary doorway traversal is not yet asserted. LCD-off transitions are retained. Controlled WRAM fixtures and invulnerability are not ordinary play. No new full-ROM runtime results exist at packaging time (PyBoy unavailable locally).
- Review any candidate FAIL or REVIEW before promotion; legacy baseline contrast and HUD overlap can legitimately be REVIEW. Do not interpret green CI alone as visual acceptance.
