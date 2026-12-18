# Phase 8.0-A — GitHub Desktop deployment
Repository: johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab
Prerequisite: already deployed stable Phase 7.0 A/B/C and frozen Phase 6.3.3. Pinned commit e8a7247a40a430ff994e0545d66adeda23b7ebc6.

1. Back up your ROM and battery save. Open GitHub Desktop and select PocketDungeon-Emulator-Lab, branch main. Fetch origin, then pull if needed.
2. Select Repository > Show in Explorer. Extract the **Phase 8.0-A deployment ZIP** in a separate folder.
3. Copy phase80a into the repository root and merge .github/workflows/pause-phase80a.yml into the existing workflows directory. Keep phase70, phase70b, phase70c, tests, roms and all other files. Do not replace the existing repository with the full offline release ZIP.
4. In GitHub Desktop Changes, confirm the new workflow, phase80a/roms/PocketDungeon-Test014-A.gbc, exact reference ROM, manifest, tools/build_test014a.py, all tests, run_phase80a.py, frozen identities, requirements and documentation.
5. If Python files do not appear, open PowerShell in the repository folder (Explorer address bar: type powershell, Enter). Verify git status. If ignored: 
       git add -f phase80a/tools phase80a/tests phase80a/run_phase80a.py
   Add only the source folders, not virtual environments or test outputs. Return to Desktop.
6. Commit to main: Add Phase 8.0-A pause menu and save quit regression.
7. Click Push origin. Open https://github.com/johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab/actions and select Pocket Dungeon Phase 8.0-A Pause and Save Quit.
8. The push triggers the workflow. If necessary use Run workflow on main. Both the unchanged C gate and new candidate gate run, then summary and screenshots are uploaded as pocket-dungeon-phase80a-results.
9. Tell ChatGPT when push completes so the actual run can be retrieved/verified before manual acceptance.

The old workflow and all frozen scripts remain unchanged. The new integrity gate verifies 133 exact predecessor paths and the new ROM and manifest. It will fail if a frozen source is missing or modified. Don't delete or rewrite the earlier scripts to fix such a failure. On Windows check Git line-ending conversion if local checksum validation fails; the GitHub checkout must match the pinned bytes. The verified clean full release archive supports offline tests.

## Offline automated testing
Extract the complete release ZIP (not just the incremental deployment) or use your existing repository. Python 3.12:
    py -3.12 -m venv .venv
    .\.venv\Scripts\python -m pip install -r phase80a/requirements-phase80.txt
    .\.venv\Scripts\python phase80a/run_phase80a.py --output test-results/phase80a

Use a fresh output directory for each run. No network is needed after dependencies are installed. The process uses temporary ROM copies and scratch battery saves, never a player's actual RAM file. JSON/Markdown reports, actual emulator PNG screenshots, test logs and aggregate summary are produced. Linux/macOS may use python3 and .venv/bin/python.

Expected local gate from the verified build: 745 candidate PASS, 778 reference PASS, 0 FAIL, 3 inherited REVIEW per gate, 18 distinct helper/oracle passes. Any unexpected finding or missing suite fails the new summary.
