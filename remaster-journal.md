# Remaster journal

Follow [AGENTS.md](AGENTS.md) and the [task cards](lba2-classic-community/docs/plan/remaster-plan.md). Paths below are relative to the project root. Later entries supersede earlier ones. Older ones are in [the archive](remaster-journal-archive.md).

### 27 December 2026, 17:50: rooms 33, 34, 27 and 2 installed

After the hand-over above, the four rooms were tested in their last version (state "same" in hd and hd4), looked at beside 1997 and installed; the refectory's door (135, 136) was made darker first. Evidence: `runs/20261227-bugs/20261227-{templo,capilla,refectorio,cloacas}-a`. Not seen: gates, bars and pressed buttons moving.
All four drafts (26, 31, 32, 41) are baked and compared; the corrections are listed in `remaster-work/astra/NEXT-SESSION.md`. Nothing is left running. Rollback: remove their packs from `packs-twinsen`.
Next: the user's new bugs in `remaster-work/bugs`, GPT's line, then draft 31.

### 27 December 2026, 19:50: the user's eight bugs; rooms 31, 41 and 32 installed

Scope (from 18:00): GPT's line, the bugs in `bugs/unsolved`, drafts 31, 26, 41 and 32.
Bugs. FPS: every drop of a fountain uploaded the 8 MB sprite page; now one slot per colour (`GpuRenderer_DrawFlowDot`), courtyard 29 from 12 to 305 FPS. Skins: ramp 1 runs on into ramp 2 (`people.py tint`). Skeleton and 45 more bodies modelled. Floor switches 127 and 128 are one object (`ball_switch`). Sendell's plate in four frames (190 to 193). Blow gun without the tunic: 1997 shows none either; `blowgun.py` makes `body_1000.hdp`, drawn in place of body 0 during clip 28 only (`HDBODY.CPP`). Missing floor of room 2: in the script, **not baked**. Smooth rocks and horned heads: in GPT's line (`rocas`).
Rooms 31, 41 and 32 corrected, baked, seen beside 1997 and installed with sprites 159, 210, 214, 226, 149, 156, 199, 201, 209.
Checks: state "same" in soft, off, hd and hd4 (`runs/20261227-bugs/20261227-{base,platillo,embarcadero}-a`, `runs/20261227-bugs2`, `runs/20261227-weapon`); `review.py --replay --self-test` 45 ok; host tests 141 of 143, the two known failures.
Room 26 is baked, **not installed**: it is the invisible labyrinth and the engine keeps 1997's bricks there. Brief ready: `astra/laberinto-brief.md`, to start after `gotas` (same files).
Not seen: switches changing state, moving doors, the four plates' switch in play. Clearing body 28's pack was on purpose.
Rollback: `git revert`; the old bodies are in `remaster-work/old/20261227-bodies`; delete the new packs.
Next: `remaster-work/astra/NEXT-SESSION.md`.

### 27 December 2026, 22:00: start. GPT's drops, rocks, mines 11, 10, 12 and base rooms 13, 23

Scope: review and integrate `gotas`, `rocas`, `mina`, `mina2`, `mina3`, `base2`, `base3`; bake, test and install rooms 2, 19, 20, 27, 21, 13, 23 and the mines; keep GPT's line full (51 to 54, `laberinto` for room 26).

### 28 December 2026, 01:40: rooms 2, 19, 20, 21, 27 again; 13, 23, 11, 12 installed; 10 in its last bake

Drops and sparks: soft, one draw a flow (`hdflow`, `FLOWDOT.H`); the palette bank says which is a spark. Rock follows 1997's folds; one horned head for four rooms.
Mine 10 showed 1997's bricks in HD: from the first chapter the game puts in GRM 0 (fallen rocks, a barrier across the rails) and the pack has another grid sum. The same for room 41 in flight, installed since the 27th without it. Both now have `--grm 0` in `mina2.py` and `platillo.py`; of the rooms with a pack, only 10, 15, 38 and 41 have a GRM.
Checks: state "same" in soft, off, hd and hd4 for all nine rooms (`runs/20261227-bugs/20261227-*-a`), seen beside 1997. Drops: `runs/20261227-drops/o2`, `o4`; `review.py --replay --self-test` 45 ok, host tests 142 of 144 (two known), both before the last tint of the spark.
Courtyard 29 at 640x480, nothing else running: 333 to 347 fps with `hdflow 1`, 338 to 347 with 0, 347 to 355 with no drops at all (`runs/20261227-fps/f.py`).
Open: the soft mode crashed once while starting under load (0xC0000005), not again, cause unknown. Room 23: tiny black notch beside the front door. Not seen: switches, doors, belts, lifts and wagons moving.
Rollback: `git revert`; delete the new packs.
Next: `remaster-work/astra/NEXT-SESSION.md`.

