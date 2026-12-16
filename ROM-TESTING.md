# Phase 4 — Reference ROM validation

Target: johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab, branch main.

## Deploy using GitHub Desktop (Windows)
1. Select PocketDungeon-Emulator-Lab in Current repository. Fetch origin and pull if needed.
2. Repository > Show in Explorer. Extract the ZIP to a temporary folder, then copy its contents (including .github) directly into the repository root. Do not copy a parent folder or delete .git. Keep the existing emulator-smoke-test.yml and README.md. If the ROM already exists, verify it is identical; the script checks its SHA-256.
3. In Desktop Changes, inspect the new files. If requirements.txt already exists, review and merge dependencies rather than blindly overwriting. Commit to main with `Add Phase 4 reference ROM validation` and Push origin.
4. Open https://github.com/johnnyprudente-ghrepo/PocketDungeon-Emulator-Lab/actions and select Pocket Dungeon Reference ROM Validation. The push should trigger it; alternatively Run workflow > main > Run workflow.
5. Open the completed run. Read the summary and download artifact `pocket-dungeon-reference-results`. Upload the artifact ZIP to ChatGPT for analysis, especially if the run fails.

## Local testing (optional)
Python 3.12 recommended. From repository root:
```
python -m pip install -r requirements.txt
python tests/reference_validation.py --static-only
python tests/reference_validation.py
```
Offline installation: on an internet-connected machine with the same OS, architecture and Python version, run `python -m pip download -r requirements.txt -d wheels`, transfer wheels and install with `python -m pip install --no-index --find-links wheels -r requirements.txt`.

## Interpretation
Static verification checks six ROM properties. Runtime uses a null-window PyBoy instance, waits 240 frames, captures 160x144 screenshots, checks initialized coordinates and measures 120-frame host throughput. Each directional test starts a fresh emulator and samples 24 held-input frames at WRAM C000/C001. A blocked direction can reflect walls, enemies, or obstacles rather than a regression; inspect screenshots and coordinates before diagnosing. The test assumes the reference enters gameplay without Start. If not, inspect boot screenshot and adjust boot sequence. OAM diagnostics include raw entries, sprite height and scanline occupancy; these are not visual proof of transparency, animation quality or flicker. Screenshots are generated only during real runtime execution. Boss tests are deferred. Dependencies use compatible ranges; exact installed versions are recorded in runtime reports. Reports and screenshots go to test-results/reference; do not commit generated outputs. The included verification reports are static-only, not emulator results. PyBoy was unavailable in the packaging environment, so runtime code has not been executed there.
