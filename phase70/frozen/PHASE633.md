# Phase 6.3.3 — Boss Boundary Regression

## Why this phase
Phase 6.3.2 actual run: 469 PASS, 40 FAIL, 15 REVIEW. All 12 synchronized interior boss transparency checks, VRAM preflight, and natural doorway tests succeeded. The 40 failures were wrong weapon stride expectations (32), synchronized-motion assumptions (4), and palette coincidence (4). Edge reports demonstrated actual clipping. Do not treat historical CI as a new 4f.1 run.

## Included
Three locked ROMs: accepted 4e.1, revised 4f (untouched), 4f.1 (new). Both reproducible patch scripts and instruction verifiers. Previous comparative stress, walking, silhouette, menu, battle, and restart coverage retained. Natural doorway pathfinding and VRAM bank boundary preflight retained on all three ROMs. New 4f.1 boss tests: 3 bosses × 4 phases × 8 boundary positions = 96 paired capture fixtures, plus 12 interior phase captures and 600-frame combat per boss. Each edge requires exact phase and complete tile grid, zero opaque viewport/HUD/wall overlap, ≤10 sprites/scanline and synchronized color-zero compositing. Coordinates are diagnostic WRAM fixtures, not natural boss encounters at every edge.

Sword oracle verifies the ROM's 8-phase instructions and all 24 tier/angle identities before testing actual A input and each phase. Loot has independent 0/48/96 frame offsets in its 144-frame cycle; 12 stable runtime samples per set, distinct 4-pixel trajectories, stationary shadows and paired endpoint checks. Palette-aware normal-room loot assertions require expected RGB555 color for every non-occluded opaque pixel, including floor-colored outline; transparent pixels must be unchanged outside other sprite overlaps. Native sword pickup art must match loader bytes. Actual prior Phase 6.3.2 PNGs and tests with corruption negative controls are included as offline fixtures (not new screenshots).

## GitHub Desktop deployment
1. Extract ZIP into a temporary folder. In GitHub Desktop open PocketDungeon-Emulator-Lab, switch to main, Fetch origin and Pull if necessary.
2. Repository > Show in Explorer. Copy all extracted files/folders into repository root, including .github, build, tests, fixtures, roms and verification. Accept matching-file overwrite. Never delete .git or unrelated workflows. Existing 4e.1 and 4f binaries should be unchanged. If build files are ignored, ensure .gitignore allows !/build/ and !/build/*.py.
3. Review Changes. Commit as "Phase 6.3.3 - boss rendering boundaries and ROM-based effects". Push origin.
4. Open https://github.com/johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab/actions and choose **Pocket Dungeon Phase 6.3.3 Boss Boundary Regression**. If it did not start automatically, Run workflow on main.
5. Download artifact **pocket-dungeon-phase633-results**. Inspect summary.json / summary.md and preflight, boss, effects, doors, visual and restart reports plus PNGs. Send run URL or artifact ZIP for analysis.
6. Required FAIL, missing report or skipped runtime test fails job. REVIEW is not a pass; older heuristic reviews remain in the retained visual suite, and must be reconciled with the dedicated suites. No stable promotion until actual CI and manual acceptance.

## Offline emulator run
Python 3.12; requirements pinned to exact versions used by Phase 6.3.2. Windows: open PowerShell at repository root. Linux/macOS: use terminal. Install once, then runs operate locally.
```
python -m pip install -r requirements.txt
python tests/test_phase631_helpers.py
python tests/test_phase633_oracles.py
python tests/phase632_preflight.py --output test-results/phase633/preflight
python tests/phase631_boss.py --output test-results/phase633/boss
python tests/phase631_effects.py --output test-results/phase633/effects
python tests/phase631_doors.py --output test-results/phase633/doors
python tests/phase63_visual.py --output test-results/phase633/visual
python tests/phase63_restart.py --output test-results/phase633/restart
python tests/phase631_summary.py --root test-results/phase633
```
Add --static-only to five suites (not live preflight) and summary for static verification without PyBoy. Helper tests require Pillow and NumPy. Check ROM SHA256 hashes against ROM-SHA256SUMS.txt. Rebuild:
```
python build/build_test012_4f_1.py --base roms/PocketDungeon-Test012.4f.gbc --output rebuilt.gbc
python -c "from pathlib import Path; assert Path('rebuilt.gbc').read_bytes()==Path('roms/PocketDungeon-Test012.4f.1.gbc').read_bytes()"
python build/verify_boss_4f_1.py --dir roms --report test-results/phase633/boundary-routines.json
```

## Current evidence
87 repeated static assertions pass, five emulator suites skipped, live preflight not run; 18 helper/oracle tests pass (15 prior + 3 new); 1,308 synthetic render frames pass. Actual new PyBoy runtime, screenshots, and full natural gameplay are unverified. This package has not been pushed to GitHub. See Test012.4f.1-README.md and MANUAL-ACCEPTANCE-633.md.
