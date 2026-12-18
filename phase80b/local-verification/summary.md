# Pocket Dungeon Phase 8.0-B

**PASS_WITH_INHERITED_REVIEW**

ROM SHA-256: `2912ac17621defd686130f8644897f6f739f104fe83ce4f41eb2b9de883dfdf4`

| Suite | PASS | FAIL | REVIEW | SKIP |
|---|---:|---:|---:|---:|
| pause | 10 | 0 | 0 | 0 |
| persistence | 11 | 0 | 0 | 0 |
| frozen/preflight | 4 | 0 | 0 | 0 |
| frozen/boss | 278 | 0 | 0 | 0 |
| frozen/effects | 190 | 0 | 0 | 0 |
| frozen/doors | 33 | 0 | 0 | 0 |
| frozen/visual | 170 | 0 | 3 | 0 |
| frozen/restart | 36 | 0 | 0 | 0 |
| economy | 10 | 0 | 0 | 0 |
| **Candidate total** | **742** | **0** | **3** | **0** |

Frozen Test014-A: {'PASS': 745, 'FAIL': 0, 'REVIEW': 3, 'SKIP': 0}
Frozen Test013-C: {'PASS': 778, 'FAIL': 0, 'REVIEW': 3, 'SKIP': 0}
Frozen helper/oracle checks: 18

## Inherited visual review items
- revised combat effect retention: {'requested': 98, 'present': 47, 'reason': 'Tuple evidence only; culling and logical/shadow timing require review; no guaranteed loot fixture.'}
- candidate combat effect retention: {'requested': 98, 'present': 47, 'reason': 'Tuple evidence only; culling and logical/shadow timing require review; no guaranteed loot fixture.'}
- ordinary room transition blanking: Retained frozen heuristic; dedicated natural doorway suite tests actual transitions.

## Issues
- None.

## Limitations
- Candidate uses original frozen routines through explicit identity/menu adapters; original gate rerun independently.
- No physical hardware/power-loss testing. Controlled high-gold and loot fixtures labeled in economy report.
- GitHub results are not implied by a local run.
