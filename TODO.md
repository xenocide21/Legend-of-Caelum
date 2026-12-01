# Legend of Caelum - edit list (collected during user playtest; do in one big session)

## Open
1. Elexa's recruit scene (SC_TEXT(23), interiors.py tower scene): add a line pointing to Saint Ivo's Abbey and the cleric there. The abbey door already says "SEE THE TOWER FIRST" until Elexa joins.

2. BUG (user report): Hob the rancher (Meadowmere, build_assets.py ~line 708) gives only a rumour dialog, so Comet can never be obtained (no mount, no race quest). Cause: his spawn has data=65, but the Comet gift in ai.c interact() runs only for data == 112. Fix: spawn him with data=112 (dialogs 24/25/26 then apply). Check that an existing save with the Wight already beaten gets Comet on the next talk to Hob.
3. DECIDED, NO CHANGE (user, 21:55): the Kraken stays a random sea encounter (1 in 16 per sea fight after the Frost Wyrm, no running). Intentional: a sea monster that can wipe an unprepared party, and a reminder to save often. Do not 'fix'.

## Playtest log (what the user reported, and how it compared with the bot)
- Barrow Wight (boss 1): beaten with Caelum + Wren at level 8, leather gear, upgraded weapons, iron shield only; party ended at about 20% HP. Bot at natural level 9 won with 68%. User: "pretty good", close fight. Arrived slightly early, as intended. No change needed.
- User then recruited Elexa (after the Wight) and Aurelie (abbey, requires Elexa), reached level 12 before dungeon 2.

## Done
(nothing yet)
