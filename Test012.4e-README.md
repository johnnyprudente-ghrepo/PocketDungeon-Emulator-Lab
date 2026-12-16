# Pocket Dungeon Test012.4e — Visual Polish (experimental)

Baseline: accepted Test012.4d, SHA-256 08610199ff42ef2a2cb222a67bed5708761543fb984f887e06de23f57ba5fff4.
Candidate: d8f84101752e5e712d9fbc878a3acd4dc4cedcdbc6fa619ab347ed5a75b5e93d (32768 bytes).

Changes: CGB background priority on top HUD and bottom boss name/meter, nonzero background pixels in both HUD strips, menu palette 0 high contrast with original palette restored at room load, subtle arm pixel changes on existing walk frames (left mirrors right), sword and pickup icons prioritized before optional effects, shorter scanline budget clear, unrolled menu fill and graphics uploads. HUD text is pink rather than white to retain the red/pink heart palette and nonzero priority pixels. Boss size unchanged. No collision, combat, economy, dungeon or boss logic patches; runtime preservation remains to be confirmed. Existing OAM DMA path unchanged.

Build with `python build_test012_4e.py --base PocketDungeon-Test012.4d.gbc --output PocketDungeon-Test012.4e.gbc` from the release ZIP. The included 4d Python module provides assembler and tile helpers. Reproducible byte comparison, static checks and 600 synthetic renderer cases passed; PyBoy runtime pending. The instruction harness is not a complete emulator. Menu/room LCD-off redraws are shorter in isolated routines, not eliminated. Optional effects can still be culled; actual input latency and perceived animation quality are unverified. Keep 4d as fallback.

## Manual acceptance checklist
Mark PASS / FAIL / NOT CONFIRMED for each.
- Boot, movement response, no sustained slowdown.
- Up/down/left/right walking: visible alternating steps and natural arm movement; all four armor tiers retain appearance.
- Top HUD and boss name/meter stay legible when actor overlaps; no clipped HUD text.
- Inventory and shop text contrast; purchase potion, use potion, exit and restore HUD/palette.
- Sword visible in crowded combat; loot icons and floating motion visible; no flicker/corruption.
- Room transitions in both directions; randomized rooms/obstacles; no prolonged blank screen.
- START+Left/Up/Right activates correct boss, health meter changes, pillars block movement, exit locked.
- Victory, game over, five restarts; normal dungeon completion and boss gate.