### 28 December 2026, 02:00: mine 10 and the saucer in flight installed; gates in their place

Rooms 10 (both grids) and 41 with GRM 0 installed, with sprites 139, 140, 325 to 328. A changed grid needs its own `--light --grm N` run: packing wants `nokey.png`.
The two gates of the mines were drawn 92 pixels too low, and the cord of the tavern's bar 27 to the right and 16 down: the picture's header has a shift of its own (bytes 2 and 3) that `room_ref.py` did not read. Only 139, 140, 147, 233 and 267 have one; the first three are baked again, 233 and 267 have no pack yet.
To see the states: room 10 whole again with `vargame 253 4`; room 41 in flight with `varcube 6 1`.
Checks: state "same" in soft, off, hd and hd4, seen beside 1997 (`runs/20261227-bugs/20261227-{mina2-a,mina2-b,mina2-h,mina-d,platillo-v,taberna-c}`); `test_grm`.
Rollback: `git revert`; delete the new packs.

## 28 December 2026, 03:25 - C4: rooms 52 and 54 installed; labyrinth engine change under check

- **Installed:** 52 (`base4.py`) and 54 (`base6.py`, sprites 211, 236, 237). State "same" in off, hd and hd4 against 1997's software mode, looked at beside 1997. 51 (`cueva.py`) had the same result, but came out browner than 1997: fill light changed, baked again, to be tested again.
- **Labyrinth (room 26), not committed:** Sol's change draws the hidden paths from `room_026_paths.hdp`, cut to the 3x3x3 cells of each reveal. Built. `review.py --replay --self-test` 45 ok; host tests 142 of 144 (the two known ones). Still to do: both bakes of 26 and the look in the game.
- **Drafts:** 83 and 79 corrected after the first draft (glass, lamp, stone, lattice); 80 and 53 waiting for their first. Pictures `alcoba2_quilt` and `palacio_portrait` added to `pictures.py`.
- **Evidence:** `remaster-work/runs/20261228-room-52.png`, `-54.png`, `runs/20261227-bugs/*.log`, `review.log`, `hd-ctest.log`.
- **Not tested:** doors, lifts and gates moving in 52 and 54.
- **Rollback:** delete the room's pack from `packs-twinsen`; `git checkout` the engine files.

## 28 December 2026, 03:47 - C4: labyrinth 26, rooms 51 and 53 installed; faster bakes

