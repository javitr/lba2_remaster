# Remaster journal

Follow [AGENTS.md](AGENTS.md) and the [task cards](lba2-classic-community/docs/plan/remaster-plan.md). Paths below are relative to the project root. Later entries supersede earlier ones. Older ones are in [the archive](remaster-journal-archive.md).

## 2026-12-25 · Room 1, the statue is Dr. FunFrock

- Started, at the user's request with a picture. Scope: the statue beside the target was modelled as a garden gnome; it is Dr. FunFrock, Twinsen's enemy. New shape after the 1997 blocks and his figure, a new bake of room 1, the same checks. By Claude.
- **Done.** `assets/funfrock.py` replaces `gnome.py`: his big head and jaw, the lip, the V of the brows, the tuft and the robe with its sash, with the tomato running down his brow. The proportions come from the 1997 statue, the face from bodies 313 and 314. `den.py` turns him 27 degrees, so that one eye shows as in 1997, and the stone has finer cracks and dirt in the hollows.
- Checks. In the new bake nothing outside the statue's rectangle differs by more than 13 levels of 255 (render noise). Hero in 16 places at 1x and 4x, 1997 and software: state differences 0; at 1144x480 only the camera, as before. Out through the door: 0. No engine file changed, so host tests were not run. Not tried in a visible window.
- Evidence. `remaster-work/runs/20261225-c15/ff` (`pair.png`, `game.png`). Installed in `packs-twinsen`. Rollback: `remaster-work/runs/20261225-c15/backup/room_001-gnome.hdp` over `room_001.hdp`, and revert the commit.

**Next TODO.** Unchanged: the user's opinion on Twinsen in a window, Astra's second part of H5 at 22:20, then H4 or the door and painting of C1.5.

## 2026-12-25 · H5, the 1997 room comes back after finding an object

- Started, from a video by the user. Scope: after the found-object scene the old room stays on screen, except around the hero, until the menu is opened and closed. Engine fix with its checks. By Claude.
- **Done.** `RestoreScreen` put the backup into `Log`. Indoors under `GpuScene` the backup is the room's 1997 plate, which then hid the target until the next full redraw. The dialogue had the same fault, fixed there only in 246c208. The restore is now one function, `RestoreScreenCopies`, which empties `Log` in that case. `RestoreScreen`, `Dial` and the F9 capture use it, so the inventory, the behaviour menu, saving and the help screen close the same way.
- Checks. The bedroom and the secret room, an object given with `give`: before, the 1997 room stayed on screen in HD at 640x480 and 1144x480; after, HD in all eight later frames. State equal to software in both; the wide view differs only in the render width. `review.py --replay --self-test`: 45 of 45. Host tests: 140 of 142, the two known failures.
- Not tested. Closing the inventory and the behaviour menu: the console cannot leave them, so the script hung. They share the fixed function. `test_gpu_ui_parity.sh`, clang-format, the game in a window and SDL3 GPU were not run.
- Evidence. `remaster-work/runs/20261225-found` (`before.png`, `after.png`, `found.py`), `remaster-work/runs/20261225-203739-review`. Rollback: revert the commit and rebuild.

**Next TODO.** Astra's second part of H5 changes `INVENT.CPP` and `MESSAGE.CPP` too: reconcile it with this. Then the door and painting of C1.5.

## 2026-12-25 · C1.5, the bedroom door and the hall painting

