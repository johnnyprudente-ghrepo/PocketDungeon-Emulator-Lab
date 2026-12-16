# Phase 6.3 — Enhanced Chibi Bosses regression deployment (revised)

Repository: johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab. Candidate SHA-256: af2e7c3c1eb5aa71dafcc5ccca050f73f78b7b9216c5cd69605d463f2c0ec193. Accepted reference: 012.4e.1. This ZIP supersedes the earlier Phase 6.3 version. No GitHub upload or CI run has been performed for this revised candidate.

## GitHub Desktop deployment
1. Extract this ZIP to a temporary folder, then open the existing PocketDungeon-Emulator-Lab repository in GitHub Desktop. Select main and fetch/pull origin if necessary.
2. Repository > Show in Explorer; copy the extracted directories and files into that repository root, including the hidden .github folder. Replace matching Phase 6.3 files. Keep previous workflows, ROMs and test files. Don't replace the repository's .git directory.
3. Confirm these are listed under Changes: `roms/PocketDungeon-Test012.4f.gbc`, `roms/PocketDungeon-Test012.4e.1.gbc` (if not already present), `roms/PocketDungeon-Test012.4f.manifest.json`, `build/build_test012_4f.py`, `build/verify_boss_4f.py`, `build/verify_render_routines.py`, `tests/phase63_boss.py`, `tests/phase63_visual.py`, `tests/phase63_restart.py` and `.github/workflows/boss-regression-phase63.yml`. If build files are ignored, append `!/build/` and `!/build/*.py` to the existing .gitignore; do not replace its other rules. Track the scripts before committing.
4. Commit to main with summary "Phase 6.3 - revised 012.4f chibi bosses"; push origin.
5. In GitHub Actions, select **Pocket Dungeon Phase 6.3 Chibi Boss Regression**. The push triggers it, or select Run workflow > main. Verify the SHA in reports is the revised SHA above.
6. Inspect every step (rebuild and routine verification, emulator setup, boss stress, comparative visual, restart). Download the artifact `pocket-dungeon-phase63-results` from the run summary. It contains JSON/Markdown, screenshots, and routine verification. Reports are published even when tests fail. Send the artifact ZIP and failed logs for diagnosis. REVIEW and SKIP are not passes.

## Local emulator testing
From the extracted root, install the pinned prior-CI dependency versions with Python 3.12 (use a virtual environment if possible):
```
python -m pip install -r requirements.txt
python build/build_test012_4f.py --base roms/PocketDungeon-Test012.4e.1.gbc --output rebuilt.gbc
python -c "from pathlib import Path; assert Path('rebuilt.gbc').read_bytes()==Path('roms/PocketDungeon-Test012.4f.gbc').read_bytes()"
python build/verify_boss_4f.py --dir roms --report test-results/phase63/routines.json
python tests/phase63_boss.py --output test-results/phase63/boss
python tests/phase63_visual.py --output test-results/phase63/visual
python tests/phase63_restart.py --output test-results/phase63/restart
```
Run with `--static-only` to validate ROMs without PyBoy. For offline use, previously download the pinned wheels on a compatible online machine and install using `python -m pip install --no-index --find-links wheels -r requirements.txt`. No emulator binaries are bundled.

## Test scope
- Candidate: exact uploaded tile bytes, composite dimensions, idle and movement phases, 600 active frames per boss (1,800 total), complete hero and boss parts, scanline peak, frame counter, attacks, blank-screen detection, paired pixel transparency, inventory return and a natural obstacle-navigation fixture.
- Both ROMs: comparative gameplay visuals, directional walking, active stress, input latency, cadence, HUD, transparency, menu transitions, and boss diagnostics.
- Both ROMs: six terminal scenarios (three quick-boss victories, normal gate victory, game over, held START) and five repeated restart cycles. Verify stable fresh dungeon state for 60 additional frames.
- Controlled WRAM fixtures isolate scenarios; they are not evidence of a naturally earned dungeon victory. Some configured pixel comparisons may require review. Manually test all dungeon sizes, rewards, equipment, phase animation quality, unassisted progression and the restart behavior.

The package includes static test results and the actual isolated-routine report. Full PyBoy run and physical tests are pending; screenshot generation will occur under CI. The boss preview is generated from sprite tile data, not a captured game frame.
