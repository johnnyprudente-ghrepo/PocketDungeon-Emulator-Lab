# Phase 6.3.2 run summary
**STATIC_ONLY** — {'PASS': 54, 'FAIL': 0, 'REVIEW': 0, 'SKIP': 5}

| Suite | PASS | FAIL | REVIEW | SKIP |
|---|---:|---:|---:|---:|
| boss | 6 | 0 | 0 | 1 |
| effects | 12 | 0 | 0 | 1 |
| doors | 12 | 0 | 0 | 1 |
| visual | 12 | 0 | 0 | 1 |
| restart | 12 | 0 | 0 | 1 |

## Non-pass findings
- SKIP — boss: Full emulator execution
- SKIP — effects: Full emulator execution
- SKIP — doors: Full emulator execution
- SKIP — visual: Full emulator execution
- SKIP — restart: Full emulator execution

Review findings are not passes and must be addressed before stable promotion. The retained Phase 6.3 visual suite still emits legacy heuristic reviews; use the new effects and doors reports to assess those specific issues. Required invalid captures and missing reports fail CI.
