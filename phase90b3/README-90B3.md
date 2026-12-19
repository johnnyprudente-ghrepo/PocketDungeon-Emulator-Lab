# Pocket Dungeon Test015-B.3 — Treasure Celebration

Based on the exact manually accepted Test015-B.2 ROM. A chest's successful original award and claimed flag now invoke a short full-screen treasure close-up. The chibi hero raises the newly discovered item, sparkles appear, and a four-note original native Game Boy Color jingle plays. The scene automatically closes after about 1.2 seconds per item. Gameplay is frozen while the animation is running; the previous room, palette, equipment, health, and music sequencing are restored. The opened chest stays opened.

Reward presentation by dungeon:
- Stone Keep: steel sword, then leather armor (shown as a shield).
- Mossbound Ruins: chainmail shield.
- Moonstone Crypt: gold sword.
- Amber Vault: gold plate shield.
- Secret treasure: a stack of coins and 15 GOLD. The original legacy 10G chest path also uses a coin illustration.

No reward values, combat statistics, dungeon routes, or battery save format changed. Original full-campaign victory, music, sound effects, forgiving B + Select exit, and legacy Continue remain. Like Test015-B.2, multi-dungeon progress is still an in-session preview: the battery-backed multi-dungeon journal remains deferred. Start a new game in a separate ROM folder; do not import an older emulator save state.

## Build and test locally
From the extracted repository root, with Python 3.12:
```sh
python -m pip install -r phase90b3/requirements-phase90b3.txt
python phase90b3/tools/build_test015b3.py
python phase90b3/tests/test_campaign.py --output test-results/phase90b3
```
The test checks exact reconstruction (A.1 -> B Preview -> B.1 -> B.2 -> B.3), header/global checksum, inherited Phase 9.0-B.2 scenarios, and actual puzzle/key, plate, switch, doorway and chest button input through all four campaign dungeons. It measures the four rendered animation phases and captures live emulator stereo audio. Actor position and boss-completion fixtures shorten traversal and combat; no direct writes to ROM, OAM, VRAM, save data, or chest claim flags. The original 10G legacy chest illustration is present in the ROM but not exercised by a separate old-save chest test. Physical device behavior and subjective audio/animation quality still need manual acceptance.

## GitHub Desktop
Extract PocketDungeon-Phase9.0-B.3-Treasure-Celebration.zip into the root of PocketDungeon-Emulator-Lab, keeping existing phases. Commit the added phase90b3/ and .github/workflows/treasure-phase90b3.yml, then push origin. From Actions, open the Pocket Dungeon Phase 9.0-B.3 Treasure Celebration workflow and download its report/screenshots/audio artifact. No GitHub push or remote Actions run is claimed in this package.

## Hardware design
The close-up uses the same alternate signed-tile map approach as the established menu system (VRAM 9000 and 9C00); it temporarily disables OBJ rendering so the image is not subject to sprite scanline crowding. The room's active unsigned tiles, primary map and OAM are untouched. Initial uploads occur LCD-off following VBlank. Subsequent tile/attribute changes are bounded VBlank writes. The full previous BG palette and LCD/scroll/bank registers are restored. The jingle temporarily uses two pulse channels, pauses the song's sequencer at its current step and resumes the score at the next note. All content is stored in the previously unused ROM bank 14; cartridge capacity stays 256 KiB.
