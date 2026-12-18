# Pocket Dungeon Test014-B — Parchment and Economy Edition

**Development candidate; locally verified in PyBoy, awaiting GitHub deployment and manual acceptance.**
Built from exact manually accepted Test014-A (31/31 manual checks).

## Changes
- Native 160×144 warm parchment inventory and merchant, rolled edges, hand-lettered calligraphy-inspired titles, high-contrast small body lettering, item icons, purchase messages and selection highlights.
- SELECT opens inventory; B in the starting room opens the merchant (same interaction as Test014-A). D-pad up/down selects a row, A uses or buys/selects, B goes back. START cannot accidentally open the pause menu inside a scroll. The inventory pauses gameplay; returning restores the dungeon.
- Weapon and armor shop categories show stats and equipped/better-owned state. Upgrades are applied immediately. No duplicate or downgrade purchases, no negative balance, no purchase with insufficient funds, no repeated transaction from holding A. Potions restore two hearts (cap five), stock limited to nine.
- Gold pickups saturate at 999; gameplay HUD and both scrolls display three digits.
- The original combat stats, title, pause, bosses, diagnostics, generation and movement are retained. Existing dropped gear remains collectible.

## Shop prices
| Item | Gold |
|---|---:|
| Potion | 5 |
| Steel sword | 15 |
| Gold sword | 30 |
| Leather | 10 |
| Chainmail | 20 |
| Gold plate | 30 |

Equipment prices are initial tuning decisions; combat/armor statistics unchanged. Starter iron and green equipment are not purchasable.

## Important save compatibility
Back up your existing battery save before testing. The ROM still uses MBC5+RAM+BATTERY and 8 KiB SRAM. Test014-B reads valid Test013-C / Test014-A v1 checkpoint records. Both save slots, the existing 268-byte payload, 285-byte record and CRC/commit protocol are retained. Balances <=99 write v1; >99 write v2 using the same layout with expanded digit validation. B reads both, chooses the latest valid record, and falls back to older valid records if newer ones are damaged. A v2 save is NOT readable by an older ROM (it may restore the older v1 record instead). Do not downgrade using your live save. Keep a separate emulator copy and backup. Emulator filenames often determine the battery filename; copy/rename the backup to match the new ROM per your emulator.
Manual Save and Save & Quit are via START. Checkpoint eligibility, diagnostic isolation, title/overwrite protections and boss handling are unchanged.

## Reproduce
Python 3.12, standard library only for build, run from archive/repository root:
```sh
python phase80b/tools/build_test014b.py --base phase80b/roms/PocketDungeon-Test014-A.gbc --output rebuilt/PocketDungeon-Test014-B.gbc
```
The builder, derived save engine, pinned native sprite/menu tile data and art sources are in this package. Output SHA must match phase80b/roms/PocketDungeon-Test014-B.manifest.json. 128 KiB ROM, 8 KiB battery SRAM. Asset JSON is included so no desktop fonts or asset-generation dependencies are required for rebuild.

## Verification
Phase 8.0-B locally: 742 PASS, 0 FAIL, 3 inherited REVIEW, 0 SKIP; includes ten new grouped economy and scroll tests and all 732 inherited runtime checks. Earlier A integrity assertions are rerun on the unchanged baseline (745 PASS) and B has its own exact ROM integrity group. Test013-C gate: 778 PASS, 0 FAIL, 3 inherited REVIEW, and 18 helper/oracle assertions. See the full evidence ZIP for logs, screenshots, JSON and Markdown. The three reviews are two combat-effect tuple heuristics and ordinary-room blanking; dedicated effect and doorway tests passed. Local emulator testing is not physical hardware acceptance. High balance and selected item boundaries use explicitly labeled controlled fixtures. Actual ROM executes pickup, purchase, save and cold Continue behavior. No physical interruption/power-loss testing performed.
