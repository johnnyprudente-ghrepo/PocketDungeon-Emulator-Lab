# Test014-D manual acceptance

Use a new ROM filename and backup your save. Start a New Game from the title; puzzle content does not appear in legacy saves or cold diagnostic mode. Mark PASS, FAIL or NOT CONFIRMED. Record any symptoms and how to reproduce.

## Boot and exploration

- [ ] 1. ROM boots; title artwork and New Game / Continue remain readable
- [ ] 2. New Game produces a connected 4–8-room dungeon with three enemies per room
- [ ] 3. Gold key is visible and reachable in the starting room
- [ ] 4. Matching barred gate blocks movement before key collection
- [ ] 5. Walking over key collects it exactly once
- [ ] 6. Inventory scroll shows Key x1; exiting restores dungeon graphics
- [ ] 7. Walking into locked gate consumes key and opens it
- [ ] 8. Gate stays open on both sides; revisiting does not respawn key
- [ ] 9. Every regular room and merchant remain accessible

## Puzzle and secret rooms

- [ ] 10. Pressure plate displays correctly and latches on when stepped on
- [ ] 11. Sword switch displays correctly and latches when hit with A
- [ ] 12. Closed chest blocks movement and cannot open before both latches
- [ ] 13. B near chest after both latches opens it and awards exactly 10 gold
- [ ] 14. Repeated B presses, revisits and menu transitions do not duplicate reward
- [ ] 15. Chest remains closed if 10G would exceed the 999G limit
- [ ] 16. Cracked wall is visible; walking into it before discovery does not enter
- [ ] 17. Striking cracked wall reveals a passage
- [ ] 18. Pushing right into revealed passage loads a separate empty bonus chamber
- [ ] 19. Secret chamber has a visible chest and bottom-centre exit
- [ ] 20. B opens bonus chest once for 15 gold; cap protection works
- [ ] 21. Save / Save & Quit are blocked while inside secret chamber
- [ ] 22. Bottom-centre exit returns to original regular room with actors and loot preserved
- [ ] 23. Re-entering secret chamber preserves opened chest and does not duplicate reward

## Save and progression

- [ ] 24. Save and Continue before collecting key preserve correct puzzle placement
- [ ] 25. Save and Continue after unlocking gate preserve key consumption and gate state
- [ ] 26. Save and Continue after activating plate or switch preserve latch state
- [ ] 27. Save and Continue after opening chests preserve gold and opened states
- [ ] 28. Cold restart in secret chamber returns to the safe pre-entry checkpoint
- [ ] 29. Save & Quit after returning from secret chamber restores reward and state
- [ ] 30. Existing older save loads without adding puzzle objects or locks
- [ ] 31. New Game overwrite confirmation and Return to Title protection work
- [ ] 32. All regular enemies must be defeated before boss arena becomes available
- [ ] 33. After all enemies are defeated, root bottom entrance prioritizes boss arena
- [ ] 34. Normal boss victory restarts into a fresh normal dungeon
- [ ] 35. Game over resets puzzle state and progression
- [ ] 36. Five consecutive victory/restart cycles do not freeze

## Previous gameplay and rendering

- [ ] 37. Four-direction chibi movement, walking animation and sword rotation remain responsive
- [ ] 38. All three regular enemy types and room themes display correctly
- [ ] 39. Obstacle collision and enemy navigation remain correct near puzzle chest
- [ ] 40. Gold, sword, shield and potion loot graphics remain visible and float naturally
- [ ] 41. Health HUD, equipment upgrades, armor protection and potions behave normally
- [ ] 42. Inventory and merchant scrolls remain readable; purchases and 999G cap work
- [ ] 43. Slime King, Dark Knight and Inferno Dragon quick encounters work on cold boot
- [ ] 44. Boss HP HUD, arena collision, boss animation and navigation remain correct
- [ ] 45. Pause / Resume and checkpoint protection remain correct outside secret chamber
- [ ] 46. Room transitions restore the full scene without persistent corruption or excessive blanking
- [ ] 47. No excessive flicker, gameplay slowdown or missing sprites during combat

## Additional observations

