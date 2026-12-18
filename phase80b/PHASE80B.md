# Deploy Phase 8.0-B with GitHub Desktop
Prerequisite: the unchanged Phase 8.0-A/7.0-C and earlier phases already committed in the PocketDungeon-Emulator-Lab repository. The incremental ZIP adds only phase80b/ and .github/workflows/economy-phase80b.yml. Do not delete, replace, or move earlier phases.
1. Open GitHub Desktop, select PocketDungeon-Emulator-Lab, main. Fetch/pull any existing updates. Choose Repository > Show in Explorer.
2. Extract PocketDungeon-Phase8.0-B-Deployment.zip directly into that repository root. The root must contain phase80a, phase80b, phase70c, .github, not another enclosing deployment folder.
3. Verify that phase80b/roms has both exact GBC files, phase80b/tools has the build and save engine, phase80b/tests has both regression scripts, phase80b/assets has runtime-scroll.json, phase80b/run_phase80b.py exists and .github/workflows/economy-phase80b.yml appears in Changes.
4. If Git ignores files (especially .py or .gbc), use PowerShell in the local repository. In Explorer address bar type powershell and press Enter; then run:
   ```powershell
   git rev-parse --show-toplevel
   git add -f phase80b .github/workflows/economy-phase80b.yml
   git status --short
   ```
   Only expected new phase80b files and workflow should be staged. Do not force-add generated test output directories.
5. In GitHub Desktop, commit to main with "Phase 8.0-B parchment inventory, merchant and economy regression" and Push origin.
6. In GitHub.com > Actions select "Pocket Dungeon Phase 8.0-B Parchment and Economy". Push on main starts it, or Run workflow starts it manually. Inspect all steps; expected final status PASS_WITH_INHERITED_REVIEW, 742 candidate PASS, 0 FAIL, 3 inherited REVIEW, 0 SKIP. Earlier gates also run. Download artifact pocket-dungeon-phase80b-results.
7. Tell ChatGPT that push completed so actual CI can be checked. Local success is not proof that the GitHub run has passed.

## Local/offline use
The full release includes all predecessor files (the incremental deployment assumes they are already installed). Use Python 3.12; create a virtual environment and install pinned dependencies:
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r phase80b/requirements-phase80b.txt
.venv\Scripts\python.exe phase80b/run_phase80b.py --part all --output test-results/phase80b
```
On Linux/macOS use python3.12 and .venv/bin/python. After dependencies installed no network is required to execute the tests. --part verify checks identities and exact rebuild; --part frozen runs the unchanged predecessor gate; --part candidate runs B; --part summary aggregates an existing output directory. Full suite produces screenshots, individual logs and JSON/Markdown reports. Predecessor inputs are verified, not silently repaired. Keep test-results outside tracked paths.
