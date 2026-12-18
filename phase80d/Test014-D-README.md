# Pocket Dungeon Test014-D — Dungeon Exploration & Puzzles

**Development candidate, not a stable release until manual acceptance.** The exact accepted Test014-C remains the stable baseline. Use a separate ROM filename and back up your existing battery save (.sav or .ram). Older versions cannot read new v4 checkpoints; v1/v2/v3 continue without newly generated puzzles. No existing save migration is forced.

## New controls and mechanics
- Start a normal **New Game** on the title screen to generate puzzle content. Existing cold-boot diagnostic size and boss shortcuts keep their previous test behavior and do not alter production saves or generate puzzles.
- A gold key appears in the starting room. Walk over it; Select opens inventory, including the key count. Walk into the matching gold barred doorway to spend one key and unlock the passage in both directions.
- In a different randomized regular room, step onto the pressure plate and hit the wall switch with the rotating sword (A). Both latch permanently. When both are active, stand next to the 16×16 chest and press B. The chest opens once for 10 gold.
- Find the cracked right-hand wall in another regular room. Strike it with A near the crack, then push right into the revealed entrance. The optional secret chamber is separate from the 4–8 regular rooms and boss arena. It contains a second chest (15 gold). Return through the bottom-centre doorway.
- Chests remain closed if the entire reward would exceed 999 gold. Spend gold and try again. Neither chest consumes extra inventory slots, and B does not require a particular facing.
- Secret entry first commits a safe normal-room checkpoint. Saves are unavailable inside the bonus chamber: the original pause menu reuses its **BOSS ENCOUNTER / BOSS SAVE LOCKED** wording there, even though no boss is present. Return to the regular room and Save or Save & Quit to persist the reward. A power cycle inside the chamber returns to the pre-entry checkpoint, rolling back any unsaved rewards.
- Regular enemies, bosses, combat, equipment tiers, potions, chibi artwork, title and scroll menus otherwise retain the same mechanics. All regular enemies must be defeated before the boss entrance opens. The boss entrance takes precedence over the regular bottom doorway after completion.

## Scope and limitations
- The two latch devices unlock the reward chest; no second independent moving wall/portcullis is implemented. Gate/chest graphics show discrete locked/open and off/on states, not a full staged opening animation. The room containing each puzzle varies by seed; object positions use bounded native tile placements.
- 128-KiB CGB MBC5 + battery ROM; 8-KiB SRAM. Puzzles use background tiles, not OAM entries. Version 4 adds 32 bytes to the previous 276-byte payload: 308-byte payload, 325-byte record; two redundant journal records, CRC32 and marker-last writes.
- Some emulator tests use labeled controlled coordinates, balances, completion and boss-HP fixtures. They exercise real ROM interactions and are not an unassisted full playthrough. Full graph/seed reachability is a model. Doorway blanking and existing combat-retention heuristics remain review items when triggered. Physical cartridge testing and manual acceptance are still required.
- No GitHub push is implied by local verification. Deploy the separate Phase 8.0-D ZIP to the existing repository.

See `PHASE80D.md` for local rebuild and GitHub Desktop deployment directions, and `MANUAL-ACCEPTANCE-80D.html` or `MANUAL-ACCEPTANCE-80D.md` for manual acceptance.
