# Pocket Dungeon Phase 6.3.1 — Automated Regression Correction
Deployment target: johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab (main).

**Test-only update.** Both 32 KiB ROMs are identical to deployed Phase 6.3:
- accepted 012.4e.1: 36fddffe873a47ac1d4eeacac506fec6ed4d9f707026a173e3979b28dc334e86
- revised 012.4f: af2e7c3c1eb5aa71dafcc5ccca050f73f78b7b9216c5cd69605d463f2c0ec193

No gameplay, boss collision, artwork or ROM changes. This corrects the test fixture; it does not claim dragon edge clipping in the unchanged ROM is fixed. No deployment has been pushed on your behalf.

## What's new
- Stable synchronized capture: two consecutive fully unchanged hardware OAM, logical/shadow OAM, VRAM and framebuffer ticks; saved-state OBJ-on / OBJ-off / OBJ-on replay at identical fixed state. Checks for background changes outside sprite bounds; mismatched state or missing required capture fails, not a guessed alignment or a pass. Test real color-zero masks without moving them to fit the image. Four phases × three bosses = 12 required isolated transparency scenarios, plus previous 600-frame active stress per boss and natural navigation fixture.
- Four boss edge fixtures per boss (12 total): exact eligible composite tiles and scanline limit, plus separate actual opaque pixels outside screen/playable floor. Known cropping/wall overlap is REVIEW, not cleared. These controlled edge probes are not a claim that all natural wall paths were tested.
- Both ROMs: actual A input at all three equipment tiers, followed by eight pinned animation phases each (48 total comparisons). Actual OAM tuple, tile identity and sprite pixels checked. Controlled loot records ensure three gold amounts, 16x16 sword, shield, shadows, slow bob at two cycle positions are genuinely requested, emitted and visible. Overlapping opaque pixels of other sprites excluded; at least 85% of eligible opaque pixels must differ from background, and all eligible transparent pixels must be identical. Not proof of unassisted loot acquisition, purchase or damage.
- Both ROMs: read but never mutate generated room connection graph/collision rectangle; navigate the actual dungeon using D-pad, with temporary invulnerability only. Every directed connection in one generated dungeon per ROM; measure transition blank frames and restore HUD/hero for four consecutive frames. Generated layouts may differ. 20 built-in graph tables and 4 obstacle rectangles verified in offline helper tests.
- Original comparative Phase 6.3 and restart suites retained. Their older effect/door heuristic REVIEW entries remain visible as historical checks, supplemented by the new deterministic suites; don't count them as PASS.
- Existing workflow filename is reused so the superseded Phase 6.3 job does not run on every push and report the old false failures. Historical run remains accessible. Previous unrelated workflows unchanged.

## Deploy using GitHub Desktop (Windows)
1. Extract ZIP to temporary directory. Open the existing repository in GitHub Desktop and select main, Fetch origin, Pull origin if needed.
2. Repository > Show in Explorer. Copy extracted contents into repository root, preserving .github, tests, build, fixtures and roms directories. Accept overwrite prompts for matching files. Never delete the repository .git directory or unrelated earlier files.
3. Check Changes. Expected: new Phase 6.3.1 scripts, new fixtures, hash-lock, documentation, workflow update and local verification evidence. The two ROMs should not change if your revised Phase 6.3 deployment was already correct. If Git ignores files under build/, ensure existing .gitignore allows !/build/ and !/build/*.py.
4. Commit to main: "Phase 6.3.1 - synchronized regression correction". Push origin.
5. Open Actions > **Pocket Dungeon Phase 6.3.1 Automated Regression Correction**. If necessary select Run workflow on main. It reuses the Phase 6.3 workflow file.
6. Inspect all steps; download artifact **pocket-dungeon-phase631-results**. Send ZIP/run URL for diagnosis. New report directories boss, effects, doors, visual, restart; summary.json/.md and helper logs. Any missing required report, invalid required capture or FAIL fails job. REVIEW is not a pass; known clipping or legacy inconclusive evidence may remain even if workflow is green.
7. Do not promote 4f to stable solely on a green workflow. Inspect edge REVIEW and complete manual acceptance.

## Offline run
Python 3.12 recommended. Pinned dependency versions have already run under Phase 6.3; a new full emulator run is not available in the packaging environment.
```
python -m pip install -r requirements.txt
python tests/test_phase631_helpers.py
python tests/phase631_boss.py --output test-results/phase631/boss
python tests/phase631_effects.py --output test-results/phase631/effects
python tests/phase631_doors.py --output test-results/phase631/doors
python tests/phase63_visual.py --output test-results/phase631/visual
python tests/phase63_restart.py --output test-results/phase631/restart
python tests/phase631_summary.py --root test-results/phase631
```
Add --static-only to each of the five suites and the summary to validate cartridge integrity without PyBoy. Unit tests require Pillow/NumPy. Windows hash verification: Get-FileHash roms\*.gbc -Algorithm SHA256. Standard-library reproducibility check:
```
python build/build_test012_4f.py --base roms/PocketDungeon-Test012.4e.1.gbc --output rebuilt.gbc
python -c "from pathlib import Path; assert Path('rebuilt.gbc').read_bytes()==Path('roms/PocketDungeon-Test012.4f.gbc').read_bytes()"
python build/verify_boss_4f.py --dir roms --report test-results/phase631/routines.json
```

## Local verification included
- 12/12 helper tests PASS, including stable frame pipeline simulation, rejects OAM mismatch/off-state drift/background changes and actual previous Phase 6.3 screenshot mask comparisons (and rejects one-pixel-shifted masks).
- 54/54 repeated static ROM integrity assertions PASS, 5 runtime SKIP (static-only mode).
- Both ROM hashes exact, deterministic rebuild byte identical; 1200 synthetic crowded render cases, 4095 collision coordinates, peak 10 per scanline from isolated instruction harness.
- ZIP extracted/rechecked, Python compiled; CI workflow YAML checked.
- No actual new PyBoy execution, screenshot capture or live gameplay tests performed locally. Previous screenshot fixtures are explicitly labelled from GitHub run 49888024122 (not new emulation). First live run may reveal additional test or game defects.
