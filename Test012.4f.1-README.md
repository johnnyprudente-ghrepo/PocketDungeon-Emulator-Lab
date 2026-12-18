# Pocket Dungeon Test012.4f.1 — Boss Rendering Boundary Hotfix

Status: **testing candidate, not a promoted stable build.**

The exact revised 4f ROM (SHA-256 af2e7c3c1eb5aa71dafcc5ccca050f73f78b7b9216c5cd69605d463f2c0ec193) is the input. 4f.1 SHA-256 is c07abdf152004ea4b144541337fab688f261aea4065d82d1ca873ea66e657b45. Both are 32 KiB CGB ROMs. The header/global checksums are valid.

## Changes
- Clamp the composite boss drawing origin to the playable screen rectangle (x=8–151, y=16–135) before the existing 24x24 or 32x32 tile emission. All four animation phases use the same clamp, including at corners.
- Retain exact art and palette bytes, tile allocation, scanline selection and synchronized OAM DMA. No change to hero art, attack, HP, armor, weapon values, item logic, dungeon generation, pillar collision, arena progression or victory/START reset logic.
- Patch 92 changed bytes total: two jump hooks, 78-byte clamp code in previously zero-filled space, header title and checksums. No ROM capacity/banking changes.

## Verification
- Exact deterministic rebuild, ROM hash and checksum checks.
- 512 clamp machine-code input cases, 1,308 composite frames including all bosses, all phases, edges and corners; 780 interior/unclamped cases identical to the prior OAM output; 615,196 opaque artwork pixels within play rectangle. Peak 10 sprites per scanline. Core WRAM and logical OAM unchanged.
- Prior 4f collision harness: 4,095 cases, 1,200 synthetic frames passed; 4f.1 collision code byte-identical.
- Worst sampled renderer execution: 27,544 CPU clocks vs 23,684 prior; at most 3,860 additional clocks in stress fixture, partly due to more visible tile allocation. Real gameplay cadence needs PyBoy.
- A render-only clamp can shift artwork relative to the boss logical center by up to 20 pixels in tested extreme fixtures. Combat physics are untouched, so manually confirm near-wall hit feel and any apparent pillar overlap. A visible edge correction is not proof of perfect alignment.
- The historical bug fix for victory restart is byte-preserved; full emulator restart tests are included in Phase 6.3.3.
- PyBoy is not installed in the local packaging environment. No new emulator screenshots, fresh gameplay results, hardware or John GBC Lite validation are claimed. 4f.1 is ready for CI testing, not yet manual acceptance or stable promotion.

## Rebuild
In release ZIP directory (Python 3.10+; standard library only):
```
python build_test012_4f_1.py --base PocketDungeon-Test012.4f.gbc --output rebuilt.gbc
python -c "from pathlib import Path; assert Path('rebuilt.gbc').read_bytes()==Path('PocketDungeon-Test012.4f.1.gbc').read_bytes()"
```
For instruction harness and full tests deploy the separate Phase 6.3.3 package.
