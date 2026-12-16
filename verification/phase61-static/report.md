# Phase 6.1 extended visual regression

Mode: static

{'PASS': 18, 'FAIL': 0, 'REVIEW': 0, 'SKIP': 1}

| Check | Status |
|---|---|
| reference sha256 | PASS |
| reference size | PASS |
| reference logo | PASS |
| reference cgb | PASS |
| reference header | PASS |
| reference global | PASS |
| previous sha256 | PASS |
| previous size | PASS |
| previous logo | PASS |
| previous cgb | PASS |
| previous header | PASS |
| previous global | PASS |
| candidate sha256 | PASS |
| candidate size | PASS |
| candidate logo | PASS |
| candidate cgb | PASS |
| candidate header | PASS |
| candidate global | PASS |
| Full emulator execution | SKIP |

## Limitations
- Controlled invulnerability and WRAM positioning isolate rendering; not proof of unassisted completion or equipment acquisition.
- OAM limits count offscreen X entries because hardware scanline selection does.
- Pixel-mask comparisons require stable paired frames; failed setup is REVIEW, not PASS.
- Boss damage, economy, full dungeon completion and physical hardware still need manual checks.

REVIEW and SKIP are not passes. See JSON and PNG artifacts.
