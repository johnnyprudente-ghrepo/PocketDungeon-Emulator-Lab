# Pocket Dungeon Test013-C — Persistent Gameplay Save and Continue

**Development baseline:** Test013-B approved by the owner, including title art and menu. Continue in B was intentionally a preview. C is a candidate for manual acceptance.

## In-game controls
- Cold boot without buttons held: title screen. Up/Down to highlight New Game or Continue, then A or START.
- New Game creates a fresh random dungeon and commits its first checkpoint before gameplay begins. If an existing compatible save or unreadable data is found, explicit YES is required. NO is selected by default; B cancels.
- **To save in a regular dungeon room:** release the D-pad and A, wait for the sword animation to finish, then press and release START. A small **S** at the right edge of the HUD acknowledges the completed save; E indicates a failed write. If START was ignored during an attack, movement, or menu, release and retry after standing still.
- Close the emulator normally so it flushes battery-backed cartridge RAM. Reopen or reset the same ROM without cold diagnostic buttons. At the title select Continue. The saved dungeon is restored. Do not use emulator save-state or auto-resume for this test. Test C uses its own RAM filename, not B's.
- A checkpoint is automatically made immediately before entering the unlocked boss arena. A cold Continue after leaving the emulator during the fight returns to the pre-boss checkpoint (boss combat resets; no mid-fight saving).
- Victory and Game Over retire the current run (committed tombstone), so a fresh cold boot offers New Game. Pressing START on the terminal screen retains the existing restart behavior and creates a new initial checkpoint when in normal mode. As with other corrupt latest records, damage to a retirement record can recover the previous valid checkpoint.
- The approved cold diagnostic controls remain: START+Left/Up/Right for the bosses, START alone random boss, SELECT+Left/Up/Right for manual boss selection, Right/Left/Up/Down/A for 4/5/6/7/8 rooms. They intentionally bypass the title and **never write production saves**, including subsequent in-session restarts. B+SELECT's synthetic diagnostic journal uses separate SRAM offsets now.

## Implemented production save format
Single logical save slot, two alternating 285-byte records in 8 KiB MBC5 battery RAM. Each has magic, version, bounded length, record kind, 32-bit sequence, 268-byte canonical gameplay payload, IEEE CRC32 and commit marker. The inactive record is marked invalid first, written and read back, committed last, then read back again. Newest valid committed record wins (modulo sequence order); a corrupt or interrupted latest record falls back to the previous valid record. Header, length, checksum, field bounds, graph and room data are validated prior to restore. Unknown/incompatible data requires confirmation before New Game. Old synthetic B1 preview records are not accepted as playable saves.

Serialized: player position and health, gold digits, equipment, potions, total kills, current room, generation seed/state, all eight room layout indices, total enemies, doorway graph, and all eight canonical enemy and loot records (positions, health, active flags and item amounts). Active room state is synchronized before save and rebuilt from the stored record on Continue. Menus, animation phase, attack cooldowns, boss combat and temporary hit effects are not serialized. Load rebuilds renderer/HUD and grants a short initial damage-protection window. The original gameplay code and economy are retained: this specific inherited baseline stores two decimal gold digits (99 cap), despite the earlier project target of 999. No economy changes are made in this milestone.

Normal play saves at New Game, explicit safe START checkpoints, and pre-boss entrance. Ordinary doorway transitions and purchases alone do not save automatically. Full pause menu, Save & Quit and additional autosave policies are deferred to Test013-D; C prioritizes checkpoint correctness. A completed checkpoint is not an emulator save state and is not a substitute for an external backup of your battery file.

## Rebuild
The release ZIP includes the exact accepted B ROM. Use Python 3.10+ (standard library only):

    python build_test013c.py --base PocketDungeon-Test013-B.gbc --output PocketDungeon-Test013-C-rebuilt.gbc

Compare with the included SHA-256 and manifest. The deployment ZIP supplies full Phase 7.0-C test sources and CI workflow.

## Verification scope
The included local JSON/Markdown reports and screenshots document the actual PyBoy run. Natural gameplay included all three regular enemies in the initial room, gold and a weapon pickup, doorway traversal, saving and Continue in a separate OS process. Controlled fixtures cover larger resource values, victory/arena entry, repeated restarts and corruption. All five dungeon sizes were generated and restored. Frozen inherited gameplay suites and exact A/B regressions reran. Graceful emulator battery persistence is verified; actual physical battery behavior, emulator-specific flush configuration, hardware interruption, and a complete unassisted dungeon+boss victory are not proven. Manual acceptance and remote GitHub Actions verification remain.

## Local test results (final ROM)

**778 PASS, 0 FAIL, 3 inherited REVIEW, 0 SKIP**, plus 18 helper/oracle checks. The reviews are the two unchanged aggregate combat-effect retention heuristics and the ordinary doorway blanking heuristic; deterministic effects and natural doorway coverage passed. The gate has no new failures or reviews.

SHA-256: 5a95788562e7df1ba45b48c4d4e42c9823decde786902be3b9c84cab74833d25
