# Pocket Dungeon Test 012.4f — Enhanced Chibi Boss Graphics (revised candidate)

**Status:** reproducible binary and isolated routine checks PASS; full PyBoy and manual acceptance pending. Retain the manually approved 012.4e.1 as the stable fallback. This revised package supersedes the earlier 4f candidate; don't mix their manifests or ROMs.

| ROM | SHA-256 |
|---|---|
| Accepted 012.4e.1 | 36fddffe873a47ac1d4eeacac506fec6ed4d9f707026a173e3979b28dc334e86 |
| Revised 012.4f | af2e7c3c1eb5aa71dafcc5ccca050f73f78b7b9216c5cd69605d463f2c0ec193 |

## Changes
- Slime King and Dark Knight: 24×24 (9 hardware 8×8 tiles); Inferno Dragon: 32×32 (16 tiles). Two distinct idle and two movement frames per boss; animation follows actual displacement, with 32- and 8-update phase intervals respectively.
- Expressive crowned slime, oversized helmet and little sword/shield for knight, round-eyed horned dragon. Reuse three existing color palettes without modifying hero/effect palettes. Color index zero is transparent.
- Active boss graphics use bank 1 tiles 176–211 or 176–239. Upload at encounter spawn and scene redraw, not every frame. Existing actor-first scanline-budgeted renderer and synchronized OAM DMA retained.
- Boss-only padded pillar exclusion, including movement, sidesteps and knockback. Player/regular-enemy collision stays unchanged. Contact/sword hit detection retains original center-based combat ranges, damage, HP (8/12/16) and movement cadence. Visual bounds are not the combat hitbox.
- Existing hero artwork, HUD, room generation, menus, combat, quick encounter controls and the victory restart fix remain from the accepted baseline.

## Verification and limits
A byte-for-byte rebuild and six cartridge integrity checks per ROM succeeded. Isolated LR35902 instruction harness: 1,200 synthetic crowded-rendering frames, 10 sprites maximum per scanline, 4,095 pillar-coordinate checks, correct four-frame tile uploads and preserved code regions. Worst isolated renderer timing: 23,684 T-cycles (not full-game frame time). The 30 static checks across the three test suites pass; runtime tests are skipped locally.

No full-ROM emulator or physical hardware session was performed in this environment. Full game frame cadence, arena navigation around padded obstacles, actual visible sprite transparency, scene reload timing, clipping at walls and attacks need the Phase 6.3 CI run and manual acceptance. Existing wall bounds and combat hit ranges are not expanded to the full artwork; edge overlap is possible. Optional low-priority effects can be culled to maintain the hardware scanline limit. The included PNG is an art preview from ROM tile assets, not an emulator screenshot. No claim of full regression clearance is made.

## Rebuild
On Python 3.12+ (standard library, no external packages required for compilation):
```
python build_test012_4f.py --base PocketDungeon-Test012.4e.1.gbc --output PocketDungeon-Test012.4f.gbc
```
The baseline must match the exact SHA-256. The script writes the cartridge and manifest. In the deployment package, the script is in `build/` and ROMs in `roms/`. See PHASE63.md for CI and local emulator steps.

## Diagnostic controls
Cold boot holding START+Left, START+Up or START+Right selects Slime King, Dark Knight or Inferno Dragon respectively. Normal play unlocks the dedicated boss arena; after victory, release START and press again to return to the normal dungeon.
