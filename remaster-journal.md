# Remaster journal

Follow [AGENTS.md](AGENTS.md) and the [task cards](lba2-classic-community/docs/plan/remaster-plan.md). Paths below are relative to the project root. Later entries supersede earlier ones. Older ones are in [the archive](remaster-journal-archive.md).

## 2026-12-26 · C1.6, the light of the house, and jumping to a place

- The user likes the light and the characters and has played the house (C1.4, C1.7). They want to leave the house as it is and go outdoors, on Twinsen's island.
- **C1.6 done.** More key and fill light, and two soft warm lights for the study and the entrance, which have no lamp (`house.py`). Median brightness against 1997: 83 of 85, 75 of 76 and 80 of 85 in three views; before 75, 65 and 71. Same state in software, HD 1x and 4x. Installed in `packs-twinsen`; the old bake is in `art/*_h4` and `packs-c15`. Evidence: `remaster-work/runs/20261226-c16/cmp2.png`.
- **Places.** `py go.py` or `remaster-work/Ir-a.cmd` opens the game at a place of `places.txt`, with sun or storm; in the game, F12 and `exec faro`. `play.py` understands `goto faro`. Weather is the chapter, `vargame 253`: 2 is sun (`CITABAU.ILE`), 1 storm (`CITADEL.ILE`). Tests: `test_go.py`, 3 of 3. Not tested: the window itself.

## 2026-12-26 · C3, Twinsen's island outdoors

- Started. Design: one pack an island, `isle_NAME.hdp`, with shared materials, models by body and the nine cubes; the engine draws it in true colour with sun, shadow, water, sky and wind. What has no model yet stays 1997's shape in the new materials.
- Who: GPT-6.3 Astra (high), the engine side (`isle`); GPT-6.2 Sol, textures (`texg`, `texo`); Opus modelers, plants and street furniture; Claude, the pack (`assets/isle.py`, `pack_isle.py`), the kit (`blender/isle_kit.py`), checks.
- `assets/shared.py`: 879 scenery bodies on 14 islands, 734 different; 126 are in more than one, and make up 853 of the 2493 placed.
- **Done: C3.1 to C3.3**, installed in `packs-twinsen` (both weathers, 375 MB each). Engine by Astra, reviewed; then the waves, the cutouts and the ground tone by Claude. Houses by an Opus modeler. Repeating pictures on 1997 bodies are now cut where they repeat (`tiles` in `pack_isle.py`), which gave the barriers their stripes back.
- Checks: software and HD off pixel-identical to the previous engine in 20 outdoor captures; HD interiors identical in 8. `review.py --replay --self-test` 45 of 45. Host tests 141 of 143, the two known failures. Same state in the sun with a walk across cubes; menus, inventory, dialogue, found object, lightning and the 1997 switch looked at outdoors.
- **State in the storm.** After some seconds wandering actors can differ between modes. The cause is the rain: a drop that lands draws a random number, and landing is read from the picture. With `hide rain 1` software, off, HD and HD 4x are the same. It was there before: the previous engine in software also differs between 640 and 1144 wide. Left as it is.
- Cost: 1.6 to 2.8 ms of CPU a frame at 3440x1440, hidden window; about half a second more to load the island. A real window opened at the lighthouse and responded for 12 s; nobody has played in it.
- Not tested: frame time in a real window, a long session, quests outdoors, SDL3 GPU, another PC.
- Evidence: `remaster-work/runs/20261226-isle` (`v3.png`, `perf/w.png`, `vd3`, `ui`, `last`). Rollback: delete `isle_*.hdp` from `packs-twinsen` for 1997's outdoors; `astra/lba2cc-before-isle.exe` is the previous engine.

**Next TODO.** The user's opinion of the island. Then C3.5 (townspeople and the Dino-Fly) or C3.4. C1.7 still needs `Play-LBA2-HD.cmd`.

## 2026-12-26 · C3.8, the user's notes on the island: places, wind, water, sky