- Started. Scope: sprite actors 100 and 101 drawn in HD over the HD room, moving with the 1997 timing. Engine part, art and checks. By Claude.
- **Done.** Engine: `HDSPRITE.CPP` draws a sprite actor from `sprite_NNN.hdp` in a room that comes from its pack. The picture stands and is as deep as seen from the actor's point, so it follows the actor, and `GpuRenderer_DrawPicture` can now shift a picture's depth and leave the room's alone. A first version wrote it, and the shut door's depth then hid the open door and Twinsen in the passage.
- Art: the door's leaf (arched moulding, boards, brass knob) and the painting are in `house.py`, baked alone in the house's light with `--sprite 100|101|102`. The painting has two faces: the blue head, and the letter taped behind it that shows when Twinsen turns it. `look_textures.py` draws both; the writing is not readable, as in 1997. `pack_room.py --sprite` packs them; it still packs room 0 byte for byte.
- Checks. The key from the cabinet, the door opening and Twinsen going through, in 16 captures at 4x; the painting turned with the action key; the introduction's dialogue. State equal to software in all, at 1x, 4x and 1144x480 (there only the render width differs). Switching HD off and on in play returns the same picture; its 20 extra ticks move the hero one animation frame. With HD off, pixel-identical to an earlier build. Damaged packs are refused with a warning and leave the 1997 sprites. `review.py --replay --self-test`: 45 of 45. Host tests: 140 of 142, the two known failures.
- Not tested: a visible window, SDL3 GPU (it has no pictures), clang-format, the door closing behind the hero.
- Evidence. `remaster-work/runs/20261225-door` (`zoom.png`, `painting.png`, `open.py`, `flip.py`, `more.py`), `remaster-work/runs/20261225-213314-review`. Installed in `packs-twinsen`. Rollback: delete `sprite_10?.hdp` there for the 1997 sprites; revert the commit and rebuild for the engine.

**Next TODO.** Astra's second part of H5 at 22:20: reconcile it with the restore fix and with this. The user's opinion on Twinsen in a window (C1.4). Then H4.

## 2026-12-25 · Agents and roles

- Started and completed, at the user's request. Scope: who does what, and how to spend less quota with the same quality. By Claude; `play.py` by GPT-6.2 Sol.
- Measured. This day's Claude session: 487 calls, 246,000 tokens of context on average, 116 million read from the cache and 0.9 million written. The context read again on each call is most of the cost. Astra high spent 14.5 million tokens and about 40% of the 5-hour quota on H6.
- **Done.** `AGENTS.md` rewritten: start of a session, roles, briefs and reviews, spending rules, records. Agents `coder` (Sonnet) and `modeler` (Opus) in `.claude/agents`. `remaster-tools/README.md` has the commands. `delegate.py` runs a ChatGPT model in its own clone, refuses when the quota is spent and reports tokens and odd commands. `play.py` tries a console script in every mode and makes one sheet. Entries before today's last ones moved whole to `remaster-journal-archive.md`: a session now starts by reading about 5 KB of journal, not 52.
- Checks. Sol medium made `play.py` in 6 minutes; its tests could not run there (no Python in its sandbox) and one expected a wrong text, corrected here: 4 of 4 pass. On the game, door and painting in five modes in 6 seconds, states as before. Sol also made a plaster texture that tiles (`remaster-work/art/drafts/plaster.png`), not used yet. No engine file changed.
- Not tested. The agents `coder` and `modeler`, and the roles `hard` and `model` through `delegate.py`: the next real tasks will show.
- Rollback: revert the commit.

**Next TODO.** Astra's second part of H5 is running in `remaster-work/astra/covers`: review it and reconcile it with the restore fix and the sprite actors. The user's opinion on Twinsen in a window (C1.4). Then H4.

## 2026-12-25 · H5, menus, inventory and fades over the HD room

- Started and completed this part. Scope: integrate Astra's second part of H5 with today's restore fix and sprite actors. Written by GPT-6.3 Astra (high), reviewed, merged and tested by Claude.
- **Done.** While a menu, the inventory, a dialogue or a found object is open, the HD room and characters stay in the target at full resolution, and the shade is laid over them at each present, so it cannot build up (`GPUMODAL.H`). The room keeps its unfaded palette, and a fade is one veil at present (`GPUFADE.H`): leaving the house now fades smoothly in HD.
- Corrected in review. The menus' own palette was taken for a fade and left a haze over the room until the next redraw: a veil that fits worse than none is now dropped, with a test. A restore inside another modal keeps that one's copy.
- Checks. Options, display, pause, inventory, holomap, dialogue, found object, before and after each: software and HD off are pixel-identical to the previous commit (0 in 36 captures), HD shows no stale pixels at 1x, 4x and 1144x480, and states are the same. Room change dumped frame by frame. `review.py --replay --self-test`: 45 of 45. Host tests: 140 of 142, the two known failures.
- Left, so H5 stays open: a lightning flash greys the black round the room; the behaviour menu and transparent sprites over HD were not captured. Not tested: a window, SDL3 GPU.
- Evidence. `remaster-work/runs/20261225-covers` (`cmp/pair.png`, `fade.png`, `ui.txt`, `modal.txt`, `dump.py`), `remaster-work/astra/covers-answer.md`. Rollback: revert the commit and rebuild.

