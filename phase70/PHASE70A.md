# Phase 7.0-A — GitHub Desktop deployment and offline testing
This is a new isolated Gate A workflow, not a replacement for Phase 6.3.3. The 49 frozen original deployment files are independently checked against their pinned commit identities. The diagnostic ROM, build, adapter and tests live under phase70/. Its frozen/ subdirectory is a byte-identical offline snapshot of those 49 files, including original regression sources and ROMs. Root Phase 6.3.3 files are never replaced. Snapshot nested workflow is not active; only the new root workflow runs for phase70 changes.

## GitHub Desktop
1. Fetch origin in PocketDungeon-Emulator-Lab; confirm main is current. Ensure existing frozen deployment files are present and unchanged relative to commit 8f434b654b3e1808f99194789901edfaeee1e100.
2. Repository > Show in Explorer. Extract the deployment ZIP into the repository root (not a folder inside phase70).
3. Confirm the new paths are .github/workflows/persistence-phase70a.yml and phase70/… . No original workflow/ROM/test changes should appear.
4. Commit with summary "Phase 7.0-A: cartridge persistence proof". Push origin.
5. Actions > Pocket Dungeon Phase 7.0-A Cartridge Persistence. Wait for run; use Run workflow if necessary.
6. Download pocket-dungeon-phase70a-results. Send the ZIP or confirm the run is ready for review. It includes actual JSON/Markdown, screenshots, logs and synthetic probe RAM only.
7. Do not mark Test013 ready for production saves. Confirm Gate A on GitHub before integrating title/menu and real checkpoint schema.

## Offline testing
Install Python 3.12 and run from the repository/extracted package root in PowerShell:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r phase70\requirements-phase70.txt
    .\.venv\Scripts\python.exe phase70\build\verify_test013a.py --rom-dir phase70\roms --output test-results\phase70a\routines
    .\.venv\Scripts\python.exe phase70\tests\phase70_persistence.py --output test-results\phase70a\live
    foreach ($suite in 'preflight','boss','effects','doors','visual','restart') {
      .\.venv\Scripts\python.exe phase70\tests\phase70_frozen_adapter.py --suite $suite --output "test-results\phase70a\regression\$suite"
      if ($LASTEXITCODE -ne 0) { Write-Warning "$suite failed; inspect its report" }
    }
    .\.venv\Scripts\python.exe phase70\tests\phase70_summary.py --root test-results\phase70a

For offline use install dependencies beforehand (or download wheels on a connected machine using pip download, then pip install --no-index --find-links <wheel-folder> -r phase70/requirements-phase70.txt). Builder and isolated instruction test need no third-party dependencies.

## Exact comparison adapters
Frozen tests run from a temporary directory. Only build selection, temporary paths/aliases, 64 KiB header/checksum validation and the correct composite reference role are adapted. The historical visual test explicitly expects miniature boss sprites for its "previous" label; the 4f.1 reference uses the "revised" role instead. The adapter reapplies identical relative walking and menu blanking thresholds. No frozen source, fixture or assertion edits. Dedicated doorway, transparency, edge, sword and loot suites remain in scope. Known reviews are not converted to PASS. A new review, missing suite, FAIL or SKIP blocks Gate A.

The original Phase 6.3.3 workflow and accepted result remain independent. The new suite is Gate A, not the complete planned Phase 7.0 title/save/Continue regression.
