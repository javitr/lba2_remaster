# Remaster journal

Follow [AGENTS.md](AGENTS.md) and the [task cards](lba2-classic-community/docs/plan/remaster-plan.md). Paths below are relative to the project root. Later entries supersede earlier ones. Older ones are in [the archive](remaster-journal-archive.md).

### 27 December 2026, 13:50. The user's bugs: done but for one frame

Rooms 3, 4, 7, 8, 9, 14, 15, 18, 21, 22, 28, 36, 37, 38 and 40 and sprites 101, 121-123, 231 and 232 installed again with their right pictures (`pictures.py`), hearts, columns and sign. State equal in soft, off, hd and hd4 (`remaster-work/runs/20261227-bugs`). Room 38 changes its slate with the chapter and back, seen in the game. Rooms 193 and 194 are the same grids as 0 and 1: their packs are copies, not played.
Not seen: the museum's open safe (its pack is there, nobody has opened it in a test), and doors and lifts moving. Sendell's portrait in the museum gets a broader frame: baking.
Shared: `cave_parts.rock_wall` is now folded rock, the sewers' water is paler, the cartons all carry the two Bs. Rollback: `git revert`, packs from the art folders.
Next: install 17 and 20 when their light is baked, then 16, 6, 29, 39, 24, 19. Briefs queued for GPT: 25 with 30, 27, 33, 34.

### 27 December 2026, 14:40. Rooms 17, 20 and 29 installed; the characters' light in minutes

Canal, gallery and courtyard with their sprites: state equal in soft, off, hd and hd4 (`remaster-work/runs/20261227-bugs/20261227-{canal,galeria,patio}-a`). Not seen: doors, bars and Sendell's plate moving.
`house_parts.inside` asked every object in turn (an hour in the canal); one BVH tree gives the same cells in seconds. The picture without the key is baked at half the size and `pack_room.py` scales it: on room 28 the light is the same, the shadows' share differs by 1.7% on average. A light takes 2 to 5 minutes (`remaster-work/light.sh "SCRIPT ROOM"`), 15 beside a big bake.
Rooms 39 and 24 (sprite 141) installed at 14:50 after the same checks.
Room 6 with ten sprites installed at 15:35, room 5 and its door again, the museum with its broad portrait frame.
Of 148 interiors 134 have a grid of their own: 193 is room 0, 194 room 1; scenes 42 to 50 are outdoors. Queued for GPT: 2, 25 with 30, 27, 33, 34, 41, 31, 32; then 13 (brief `base2`, needs 31's `base_parts.py` committed).
Rooms 16 and 19 (sprite 186) installed at 16:00. No bake is left in line.
Next: what GPT hands over from 16:43. Rollback: `git revert`, delete the packs.

### 27 December 2026, 17:00: rooms 25, 30 installed; 2, 33, 34, 27 in the last bake

GPT handed over `bano`, `cloacas`, `templo`, `refectorio`, `capilla`; corrected here: 1997's tile patterns and lid (sprite 142), softer rock (`cave_parts.FOLD`, `soft_fold`), grooved mouldings (`grooved`), the hat with the rabbit, carved seal, chalkboard (`pictures.py`).
Checks: 25 and 30 state "same" in soft, off, hd, hd4, looked at. Not seen: the jet lifting the lid, gates, lit button (144).
Next: install 33, 34, 27, 2 after looking. Queue: 41, 31, 32, 26, then 13 and 23 when `base_parts.py` is in git.

### 27 December 2026, 17:40: hand-over, GPT's line stopped

The user asked to stop what waited for 21:44 (11, 10, 12, 13, 23) and go on in a new session. Drafts by GPT in git, not yet corrected: `base` with `base_parts` (31, half done), `platillo` (41), `embarcadero` (32), `estrellas` (26). Rooms 33, 34, 27, 2 are baked, not tested in their last version nor installed.
Next: `remaster-work/astra/NEXT-SESSION.md`, step by step. Rollback: `git revert`.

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
