# Pocket Dungeon Test013-B — Title Screen and Main Menu

**Candidate for manual acceptance.** Built from the exact SHA-256-validated Test013-A cartridge persistence prototype. This is the title/menu milestone, not the full gameplay save release.

## Controls
- Cold boot with no buttons held: title screen. Up/Down select New Game or Continue. A or START confirms after a fresh release/press.
- With no compatible record, Continue is dim and cannot launch a game.
- A compatible menu-preview record enables Continue; selecting it displays **SAVE PREVIEW ONLY / RESTORE IN TEST C**. A, START or B exits the notice.
- On New Game with an existing preview or unreadable record, the dialog defaults to NO. Left/Right selects NO/YES, B cancels, A/START confirms. YES begins a fresh normal dungeon **without changing cartridge RAM** during this milestone.
- Existing cold boot diagnostic paths intentionally bypass the title: START+Left/Up/Right launches Slime King/Dark Knight/Inferno Dragon; START alone chooses a random boss. SELECT+Left/Up/Right selects a future boss. Right/Left/Up/Down/A select dungeon sizes 4/5/6/7/8 respectively. B+SELECT invokes the earlier **synthetic probe** (not a gameplay save); never use that chord with irreplaceable save data.
- In normal gameplay existing controls and victory/game-over restart behavior are unchanged.

## Persistence scope
The original bank 2 mapper/probe journal and bank 3 signature code remain byte-identical. The new menu reads both existing SRAM buffers and regards all-zero/all-FF data and PDPB diagnostic records as no gameplay save. Unknown records are protected and shown as unreadable; the newest CRC-valid committed PDSV B1 menu test record is selected using modulo sequence ordering. Corrupt copies fall back to the surviving compatible record. No new gameplay save-writing or restore code executes. The B1 test fixture is intentionally not the future production save schema.

Gate C will implement the real logical-state serialization, initial checkpoint generation, Continue restore, pause and Save & Quit. No production game-state save should be expected from Test013-B. Do not replace any real emulator battery file with a synthetic test fixture. Preserve a separately backed-up copy of earlier SRAM files.

## Verification
- Actual local PyBoy 2.9.0 emulator, not just ROM header or archive inspection.
- All 49 frozen files retained, 64 KiB ROM, MBC5+RAM+BATTERY, 8 KiB SRAM; ROM header and global checksums correct.
- 757 passed, 0 failed, 3 inherited heuristic reviews, 0 skipped; 18 additional helper checks passed.
- The three known review findings remain visible: two aggregate combat-effect retention heuristics, and ordinary room-transition blanking heuristic. Independent deterministic effect and natural doorway suites passed.
- The title was rendered in 180 consecutive frames with no blank frames; animated torches and stable lower menu were verified. All save-fixture menu interactions used real PyBoy inputs; the fixture bytes were deliberately generated. The original live journal write/flush/reopen tests ran on Test013-B.
- Usage of controlled WRAM fixtures in inherited gameplay tests is retained; no claim of a fully unassisted playthrough or testing on physical hardware. Remote GitHub Actions deployment is not yet run for Phase 7.0-B.

## Rebuild
From this release directory with Python 3.10+ (no third-party dependencies for compilation):
```
python build_test013b.py --base PocketDungeon-Test013-A.gbc --output PocketDungeon-Test013-B-rebuilt.gbc
```
The output must match SHA-256 ddbda9aab660b6dae4f309968985cf4e2ad2b8e14b063e099bece504846f9ea1. The archive contains the exact Test013-A ROM, not a replacement for the user-approved baseline. The separate Phase 7.0-B deployment ZIP contains the tests and CI workflow.

## Known manual checks carried forward
- Slime King near all four walls.
- Inferno Dragon near all four walls.
These have automated coverage but remain previously unconfirmed manual observations.
