# Phase 8.0-C deployment using GitHub Desktop

1. Open the **PocketDungeon-Emulator-Lab** repository in GitHub Desktop. Select main, Fetch/Pull origin, then Repository > Show in Explorer.
2. Extract PocketDungeon-Phase8.0-C-Deployment.zip directly into the local repository root. It adds phase80c/ and .github/workflows/diversity-phase80c.yml. Preserve every earlier phase. Do not extract into a nested directory.
3. Check that phase80c/roms contains the B reference and C candidate, phase80c/tools contains all reproducible builder modules, phase80c/tests contains the new and adapted scripts, and the workflow is inside .github/workflows.
4. If GitHub Desktop does not list all files, open PowerShell from the repository root (Explorer address bar: powershell), then:
   ```powershell
   git rev-parse --show-toplevel
   git add -f phase80c .github/workflows/diversity-phase80c.yml
   git status --short
   ```
   Do not stage generated test-results, ROM saves, or earlier file changes. The full release ZIP includes predecessor inputs for offline use; the small deployment assumes the earlier frozen phases already exist. If a frozen file is missing, restore that exact file from the full release, not a rewritten version.
5. Commit with "Phase 8.0-C dungeon diversity and encounter save regression". Push origin.
6. On GitHub.com select Actions > Pocket Dungeon Phase 8.0-C Dungeon Diversity. Push to main triggers the workflow; Run workflow is available too. Expected local-equivalent final status: PASS_WITH_INHERITED_REVIEW, 748 PASS, 0 FAIL, 3 REVIEW, 0 SKIP. Artifact: pocket-dungeon-phase80c-results. Do not infer remote success from these local results.
7. Tell ChatGPT push completed so actual CI can be inspected before manual acceptance.

## Offline local regression and build
Use the **full release ZIP**, extracted to a new clean folder, and Python 3.12. From that folder:
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r phase80c/requirements-phase80c.txt
.venv\Scripts\python.exe phase80c/run_phase80c.py --part all --output test-results/phase80c
.venv\Scripts\python.exe phase80c/tools/build_test014c.py --base phase80c/roms/PocketDungeon-Test014-B.gbc --output rebuilt/PocketDungeon-Test014-C.gbc
Get-FileHash rebuilt/PocketDungeon-Test014-C.gbc -Algorithm SHA256
```
Linux/macOS: use python3.12 and .venv/bin/python. Once dependencies are installed, tests are offline. The gate supports verify, frozen, candidate, summary and all. Both ROMs are verified, and predecessor files are hash pinned. Built manifest provides patched region map and symbols.
