# Phase 6.2.1 — Victory restart hotfix
Copy this archive's contents into the existing PocketDungeon-Emulator-Lab repository root (preserve .git). Keep the existing .gitignore exceptions !/build/ and !/build/*.py. Commit and push. Phase 6.2 and Phase 6.2.1 workflows are included; older workflows are retained. Check both runs and download their artifacts.

## Scope
Cold boot retains START/SELECT diagnostic combinations. In-game restart always uses normal randomized initialization, even with START or a direction held. A START held when terminal entry occurs must be released before a new press is accepted. Diagnostic boss selection after a terminal screen now requires emulator reset, by design. Existing initialization handles game state and dungeon generation. No intentional changes to combat, graphics, menus, arena, or statistics.

## Verification
12 static checks and 14 isolated instruction-dispatch assertions passed locally. The isolated harness does not execute full initialization or the RNG itself. PyBoy is not installed locally. Runtime suites are prepared but not executed. Phase 6.2 GitHub results were not present when checked. Normal progression regression injects the completed kill count and entrance position, then exercises the actual gate; victory is triggered by injecting zero boss HP. It does not prove a naturally earned victory. Manual acceptance must include an ordinary dungeon clear and all three quick bosses, held START, game over, and repeated victory restarts. Keep 4d as stable fallback until accepted.
