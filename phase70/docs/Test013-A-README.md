# Pocket Dungeon Test013-A — Cartridge Persistence Prototype
**Internal Gate A / diagnostic ROM, not complete Test013.** Actual local PyBoy 2.9.0 verification completed December 17, 2026: 720 PASS, 0 FAIL, 3 inherited REVIEW, 0 SKIP; 18 additional helper tests passed. GitHub Actions deployment still needs to run in your repository.

The ROM still boots into the accepted Test012.4f.1 dungeon game. The approved title, main menu, Save & Quit, Continue, pre-boss checkpoint, and normal-run retirement are planned for subsequent gates. No player/world state is saved by this ROM.

## Cartridge
64 KiB, four ROM banks, MBC5+RAM+BATTERY ($0147=$1B, $0148=$01, $0149=$02), CGB-compatible flag $80, 8 KiB SRAM. Both checksums regenerated. The fixed-bank trampoline lives at $3F80 in the previously unused final 128 bytes of bank 0 (after original dragon idle artwork ending at $3F00). The 3-byte ROM entry jump is redirected, and the original entry at $0BC0 is restored after the probe. DI, initialized stack, preserved register pairs, explicit bank high/reset and SRAM disable; legacy bank 1 ($4000–$7FFF) is byte-identical. The probe runs in bank 2. Bank 3 contains a small return signature to prove a non-legacy ROM bank call returns safely. The manifest lists exact changed ranges. No render, combat, menu, boss or restart patch.

## Synthetic diagnostic journal
Use a fresh ROM filename and separate cartridge save file. Cold boot holding **B + SELECT only**, then release both. Normal boot and all existing diagnostic controls only read and never write probe records. The new chord waits for release after disabling SRAM before handing back to the original entry. No visual message yet; the emulator suite inspects the mailbox and flushed battery file. In-game presses and normal restarts do not run the cold-boot probe.

SRAM has two 4 KiB regions, A at $A000 and B at $B000, but the test record occupies only the first 21 bytes of each. Deliberately incompatible with production saves:
| Offset | Bytes | Meaning |
|---:|---:|---|
| 0 | 4 | PDPB (prototype only; production will use PDSV) |
| 4 | 1 | Version 1 |
| 5 | 2 | Payload length, little endian = 4 |
| 7 | 1 | Diagnostic kind D1 |
| 8 | 4 | Sequence, little endian |
| 12 | 4 | Synthetic payload BANK |
| 16 | 4 | IEEE CRC32 of bytes 0–15, little endian |
| 20 | 1 | Commit marker A5 |

The ROM checks both records' fixed fields, CRC and marker, selects newest valid using modulo 32-bit sequence (ties and exactly half-range prefer A), chooses inactive slot, clears/verifies its marker, writes/verifies body, commits marker last, verifies entire record, rescans, then disables SRAM. Previous valid record remains untouched. If either slot begins with production PDSV, the write chord refuses to touch it. **Never use a user save file with this prototype**, even though the magic safeguard exists. Final schema requires separate logical-state audit and variable-length records.

Test observability: WRAM $CF80–$CFFF is probe scratch; CF80–83 = PD13, CF84 status (0 no valid record, 1 valid read, 2 verified write, 3 rejected/failed write), CF85 selected slot (0/1/2), CF86–89 sequence, CF8C = D3 from actual bank 3. These are nonpersistent scratch, not future gameplay save fields.

## Verification
The live suite writes via actual ROM instructions and cold chord, gracefully closes PyBoy and reopens in independent processes using only the ROM and saved cartridge .ram file. Primary persistence never uses save states. Three alternating writes and three independent reloads passed; actual corruption fallback, cold diagnostic isolation and controlled victory restart isolation passed. Isolated instruction model passed 637 complete boot routine executions plus 66 interrupted-store cases, 168 single-bit corruptions, 44 individual store faults, 135 sequence pairs, and full register/stack/banking checks. The live regression used exact old test sources with a temporary comparison adapter. Movement measured 31 pixels per 32 frames and 2-frame response for all four directions in both builds. Dedicated boss, sword, loot and natural doorway tests passed. Three old heuristic REVIEW findings remain (two combat effect tuple counts 47/98, one ordinary doorway transition heuristic; dedicated tests passed). Initial diagnostic chord opened a legacy menu; fixed via release gate. An initial visual comparison mislabelled composite reference as historical miniature boss build; corrected adapter reference role and reran without weakening tests.

Graceful PyBoy exit does not certify real battery or abrupt OS/physical power-loss durability. Isolated power-cut tests model individual SRAM stores, not an actual filesystem. No hardware tested. No persistent player/world state, Continue, title/menu, or production journal format implemented. See the approved plan for next gates.

## Manual acceptance
Use the Test013-A ROM in John GBC Lite, with no old save state or copied save file. Continue using Test012.4f.1 for stable gameplay.
- [ ] Normal ROM boot into dungeon; colors/HUD correct.
- [ ] Movement, circular attacks and sprites responsive.
- [ ] Inventory/shop and room transitions work.
- [ ] Cold START + Left/Up/Right quick bosses work at 8/12/16 HP.
- [ ] Boss victory and game over restart into a normal dungeon.
- [ ] 4–8 room size controls still work.
- [ ] Hold B+SELECT from cold boot, release, normal dungeon appears (no visible save notification or Continue expected).
- [ ] Close emulator gracefully, reopen normally; no corruption or freeze. Actual persistence is verified by Phase 7.0-A, not by the screen.
- [ ] PD-MAN-01: Slime King sprite and hit alignment at all four walls.
- [ ] PD-MAN-02: Inferno Dragon sprite and hit alignment at all four walls.
