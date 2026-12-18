# Pocket Dungeon — Stable development baseline Test012.4f.1

**Decision:** Approved for continued development by Johnny Prudente. Freeze the ROM and Phase 6.3.3 regression coverage. Manual acceptance is 16 PASS, 0 FAIL, 2 NOT CONFIRMED. This is a development baseline, not a claim of exhaustive retail cartridge qualification. No further rendering hotfix is warranted on current evidence.

## Immutable reference and evidence

- Repository: [PocketDungeon-Emulator-Lab](https://github.com/johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab).
- Tested commit: [8f434b654b3e1808f99194789901edfaeee1e100](https://github.com/johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab/commit/8f434b654b3e1808f99194789901edfaeee1e100). This commit, not the moving main branch, is the canonical freeze.
- ROM: roms/PocketDungeon-Test012.4f.1.gbc; 32,768 bytes.
- ROM SHA-256: c07abdf152004ea4b144541337fab688f261aea4065d82d1ca873ea66e657b45.
- Actual [run 50191926664](https://github.com/johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab/actions/runs/50191926664), job 154791185475, artifact 17180545657.
- Raw artifact SHA-256: cfa310704c6d8c85be61ca9c06e7d5313bc002af638e7ca19737be2f5c408d9e; 1,416 archive entries including 1,398 PNGs. Original archive preserved, not reconstructed.
- All 49 non-report entries of the Phase 6.3.3 deployment ZIP (workflow, ROMs, build scripts, tests, dependency pins, fixtures, and guides) independently matched their Git blob identities at the tested commit. 17 local static verification entries remain separately identified in the original package, not represented as live emulator reports.
- CI workflow conclusion success; aggregate report REVIEW: 907 PASS, 0 FAIL, 4 REVIEW, 0 SKIP. Maintain exact statuses; do not relabel reviews.
- 18 helper tests passed in CI. 96 edge/corner cases and 108 boss transparency assertions passed; no boss opaque pixels outside the defined drawable bounds at tested positions. Controlled fixtures do not replace natural play.

## Manual acceptance record (user-reported)
| Status | Acceptance check |
|---|---|
| NOT CONFIRMED | Slime King displays correctly near all four walls |
| PASS | Dark Knight displays correctly near all four walls |
| NOT CONFIRMED | Inferno Dragon displays correctly near all four walls |
| PASS | Boss animations remain smooth |
| PASS | Bosses do not overlap the HUD or outer walls |
| PASS | Bosses navigate around pillars correctly |
| PASS | Sword hits register accurately near walls |
| PASS | Boss contact damage feels accurate near walls |
| PASS | Sword and loot remain visible during crowded combat |
| PASS | Movement remains responsive without flickering |
| PASS | Inventory and shop work correctly |
| PASS | Complete a normal dungeon playthrough |
| PASS | Slime King victory restarts correctly |
| PASS | Dark Knight victory restarts correctly |
| PASS | Inferno Dragon victory restarts correctly |
| PASS | Normal dungeon victory restarts correctly |
| PASS | Game over restarts correctly |
| PASS | Five consecutive restarts complete without freezing |

Additional observations: none supplied.

## Open checks; non-blocking for development
- PD-MAN-01: Slime King, all four walls in unassisted gameplay. 32 automated boundary cases passed; manual verification remains outstanding.
- PD-MAN-02: Inferno Dragon, all four walls in unassisted gameplay. 32 automated boundary cases passed; manual verification remains outstanding.
- Carry these into the next manual acceptance without changing their status. Test contact and sword alignment too. The renderer-only clamp can shift displayed art by as much as 20 pixels relative to the logical coordinate at extremes; user accepted near-wall hit feel in tested cases.
- Legacy REVIEW: combat effect retention for 4e.1, 4f and 4f.1, identical 47/98 tuple count in controlled legacy diagnostic; deterministic effects passed and crowded combat passed manually. Ordinary-room transition blanking review from old visual suite; dedicated natural doorway suite passed with 4-frame maximum for all tested ROMs. Preserve the old results as recorded, not as new failures.

## Freeze policy
Do not modify the three locked ROM binaries, Phase 6.3.3 tests/oracles/workflow, requirements, fixtures, or checksum lock file. Do not rewrite the accepted result; continue to run it separately as an unchanged regression anchor. Test013 must use a new ROM pathname, new build script, new manifest and new workflow/suite with its own checksum lock. New candidate may be compared to the exact stable reference but must never replace it. Treat old local static output separately from actual CI results. Never regenerate actual screenshots as evidence.

Keep the full original deployment ZIP and original CI artifact together with the verification report, log, and SHA256 manifest. GitHub API refused creation of a dedicated frozen branch (403 integration permission); the immutable tested commit and validated archive are the authoritative freeze. No GitHub protection, tag, release or new branch is claimed. Optionally create the named archive branch yourself from the full tested SHA; do not branch from future main by accident. Store the archive outside the working tree or in a release download location, not over existing files.
