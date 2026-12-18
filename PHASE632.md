# Phase 6.3.2 — Emulator Test Infrastructure Hotfix
Test-only overlay for johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab main, based on Phase 6.3.1. Both locked ROMs and build scripts unchanged. No gameplay changes.

## Changes
- Full VRAM reads use an in-range exclusive endpoint and explicitly read the final byte; all 8192 bytes per bank are included in synchronization signatures. Fake memory now rejects the original invalid endpoint.
- Live preflight checks both banks and a synchronized sword capture on each ROM, saves screenshots and reports. Failure fails CI; remaining suites still execute for diagnostic evidence.
- Paired captures retain the exact synchronized logical OAM bytes for sword/loot matching. All previous phase, transparency and pixel thresholds retained. Correct visible Y range; edge fixture rejects unintended boss movement. Clipping remains REVIEW, not fixed.
- Door approaches use actual ROM aperture ranges, feedback-driven short input pulses with release settling, and replanning from observed position. No position writes. Failed movement edges excluded. Prior stall (21,80) now qualifies as left approach. Existing graph coverage, transition and HUD assertions retained.
- Existing workflow filename reused, earlier unrelated workflows unchanged. Historical Phase 6.3.1 verification retained separately.

## Deploy
Extract into temporary directory, copy all contents including .github into existing Emulator-Lab repository root, overwrite matching files, preserve .git and unrelated files. GitHub Desktop: main, commit `Phase 6.3.2 - emulator infrastructure hotfix`, push origin. Actions: Pocket Dungeon Phase 6.3.2 Emulator Test Infrastructure Hotfix. Download artifact `pocket-dungeon-phase632-results`. Review preflight, boss, effects, doors, visual, restart and summary. No push performed by packaging.

## Verification and limitations
15 helper tests, 54 static ROM assertions, 5 runtime skips, exact ROM hashes, byte-identical rebuild, isolated 1200 synthetic render frames and 4095 collision cases. See verification/phase632. PyBoy unavailable locally; no live preflight or new screenshots executed. New pathfinding and capture changes are proposed fixes pending actual CI. No hardware or manual acceptance. Dragon edge clipping remains unresolved. Do not promote candidate until actual results reviewed.