**Next TODO.** The user's opinion on Twinsen in a window (C1.4). Then H4; the rest of H5 can go to Astra.

## 2026-12-25 · What ChatGPT's models may see

- Done. The user allows captures and models of the original game to go to OpenAI for these tasks. `AGENTS.md` says what may go and what never does; Astra medium is now the first choice for props and rooms. `delegate.py run ... --with FILES` copies references into the clone and refuses anything else. Checked: refusals and the copy, with the model's launch replaced; no real task has used it yet. Rollback: revert the commit.

**Next TODO.** Astra: the rest of H5. Then H4. The user's opinion on Twinsen in a window (C1.4).

## 2026-12-25 · H5, the rest, and H4, light and shadow

- Started. Scope: GPT-6.3 Astra (high) in two clones at the same time: `h5rest` (lightning over an HD room, transparent sprites) and `h4light` (bodies lit by the room, cast and received shadows). Claude: briefs, the light data in the bake and the pack (version 3), review and checks in the game.
- Seen first: the behaviour menu over the HD room is right; the lightning flash is a grey veil (`remaster-work/runs/20261225-h5rest/before/pick.png`).
- **H5 done**, by Astra (11 minutes, 28% of the 5-hour quota, 5% of the week's). At present the room goes through a luminance curve fitted to the flash palette (`GpuFade_Fit`, `GL_SetToneCurve`); plain fades keep their veil. Transparent sprites mix true colours over a room picture, with the opacity of the 1997 table (`GpuBlend_Opacity`). New: `spawn extra <n> ... blend 1`.
- Checks for H5. Lightning, behaviour menu, transparent and thrown balls, by frame dump in software, HD off, HD 1x and 4x: state equal, software and HD off pixel-identical to the previous build, HD changed only in the flash. The behaviour menu holds the game's clock, so its state is not compared. `review.py --replay --self-test`: 45 of 45. Host tests: 140 of 142, the two known failures.
- Not tested for H5: a transparent sprite behind a wall, a flash under a menu, a window. Evidence: `remaster-work/runs/20261225-h5rest` (`after/pick.png`, `blendzoom.png`, `cap.py`). Rollback: revert the commit and rebuild.
- **H4 done.** Engine by Astra (18.5 minutes, 6.1 million tokens), merged by Claude with H5's changes and with a slightly stronger contact shade; bake and pack by Claude. A body takes the light of the cells round it and the key, casts a soft shadow that climbs walls and furniture, shades itself and darkens the floor under its feet (`HDLIGHT.H`, `BODY_LIGHT.H`, `BODY_MAPS.H`). 1997's blob goes for those bodies only.
- Checks for H4. Bedroom, bed, living room, room 1, a sporty jump, options menu, dialogue, at 1x, 4x and 1144x480: state equal to software. Software, HD off, and HD with the old packs: pixel-identical to the H5 build in 8 captures each. Against the room without actors only the figure and its shadow differ; a dumped walk leaves no trail and a dialogue does not darken the floor. `review.py --replay --self-test`: 45 of 45. Host tests: 140 of 142, the two known failures.
- Frame time, rendering hidden, two bodies: 2.4 to 2.5 ms at 1144x480 with quality 1, 3 (3432x1440) and 4; 0.6 to 0.8 before.
- Not tested: a visible window, five bodies at once, the stairs, an actor that stays 1997 beside a lit one, SDL3 GPU. A lamp casts no moving shadow.
- Evidence: `remaster-work/runs/20261225-h4` (`antes-despues.png`, `b.png`, `walk.png`, `speed.py`). Installed in `packs-twinsen`. Rollback: copy `room_00?.hdp` from `packs-c15` there for the old light; revert the commit and rebuild for the engine.

**Next TODO.** The user's opinion on the light and the characters in a window (C1.4, C1.5). Then C1.6, the lighting pass.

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
