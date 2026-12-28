# Commands for the remaster

What each session needs, so nobody works it out again. Git Bash, from the project root unless it says otherwise. Every tool explains itself at the top of its file.

## Build and check the engine

```sh
powershell -NoProfile -ExecutionPolicy Bypass -File remaster-tools/Build.ps1 -Hd > remaster-work/hd-build.log 2>&1; grep -iE "error|0\.14" remaster-work/hd-build.log | head
```

About a minute. It leaves the game in `remaster-work/hd-win64/lba2cc.exe`, which the user's `remaster-work/Probar-Twinsen.cmd` starts with the packs in `remaster-work/packs-twinsen`.

```sh
(cd remaster-tools && py review.py --replay --self-test > ../remaster-work/review.log 2>&1; grep -c "^ok" ../remaster-work/review.log; grep -v "^ok" ../remaster-work/review.log | tail -5) &
(export PATH=/c/msys64/mingw64/bin:$PWD/remaster-work/deps/sdl3/SDL3-3.4.18/x86_64-w64-mingw32/bin:$PATH; cd remaster-work/build-sdl3 && cmake --build . --parallel 8 -- -k 0 > ../hd-tests-build.log 2>&1; ctest -j 8 > ../hd-ctest.log 2>&1; grep -A4 "tests passed\|FAILED" ../hd-ctest.log) &
wait
```

Expected: 45 comparisons `ok`, and 142 of 144 tests. `test_console_script` (it does not compile on Windows) and `test_crash_report` always fail.

## Try something in the game

```sh
cd remaster-tools && py play.py SCRIPT.txt --modes soft,hd,hd4 --packs packs-c15 --crop 100 0 420 240
```

It runs a console script in each mode at the same time, compares every state with the first mode's, and makes `sheet.png`, a row per mode. Modes: `soft` (1997 software), `off` (OpenGL, HD off), `hd`, `hd4` (4x) and `wide`. Seconds for a short script. At `wide` only `scene.render_w` should differ. `--exe` runs another build, to compare with. Lines of the script:

| Line | Does |
|---|---|
| `skipmodals 1`, `wait 330` | pass the introduction |
| `teleport X Y Z ANGLE` | world units; angles 0 to 4095, 0 faces +z and 2048 faces -z |
| `input 0x80 3`, `input up 60` | the action key, walking, for that many ticks; follow it with a `wait` as long, it does not stop the script |
| `cube 1` | another room; 0 is the house, 1 the room behind the bedroom door |
| `hdscene 0`, `give N` | HD off, an object found |
| `shot NAME` | a picture, a column of the sheet |
| `ui menu-options {NAME}` | a menu's picture: also `menu-pause`, `display`, `inventory`, `holomap`; `dialog 1` and `found-object 0` need `skipmodals 0` first |

The console does not run while the inventory or the behaviour menu is open. Dialogues have `waitfor dialog` and `wait N polls`. Give floors their real height: the bedroom is at y 2048, the hall at y 768. More in [CONSOLE.md](../lba2-classic-community/docs/CONSOLE.md).

## Art

Coordinates in the Blender scripts are bricks: `x / 512`, `y / 256`, `z / 512` of the engine's units. `B=$(ls remaster-work/deps/blender/*/blender.exe)`. Blender prints a lot: always send it to a file and search it for `Error|^BAKED`.

