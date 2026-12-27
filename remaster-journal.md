# Remaster journal

Follow [AGENTS.md](AGENTS.md) and the [task cards](lba2-classic-community/docs/plan/remaster-plan.md). Paths below are relative to the project root. Later entries supersede earlier ones. Older ones are in [the archive](remaster-journal-archive.md).

## 2026-12-27 · The night's queue (C3.10, C3.11, C4, C5)

- Waiting for the quota (01:42), in order: `taberna`, `tubos`, `mago`, `caminos` (Sol), `cofre` (room 18) and `alcoba` (room 35). `cofre` starts the sewers' family with `sewer_parts.py`, `alcoba` the desert's with `desert_parts.py`; neither needs the tavern.
- Ready, not queued: `bodega`, `equipaje` (after the tavern is in git), `cintas`, `equipajes` (after `equipaje`), `escaleras` (28, after `cofre`), `salon` (40, after `alcoba`).
- Finished phases moved to `remaster-plan-done.md`, older entries to the archive: the plan is 9 KB, the journal 8.
- Next: as each task ends, review, bake, compare with 1997, install, commit; then queue what it unlocks.

## 2026-12-27 · C3.11 the paving, C3.10 the tube people

- **C3.11 done.** Sol's paving, with grass in the joints, and stone for the kerbs. The ochre and red setts halved in chroma, because they showed the repeat every 4 m. Scenes 42 and 43 in the sun, 42 in the storm, soft, off and hd at 1280x720: states same.
- **C3.10 done.** Astra's `Tube` family in `faces.py`: bodies 186, 187, 191, 205 (and her child), 206; a shine on the visor of 49 and 50. `test_faces.py` 6/6; seven other bodies rebuilt byte for byte. 191 and 206 seen in the game (scenes 172 and 174, states same, also hd4). 186, 187 and 205 only in the sheet of models: they belong to scene 48's party.
- Installed in `packs-twinsen`. Evidence: `runs/20261227-paths` (`look.png`, `look2.png`, `tubes.png`). Rollback: `art/isle/textures/paving-before.png` and pack again; for the bodies, `people.py` of the commit before.
- `go.sh` was edited while tasks ran, and bash reads it as it goes: `tubos` ended with a syntax error after its work was done, no harm. Copy it, never edit it in use.
- The tavern baked at the first try; one round of corrections is on its way, and its poster.

## 2026-12-27 · C4, room 18: the sewers' treasure chamber

- `cofre.py` and `sewer_parts.py` by Astra; the director closed a gap in the right wall, the dark flecks on the caps and raised the light. Lid of the casket as sprite 137. `remaster-work/final.sh SCRIPT ROOM SPRITE...` does the three final bakes.
- soft, off, hd, hd4 at 640x480 and soft, hd at 1280x720: states same. The lid opening was not seen. Evidence: `runs/20261227-cofre`. Rollback: delete `room_018.hdp` and `sprite_137.hdp` from `packs-twinsen`.

## 2026-12-27 · C5, room 35: the first house of the desert town

- `alcoba.py` and `desert_parts.py` by Astra; the director made the plaster browner and the rug lighter.
- soft, off, hd, hd4 at 640x480 and soft, hd at 1280x720: states same, also after leaving by the door. Evidence: `runs/20261227-alcoba`. Rollback: delete `room_035.hdp` from `packs-twinsen`.

## 2026-12-27 · C4, room 3: the tavern

- `taberna.py`, `tavern_parts.py` by Astra, one round of corrections; the poster by Sol. Sprites 104 (red door) and 147.
- soft, off, hd, hd4 at 640x480 and soft, hd at 1280x720: states same; hall, bar, stairs and upper floor seen. Not seen: the red door opening. Evidence: `runs/20261227-taberna`. Rollback: delete `room_003`, `sprite_104`, `sprite_147` from `packs-twinsen`.
- Drafts in git, not installed: `bodega` 4, `equipaje` 5, `escaleras` 28, `salon` 40. In ChatGPT's line: corrections of 4, 5 and 28, `papeles` (Sol), `cintas` 16, `equipajes` 6, `bazar` 36, `observatorio` 38. The last two use `astra/go2.sh NAME NNN`.

## 2026-12-27 · C4, room 21: the weather wizard's house

- `mago.py` by Astra, one round of corrections; the director set the stone's and the curtain's colours and the light. Papers by Sol. Sprites 124, 128, 238.
- soft, off, hd, hd4 at 640x480 and soft, hd at 1280x720: states same. Not seen: the gates (124, 128) and 238 moving. Evidence: `runs/20261227-mago`. Rollback: delete `room_021` and the three sprites from `packs-twinsen`.

## 2026-12-27 · C4, room 4: the tavern's cellar

- `bodega.py` by Astra, one round of corrections; the director closed the last hole under the stairs. Sprite 107 (the loose crates).
- soft, off, hd, hd4 at 640x480: states same. At 1280x720 HD differs from soft only in `camera.offset_*`: HD draws interiors at the fixed scale 256 (`IsoView_ScaleNow`), so it shows more room and the camera recentres later. An engine limit from before, seen in any big room. Not seen: a crate being pushed. Evidence: `runs/20261227-bodega`. Rollback: delete `room_004` and `sprite_107` from `packs-twinsen`.

## 2026-12-27 · C4, room 28: the sewers' stair room

- `escaleras.py` by Astra, one round of corrections; the director darkened capitals and door. Notes by Sol. Sprites 133, 134 (the door).
- soft, off, hd, hd4 at 640x480: states same; at 1280x720 only `camera.*` differs (see room 4). Not seen: the door opening. Evidence: `runs/20261227-escaleras` (`b`, `w`). Rollback: delete `room_028`, `sprite_133`, `sprite_134` from `packs-twinsen`.
- From now on: `remaster-work/bake.sh SCRIPT ROOM [SPRITES]` bakes in line and `remaster-work/install.sh` installs a tested room.

## 2026-12-27 · C5, room 36: the shop of Desert Island

- `bazar.py` and the shared `bazaar_parts.py` by Astra; the director added the corner's bands, wider floor stripes and the pale inner wall. `salon.py` now uses the shared parts and bakes the same.
- soft, off, hd, hd4 at 640x480 and soft, hd at 1280x720: states same. Not seen: buying. Evidence: `runs/20261227-bazar`. Rollback: delete `room_036` from `packs-twinsen`.

## 2026-12-27 · C5, room 38: the astronomer's house

- `observatorio.py` by Astra at the first try; the director made the lower walls pale, widened the inlays and lit the space under the gallery. Blackboard and chart by Sol.
- soft, off, hd, hd4 at 640x480 and soft, hd at 1280x720: states same, on both floors. Not seen: climbing the ladder. Evidence: `runs/20261227-observatorio`. Rollback: delete `room_038` from `packs-twinsen`.

## 2026-12-27 · C4, room 5: the baggage claim

- `equipaje.py`, `baggage_parts.py` by Astra, one round of corrections; the director set the cartons' and the lifts' colours. Papers by Sol. Sprites 103 (door), 106 (lifts), 109 and 110 (levers), 113 (parcel).
- soft, off, hd, hd4 at 640x480: states same; at 1280x720 only `camera.*` differs (see room 4). Not seen: the lifts and the door moving, 113. Evidence: `runs/20261227-equipaje` (`b`, `w3`). Rollback: delete `room_005` and the five sprites from `packs-twinsen`.

## 2026-12-27 · C5, room 40: a living room of the desert town

- `salon.py` by Astra at the first try; the director made the palm's fans. Posters by Sol.
- soft, off, hd, hd4 at 640x480 and soft, hd at 1280x720: states same. Evidence: `runs/20261227-salon`. Rollback: delete `room_040` from `packs-twinsen`.

## 2026-12-27 - The user's bugs, pictures with their 1997 subjects, rooms whose grid changes (start)

- Scope: Sendell's sign, hearts, column tops (28, 21, 36, 18, 3, 4, 22, 14); the paintings of 0, 7, 8, 9, 15, 37, 40; packs for the changed grids of 15 and 38; drafts of 16, 6, 29, 39, 24, 19.
- GPT refuses pictures of the game's characters: `blender/pictures.py` makes them, from our own 3D Twinsen and drawn shapes. Do not ask GPT again.
- Engine: `room_NNN_XXXXXXXX.hdp` for a changed grid. Host tests: the two known failures only. `review.py --replay --self-test` 45 of 45.
- 28, 21, 36, 18, 3 installed: state the same in soft, off, hd, hd4 (`runs/20261227-bugs`).
- `remaster-work/fast.sh` bakes and packs again without the characters' light (40 min a room), for changes that do not move light.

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
