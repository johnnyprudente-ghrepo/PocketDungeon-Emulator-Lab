# Test014-C manual acceptance
Use a fresh copy of the candidate, back up existing battery saves first, and use emulator in-game save, not save states, when testing persistent compatibility. Record PASS / FAIL / NOT CONFIRMED after each line. Complete after GitHub Phase 8.0-C is verified.

## New gameplay
- [ ] Title boots and menus are legible.
- [ ] New Game retains overwrite protection; cancel keeps prior save.
- [ ] Opening merchant room is Stone Keep with three original slimes.
- [ ] Bat is cute and recognizable, wings animate naturally, movement faster than slime.
- [ ] Skeleton is cute and recognizable, steps animate naturally, movement slower than slime.
- [ ] Each regular enemy dies in two iron sword hits; stronger swords retain existing damage.
- [ ] Contact damage, armor block and knockback still work.
- [ ] Bats and skeletons navigate pillars and walls without trapping or phasing.
- [ ] Enemies and loot remain accessible, including near doors.
- [ ] Four themes appear per newly generated 4–8-room dungeon.
- [ ] Mossbound Ruins green palette and decoration are readable.
- [ ] Moonstone Crypt blue palette and decoration are readable.
- [ ] Amber Vault warm palette and decoration are readable.
- [ ] Obstacles remain solid in all themes.
- [ ] Early rooms feel approachable and mixed encounters vary between New Games.
- [ ] Room theme and enemy types remain identical on revisit.
- [ ] Defeated enemies and uncollected loot persist.
- [ ] Movement remains responsive; no substantial flickering, blank gameplay or corruption.
- [ ] Hero armor, rotating sword, hit/shield effects and new enemy palettes remain distinct.
- [ ] Coins, sword, shield, potion pickups and floating shadows remain recognizable.
- [ ] Inventory and merchant parchment menus restore the correct current theme on exit.
- [ ] 999 gold capacity, equipment purchase, insufficient gold protection, potion use all work.

## Save and continue
- [ ] Normal New Game creates a valid save; Resume and Return to Title work.
- [ ] Save in a mixed room, quit, fully close emulator, reopen ROM, Continue: same layout, theme, enemies, gold, equipment, potions, health and loot.
- [ ] Save & Quit works and Continue restores accurately.
- [ ] Unsaved-progress cancel/confirm prompts work; cancel preserves gameplay.
- [ ] A backed-up B legacy save loads unchanged (all slime and stone); New Game creates mixed v3 only after confirmation.
- [ ] Cold diagnostic shortcuts do not overwrite the production save.

## Dungeon progression and bosses
- [ ] All five size shortcuts and random mode work (Right 4 / Left 5 / Up 6 / Down 7 / A 8 at cold boot).
- [ ] Three enemies per room and dynamic total (12/15/18/21/24).
- [ ] Reciprocal doorways, all rooms accessible.
- [ ] Boss arena unlocks only after all regular enemies defeated.
- [ ] Boss arena retains pillars, movement, collision, names and dynamic health meter.
- [ ] START + Left, Up, Right from cold boot select Slime King, Dark Knight, Inferno Dragon.
- [ ] Boss stats 8/12/16 HP, respective movement, armor and potion behavior preserved.
- [ ] Unsafe boss save blocked; pre-arena checkpoint remains usable.
- [ ] Victory from each boss and normal game over returns to title/normal restart correctly, no chained boss.
- [ ] Five consecutive new game/restart cycles succeed.
- [ ] Terminal save retirement prevents resuming an ended run.
