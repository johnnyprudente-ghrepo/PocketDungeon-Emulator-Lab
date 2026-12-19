# Phase 8.0-D — Deployment and local emulator tests

Candidate: Test014-D, ROM SHA-256 `e6cf738f6780bdb70775aefafe0a4f740ae30347edf2891d60d493b920878bf6`.
Frozen Test014-C SHA-256 `3c6349172f2591ca0d81f8f03e8c4d2428ff506b3315a5329eaf81a2633daf1b`.
Test014-C remains stable pending Test014-D manual acceptance.

## GitHub Desktop deployment (existing PocketDungeon-Emulator-Lab)
1. Select the existing repository, not a new repository. Fetch origin; verify main is current and no unintended changes are pending.
2. Repository > Show in Explorer. Extract the **deployment** ZIP elsewhere first. Copy its `phase80d` folder and `.github/workflows/puzzles-phase80d.yml` into the repository root. Merge folders; never replace predecessor folders.
3. In Desktop Changes, review the newly added files. If scripts are missing because of a gitignore rule, open your terminal **in the actual repository** (Repository > Open in Command Prompt if present, or open Explorer, type cmd in the address bar, Enter). Run `git status` before staging. Then run `git add -f phase80d .github/workflows/puzzles-phase80d.yml`. Avoid staging unrelated files.
4. Commit with summary `Add Pocket Dungeon Test014-D and Phase 8.0-D puzzle regression`. Push origin.
5. Open Actions and select **Pocket Dungeon Phase 8.0-D Puzzle Exploration**. Wait for all steps. If push did not trigger it, choose Run workflow on main. Download `pocket-dungeon-phase80d-results`, which includes summary JSON/Markdown, per-suite logs and screenshots, and frozen-C gate outputs.
6. Do not approve the candidate if the workflow has a failed or skipped required check. REVIEW is preserved for unresolved visual diagnostics; inspect before manual acceptance.

## Local run (offline once dependencies have been installed)
Use Python 3.12 in the repository root:
```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r phase80d/requirements-phase80d.txt
python phase80d/run_phase80d.py --output test-results/phase80d
```
For only candidate tests after installation: `python phase80d/run_phase80d.py --part candidate --output test-results/phase80d`.
`--part verify` audits hashes and rebuilds without PyBoy. Full aggregation requires the frozen and candidate results. The original C suite and its older gates are retained unchanged; D-specific adapters preserve prior assertions, use a real key pickup for the natural doorway prerequisite, and add the closed-chest obstacle to pathfinding. The D suite validates v4 separately from the older v3-only save parser.

Rebuild:
```sh
python phase80d/tools/build_test014d.py --base phase80d/roms/PocketDungeon-Test014-C.gbc --output phase80d/roms/PocketDungeon-Test014-D.gbc
```
The builder uses the frozen C journal emitter and B scroll font/renderer; both are included in the standalone release ZIP, and already exist in the GitHub repository. The candidate is pure GBC machine code; test fixtures never patch the ROM.
