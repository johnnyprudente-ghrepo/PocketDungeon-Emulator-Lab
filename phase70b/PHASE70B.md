# Phase 7.0-B — deployment guide (GitHub Desktop)

Repository: johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab.
**Prerequisite:** the completed Phase 7.0-A deployment in the same repository, including phase70/build/*.py and phase70/frozen/build/*.py. The previous successful workflow verified those files. This package adds a new directory and a new workflow; it does not replace Phase 7.0-A or any frozen tests.

1. Open GitHub Desktop; select PocketDungeon-Emulator-Lab and branch main.
2. Click Fetch origin, then Pull origin if prompted.
3. Use Repository > Show in Explorer to open the actual local repository folder (the one containing .git).
4. Extract this ZIP elsewhere. Copy the included **phase70b** folder and the contents of **.github/workflows** into the existing repository root, merging the folder when prompted. Do not replace or delete any existing workflows or phase70.
5. Return to GitHub Desktop. The Changes tab should show the new .github/workflows/persistence-phase70b.yml, phase70b/tools/build_test013b.py, phase70b/tests/*.py, phase70b/roms/PocketDungeon-Test013-B.gbc, manifest, SHA file, requirements and docs. The new source folder is named tools rather than build to avoid the previous nested-build ignore rule.
6. Commit to main with summary: "Add Phase 7.0-B title and menu regression".
7. Click Push origin.
8. Open https://github.com/johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab/actions and select **Pocket Dungeon Phase 7.0-B Title and Main Menu**. The push starts the workflow automatically. If needed, Run workflow on main.
9. Wait for the run to finish. Open the summary and download artifact pocket-dungeon-phase70b-results. It contains summary.json, summary.md, individual reports and emulator screenshots.
10. Tell ChatGPT when the push is complete so we can verify the actual remote run and compare with the local report before approving the milestone.

If any new file is missing from GitHub Desktop, open PowerShell in the repository folder (click Explorer address bar, type powershell, Enter) and run:
```powershell
git status --short
git check-ignore -v phase70b/tools/build_test013b.py
```
Only if the actual new source is ignored, add that exact file with `git add -f phase70b/tools/build_test013b.py`, then commit/push using Desktop. Do not run git commands outside the repository.

## Local offline testing
Open a PowerShell window in the existing Phase A + Phase B repository root. Install Python and the pinned packages once while connected. After installing, all ROM/test operations are offline.
```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r phase70b/requirements-phase70.txt
.\.venv\Scripts\python phase70b/tests/phase70b_integrity.py --baseline phase70/roms/PocketDungeon-Test013-A.gbc --output test-results/phase70b/integrity
.\.venv\Scripts\python phase70b/tests/phase70b_menu.py --baseline phase70/roms/PocketDungeon-Test013-A.gbc --output test-results/phase70b/menu
.\.venv\Scripts\python phase70b/tests/phase70b_persistence.py --output test-results/phase70b/live
.\.venv\Scripts\python phase70/build/verify_test013a.py --rom-dir phase70/roms --output test-results/phase70b/routines
.\.venv\Scripts\python phase70/frozen/tests/test_phase631_helpers.py 2>&1 | Out-File -Encoding utf8 test-results/phase70b/helpers.log
.\.venv\Scripts\python phase70/frozen/tests/test_phase633_oracles.py 2>&1 | Out-File -Encoding utf8 test-results/phase70b/oracles.log
foreach ($suite in @('preflight','boss','effects','doors','visual','restart')) {
  .\.venv\Scripts\python phase70b/tests/phase70b_frozen.py --suite $suite --output "test-results/phase70b/regression/$suite"
}
.\.venv\Scripts\python phase70b/tests/phase70b_summary.py --root test-results/phase70b
```
The aggregate gate requires all reports, successful helper logs and no new failures/reviews. It retains the three known REVIEW statuses, not fabricated PASS results. No real user saves are read or modified by these scripts; tests use temporary ROM copies and synthetic fixtures.

## Scope
Title and menu plus actual Gate A battery probe. Compatible PDSV B1 records are synthetic preview fixtures, not actual game saves. No production Continue reconstruction, Save & Quit or pause yet. Existing terminal restart and diagnostic paths remain unchanged.
