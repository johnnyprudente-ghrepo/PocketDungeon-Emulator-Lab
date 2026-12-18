# Pocket Dungeon Test014-A — manual acceptance checklist
Use the candidate ROM once its GitHub regression passes. Back up Test013 battery data.
Mark each item PASS / FAIL / NOT CONFIRMED. Do not use auto-resume/save states.

## Pause and resume
- [ ] Normal cold boot loads title; New Game and Continue work.
- [ ] START immediately after entering dungeon opens pause menu.
- [ ] All four options are legible; selection arrow and text visible.
- [ ] Up/Down selects, and A chooses Resume.
- [ ] B and START resume without triggering another pause or attack.
- [ ] Holding START opens exactly one menu; holding A does not repeat a command.
- [ ] Hero, enemies, slash and loot stop animating while paused.
- [ ] Health, enemy state and invulnerability do not advance while paused.
- [ ] Dungeon, HUD, colors, loot, walking and combat restore on resume.
- [ ] Repeat pause/resume at least ten times without slowdown or freezing.
- [ ] START while inventory/shop is open does not create a checkpoint or overlap menus.

## Checkpoints
- [ ] Save displays GAME SAVED and remains paused.
- [ ] Save & Quit saves and returns to title after release.
- [ ] Continue restores location, room layout, dead enemies, uncollected loot, health, gold, equipment and potions.
- [ ] Close emulator normally, reopen and Continue without save states.
- [ ] Import a **backup copy** of a Test013 battery file and Continue in Test014-A; preserve original.
- [ ] Return to Title defaults to No and A on No leaves the pause menu open.
- [ ] B/START cancel the discard confirmation.
- [ ] Explicit Yes returns to title without saving; Continue loads only last checkpoint.
- [ ] Overwrite protection still works.
- [ ] Pause during a sword slash disables both save options; resume, finish slash, save normally.

## Bosses and diagnostics
- [ ] Slime King: pause/resume; both save options unavailable.
- [ ] Dark Knight: pause/resume; both save options unavailable.
- [ ] Inferno Dragon: pause/resume; both save options unavailable.
- [ ] Confirmed Return to Title during normal boss combat restores pre-boss checkpoint on Continue.
- [ ] Quick boss and manual dungeon diagnostics never overwrite normal save.
- [ ] All 4–8 room sizes, doorway and obstacle collision remain functional.
- [ ] Victory and game over retire saves; terminal START generates a normal fresh dungeon.
- [ ] Five consecutive restarts work without freezing.
- [ ] Historical boundary check: Slime King displays correctly by all four walls.
- [ ] Historical boundary check: Inferno Dragon displays correctly by all four walls.

Additional observations:
