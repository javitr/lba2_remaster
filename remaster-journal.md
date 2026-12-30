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

## 28 December 2026, 09:19 - PAUSED by the user

- **Status:** paused to test and to think about the direction. GPT's line stopped by hand: `tunel` (111) has a first draft, `pasarelas2` (106) nothing yet, `gruta113` (113) and `nave` (114, 115) never started. Nothing runs and nothing is scheduled.
- **To go on:** `remaster-work/astra/NEXT-SESSION.md`. Start nothing before asking the user what they found and decided.
- **Backup:** `backups/20261228_remaster_work.zip`, git-ignored, with `RESTORE.md` inside.
- **Backup checked:** 8.6 GB, 27349 files, every checksum right; extracted elsewhere, room 104 played from it in soft and hd: state same. The test copy `D:\lba2-restore-test` can be deleted.

### 30 December 2026: disk cleaned at the user's request (project still paused)

- **Deleted for good, about 36 GB:** `D:\lba2-restore-test`; from `remaster-work`: `packs-c15`, `packs-kerb`, `packs-skin`, `packs`, `old`, `bugs-look`, 64 clones of finished tasks in `astra`, and the captures, logs and test models of `runs` (scripts, results and `sheet.png` stay). Older entries that cite those paths no longer find them.
- **Kept:** `packs-twinsen`, `art`, `ref`, `reference`, `bugs`, `deps`, the builds, all saves, the notes and briefs of `astra`, the clones `tunel` and `pasarelas2`.
- **Checks:** the kept folders have the same file counts and sizes as before; room 104 played from `packs-twinsen` in soft and hd: state same (`runs/20261230-cleanup/sheet.png`). Other rooms, the 45 comparisons and the host tests were not run: no code changed.
- **Backup:** the user moved the zip to another disk; `backups/` is empty here. That copy was not checked from this machine.
- **Rollback:** none for the deleted files; packs and bakes can be made again with the scripts.
- **On return, before any test:** `cp -r remaster-work/packs-twinsen remaster-work/packs-c15` and `mkdir -p remaster-work/bugs-look`; then `remaster-work/astra/NEXT-SESSION.md`.
