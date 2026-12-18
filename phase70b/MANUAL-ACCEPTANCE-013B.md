# Test013-B manual acceptance checklist

Use the new ROM in John GBC Lite. Start with a clean emulator ROM entry; back up existing battery RAM/save states first. Do not use save-state restoration when testing cold boot.

Mark each item PASS, FAIL or NOT CONFIRMED. A blank new cartridge should not have a usable Continue option; real Continue is scheduled for Test013-C.

- [ ] ROM boots into title without holding buttons.
- [ ] POCKET DUNGEON lettering, stone doorway and chibi hero look correct.
- [ ] Torch animation is smooth and title remains stable.
- [ ] New Game is selected by default.
- [ ] Up/Down move selection between menu entries.
- [ ] Continue appears dim with no save and does not start a game.
- [ ] A selects New Game only after a fresh press.
- [ ] START selects New Game and does not launch a quick boss from title.
- [ ] Holding a direction does not cause repeated selection or accidental launch.
- [ ] Holding A/START does not skip into combat; release launches normal gameplay.
- [ ] HUD, colors, chibi sprites, movement and sword attack appear unchanged after title.
- [ ] Room generation, collision, loot, inventory and shop remain correct.
- [ ] START+Left from a cold boot activates Slime King.
- [ ] START+Up from a cold boot activates Dark Knight.
- [ ] START+Right from a cold boot activates Inferno Dragon.
- [ ] START alone from a cold boot activates a random boss.
- [ ] SELECT+direction and all five dungeon size overrides work.
- [ ] Victory and game over restart into a normal dungeon, not another boss.
- [ ] Five consecutive restarts work correctly.
- [ ] Previously outstanding: Slime King near all four walls.
- [ ] Previously outstanding: Inferno Dragon near all four walls.

Optional advanced tests using a disposable **synthetic preview** battery file only (do not overwrite an actual save):
- [ ] Valid preview enables Continue and displays explicit preview-only notice.
- [ ] New Game prompts with NO selected by default.
- [ ] B/NO cancel without modifying the preview.
- [ ] YES + release starts normal game; fixture is unchanged.
- [ ] Invalid or unknown saved record stays protected and does not enable Continue.

Actual persistent gameplay saves/restoration, pause, save & quit and terminal save retirement are not acceptance items in this gate. They remain upcoming tasks.
