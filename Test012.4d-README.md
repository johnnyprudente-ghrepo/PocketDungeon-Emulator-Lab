# Pocket Dungeon Test 012.4d — Rendering Engine Optimization

Status: **experimental candidate, static + isolated routine validation only**. Do not replace the validated 012.3a reference or the 012.4c baseline.

## What changed
- Original verified 32 KiB Test012.4c ROM, SHA-256 `03dc37d8844cc2f2f84b224f9be2e463bcc9407295fa889b287c4bcd961bb4da`.
- Background-tile HUD using a dedicated CGB palette: five pink/red hearts and the existing gold, weapon, armor and room values. The previous sprite HUD generation is bypassed.
- Rebuilt OAM allocator: contiguous hero and enemy quadrants first; then sword, other effects and loot, bounded to 40 entries and ten sprites per scanline. Optional pieces can be suppressed when crowded; underlying loot and attack logic is unchanged.
- Original next-VBlank shadow OAM DMA retained; no new wait in normal gameplay. Original actor palette selection retained.
- 16x16 down, back, right and mirrored-left hero art for all four existing armor tiers; idle and two walk steps, existing animation cadence. Last facing persists when idle; room redraw resets facing down. Bosses stay 8x8.
- Victory and Game Over now use two bounded VBlank updates with the LCD enabled. Existing full-screen room and menu redraws still use LCD-off. No gameplay changes to attacks, collision, enemy HP, rewards or boss selection.
- Same 32 KiB cartridge size and cartridge mapping. The patch map records exact modifications.

## Rebuild
Requires Python 3.12 or compatible Python 3; no packages required.
```
python build_test012_4d.py
python verify_render_routines.py
```
The build tool uses the included exact 012.4c input and emits the ROM and manifest. The archived prior build script is for reference only; it requires earlier inputs to recreate 4c, which are not included here.

## Actual verification completed
- Input and output checksums, Nintendo logo, CGB header, size, header/global checksum.
- Output rebuilt byte-for-byte from the included baseline.
- Isolated LR35902 instruction harness: 600 seeded crowded sprite layouts, complete player/enemy composites, no more than 10 sprites per scanline, background HUD tile/palette writes, menu-attribute cleanup and no LCD-off on terminal transition. This is a partial CPU instruction harness with mocked original draw routines and simulated PPU timing, **not full emulator testing**.
- Local PyBoy execution could not run because PyBoy was unavailable and dependency installation did not succeed in the restricted environment.
- Phase 6.1 GitHub package is provided separately for the first real emulator test.

## Gameplay control reference
- D-pad movement; A circular sword; Select inventory; B merchant/shop in starting room.
- Hold Start + Left/Up/Right on initialization for quick Slime King/Dark Knight/Inferno Dragon encounters. Release after initialization.
- Existing dungeon-size and manual boss selection controls retained.
- Start on terminal screen restarts. Actual restart behavior must be revalidated.
- Fully clear the regular dungeon, then use bottom center of start room to enter boss arena.

## Known limitations and manual checks
- New rendering can still cull lower-priority optional sword/effect/loot pieces under crowded conditions; no gameplay objects are deleted. Their presentation under load is not fully validated.
- Full gameplay throughput, LCD behavior on hardware, per-frame sprite visibility, all four armor palettes, collision, boss interactions, equipment, loot, menus, game over, victory, and restart await real emulator and manual validation.
- No enlarged bosses, new hurt/heal poses, new combat stats, new inventory system, or new merchant interactions. Existing features are intentionally not modified.
- No claim that 4d passed full runtime or is a stable release.
