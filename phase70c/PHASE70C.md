# Phase 7.0-C — GitHub Desktop deployment

**Repository:** johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab  
**Prerequisite:** the already deployed Phase 7.0-A and Phase 7.0-B folders and workflows. This package adds phase70c and a new workflow; nothing from A/B or Phase 6.3.3 is replaced.

1. Open GitHub Desktop, select PocketDungeon-Emulator-Lab, branch **main**.
2. Fetch origin; pull if prompted. Use **Repository > Show in Explorer**.
3. Extract the deployment ZIP in a separate folder. Copy **phase70c** and the contents of **.github/workflows** into the repository root. Merge the existing .github directory; do not remove existing files.
4. Return to GitHub Desktop. Verify that Changes lists phase70c/roms/PocketDungeon-Test013-C.gbc, the manifest, phase70c/tools/build_test013c.py, all phase70c/tests/*.py, docs, checksums, requirements and .github/workflows/persistence-phase70c.yml.
5. Commit to main with summary **Add Phase 7.0-C persistent gameplay save and Continue**.
6. Click **Push origin**.
7. Open [Actions](https://github.com/johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab/actions), select **Pocket Dungeon Phase 7.0-C Persistent Gameplay**. The push should start it; otherwise Run workflow on main.
8. Wait for completion. Download **pocket-dungeon-phase70c-results**. The summary and all JSON/Markdown reports, emulator screenshots and checks are inside.
9. Report when the push completes. The remote run must still be independently verified.

If a source file does not appear in Changes, in Explorer open PowerShell from the repo directory (address bar: type powershell, Enter). Run git status --short and git check-ignore -v phase70c/tools/build_test013c.py. If ignored, use git add -f phase70c/tools/build_test013c.py, then commit/push from Desktop. Never run Git commands outside the folder containing .git.

## Local offline tests
Python 3.12 and the pinned packages are required; after installation no network is required. From the repository root:

    py -m venv .venv
    .\.venv\Scripts\python -m pip install -r phase70c/requirements-phase70.txt
    .\.venv\Scripts\python phase70c/tests/phase70c_integrity.py --baseline phase70b/roms/PocketDungeon-Test013-B.gbc --output test-results/phase70c/integrity
    .\.venv\Scripts\python phase70c/tests/phase70c_persistence.py --output test-results/phase70c/persistence
    foreach ($suite in @('preflight','boss','effects','doors','visual','restart')) {
      .\.venv\Scripts\python phase70c/tests/phase70c_frozen.py --suite $suite --output "test-results/phase70c/frozen/$suite"
    }

The full CI also reruns the exact A/B regression scripts, helper/oracle tests and aggregate gate. All persistence scenarios use temporary emulator ROM copies and RAM files; they never read or modify your real save. See the workflow for the exact full run sequence.
