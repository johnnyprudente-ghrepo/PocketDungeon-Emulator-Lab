# Test014-B manual acceptance checklist

Use a separate emulator battery backup. Test014-A remains stable until this candidate is accepted. Mark PASS / FAIL / NOT CONFIRMED; do not claim a boundary you cannot reach naturally. High gold boundaries are already covered in the automated suite.

## Visuals and input
- [ ] ROM boots; approved title, New Game and Continue remain readable.
- [ ] SELECT opens inventory with a warm unrolled parchment design.
- [ ] B in the starting room opens a matching merchant scroll.
- [ ] Calligraphy-style headings, compact body lettering and prices are readable.
- [ ] Icons and highlight show the correct item/selection.
- [ ] Three digits show gold in the HUD and both scrolls, including leading zeroes.
- [ ] Up/down moves selection predictably; A chooses; B goes back.
- [ ] START inside scroll does not trigger pause or accidental transactions.
- [ ] Enemies, movement and combat pause while scroll is open.
- [ ] Repeated menu exits restore colors, HUD, loot and sprites.
## Transactions
- [ ] Potion costs 5 gold and increases count once.
- [ ] Using a potion restores two hearts up to five.
- [ ] Holding A does not buy multiple items.
- [ ] Insufficient funds leave both gold and inventory unchanged.
- [ ] Full potion stock and full-health use are protected.
- [ ] Weapon submenu shows equipped sword, steel (15G), gold (30G).
- [ ] Purchasing a steel/gold sword deducts exact price and upgrades equipped weapon.
- [ ] Armor submenu shows leather (10G), chainmail (20G), gold plate (30G).
- [ ] Purchasing an armor upgrade deducts exact price and changes appearance.
- [ ] Owned/lower equipment cannot be purchased again.
- [ ] Purchase/insufficient funds/equipped notices are clear.
- [ ] Coin pickup increases balance; 100+ gold displays correctly if attainable.
- [ ] 999 cap saturates if attainable (otherwise NOT CONFIRMED).
## Save and gameplay regression
- [ ] A copied Test014-A v1 battery Continue restores progression (back up first).
- [ ] START pause: Resume, Save, Save & Quit, Return to Title and unsaved confirmation still work.
- [ ] Save & Quit and cold Continue restore gold, equipment, potions, health and room state.
- [ ] If naturally attained, save/reload more than 99 gold successfully (v2; do not downgrade).
- [ ] New Game overwrite prompt protects existing save.
- [ ] Diagnostic quick boss/size selection does not overwrite normal save.
- [ ] Hero movement, combat, loot, obstacles, doors and room persistence work.
- [ ] Boss names and health meters, navigation and collision function.
- [ ] Boss pause and victory/Game Over returns work; five repeated cycles do not freeze.

Additional observations:
