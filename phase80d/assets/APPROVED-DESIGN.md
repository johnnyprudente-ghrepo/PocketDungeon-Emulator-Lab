# Pocket Dungeon Test014-D — Dungeon Exploration & Puzzle Mechanics

**Design stage only.** Test014-C remains the stable candidate approved by the owner after all 39 manual checks. GitHub Phase 8.0-C passed with 748 PASS, 0 FAIL, 3 inherited REVIEW, 0 SKIP. The accepted source commit is `1a95ef8f58eedf437c2e6fdb6c9d7a485ecfbf2c`; ROM SHA-256 `3c6349172f2591ca0d81f8f03e8c4d2428ff506b3315a5329eaf81a2633daf1b` (128 KiB). This design does not alter the ROM or the remote repository.

## Proposed gameplay

| Mechanic | Interaction | Persistent result |
|---|---|---|
| Treasure chest | B while near and facing chest; closed chest blocks movement | Opened chest stays open, one reward only. Visible open lid replaces closed tile. |
| Gold key | Walk over key; count shown in parchment inventory (no crowded gameplay HUD) | Single-use key unlocks linked gate, never respawns. |
| Locked doorway | Walk into gate with key; otherwise stays closed | Both sides unlock together; can traverse freely thereafter. |
| Pressure plate | Step on plate | Once triggered, latches permanently and opens linked barrier. |
| Sword switch | Hit within existing rotating sword radius with A | Latches on permanently; only one activation per switch. |
| Secret chamber | Strike recognizably cracked wall with A, then enter revealed opening | Entrance stays revealed; optional reward chest, free return. |

One key lock maximum in initial D. One or two latch puzzles and one optional secret reward chamber, depending on validated layout templates. Make the secret room a separate optional leaf beyond the 4–8 **regular** rooms and separate boss arena, with no mandatory enemies. If the extra room does not fit the existing state/index architecture safely, hold it back rather than silently alter regular room count. Never place a key behind the gate it opens, on a blocked tile or behind a puzzle requiring the same key. Merchant B interaction retains existing behavior; resolve chest/merchant proximity without changing existing shop commands. Boss arena unchanged.

Chests use existing reward types and gold cap; quantities and deterministic reward selection to be defined before implementation. Never duplicate loot on revisit, menu close, reload, repeated B presses or save recovery. A full potion/gold counter must not consume a reward silently: retain pending excess or show a clear capacity prompt; choose a bounded policy during implementation. No changes to established combat damage, movement, armor, or potion statistics. Keep key access independent of equipment.

## Graphics and timing

- Eleven native design states, 23 row-major 8×8 2bpp tile patterns before rotations/extra transitions. Chest 16×16, key/plate/switch/secret clues 8×8, gate 16×16 repeated across doorway width. Preview uses a decoded old tilemap and existing hero/enemy assets, not a new ROM screenshot.
- Chests and puzzles use BG tile cells; preserve 40-entry OAM / 10 entries per scanline limits, existing DMA, HUD, 16×16 characters and boss graphics. The 4-color palette families in the preview include floor base color. Captured regular-room tile maps use BG palettes 0 and 7 only, but unused palette slots and tile space must be checked at runtime/menu/title/boss transitions. Do not assume availability; restore overwritten palette state and reserve current HUD.
- Chest lid and mechanism state changes use synchronized tile updates, only when changed. No full LCD disable or VRAM update on every gameplay frame. Use shape differences as well as color for readable state across all four themes.

## Generation constraints

1. Keep legacy 4–8 regular-room graph, three enemies per regular room (12–24 total), boss unlock and victory conditions unchanged. Keep every starting-room exit and merchant reachable.
2. Randomly select a validated puzzle layout template suitable for the actual seed, graph and obstacles. Door locks operate on reciprocal connections; no one-way trap. Gate bypass through corner movement must be impossible.
3. Validate reachability in a state graph tracking visited room, key count, gate flags, plate/switch state, and secret discovery. Prove paths to all regular enemies, key, loot, merchant, boss entrance and optional chamber return. Validate concrete coordinate paths with existing player footprint and obstacle collision, not just room connectivity. Use fallback no-lock layout if no approved placement fits; document fallback frequency.
4. Avoid spawning enemies inside chest, gate or obstacle footprints. Never trap a hunting enemy behind a permanent barrier or create required loot outside traversable cells.
5. Require an actionable visual clue before entering secrets. Boss chamber remains locked during combat and cannot be used as a secret room.

## Persistence proposal

- Retain existing 8 KiB SRAM and two redundant 4 KiB journal slots. New normal puzzle runs tentatively use v4: v3 276-byte payload + 32 proposed metadata bytes = 308 payload bytes, 325-byte full record with existing 12-byte header, CRC32 and commit marker. Exact fields and WRAM layout subject to build audit.
- Proposed 8 global bytes (layout ID, key count, unlocked gate and secret flags, reward/room context and reserved bits) plus 3 bytes per regular room (8 maximum: template/state, object activation/collection and reward state). Validate all ranges, unused room bytes, legal flag combinations, layout connectivity and save checksum before restore. Store active secret context in the fixed global metadata only if safe; otherwise protect checkpoint and defer saving in bonus chamber explicitly.
- Existing v1/v2/v3 records remain readable exactly as before, with no automatic destructive migration and no newly added locks in old runs. New Game creates v4 after overwrite confirmation. Cold diagnostic modes remain isolated from production saves. Terminal save retirement, redundant commit-last behavior, safe boss save restriction and title/pause workflows unchanged.
- Back up older battery saves before test; v4 records are not backwards-compatible with older ROMs.

## Phase 8.0-D acceptance gate

- Freeze exact C ROM, manifest, scripts and all predecessor suites; independently rerun existing regression gates without weakening them.
- Enumerate puzzle placement candidates for each of 20 existing graph templates and all room counts/themes. Exhaustively solve abstract progression; run PyBoy real input paths, blocked gates, reciprocal unlocking, pressure/sword interactions, secret entry and return, enemy navigation and all boss variants. Include adversarial negative tests (locked gate without key, repeated chest opening, invalid records, interrupted writes, no reward duplication, diagnostic isolation, full inventory).
- Save and continue before/after each puzzle state and across menu/room transitions, restore v1/v2/v3 and v4, new game/restart and terminal retirement. Compare exact baseline movement/latency, OAM/scanline counts, palette and tile safety; retain 600-frame stress and inherited review diagnostics. Collect JSON, Markdown, screenshots and checksum manifest.
- Manual approval required for native artwork and interactions; then compile the actual ROM and produce verified release/deployment packages. No proof of runtime implementation or actual puzzle solvability is claimed at this design stage.

## Approval decisions

Approve or revise the 11 artwork states, one-key maximum, permanently latched puzzles, single optional secret chamber policy and v4 save architecture. Reward quantities and actual palette/tile/bank allocation will be chosen and disclosed after code/ROM audit.
