# Remaster journal

Follow [AGENTS.md](AGENTS.md) and the [task cards](lba2-classic-community/docs/plan/remaster-plan.md). Paths below are relative to the project root. Later entries supersede earlier ones. Older ones are in [the archive](remaster-journal-archive.md).

## 2026-12-26 · C3.10 and C4, faces of the adults and the island interiors

- Started, at the user's request, using up ChatGPT's 5-hour quota as it renews. Astra (medium), one clone each: `paul` (room 7), `vecino` (9), `escuela` (37), `caras` (C3.10). Next: rooms 22, 14 and 8, which share stone walls, 15 (museum), and the tavern (3). Claude: the reference sheets (`assets/room_ref.py`), bakes, review, integration.
- **Progress, 2026-12-26.** Astra wrote every room and `faces.py`; Sol painted (new compositions, not 1997's); Claude baked, reviewed, tested. One round of corrections for the faces, pharmacy, neighbour and museum; Claude then lightened the pharmacy's stone.
  - Installed in `packs-twinsen`: rooms 7, 37, 22, and the faces of 37, 44-48, 61, 84, 85, 153-155, 170, 180, 189, 201.
  - Checks: rooms 7, 37, 22 and scenes 3 and 42: state as in 1997 in soft, off, hd and hd4 (not scene 3), all at 640x480; furniture hides Twinsen as in 1997. Bodies 49 and 186, not listed, rebuilt byte for byte. `test_faces.py`, 5 of 5. No engine change, so no `review.py`. Not seen in play: 61, 84, 170, 180, 189, 201.
  - Evidence: `remaster-work/runs/20261226-rooms`, `20261226-c310`, `rooms`. Rollback: delete `room_007`, `room_022`, `room_037.hdp`; the old bodies are in `remaster-work/packs-c310-before`.
  - Open: final bakes and tests of 9, 14, 15; room 8 (`taquilla`) and the sprite actors 120, 121, 122, 130, 145, 231 (`objetos`) with Astra. TODO: the tube people's faces (49, 186, 187, 191, 205, 206), tavern (3).
- **Handoff, 2026-12-26 21:20.** ChatGPT's 5-hour quota is spent (96%, renews 27 Dec 01:42).
  - Also installed: room 14 (shop) and sprite 130 (pharmacy's umbrellas); state as in 1997 in soft, off, hd and hd4 at 640x480 (`--resolution 640x360` gave 640x480 pictures: larger sizes were not tested here). The scripts of 9, 15, 8 and of sprites 120, 121, 122, 145, 231 are accepted; sprites are baked in `art/sprite_NNN` with 64 samples.
  - Final bakes were running when this was written: room_009, room_015, room_008. A room is ready when `runs/rooms/NAME/final--light.log` says BAKED light. Then pack, test, install and record them.
  - New tools: `delegate.py --wait` and `line` (two Astra tasks at most, waits for the quota, goes on after a cut; `test_delegate.py`, 3 of 3; not yet used on a real task); `room_ref.py` also gives the sprite actors.
  - Ready for GPT, started with `bash remaster-work/astra/go.sh NAME`: `taberna`, `tubos`, `mago`; after the tavern is committed `bodega`, `equipaje`; after that one `cintas`, `equipajes`.
  - TODO, small: the goods on the shop's benches are still 1997 sprites.

## 2026-12-26 · C3.10 and C4 continued, and the kerbs of the island's paths

- Started. Queue: `taberna`, `tubos`, `mago` (Astra). Claude (Opus 5.6): rooms 9, 15 and 8 packed, tested and installed; then the kerbs that edge the paths in 1997, lost in HD, with a new paving with grass in its joints (the user's request, with a picture of the style).
- **Rooms 9, 15 and 8 done**, installed in `packs-twinsen` with sprites 145, 120, 121, 122 and 231.
  - Fault found and mended: the museum's upper door, once open, came out through the front of its HD wall. The engine now also keeps HD sprites inside 1997's clip rectangle, 4 pixels wider (`HD_SPRITE_SLACK`, `OBJECT.CPP`).
  - Checks: state as in 1997 in soft, off, hd and hd4 at 640x480 for the three rooms; 9 and 8 also in soft, off and hd at 1280x720; both museum doors and the lever in use. `review.py`, 45 of 45; host tests, 141 of 143 (the usual two).
  - Not tested: the museum at a larger size; the button only pressed, with no change seen in 1997 either; the house's door open (locked at the start of a new game), which uses the same new clip.
- **C3.11, kerbs done**, installed for sun and storm. `pack_isle.py` reads where 1997's page has edging stones and lays 1394 hewn blocks there, one in eight ochre, with grass at their foot. No engine change: they go with the plants, so they cast no shadow of their own.
  - Checks: streets of scenes 42 and 43 in the sun (soft, off, hd at 1280x720) and 42 in the storm: state as in 1997. Not tested: hd4 outdoors, frame rate in a window, the other islands (they have no pack yet).
  - Waiting: `caminos` (Sol, in line): `paving.png` with grass in the joints and `kerb.png`. When it ends, look at them, copy them to `art/isle/textures`, pack both islands, test, install.
- Evidence: `remaster-work/runs/20261226-r3` (`final.png`, `door2.png`), `20261226-kerb` (`final.png`: 1997, before, now). Rollback: delete those rooms and sprites; copy both `isle_*.hdp` from `packs-isle`; revert the commit.
- In line for the quota (27 Dec 01:42): `taberna`, `tubos`, `mago`, `caminos`. Next: `bodega`, `equipaje` once the tavern is committed.

## 2026-12-26 · Backup before cleaning

- `backups/20261226_remaster_work.zip` (1.69 GB, 6382 files, git-ignored: it holds saves and art made from the game). It has the repository with its history, `hd-win64`, `packs-twinsen`, `art`, `ref`, `reference`, the briefs, `deps/sdl3` and the player folders. Not in it: the original game, Blender, the captures in `runs`, the clones and the trial packs.
- Checked: extracted to another folder, every checksum right; `play.py` from there in soft and hd, scenes 42 and 9: states same; the pictures same except the street in HD, which also differs between two runs of the installed one (moving plants, sea and rain).
- The sources of the island textures that only the clone `texo` had are now in `art/isle/texture-sources`.
- Next: the user decides what to delete.

## 2026-12-26 · Cleaning done

- The user approved it. 16.3 GB freed; the project is 7.9 GB without `backups`. Deleted from `remaster-work`: the single captures and old packs, blends and programs in `runs` (the sheets, logs, scripts and `runs/rooms` stay), the 25 clones of finished GPT tasks (briefs and answers stay), `packs-c16 -c310-before -c35 -c4 -copy -dino -h4 -same -isle`, `flat-*`, `build-sdl2`, and the Blender and SDL3 installers.
- So the rollbacks that older entries place in `packs-isle` and `packs-c310-before` are gone: repack from the commit instead. The finished tasks cannot be resumed.
- Checked after: kerb scenes in soft, off and hd same; `review.py --replay --self-test` 45 of 45; `test_play.py` and `test_go.py` 4/4 each; the four queued tasks still waiting, their references in place.
- The user moved the first backup zip to another disk at 23:50; that is the good copy. A second one with the same name was made in `backups` after the cleaning and read back, checksums right; the user may delete it.
- Next: the queue renews at 01:42; see `remaster-work/astra/NEXT-SESSION.md`.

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
