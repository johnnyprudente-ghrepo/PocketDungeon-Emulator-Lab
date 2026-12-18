# Pocket Dungeon Test014-A — Pause Menu and Save & Quit
Status: compiled, verified in PyBoy; candidate for GitHub deployment and manual acceptance. Stable Test013 is unchanged.

## Play
Normal cold boot opens the title. A or START selects. D-pad movement, A sword, SELECT inventory, B shop/merchant, and terminal restart remain as before.

**START during a playable dungeon or boss encounter opens Pause.** Release the button first. Up/Down selects; A confirms. B or START resumes (or cancels a confirmation first). The four entries are:
- Resume — returns to the exact running scene.
- Save — commits the current checkpoint, acknowledges GAME SAVED, remains paused.
- Save & Quit — commits and checks the result, then returns to the title only after release. Continue loads the committed checkpoint.
- Return to Title — always prompts before discarding any unsaved progress. No is selected by default; B/START cancel. Yes waits for release before returning. This does not create a save.

Boss arenas, active sword slashes and diagnostic games cannot save. The menu labels the reason, and attempted Save or Save & Quit displays SAVE UNAVAILABLE without writing SRAM. Resume and finish the slash before saving. In a normal boss encounter, leaving via the confirmed Return to Title allows Continue to restore the pre-boss checkpoint. Diagnostic sessions never overwrite a normal save. A failed save keeps the menu open and displays SAVE FAILED; you may retry. Existing inventory/shop modes intentionally ignore START and must be closed before Pause.

## Save compatibility
The exact Test013 schema-v1 journal, payload, redundant record offsets, CRC and commit marker are untouched. Two alternating 285-byte records remain in 8 KiB battery-backed SRAM. PyBoy verified a real Test013-produced save opening in Test014-A and a Test014-A-produced save reopening in Test013, all 268 payload bytes equal. Back up your existing .sav/.ram before testing. Emulators often associate battery data with the ROM filename, so use their documented import/copy method; don't rename or overwrite your only original save. Do not use emulator save-state/autoresume to test cartridge saves. Save & Quit returns to the title, not the emulator OS; close the emulator gracefully to flush battery RAM.

## Implementation
The new blocking pause routine lives in previously unused ROM bank 3. It uses the dormant signed tile graphics area (VRAM 0x9000+) and alternate BG map (0x9c00) with sprites temporarily disabled. A temporary palette color is restored on Resume. The gameplay loop, active actor memory, OAM and active scene tiles/maps do not advance while paused. A fixed-bank bridge calls the unchanged production journal writer while bank 1 is mapped, then restores bank 3. Return to Title uses the original cold title entry with all input released. The legacy game data/code bank 1 and title/persistence bank 2 are byte-identical to Test013; only declared hooks, new bank3 code/data, header and checksums change.

The actual ROM is 64 KiB CGB MBC5+RAM+BATTERY, 8 KiB SRAM. Internal title is POCKETDUNGEON14.
Candidate SHA-256: 4ac6236382ffd2838806da60dbccca5215bc015755879e919c5ea0109a780e7d
Stable SHA-256: 5a95788562e7df1ba45b48c4d4e42c9823decde786902be3b9c84cab74833d25

## Build
Python 3.10+ standard library, no external assembler:
    python build_test014a.py --base PocketDungeon-Test013.gbc --output rebuilt/PocketDungeon-Test014-A.gbc
The builder accepts only the exact stable checksum and generates the ROM and JSON manifest. The complete release ZIP contains source, exact baseline, original frozen repository structure, emulator results and instructions.

## Actual local verification
PyBoy 2.9.0, Pillow 13.0.0, NumPy 2.5.5.
- Candidate: 745 PASS, 0 FAIL, 3 inherited REVIEW, 0 SKIP.
- Untouched Test013 suite: 778 PASS, 0 FAIL, 3 inherited REVIEW, 0 SKIP.
- 18 additional frozen helper/oracle checks.
- 133 frozen source paths verified. 35 additional Phase 7.0 paths matched the pinned GitHub commit, in addition to the 49 root and 49 embedded predecessor files.
- Pause latency: 3–4 emulated frames in ten repeated cycles. 180-frame exact freeze of 480 bytes of gameplay model, 10,240 bytes of active tiles/maps, OAM and paused framebuffer. All eight expected text rows visible.
- Original corruption/recovery scenarios, real combat and doorway, cold Continue, all dungeon sizes, boss encounter, all three quick bosses and retirement were exercised on candidate via explicit real pause navigation. Controlled semantic-save failure, equipment, terminal/completion and invulnerability fixtures are identified in reports.
- Three inherited review heuristics: aggregate combat-effect retention for reference and candidate, ordinary transition blanking. Deterministic effects and natural doors passed. No new findings.

Physical cartridge/power-loss tests, a full unassisted victory and manual acceptance remain outstanding. The release is not yet a new stable baseline. No economy change (existing 99 cap), new enemy or boss artwork, or additional autosave policy. GitHub Phase 8.0-A is prepared, not yet pushed or run remotely.
