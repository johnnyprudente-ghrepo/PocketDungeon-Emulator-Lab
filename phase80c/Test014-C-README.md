# Pocket Dungeon Test014-C — Dungeon Diversity and Encounter Variety

**Status: compiled, locally emulator-verified release candidate; GitHub deployment and manual acceptance pending.** Frozen, manually accepted Test014-B is unchanged.

## Changes
- Original 16×16 slime retained. Approved 16×16 chibi Cave Bat (two wing positions) and Skeleton (two step positions), four 8×8 2bpp tiles per actor. Movement cadence is one pixel per 2/4/8 logic frames for bat/slime/skeleton in an unobstructed lane. Existing contact cadence, HP, sword damage, knockback, loot, armor and boss stats retained.
- Stone Keep, Mossbound Ruins, Moonstone Crypt and Amber Vault; approved color palettes and sparse alternative floor/wall tile patterns; existing obstacle and doorway geometry unchanged. Boss arena and merchant opening room retain original styling.
- Three regular enemies per room; 4–8 normal rooms (12–24 enemies) plus dedicated boss arena. Starting room remains all slimes. Early encounter rules and all four themes guaranteed on new runs. Dungeon graph, geometry and animation mechanics unchanged.
- Runtime RNG selects among **2,560 precompiled valid encounter layouts** (128 per original graph, 20 graphs). This is a deterministic ROM lookup, not a new unrestricted real-time procedural shuffle. Enemy types and themes persist across rooms and saves.
- Title, parchment inventory/merchant screens, pause/save, 999 gold, equipment, potions, diagnostics, three bosses and restart behavior retained.

## Cartridge persistence and compatibility
New normal mixed dungeons write v3 records: 276-byte payload (existing 268 bytes plus eight room metadata bytes), 12-byte header, CRC32 and commit marker, 293 bytes total. Two redundant slots remain within the same 8 KiB battery-backed cartridge RAM; prior committed record survives interrupted/corrupt save simulations. Existing v1 and v2 records continue with original enemies/themes and legacy record format; no forced migration. Legacy v1 (up to 99 gold) and v2 (up to 999) load into C. Starting a new game creates a new mixed v3 run after existing overwrite confirmation. **Back up your .sav/.ram before using C; do not use a v3 battery with an older ROM.** A legacy run will not show the new enemies until you start a new game. Diagnostic runs never write production saves; pre-arena checkpoint and boss save restriction retained. Physical sudden-power-loss has not been tested.

## Hardware audit
- 128 KiB MBC5+RAM+battery (same capacity as B); 8 KiB SRAM. Exact declared patch regions checked; title/menu/boss assets unchanged.
- Game Boy Color OBJ tiles in bank 1: bat 176–183, skeleton 184–191, slime 48–51. 256 new pattern bytes. Four native 8×8 sprites per enemy; unchanged OAM renderer and scanline guard, 40 hardware OAM entries and 10 sprites per scanline.
- Palette #4 reserved for new bats in mixed rooms. Skeleton gets one of #1–3 unused by current hero/equipped sword. All 12 equipment combinations verified; old colors restored when leaving. Palette writes are synchronized with VBlank/OAM DMA; tested both animation phases with exact palette-aware OBJ-on/off/replay and zero transparent-pixel corruption.
- Theme tiles d0/d1 in VRAM bank 0, BG palette 0; no new collision classes. HUD palettes retained.
- Hardware behavior measured in PyBoy; physical Game Boy Color and John GBC Lite acceptance remain pending.

## Verification
Candidate SHA-256: `3c6349172f2591ca0d81f8f03e8c4d2428ff506b3315a5329eaf81a2633daf1b`
Frozen Test014-B SHA-256: `2912ac17621defd686130f8644897f6f739f104fe83ce4f41eb2b9de883dfdf4`
Python build generates identical ROM and manifest. Local Phase 8.0-C: **748 PASS, 0 FAIL, 3 REVIEW, 0 SKIP**; frozen B independently 742/0/3/0, A 745/0/3/0, 013-C 778/0/3/0, 18 helper checks. The three unchanged review items concern combat effect-retention heuristics (two) and normal room transition blanking (one); dedicated effects and doorway checks pass. Dedicated v3 tests replace the old format-only candidate persistence test; original B suite reruns untouched. During bounded 600-frame active stress, both builds performed 600 logic updates, no blank frames, peak seven sprites per scanline. These are emulator measurements, not a guarantee on physical hardware. See the reports and individual screenshots.