| What | How |
|---|---|
| Original as a model | `py remaster-tools/assets/export.py body N --clips 0 1` or `room N` |
| What a modeller without the game's data needs of a room | from `assets`: `py room_ref.py 7`: 1997's picture, its blocks, where they stand, and its sprite actors, in `remaster-work/ref` |
| Reference for a changed grid | `py remaster-tools/assets/room_ref.py 15 --grm N` writes `room_015_gN` references and lists the changed cells in the text |
| Does the game change a room's grid? | Look for `GRM` zones: `L.Room(N, grm=0)` works only where there is one. So far 10, 15, 38, 41, 80 (two: 0 and 1) and 84. Such a room needs a second pack, or 1997's bricks stay ("grid sum differs" in the log) while the state check still says "same" |
| Texture drawings | `py remaster-tools/blender/look_textures.py DIR`, then copy the new ones to `remaster-work/art/look-textures` |
| House, room 0 | `$B -b --factory-startup -P remaster-tools/blender/house.py -- --out remaster-work/art/room_000` (2.5 min) |
| Room 1 | the same with `den.py` and `room_001` |
| Other rooms | the same with `paul.py` (7), `escuela.py` (37), `farmacia.py` (22), `vecino.py` (9), `museo.py` (15), `tienda.py` (14), `taquilla.py` (8), `cofre.py` (18), `escaleras.py` (28), `equipaje.py` (5), `taberna.py` (3), `bodega.py` (4), `mago.py` (21), `alcoba.py` (35), `observatorio.py` (38), `bazar.py` (36). The stone ones share `stone_parts.py` and `tavern_parts.py`, the sewers `sewer_parts.py`, the desert `desert_parts.py` and `bazaar_parts.py` |
| Give GPT work without a pause | `delegate.py run ... --wait`: two Astra tasks at once, in order, after the quota renews; `delegate.py line` shows them. One background command per task |
| A draft beside 1997 | `py remaster-tools/blender/check_room.py paul 7` (12 s): `remaster-work/runs/rooms/paul/sheet.png` |
| What lights the characters | the same with `--light`, after the room's bake (4 min; `--probes` leaves out the picture without the key light). `pack_room.py` takes it if it is there; `--plain` leaves it out |
| One corner, quickly | add `--crop x0 y0 x1 y1 --samples 32` (picture only) |
| A sprite actor of the house | add `--sprite 100` and use `art/sprite_100` (18 s) |
| Pack them | `py remaster-tools/blender/pack_room.py --cube 0` or `--sprite 100`, with `--out remaster-work/packs-c15` |
| Pack a changed grid | `py remaster-tools/blender/pack_room.py --cube 15 --grm N` reads `remaster-work/art/room_015_gN` unless given `--baked`, and writes `room_015_XXXXXXXX.hdp` using the grid checksum |
| Character | `py remaster-tools/assets/twinsen.py`, then `$B -b --factory-startup -P remaster-tools/blender/figure.py -- twinsen`, then `py remaster-tools/assets/pack_body.py MODEL.glb --body 0` |
| His blow gun without the tunic | `py remaster-tools/assets/blowgun.py` writes `body_1000.hdp`; the engine shows it in place of body 0 during clip 28. Run it again after any change to body 0 |
| Zoé | `py remaster-tools/assets/zoe.py`, then `figure.py -- zoe` (26) `zoe_umbrella` (27, outdoors) or `zoe_pram` (203; pack it as 203 and as 204), then `pack_body.py`. To see her by the Dino-Fly: `vargame 253 0`, `vargame 40 14`, `cube 49`, `teleport actor 4` |
| Everyone else | from `assets`: `py people.py --all --jobs 16 --pack ../../remaster-work/packs-c35` (6 min, uses the installed Blender 5.2), or body numbers instead of `--all` |
| The Dino-Fly | `py remaster-tools/assets/dinofly.py`, then `figure.py -- dinofly` (167), `dinofly_rider` (166) or `dinofly_wizard` (168), then `pack_body.py` |
| Who is in a scene | from `assets`: `py cast.py 42 43`: actors, bodies and clips |
| Sheets of models | `$B -b --factory-startup -P remaster-tools/blender/lineup.py -- --out ABSOLUTE.png GLB...`; `poses.py` for the frames of a clip |

Try packs in `packs-c15` first and copy them to `packs-twinsen` when they are good.

## The island outdoors

```
py go.py faro [--storm]                    # open the game at a place of places.txt; remaster-work/Ir-a.cmd is the menu
cd assets; py pack_isle.py CITABAU         # sun; CITADEL is the storm. 30 s each, both at once is fine
py shared.py                               # which scenery bodies the islands share, by key
```

- Light, sky, sea, fog and exposure of each weather are in `WEATHER` of `pack_isle.py`; ground materials in `PAGE`, their colours in `MEAN`; walls and boards of what is still 1997's in `OBJECT`.
- The kerbs of the streets are stones made by `kerbs()` where the 1997 page shows them (`KERB`); their size and colours are the `KERB_` constants. They are packed with the cube's plants, so they cast no shadow.
- The skies are paintings, `art/isle/sky/citabau_1.png` to `_3` and `citadel_1` to `_3`: thirds of the turn, horizon at the foot, plain at both ends. `sky`, `dim` and `haze` in `WEATHER` tone them. How the wind, waves and foam look is in the constants at the top of the engine's `ISLE_GL.CPP`.
- `go.py` starts from a save of the engine's test corpus in the right chapter, never from a new game: the opening scene keeps hold of Twinsen. A place can name its save in `places.txt`.
- Models are Blender scripts on `blender/isle_kit.py`: `isle_plants.py`, `isle_street.py`, `isle_houses.py`. Each names the body keys it replaces, so a model serves every island that has that body.
- Packs come out in `remaster-work/packs-isle`; copy them to `packs-twinsen` to play them. Format and engine side: "isle" in the engine's `docs/RENDERER.md`.
- Comparing states outdoors in the storm: add `hide rain 1`. A drop that lands draws a random number, and where it lands is read from the picture, so 1997 itself changes with the width of the window.
- `ui dialog` and `ui found-object` need `skipmodals 0` before them.

## Delegate to ChatGPT's models

```sh
py remaster-tools/delegate.py quota
py remaster-tools/delegate.py run NAME ROLE remaster-work/astra/NAME-brief.md [--with CAPTURE.png MODEL.glb]     # in the background
py remaster-tools/delegate.py resume NAME remaster-work/astra/NAME-2.md
```

Roles: `code`, `hard`, `model`, `image`. It clones the last commit into `remaster-work/astra/NAME`, adds the standing rules to the brief, and prints the answer, the tokens, the quota and any command worth a look (`CHECK`). Commit first if the task needs your changes. Then read `git diff` in the clone and bring it over with `git diff | git -C <project> apply`.