- Started. The user likes the island. To better: `go.py` starts inside the opening scene with Zoe, so Twinsen can end up stuck; the leaves wave too evenly; the shallow water shows hard triangles and thin foam lines; a prettier sky. Engine shaders and `pack_isle.py` by Claude (Opus 5.6).
- **Places.** The cause: a new game opens inside the scene with Zoe, whose script holds Twinsen, the camera and the cinema bars, and those outlive a change of scene. `go.py` now loads a real save of the right chapter (the engine's test corpus), and every place clears the cinema mode. The dome skips its first-visit cutscene. Twinsen loses the tunic there, whose body is still 1997's. All 25 places in the sun and 19 in the storm: right scene, free to move, walks.
- **Wind.** Gusts of noise that travel, a phase for each tree, small flutter. **Water.** Looped wave spectrum at three sizes, its own painted bed, shoreline distance map, foam and whitecaps in the storm; no more triangles under the shallows. **Sky.** Six paintings by GPT-6.2 Sol (two runs), three a weather. Pack format LBHI v2: old island packs are refused.
- Checks: software and HD off pixel-identical to the previous engine in 4 outdoor captures; same state in software, off, HD and HD 4x in both weathers with a walk. `review.py --replay --self-test` 45 of 45. Host tests 141 of 143, the two known failures. `test_go.py` 4 of 4. Beach at 1144x480, hidden: 13.4 ms a frame against 12.8 to 13.0 before.
- Not tested: how the motion feels in play (only frame by frame, and a scripted walk in a real window at the tavern in the storm), SDL3 GPU, another PC. Going to a place with `exec` in the middle of a dialogue. The sky turns whole; clouds do not change shape.
- Evidence: `remaster-work/runs/20261226-c38` (`sh.png` beaches, `up.png` skies, `wind.png` a row of pixels over time, `before-*`, `w7-*`). Rollback: revert the commit, rebuild, and pack both islands again.

**Next TODO.** The user's opinion of the motion, water and sky in play. Then C3.5 (townspeople and the Dino-Fly) or C3.4.

## 2026-12-26 · C3.9, three visual faults of the island seen by the user

- Started. The roof of the museum's tower still shows 1997's picture; the shop doors' signs stand out in relief when they are flat pictures in 1997; a piece of the sea is missing far away. Signs' painting: GPT-6.2 Sol. Engine, models and pack: Claude (Opus 5.6).
- **Sea.** The HD island drew water in the cells outside the island and in the island's cells next to Twinsen's, but not in island cells two or more away, whose land 1997 does not draw either. They are plain sea now (`HdIsle_Begin`, `HDISLE.CPP`).
- **Museum's tower.** It was still a 1997 body: new models `town_tower` and `town_beams` in `isle_houses.py`, with the cornice and flat roof of its neighbours. No other placed body still in 1997's shape repeats those two roof pictures.
- **Shop signs.** The five doors carry one flat picture each, from `art/isle/textures/signs.png` (new cutout layer `signs`), painted by Sol after 1997's page. The relief ones are gone. Chez Luc's gilt name and the inn's parchment board stay in relief: they are not on doors.
- Checks: the hole seen with the previous engine and gone with this one from the same places; tower and signs looked at in the sun, tower and sea in the storm. Same state in software, off, HD and HD 4x in both weathers with a walk (`hide rain 1`); software and HD off pixel-identical to the previous engine in 4 captures each. `review.py --replay --self-test` 45 of 45. Host tests 141 of 143, the two known failures.
- Not tested: a visible window, SDL3 GPU, other islands' seas (they have no HD pack yet).
- Evidence: `remaster-work/runs/20261226-c39` (`hole.png` old above, new below; `final.png`, `crops.png`; `cam.sh` runs a script with the Auto camera). Installed in `packs-twinsen` and `hd-win64`. Rollback: revert the commit, rebuild, copy `art/isle/models-c38` over `models` without `town_tower` and `town_beams`, and pack both islands.

**Next TODO.** As before: the user's opinion of the motion, water and sky in play. Then C3.5 (townspeople and the Dino-Fly) or C3.4.

## 2026-12-26 · C3.5, townspeople and the Dino-Fly

- Started. The nine outdoor scenes of the island (42 to 50) use about 90 different bodies, listed by the new `assets/cast.py`. Two lines: a tool that remakes every body from its 1997 mesh, with smooth shapes and painted materials, for all of them at once; and the Dino-Fly (bodies 166 to 168) modelled by hand as Twinsen was. Both by Opus modelers; the engine's room for more bodies, checks and integration by Claude (Opus 5.6).
- **Done**, installed in `packs-twinsen` (103 body packs, all checked against their 1997 skeletons).
- People: `assets/people.py` with `blender/people.py` smooths and repaints 98 bodies from their own meshes in 6 minutes. The albedo is a colour half way up the run a 1997 face makes on its ramp; the first try took the pale end and went back. Bodies 156 and 174 are see-through and stay 1997's. The same people look new indoors too.
- Dino-Fly: `assets/dinofly.py` and `dinofly_paint.py`, by hand: 167 alone, 166 with Twinsen in the tunic, 168 with him dressed as a wizard. Tools to look: `cast.py`, `lineup.py`, `poses.py`.
- Engine: 64 HD bodies at a time instead of 16, and 128 pictures.
- Checks: same state in software, off, HD and HD 4x in both weathers with a walk; software and HD off pixel-identical to the previous engine in 28 captures. `review.py --replay --self-test` 45 of 45. Host tests 141 of 143, the two known failures. The crowded square, hidden window: about 3.0 ms a frame against 2.6.
- Weak: adults keep the plain dark eyes of 1997 (37, 61, 170); no noses, mouths or nails were added; the dress of 135 is lighter; the Dino-Fly's reins bow. Not tested: 166 and 168 in the game, only as models; dialogue close-ups; most bodies one by one in the game; a visible window; SDL3 GPU.
- Evidence: `remaster-work/runs/20261226-c35` (`final.png`, `people-heads.png`, `people-poses.png`) and `runs/dino`. Rollback: delete `body_*.hdp` but 000 and 026 from `packs-twinsen`; `astra/lba2cc-before-c35.exe` is the previous engine.

**Next TODO.** The user's opinion of the people and the Dino-Fly. Then C3.10 (faces of the adults), C3.4 or C3.7.

## 2026-12-26 · C3.10a, Zoe outdoors

- Started. The user saw a sinister face on Zoe outside. Outdoors she is body 27 (with an umbrella), made by `people.py` from the 1997 mesh; indoors body 26, made by hand. Scope: a hand-made 27 from `zoe.py`. Claude (Opus 5.6).
- **Done**, installed in `packs-twinsen`. `zoe.py` now also makes body 27: the same Zoé, the left forearm up, a closed hand and an umbrella with ribs and a handle. `people.py` no longer makes 27. `figure.py` lets parts named in `LOOSE` stand aside while the shade is baked: the cloth touches her head at rest and each left a dark mark on the other.
- Checks: body 26's shapes come out identical; 27 looked at in ten poses and in the game by the Dino-Fly and by the house, beside 1997 and the old one; same state in software, off, HD and HD 4x. No engine change, so its tests were not run.
- Weak: the cloth goes through her head in some poses, as in 1997. Not tested: a visible window, the kiss and other cutscenes played whole.
- Bodies 203 and 204 (Zoé in a short dress with a pram, scene 48, late in the game) still have the automatic face.
- Evidence: `remaster-work/runs/20261226-zoe` (`final.png`: 1997, before, now; `poses.png`). Rollback: copy `packs-c35/body_027.hdp` over the one in `packs-twinsen`; revert the commit.

**Next TODO.** Bodies 203 and 204 from the hand-made Zoé, with C3.10 (faces of the adults).

## 2026-12-26 · C3.10b, Zoe with the pram

- Started. Bodies 203 and 204 (scene 48, late in the game) from the hand-made Zoe: short dress, bare legs, pram. Claude (Opus 5.6).
- **Done**, installed in `packs-twinsen`. `zoe.py zoe_pram` makes her from body 26's own shapes, lowered 166.5 and with one waist joint more: short dress with an open back, bare legs, pumps. The pram is `assets/pram.py`, whole: 1997 left out the faces its cameras could not see and the far hind wheel. One model serves 203 and 204, which share their skeleton. `poses.py` now draws groups that also move where the engine does.
- Checks: eight poses; the final party (`vargame 157 2`, `cube 48`, about 4200 ticks) beside 1997 and the old one; same state in software, off, HD and, at the smallest window, HD 4x. `play.py` gives up after 90 s, so 4x at 1280x720 did not finish. No engine change, no engine tests.
- Not tested: a visible window; 204 in play (no scene found that puts it on).
- Evidence: `remaster-work/runs/20261226-pram` (`final.png`: 1997, before, now). Rollback: copy both bodies from `packs-c35`; revert the commit.

**Next TODO.** The user asks for C3.10 and then the island's interiors, mostly by Astra and Sol, using up ChatGPT's 5-hour quota each time.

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
