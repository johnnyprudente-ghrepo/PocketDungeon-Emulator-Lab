# Test013-C — manual acceptance

Use a fresh copy of this ROM and its own battery RAM file. Back up any existing .sav/.ram data. Do not test with emulator save states or auto-resume enabled. Record **PASS / FAIL / NOT CONFIRMED** next to each line. If a step fails, stop and record the exact emulator, button sequence, room and screenshot.

## New Game and Continue
- [ ] Title artwork and torch animation look correct.
- [ ] Continue unavailable on clean RAM.
- [ ] New Game creates a normal 4–8 room dungeon.
- [ ] Save by standing still, releasing A, pressing START. HUD S appears.
- [ ] Hold START: no repeated saving; release and press again saves.
- [ ] Acquire gold, equipment and a potion, take damage; save again.
- [ ] Defeat enemies, leave a pickup uncollected, move to another room; save.
- [ ] Close emulator normally, reopen ROM, verify Saved Game Found and Continue.
- [ ] Continue restores your position, current room, health, gold, equipment and potion count.
- [ ] Return to earlier room; defeated enemies stay defeated and uncollected loot persists.
- [ ] Room layouts, obstacles and doorway graph stay the same.
- [ ] Movement, walking, sword and knockback still work after Continue.
- [ ] Inventory, potion use and shop work after Continue; HUD restores after closing menus.
- [ ] Start multiple new runs and confirm 4, 5, 6, 7 and 8 rooms can be saved and continued.

## Safety and overwrite
- [ ] Save exists; New Game asks for confirmation and defaults to No.
- [ ] No and B cancel preserve original checkpoint.
- [ ] Yes replaces checkpoint with a new dungeon and five hearts, zero gold, starter equipment.
- [ ] Holding confirmation button does not start until released.
- [ ] Closing without a new checkpoint returns to last completed checkpoint.
- [ ] START in a menu or during sword animation does not create a new checkpoint.
- [ ] Normal completion unlocks the boss arena; entrance automatically records pre-boss checkpoint.
- [ ] Close during active boss battle; Continue returns to before arena encounter.
- [ ] Victory and Game Over retire current save; fresh title Continue is disabled.
- [ ] START after victory or Game Over begins a new normal run and initial checkpoint.
- [ ] Five consecutive restarts work without freezing.
- [ ] Cold quick boss and manual size diagnostics do not change the normal save.
- [ ] Previously outstanding: Slime King displays correctly at all four walls.
- [ ] Previously outstanding: Inferno Dragon displays correctly at all four walls.

Additional observations:
