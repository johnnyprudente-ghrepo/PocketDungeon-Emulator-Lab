# Pocket Dungeon Test014-C — Dungeon Diversity and Encounter Variety
Status: design preview, awaiting approval of artwork, behavior and persistence design. No Test014-C ROM has been compiled and no GitHub files have changed.

## Frozen baseline
Exact approved Test014-B SHA-256: 2912ac17621defd686130f8644897f6f739f104fe83ce4f41eb2b9de883dfdf4 (131072 bytes). Owner accepted the 32 manual checks; GitHub Phase 8.0-B 742 PASS, 0 FAIL, 3 inherited REVIEW. Reference captured from a temporary ROM copy in PyBoy without altering ROM or the owner's saves. The baseline screen is reconstructed pixel-for-pixel from the captured tile maps, palettes and OAM.

## Art preview
- Original slime exactly extracted from VRAM bank 1 tiles 48–51 and unchanged.
- Cave Bat: original purple sprite, large face and pointed ears, folded and spread wing frames. Recommended faster but predictable movement within original collision/navigation rules (not wall-phasing). Exact speed tuning deferred until live tests and approval.
- Skeleton: original ivory/slate chibi sprite, oversized skull, little body and two alternating foot poses. Recommended slower movement, not extra HP yet.
- First implementation: retain all existing enemy health/damage/knockback, boss statistics, equipment and shop prices; regular enemies still use two HP by default. Any later extra health or armor must be separately balanced and reviewed.
- Each 16×16 frame: TL/TR/BL/BR four 8×8 Game Boy 2bpp tiles (64 bytes), exactly one transparent index plus at most three opaque colors from RGB555. New frames total 256 tile bytes before deduplication, no larger OAM footprint. OBJ palette assignment in the live ROM still requires auditing concurrent hero/loot/effect/boss use; no palette slot has been reserved. Frame timing likewise proposed, no emulator animation asserted.
- Room themes: original Stone Keep; Mossbound Ruins (sage-green wall/stone, moss flecks); Moonstone Crypt (blue slate, floor fissures); Amber Vault (warm terracotta, worn brick patterns). Theme palettes and sparse alternative floor/wall tiles are 8×8, four-color RGB555 concepts. Preserve existing floor/solid tile collision distinction and doorway geometry; do not introduce blocked routes or decals resembling loot. Boss arena unchanged. Room previews preserve copied HUD and existing hero, geometry and actor anchor positions (source Test014-B). New enemies and decor are offline visual composites, not new ROM screenshots.

## Encounter generation proposal
- Room 1 (merchant) is three original slimes in original Stone Keep. Existing room geometry, dynamic doors, start position, regular enemy count (12–24), boss unlock and victory conditions unchanged.
- Rank normal room indices by shortest graph distance from starting room, randomize ties. Introduce one variant in each of first two ranked rooms: one introduces bat, one skeleton. Distance-one rooms: at most one variant. Distance-two: mixed or two variants, at least one slime. Distance-three-plus may have two bats and skeleton or bat and two skeletons. Randomize the three enemy slot assignments while retaining actual spawn safety.
- Use a shuffled bag of moss/crypt/amber for first three nonstart rooms (all four themes guaranteed on every 4–8-room dungeon), then shuffled bags of all four. Theme does not alter difficulty or collision.
- Offline Python model samples 256 seeds for each of the 20 exact compiled 4–8-room graph templates (5120 dungeons). Checks: connected graph, reciprocal doorways, three enemies, early limits, both variants/all themes, reproducible sample and metadata pack/unpack. This is a tested design model, not a new GBC implementation or emulator gameplay regression.

## Save compatibility decision (review before compilation)
Audit: current v1/v2 checkpoint serializes 268 payload bytes, including 27 bytes per room (enemy positions/HP, loot) and compiled graph/obstacle data. No explicit per-enemy kind or theme is persisted, nor a reliable legacy/new layout marker. Deriving new kinds from existing layout on Continue would silently change existing encounters. We therefore propose the following minimal, versioned extension if approved:
- Persist one byte per regular room: bits 0–1 enemy slot 0, 2–3 slot 1, 4–5 slot 2; type IDs 0 slime, 1 bat, 2 skeleton, 3 reserved/invalid; bits 6–7 theme IDs 0 original, 1 moss, 2 crypt, 3 amber. Inactive room bytes zero.
- Eight appended bytes in a new v3 record (276-byte payload, 293-byte record) for newly generated mixed encounters; version-aware parsing, checksums, bounds, and commit handling. Preserve both current 4KiB journal slots and last valid prior record. This requires code review and exact build/runtime tests.
- Legacy v1/v2 Continue remains all-slime / Stone Keep and keeps existing journal encoding until starting a new dungeon. No silent conversion, inflation or reroll. New mixed encounters with any balance use v3; older ROMs cannot read v3. All boss/diagnostic restrictions and safe checkpoint behavior must remain unchanged, including terminal retire.
- If this extension is not approved, limit the next build to a visual preview or defer new persistent enemies until safe schema design is accepted.

## Validation before a candidate is accepted
1. Freeze approved Test014-B and prior test sources; rerun 742/0 baseline and inherited gates without relaxing checks.
2. Add actual emulator graphics, animation phase, palette-aware transparency, scanline/OAM and input tests. Validate each enemy's movement, collision, HP and loot behavior near walls and doors.
3. All original 4–8 room layouts, no rerolls on menu/revisit, deterministic restored assignments from battery, unchanged doorway traversal and boss arena/victory. Verify variant-specific rewards only if a later reward milestone is approved.
4. Validate v1/v2 legacy imports, proposed v3 journal round-trip and redundant corrupt/torn record recovery through actual cartridge RAM emulation; diagnostic save isolation, overwrite protection and restart. Physical hardware/power interruption remain untested.
5. Produce verified ROM, reproducible build, deployment ZIP, screenshots, reports and manual acceptance checklist only after design approval.

## Reproduce the preview package
Included assets are actual native PNGs, binary 2bpp, JSON palettes/indices, capture readouts and scripts. Use Python 3.12 with Pillow 13.0.0 and PyBoy 2.9.0 to run a fresh capture. The design scripts use included reference readouts, so preview generation does not require an emulator/ROM. For the graph simulator, supply the exact accepted Test014-B GBC path:
```sh
python design_sprites.py
python make_room_previews.py
python encounter_proposal.py /path/to/PocketDungeon-Test014-B.gbc
```
Presentation sheets use DejaVu Sans for labels only; native asset encodings are independent of fonts. No baseline ROM bundled in this design-only package.
