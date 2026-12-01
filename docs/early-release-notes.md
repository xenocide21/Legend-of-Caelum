# Legend of Caelum (v0.5b: Hollowroot Barrow)

`caelum_v0.5b1.gbc` needs a Game Boy Color: it's GBC-only, runs in double-speed mode, and uses an MBC5 cartridge.

## Controls
The D-pad is turned 45° to match the diamond grid:
- **Up:** walk up-right (NE)
- **Right:** walk down-right (SE)
- **Down:** walk down-left (SW)
- **Left:** walk up-left (NW)

Other buttons:
- **A:** talk to the person you're facing, open a chest, or attack the creature you're facing.
- **A / B in a dialog box:** finish the current text and go to the next page.
- **START:** begin from the title screen.

## What's new in v0.5b: the first dungeon
- **Hollowroot Barrow** is in the eastern forest of the Vale of Aldren. Walk into the grassy mound to enter. It has **3 floors** joined by stairs. Floor B1 has an exit back to the overworld; B3 holds the boss.
- **Small keys and locked gates.** Plain gates (a wooden cube in the corridor with a keyhole) need a **Small Key**; keys come from chests, one per gate. Walk into a gate or press A facing it. The big gold gate on B3 needs the **Boss Key**.
- **Dungeon Map and Compass** (found in chests on B1 and B2). Press **SELECT** to read the map: a top-down view around you showing floors, walls, stairs and locked gates. With the **Compass** it also marks unopened chests and the boss. Without the Map it just says you have none yet.
- **Rest points:** the crystals on B2 and B3 fully heal the party (HP and MP) *and* let you save.
- **START menu** shows your Small Keys, and whether you hold the Map, Compass and Boss Key.
- **New monsters:** Skeletons (bone throw, weak to Holy and Fire), Bats (fast; weak to Storm), and the boss, the **Barrow Wight**.
- **The Barrow Wight** (fought alone, you can't run from it, no preemptive strikes). Its Chill Touch hits one hero hard, ignoring the back row. Holy and Fire do extra damage. Beating it gives **Sun Sigil I**, 300 XP and 250 GP, and a treasure chest behind the arena.
- **Battle updates:** enemy art now loads per fight, so any mix of monsters fits.

## Building
Needs GBDK-2020 4.3 and Python 3 with numpy and Pillow. Run `./build.sh`.

To jump straight to a spot for testing, run `./testbuild.sh "map,u,v,dir" out.gbc "-DFLAG ..."`. Flags: `TEST_PARTY` (all four heroes), `TEST_STRONG` (heroes at level 14), `TEST_KEYS` (2 small keys + Map, Compass and Boss Key), `TEST_NOMOBS` (no monsters except the boss). Dungeon maps are 7 (B1), 8 (B2) and 9 (B3).

## v0.5c
Steed Comet (earn it from the rancher in Meadowmere after the Barrow Wight; B to ride on the overworld; horses can't enter forest), Meadowmere town, Elexa's tower and recruit scene, faster town walking. Music comes next (v0.5d).

## v0.5d
Hero portraits in the party menu and status screen, a five-card opening story after New Game (A to advance, START to skip), and the first music: title, story, Brightwater, overworld, Meadowmere, Thornwood, Barrow, Elexa's tower, battle, boss, victory fanfare and game over.

## v0.6a
Dungeon 2: the Sunken Bell Mines (4 floors, Pickaxe, cracked walls, Iron Golem boss, Sun Sigil II), themed battle backdrops (meadow, forest, crypt, mine), 15 sound effects, and a new mine theme.

## v0.6b
Mines B3 track switch puzzle (lever and minecarts, island treasure), Saint Ivo's Abbey with Aurelie's recruit scene, and an abbey hymn.

## v0.6c
After the Iron Golem, the rubble on the east road is cleared: the Saltmarch Coast region and Port Halloway (shops, inn, crystal, rumors, a moored ship). The Fen Temple is sealed for now.

## v0.6d
Mirelight Fen Temple: four floors, water that plugs the tunnels until a floor plate drains it, the Grapple Hook and hook rings, the three-headed Fen Hydra, Sun Sigil III. Title screen now shows the version (V0.6D). Fixed a crash (solid red screen) after some fights.

## v1.0a
Content complete (pending playtest). Airship: press SELECT while flying to pick any region. Excalibur: five Lake Pearls (cracked wall, sun beam, ice block, wind gap, and Mistmere Isle itself), the Lantern (to pass the fog south of the Saltmarch coast), the Lady of the Lake and the Green Knight (level 70). Superbosses: the Green Knight, the Kraken (random at sea once the Frost Wyrm is down) and the Ancient Wyrm (Wyrmcrest Summit). Six companion quests (Wren, Elexa, Aurelie, Ysolde, Bramble, Vesper) ending in their ultimate weapons and tier-6 armor. Mini-games: steed racing (Gale Bow), fishing (Lucky Charm), the ten-tier Battle Arena (Aegis, Titan's Cleaver) and Runestones (Moonweave Robe). Hidden chests, more rumours. New Game+ (unlocked by clearing the game; the ninth fight, the Black Moon, appears in a New Game+ ending). Title screen: V1.0A.

## v0.9a
The Eclipse Citadel. Once Malachor has fallen, land on the new islet at Skyreach's north edge and enter the Citadel: eight floors of black-violet stone. Floors 1-6 each end in a shadow rematch (tougher, no Run) of a past boss: Barrow Wight, Iron Golem, Fen Hydra, Sand King, Frost Wyrm, Malachor. B4 and B7 hold the only rest crystals. B8 is Nocthar's throne: three forms in a row (the party's light mends you between forms), then the ending roll and a return to the title screen. Title screen: V0.9A.

## v0.8a
Milestone: all six dungeons and all eight heroes are in. The Skylark airship (earned with the Frost Wyrm): press B on an overworld to take off, B again over open ground to land; no encounters in the air. Fly north off the Frostlands to reach Skyreach, floating islands with the Aerie monastery and the Sanctum of Winds (Dungeon 6): five marble floors with wind currents that shove you along (two lanes, one each way), Wing Boots (B3) to leap the gaps on B4, and Hierophant Malachor on B5, who reveals the truth of the sixth Sun Sigil. Title screen: V0.8A.

## v0.7d
Ysolde joins the party at Wyrmcrest (if your party is full she waits for you at the inn). Bramble now lives in the Frozen Grove, an old forest sealed in ice on the Frostlands' south-east coast: fight along its winding path to reach him. On entering, one DPS / support hero (Ranger, Wizard, Thief or Dragoon) senses something and leaves the party; once you have Bramble, find them waiting at any inn. Title screen: V0.7D.

## v0.7c
The Frostlands. Sail north from the Sunsea Isles to a snowbound continent: Hearthholm (shops, inn, rumours), Wyrmcrest (Ysolde joins here once the Sand King is down) and the Frostspire Citadel, Dungeon 5 (needs Ysolde). Six floors of blue frost stone with sliding ice, ice blocks that only the Fire Rod (B3) melts, Vesper as the mid-boss of B4 (beaten, she finds you at an inn and joins), and the Frost Wyrm on B6 for Sun Sigil V and the Skylark. New enemies Snow Wolf, Ice Bat, Frost Wyrm; ice battle backdrop; Frostlands and Spire songs. Vesper has a new model. Title screen: V0.7C.

## v0.7b
Three new heroes and a bigger roster (eight in total). Ysolde (Dragoon: Jump, Impale, Lance Rush), Bramble (Druid: Thorns, Mend, Entangle, Bear Form) and Vesper (Necromancer: Drain, Reanimate, Hex) have classes, battle sprites, portraits, equipment (Wyrm Lance, Heartwood, Soulreaver) and save support (save format v4; old saves load fine). Bramble waits in Thornwood but only after Ysolde has joined (Ysolde is found in the Wyrmcrest Peaks, coming with the Frostlands). Vesper, once beaten, finds you at any inn. Title screen: V0.7B.

## v0.7a
Version history moves to 0.7. Quest scenes can now require a specific hero in the ACTIVE party (scene `need=` class): Corvin's Guild warehouse scene only plays while Corvin is with you, and the door stays bolted otherwise (swap him in at any inn). Later hero quests reuse the same model. Title screen: V0.7A.

## v0.6g
Dungeon 4 and the Sunsea Isles. Sail east from the Saltmarch coast to the Sunsea Isles: the Oasis of Kesh (shops, inn, rumours, save crystal) and the Tomb of the Sand King (five sandstone floors: sand blocks cleared by floor plates, hidden collapsing floor tiles that drop you a level, the Mirror Shield, sun-beam gates only a shield-bearer can cross, and Sand King Ankhar for Sun Sigil IV). Corvin's personal quest: once he has joined, the Thieves' Guild warehouse in Kesh opens onto the Guild Vault, where Guildmaster Slade waits with Whisper and the Shadowpelt. New enemies Mummy and Scarab, a desert battle backdrop, two new songs (Tomb, Dunes). ROM is now 4 MB. Title screen: V0.6G.

## v0.6f
Story gates and the Corvin plot: Caelum can't enter the Barrow without Wren; Elexa joins only after the Wight falls; the Abbey needs Elexa, the Mines need Aurelie. Corvin robs you on the Halloway jetty (a real fight), is caught by the guards, and joins from the jail. The ship no longer shows a rider. Title screen: V0.6F.

## v0.6e
The ship (Gull's Wager: sail, moor on any beach, sea serpents), Corvin the thief, and the party reserve: Wren or Elexa is called away after the Fen Hydra and found again at an inn; any inn now lets you swap heroes. Title screen: V0.6E.