- **Labyrinth (26):** installed with `room_026_paths.hdp` and sprites 422 to 424. In the game only the slabs near Twinsen show, as in 1997; walking off them, he falls the same. State "same" in off, hd and hd4. The characters' light there is stronger than the room's (`estrellas.py`), or Twinsen came out dark.
- **Correction to the entry before:** the engine change was already in git then. `install.sh` ran `git add -A`, so it went in with "Room 54 (base6)" (d187382), after the full checks but before the look in the game. `install.sh` now adds only its room's script and `places.txt`.
- **Installed too:** 51 (rock and light in 1997's grey) and 53 (`base5.py`). State "same" in every mode.
- **Bakes:** the noise is now cleaned on the graphics card (`denoising_use_gpu`): a crop of 51 from 46 to 12 seconds, at most 1 level of 255 apart.
- **Drafts accepted, final bakes running:** 79, 80, 82, 83, 84.
- **Not tested:** a thrown weapon revealing slabs in 26 (the test punched instead), more than one reveal at once, doors and lifts moving in 53.
- **Evidence:** `remaster-work/runs/20261228-room-26.png`, `-51.png`, `-53.png`; `runs/20261227-bugs/20261227-{estrellas,cueva,base5}-*`.
- **Rollback:** delete the room's packs from `packs-twinsen`; revert the engine files of d187382.
- **Next:** test and install 79, 80, 82, 83, 84; draft 78, then 81 and 85 when GPT delivers them.

## 28 December 2026, 03:54 - C7: rooms 79 and 83 installed; colour of every pack corrected; room 80 has three states

- **Colour:** the packs were lit for RESS.HQR's palette 0, but the game plays with RESS_XPL00's, which differs in twelve colours no picture uses. The tint took 3% of the red, 2% of the green and 7% of the blue from every HD room, object and character. `lba2data.light()` gives the right sum; `pack_room.py` and `pack_body.py` use it. `remaster-work/relight.exe` put it in the packs already made (294 in packs-c15, 298 in packs-twinsen; each checksum verified before). Nothing baked again.
- **Installed:** 79 (`alcoba2.py`) and 83 (`estacion.py`, sprites 184, 185, 217). State "same" in off, hd and hd4; looked at beside 1997 after the correction.
- **Room 80:** the game puts a statue in it (GRM 1) and half opens the crest (GRM 0). The normal pack is baked, not installed: in the test's chapter 1997's bricks stayed. GPT has the two states as `palacio2`.
- **Not tested:** outdoors and the older rooms by eye after the correction; the tint was only measured in 51, 52, 53, 79 and 83.
- **Evidence:** `remaster-work/runs/20261228-room-79.png`, `-83.png`; `runs/20261227-bugs/20261227-{alcoba2,estacion,palacio}-a`.
- **Rollback:** `relight.exe` with the two triples of `relight.txt` swapped, over the packs.
- **Next:** test and install 82 and 84; draft 78, 81, 85 and `palacio2` when they come.

## 28 December 2026, 04:01 - C7: room 82 installed

- **Installed:** 82 (`estacion2.py`, sprite 181). State "same" in off, hd and hd4, no 1997 bricks. Corrected after the draft: walls sharing a plane, steps, plants, gratings, light.
- **Room 84:** baked, not installed. The game opens a cell in it (GRM 0), and that state is the one the test shows; GPT has it as `estacion3b`. `brief.py` now warns when the game changes a room; 78, 81, 82 and 85 have no other state.
- **Not tested:** the lid of the booths moving (sprite 181).
- **Evidence:** `remaster-work/runs/20261228-room-82.png`, `runs/20261227-bugs/20261227-{estacion2,estacion3}-a`.
- **Rollback:** delete `room_082.hdp` and `sprite_181.hdp` from `packs-twinsen`.
- **Next:** 78, 81, 85, `palacio2` (80) and `estacion3b` (84) when GPT delivers them, after 07:44.

## 28 December 2026, 08:30 - C7: rooms 78, 80, 81, 84 and 85 installed

- **Installed:** 80 (`palacio.py`, both states of the crest, sprite 394), 85 (`estacion5.py`, sprites 150 155 185 219), 84 (`estacion3.py`, normal and GRM 0, sprites 188 189 194 196 198 205), 78 (`estacion4.py`, sprites 187 334), 81 (`hotel2.py`, sprites 268 333 417). State "same" in off, hd and hd4, no 1997 bricks; each looked at beside 1997. 83 baked again with its leaflet painted.
- **Tools:** `lba2data.Room` refuses a scene that is not an interior: 87 to 92 looked like copies of 32 to 37 only because exteriors were read as rooms.
- **Not tested:** the open crest of 80 in play (seen in its bake only), gates and lifts moving, the lid of the booths (sprite 181).
- **Evidence:** `remaster-work/runs/20261228-room-{78,80,81,84,85}.png`, `runs/20261227-bugs/20261227-{palacio,estacion3,estacion4,estacion5,hotel2}-a`.
- **Rollback:** delete those `room_*.hdp` and `sprite_*.hdp` from `packs-twinsen`.
- **Next:** test and install 86, 93, 101, 104 (baking); draft 111, 106, 113 and 114 when GPT delivers them.

## 28 December 2026, 08:37 - C7: rooms 86, 93, 101 and 104 installed

- **Installed:** 86 (`estacion6.py`), 93 (`santuario.py`), 101 (`guarida.py`), 104 (`pasarelas.py` with `pasarela_parts.py`, sprites 263 264). State "same" in off, hd and hd4, no 1997 bricks; looked at beside 1997. The edict of 93 and the print of 101 are drawn by `pictures.py`.
- **Known:** the rock of 101 is knotty where 1997 has smooth folds; if room 111 brings good folds, use them there too. Velvet with `sheen` turns whitish in the bake: use `felt(..., 0)` for deep colours.
- **Not tested:** sprites 263 and 264 moving.
- **Evidence:** `remaster-work/runs/20261228-room-{86,93,101,104}.png`, `runs/20261227-bugs/20261227-{estacion6,santuario,guarida,pasarelas}-a`.
- **Rollback:** delete those packs from `packs-twinsen`.
- **Next:** draft 111, 106, 114 (serves 115) and 113 (`gruta113`) after 12:45, when GPT's quota renews.
