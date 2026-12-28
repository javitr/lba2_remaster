# Remaster journal, archive

Entries moved whole from [the journal](remaster-journal.md), oldest first.

## 2026-12-25 · Local Windows session

- Started A1. Build an isolated three-scene comparison runner and test its failure cases. Baseline is SDL2 Release 0.14.0-dev, checkout 32bd3a6. File hashes for the protected launcher, binaries and player profile are in `remaster-work/original.csv`.

- Completed A1. Run `.\remaster-tools\Compare.ps1`. All three repeats matched state and PNG, filtered state matched in every scene, only the exterior images differed. Both mutation tests passed. See `remaster-work/runs/20261225-120513-094-compare/index.html` and checks.txt. Runs stay outside the checkout. Roll back by leaving the tools unused.
- Started A2. Compare four graphics combinations during outdoor movement, then verify an opt-in launcher and its isolated profile.
- Started A3 independently. Build from the local checkout in a fresh directory, stage private DLLs, compare captures and run host tests.
- Started A4. Test the scripted house doorway and an outdoor walk with tick digests, screenshots and isolated classic and filtered profiles.

- Completed A2. Launch `Play-LBA2-Enhanced.cmd` for bilinear terrain filtering (TextureFilter 2), with no added dither. The preview seeds its own `player-enhanced/lba2.cfg` only on first use and saves under `player-enhanced/save`. Return to `Play-LBA2.cmd` for the untouched original profile. No automatic transfer of saves.
- Evidence in `remaster-work/runs/20261225-120547-859-motion/index.html` covers cubes 42 and 43 at ticks 25, 55 and 85. All 18 state comparisons passed. Filter alone softened paving and foliage without adding the fine stippled pattern seen with dither. Continuous playback and audio remain unassessed. Identical launcher copies in `20261225-120747-138-launch` reached Nueva Partida using the title test hook. Classic filter 0, preview 2 twice, dither 0. Preview states and images matched A1 filtered references for all three scenes. The earlier probe queried a toggle and altered its disposable config, so use only the later result.

### Repeat the checks

Use PowerShell 7 from the project root. Every comparison or replay prints a new folder. Inspect its result.txt, checks.txt, per-run JSON and profile/adeline.log. For the HTML sheet open index.html in a modern browser and tick the difference box to compare at native size. These checks use the installed DotEmu data read-only. Keep local runs and recordings out of Git.

```powershell
.\remaster-tools\Compare.ps1
.\remaster-tools\Compare.ps1 -Motion
.\remaster-tools\Test-Launchers.ps1 -Reference .\remaster-work\runs\20261225-120513-094-compare
.\remaster-tools\Build.ps1
$dev = '.\remaster-work\dev-win64\lba2cc.exe'
.\remaster-tools\Compare.ps1 -Candidate $dev
.\remaster-tools\Replay.ps1 -Candidate $dev
```

For host tests run these in a fresh shell after the build. Ninja continues past independent compilation failures. Inspect both exit codes and separate missing binaries from actual test failures.

```powershell
$env:Path = "C:\msys64\mingw64\bin;$env:Path"
ninja -C remaster-work\build-sdl2 -k 0 -j 6 tests/all
ctest --test-dir remaster-work\build-sdl2 -L host_quick --output-on-failure --timeout 45 -j 4
```


### Results and handoff

- Completed A4. See `remaster-work/runs/20261225-120917-531-replay/checks.txt`. The Door recording places the hero into the house exit trigger on tick 1, transitions to cube 49 and walks. Street jumps to cube 42 and walks past scenery. Each route replays the original against itself first, then the original filtered, the development build and the filtered development build. All eight replays passed, each with 121 checks, first hash, world and view mismatch all -1 and matching final state. The frames requested at ticks 45 and 85 during movement and the final frame matched the appropriate renderer settings. Filtered pixels changed at all samples, including the preview run.
- A4 covers these two short routes. The door setup is scripted, not a walk from the bed. The tests do not cover a full playthrough, combat, per-actor visibility at the view boundary or genuine lightning targeting. Before accepting any geometry or visibility change add explicit drawn-flag and lightning-target cases. No game code changed. Replay rollback just means using the original launcher.

- Completed A3 with test exceptions. `remaster-tools/Build.ps1` configured Ninja Release in `remaster-work/build-sdl2`, built the engine first and staged `remaster-work/dev-win64/lba2cc.exe` and four DLLs. The version is 0.14.0-dev-dirty at 32bd3a610892 because of local documentation edits. No changes to the shipping engine or build folder. Rollback is to ignore the development build. All three default scene dumps and images matched A1, and all three filtered images also matched the original filtered executable. See `remaster-work/runs/20261225-120801-013-compare/index.html`. The final reconfigure left the tested binary hash unchanged.
- Windows host checks in `remaster-work/tests-build.log` and `remaster-work/ctest-final.log` (final timeout 60 s). 133 passed, five failed and one was blocked out of 139. The Python tests passed after pointing CMake at the installed Python 3.10. No assertions were changed. Investigate these separately before claiming a clean Windows suite.

| Test | Result | Observation |
|---|---|---|
| test_console_script | Blocked | MinGW lacks the declared mkdtemp in test_console_script.cpp at line 155. |
| test_video_source and test_video_source_unsigned_char | Failed | The file pointer fixture received NULL from tmpfile. |
| test_crash_report | Failed | Abort and assertion child statuses differed from expected. |
| test_switch_host | Failed | The stdio test expected a file descriptor from dup2 and received 0. |
| test_platform_sdl2 | Failed | Directory removal returned permission denied. |

- Rechecked A2 with the reusable Test-Launchers script. Passed in `remaster-work/runs/20261225-121034-498-launch`. All 11 protected launcher, binary, DLL, profile and save file hashes still match the initial manifest.
- Next TODO after A1–A4 is S1 (shadow coverage diagnostic), then S2 if S1 succeeds. I1 is an independent alternative for indoor lighting. No S or I tasks started.

## 2026-12-25 · Shadow session

- Started S1. Trace the existing software spans in an isolated build and verify mask coverage. Resume unfinished shadows, then S3 if S2 is accepted, then I1 and I2 as time allows.

- S1 progress. ShadowMask.ps1 now reconstructs the original spans from LBA2_SHADOW_TRACE=1. The trace-off executable matched all A1 references at tick 60 (20261225-122357-475-traceoff). Cube 42 covers 307 hero pixels before occlusion (20261225-122334-136-spans/42). The four-intersection self-test covers separate spans, a gap, clipping and overlap.
- Started S2 using only the hero's attached software exterior shadow. Detached entries use their low bits for angle, so they and all other actors stay on the original path.

### 2026-12-25 · S1 and S2 handoff

- **S1 completed.** The trace records the original inclusive scanline intervals before software shading in BEZIER.CPP. OBJECT.CPP brackets each projected footprint using the sort key. SHADOW_EDGE.CPP and SHADOW_EDGE.H own trace and shading logic. The trace is off by default. ShadowMask.ps1 maps the final fixed-clock frame to cyan (hero), orange (other) and magenta (overlap). See the mask toggle in [shadow-comparison.html](remaster-work/runs/20261225-122926-308-shadows/shadow-comparison.html). Clipped rows, overlapping footprints and two disjoint runs on one row were checked with synthetic fixtures in the parser and the actual C++ span hook. I did not see those edge cases in the sampled outdoor footage. Check live overlap in S3.
- **S2 completed and accepted as an opt-in pilot.** [Play-LBA2-Shadows.cmd](Play-LBA2-Shadows.cmd) starts the separate staged executable with bilinear filtering, the softer rim and a separate player-shadows profile. A one-pixel inner edge uses half the original shade level rounded up, preserving the center and coverage. Only software outdoor shadows attached to the hero's 3D draw are eligible. Detached, NPC, indoor and GPU paths retain original shading. Disable by using Play-LBA2.cmd or Play-LBA2-Enhanced.cmd. No player saves copied. All 11 original file hashes still match. The developer switches are described in [GFX_OPTIONS.md](lba2-classic-community/docs/GFX_OPTIONS.md).
- **Tests.** Under remaster-work/runs, 20261225-122646-565-compare and 20261225-122708-542-replay passed with the feature off. 20261225-122926-308-shadows passed with it on. The eight exterior frames changed 24–51 pixels each, all on the original inner edge, zero outside or in the core. The house stayed identical. Both 121-tick replays matched gameplay, camera and final state. The walking samples show no residual trail. The initial scripted inventory capture left its grid over both frames and was unsuitable for testing return. The replacement key-driven menu check confirms gamemenu then play. Actual inventory dismissal and continuous desktop motion remain unverified. A launcher copy reached Nueva Partida at filter 2 and matched the harbor test without trace (20261225-123002-555-launch-shadow).
- **Performance.** Three headless runs per setting in 20261225-123023-611-shadowperf on cube 42 with input up 100 starting at tick 10, 180 tick budget, first 20 frame records discarded. Median of run medians in microseconds, off/on, was 665/652 frame, 653/642 scene and 502/493 present. Median of run frame p95 was 769/751. No repeatable slowdown observed. This does not measure live window pacing.
- **Build checks.** Architecture, documentation symbols and whitespace checks passed. Host results in remaster-work/ctest-shadow.log match A3, 133 passed, five failures and one blocked. Docker daemon unavailable for the assembly suite. Pinned clang-format unavailable. Neither the ASM routines nor their tests changed.

### Reproduce S1 and S2

Run in a fresh PowerShell 7 shell at the project root. Keep the A4 Door.rec and Street.rec files. Test-Shadows.ps1 accepts -Recordings if a replacement Replay.ps1 run is needed. The report embeds local captures, so keep it private.

```powershell
.\remaster-tools\Build.ps1 -Shadow
$shadow = '.\remaster-work\shadow-win64\lba2cc.exe'
.\remaster-tools\Compare.ps1 -Candidate $shadow
.\remaster-tools\Replay.ps1 -Candidate $shadow
.\remaster-tools\Test-Shadows.ps1
.\remaster-tools\ShadowReport.ps1 -Run .\remaster-work\runs\20261225-122926-308-shadows
$env:Path = "C:\msys64\mingw64\bin;$env:Path"
g++.exe -std=c++98 -Ilba2-classic-community/SOURCES -Ilba2-classic-community/LIB386/H remaster-tools/test-shadow.cpp lba2-classic-community/SOURCES/SHADOW_EDGE.CPP -o remaster-work/test-shadow.exe
$env:LBA2_SOFT_SHADOW = '1'
.\remaster-work\test-shadow.exe
Remove-Item Env:LBA2_SOFT_SHADOW
```

**Next TODO.** S1 and S2 are complete. Start S3 with a live slope, stair, overlap, wall and jump. Preserve fallback where the actor is ambiguous. Then tackle I1 and I2 if time permits. No S3 or I tasks implemented yet.

## 2026-12-25 · Replanning session (12:58 Madrid)

- Started V0. The user asked for a more ambitious direction with visibly new 3D rooms and characters, built scenario by scenario, starting in the opening house. Scope is analysis, a read-only asset probe under `remaster-tools/assets`, and a rewritten plan. No engine source, build, launcher or player profile changes. The installed DotEmu data is only read.
- **V0 completed.** The plan is now version 2: new 3D rooms, props and characters drawn over the original simulation, scenario by scenario, starting with Twinsen's house. See [the plan](lba2-classic-community/docs/plan/remaster-plan.md). Version 1 is kept at `remaster-work/remaster-plan-v1.md`. Changed files are the plan, its row in the checkout's docs/README.md, this journal and the new `remaster-tools/assets`. No engine source, build, launcher or save touched. All 11 protected file hashes match.
- **E1 completed by the probe.** Evidence and full output in `remaster-work/runs/20261225-131500-replan` (checks.txt and four images). The house rebuilt from LBA_BKG.HQR differs from the A1 capture on 5,762 of 256,000 pixels, all in three regions that hold Zoé, Twinsen and a door. The exported room volume and both posed characters land on their originals under the engine's projection. GLB skeletons for bodies 0 and 26 match the engine pose math over five clips. That check pairs each vertex with the nearest engine point, not by index. The GLB files have not been opened in Blender yet.
- Scope figures: 81 visible block types in the house (52 structure, 29 props that reduce to 18 objects), 18 block libraries and 2,475 used block types over 133 indexed interiors, 469 bodies, 879 exterior objects. The house kit already covers 84 to 88% of the visible cells of four other Citadel rooms. House.py, scope.py and coverage.py reproduce these.
- Not proven: drawing a mesh in the engine, replacing the pasted front walls with depth, and any new art. These are H1, H2 and C1.1. The SDL2 build has no GPU surface, so H1 needs the SDL3 build from E4.
- Checks. Docs symbols and whitespace pass. Markdown link check unavailable (lychee missing), links in the plan resolved by hand. No host tests run because no engine code changed.
- Rollback. Copy version 1 back over the plan and restore the README row. The tools and references are unused by the game.

**Next TODO, replaces the S3, I1 and I2 instruction above.** S3, I2 and I4 are superseded by H4, and I1 is done. Do not start them. Next tasks are E2 (local commits, needs the user's OK), then E3 (portable Blender 4.5.10 LTS) and E4 (SDL3 3.4.18 MinGW package). Both downloads need the user's approval.

## 2026-12-25 · Phase E session (13:10 Madrid)

- The user approved the Blender and SDL3 downloads, local commits and phase E. The scheduled run was cancelled by the user, and its instructions were removed from this journal at their request.
- Started E2. Commit the shadow work and plan on a local branch in the checkout, and create a separate local repository for tools, plan pointers and journal. No pushes.
- Started E4. Build SDL3 with OpenGL in its own folder. Existing builds, launchers and toolchain stay untouched.
- Started E3. Portable Blender with the game's camera matched to the engine projection.
- **E2 completed.** Checkout branch `remaster` holds the shadow work, the plan and the capture change below. The project folder is its own repository on `main`. No remotes added and nothing pushed.
- **E4 completed.** `Build.ps1 -Hd` builds SDL3 with OpenGL into `remaster-work/hd-win64` in under a minute. Call it with `powershell -File`. Redirecting its output inside PowerShell 5.1 turns CMake warnings into errors. No GLSL compiler is installed, so only the OpenGL backend works, not the SDL3 GPU one.
- **E5 completed.** `py remaster-tools/review.py --replay --self-test` passed 35 of 35 checks in `remaster-work/runs/20261225-131629-review`. Open its index.html for the slider page, and closeup.png for 1997 beside 4x. An earlier version of its OpenGL check also accepted the fallback warning. That is fixed and covered by a self-test.
- Differences from software at 1x, in pixels of 307,200: house 1,211 with GpuScene and 0 without, street 160,680, harbor 154,167. The outdoor figures come with a mean step of 12 to 13 levels and look like the same picture. This is the visual baseline for OpenGL.
- Engine change. `LBA2_CAPTURE_SCALE` (1 to 4, default 1) enlarges development captures on OpenGL. Files are CONTROL.CPP, GPURENDERER.CPP, RENDER_GL.CPP, two headers and RENDERER.md.
- **E3 completed.** Evidence in `remaster-work/runs/20261225-blender-camera`. The working scene is `remaster-work/art/house.blend`. One of the 81 visible blocks has no face toward the camera, so the reference room holds 80 meshes.
- Checks. Host tests 136 passed of 138. test_console_script cannot build (mkdtemp) and test_crash_report fails, both as in A3. Add the SDL3 bin folder to PATH before ctest. Architecture, docs symbols and whitespace pass. All 11 protected files unchanged. clang-format 18 and Docker's assembly tests remain unavailable. No sound, live window or frame pacing was tested in the HD build.
- Rollback. Ignore `hd-win64`, or switch the checkout to `main`. The original launchers do not use any of this.

**Next TODO.** H1 (one HD floor lamp in the engine) and C1.1 (three looks for the bedroom corner, for the user to choose). They share no files. S3, I1, I2 and I4 stay closed.

## 2026-12-25 · Look test session

- Started C1.1. The user asked to continue with the look tests. Model the bedroom corner once and render it in three styles from the game camera. No engine changes. H1 waits for the choice.
- **C1.1 rendered, waiting for the user's choice.** The checkbox stays open until they pick one. The corner has the floor, walls, moulding, floor lamp and bed the plan asks for, plus window, curtains, wall lamp, chair, door, nightstand and candle, because the styles are hard to judge without them.
- Files. `remaster-tools/blender/look_test.py` models the corner once and renders `--style miniature`, `storybook` or `realistic`. `look_textures.py` draws the wallpaper, dado and lampshade artwork. It is new work and reads no game data. `game_camera.py` now holds the camera shared with `scene.py`. `check_look.py` compares silhouettes.
- Checks. Silhouette overlap with the original blocks: floor lamp 93%, bed 93%, nightstand 91%, wall lamp 86%, chair 67%, candle 58%. The last two are thin shapes and all outlines stay within a few pixels. Shared camera still matches the engine formula (`scene.py` check).
- Evidence. `remaster-work/runs/20261225-look-test` has index.html (slider), comparacion.png, the three renders and masks. Working scenes are `remaster-work/art/look_*.blend`.
- Risks. These are Blender path-traced stills. The game will need the light and materials baked into textures, so reflections and the lamp glow will be simpler there. Storybook outlines need extra engine work. No characters are in the picture yet.
- Rollback. Tools only. The engine, launchers and saves were not touched.

**Next TODO.** The user picks a style. Then tick C1.1, and do H1 with the new floor lamp (`L00_block_030`) in that style.

- Started C1.1 follow-up. The user chose A with the light of C, the bed texture of C, and slightly less dark. Add that mix as the `house` style and record the choice.
- **C1.1 completed.** The user chose the mix, now `look_test.py --style house`: miniature materials, the whole bed in the realistic materials, and lamp-led light. Mean brightness of the room is 61, against 57 for realistic, 83 for miniature and 88 in 1997. "Bed texture" was read as the whole bed. `--bed cloth` keeps miniature wood if the user meant only the bedding.
- Evidence. `remaster-work/runs/20261225-look-test/house.png`, first button in index.html, and `remaster-work/art/look_house.blend`. Geometry is the same as in the silhouette check above.
- Risk. Still a Blender still. How the baked version looks in the game is the open question for H1. Rollback is to choose another `--style`. No engine or save files were touched.

**Next TODO.** H1: bake and export the floor lamp (`L00_block_030`), then draw it in the engine.

## 2026-12-25 · H1 and H2 session

- Started H1. Bake the floor lamp to textures with its light, load it in the engine and draw it in the house with correct depth, behind a setting that is off by default. H2 follows, then stop.

**Started H2** (2026-12-25): per-pixel depth in place of the 1997 wall paste, for bodies, sprites, doors, extras, flows, darts and shadows. Written in the same change as H1, since the lamp needs the same depth.

- **H1 completed.** The floor lamp is drawn in all four places from a pack, with its light baked in. New: `bake_model.py` and `pack_models.py` in `remaster-tools/blender`; in the engine `SOURCES/HDSCENE.CPP`, `HDPACK.H`, `LIB386/H/3D/ISODEPTH.H`, a mesh draw in the OpenGL backend, setting `HdScene` (cvar `hdscene`, off by default). Pack: `remaster-work/packs/blocks_000.hdp`, 12,528 triangles, private.
- **H2 completed.** With `HdScene` on, bodies, sprites, doors, extras, flows, darts and shadows are hidden by depth. The 1997 paste runs only for an object that fell back to the software picture.
- Checks.
  - `review.py --replay --self-test`: 45 of 45, now with two HD variants. State dumps, hashes and views match in the three scenes and both replays. An earlier run the same day compared the existing variants with the review from before this work: 0 pixels changed with the setting off.
  - Depth against paste, bricks only, at 1x. House: 198 standable places, 184 identical, 191 under 20 pixels. All interiors, eight frames each while walking or throwing: 137 compared, 127 within 25 pixels in every frame in the last full run; interior 159 only finished when run alone and was not compared. State the same in every one compared. Eleven interiors (10, 29, 30, 41, 80, 93, 128, 136, 141, 142, 143) stop on a dialogue and were left out; nearly all of them stop with the setting off too.
  - The largest differences were viewed. Most are 1997 cutting a neck, foot or head that nothing covered, or shadows climbing walls. Two small ones are not clearly better: a ponytail tip over a pillar (interior 5) and a platform seen through a railing (186).
  - Lamp: its pixels are identical in the camera positions where the test patch is uncovered. Twinsen was viewed around each lamp, the bed, the nightstand, the staircase and three walls at 4x.
  - Missing, cut, altered, empty, wrong-version and foreign packs: one log line and the 1997 picture, 0 pixels different. Switching live gives the same picture as starting with it.
  - Host tests 138 of 140, the two known failures (`test_console_script`, `test_crash_report`). New tests `iso_depth` and `hd_pack`. Menu baseline test passes; its More options references were regenerated for the added row and match the rows written by hand first. Settings, architecture, docs and whitespace checks clean. 11 of 11 protected files unchanged.
- Evidence. `remaster-work/runs/20261225-h1-h2` (pictures, interiors.txt, packs.txt, review.txt, scripts).
- Risks. Not tested: a live window, sound, frame time, the fade to black with the lamp (only a lightning flash), and SDL3 GPU, which draws no models and keeps the paste. Slopes are approximated by the back of their cell. Modals that shade the software plate would still show the 1997 lamp there. One bake serves four places, so its light is the bedroom's.
- Rollback. `hdscene 0`, or revert the engine commit. No save, launcher or original build was touched.
- Gate 1, for the user. Depth works. The lamp clashes with the bricks around it, so the recommendation is to finish the house before showing HD.

**Next TODO.** Stopped here as asked. After the Gate 1 decision: H3, or the rest of the house's models.

## 2026-12-25 · C1.2 and C1.3 session

- Started C1.2 (shell) and C1.3 (furniture and objects). The user answered Gate 1: finish the house's models before showing HD. The house has no zones that change its blocks, and the view never turns, so the whole room is modelled and baked as one picture with its depth, instead of block by block. That lets the lamps light the floor and removes seams. The engine's block packs are replaced by room packs.
- **C1.2 and C1.3 completed.** The whole house is modelled, baked and drawn in the game: floors, walls, mouldings, stairs, window, stone and all the furniture. New in `remaster-tools/blender`: `house_kit.py` (materials and shapes), `house.py` (the house and its bake), `pack_room.py`. `look_textures.py` gained three drawings. `bake_model.py` and `pack_models.py` are removed, with the old lamp pack. Pack: `remaster-work/packs/room_000.hdp`, 113 MB, private. A full bake at 4x and 256 samples takes a minute or two.
- Engine. `HdScene` now reads one pack for a room, `room_NNN.hdp`: tiles of colour with a depth for each texel. It is used only while the room's grid is the one it was modelled on. Also fixed, with `GpuScene` on: sprites with more than 2 KB of data (the door, the painting) were refused by the GPU path and fell back to the software picture, which brought 1997 wall with them.
- Checks.
  - Outline against 1997: 108 pixels of the 1997 house are not covered at 1x; what the new one adds is dark stone fading out below.
  - Twinsen in 141 places, 26 of them on the two stairs: outline over the new house against the 1997 bricks with depth. Median difference 13 pixels, 96 under 30, four over 100. The 16 worst were viewed: moulding and railing shapes, and shadows. A shadow that landed on the stair moulding was fixed.
  - `review.py --replay --self-test`: 45 of 45. With the setting off, one of 43 pictures changed from the previous review: the door at 4x, from the sprite fix.
  - Missing, altered, cut, empty, old-version, foreign and wrong-grid packs: the 1997 picture, 0 pixels different. Switching live equals starting with it, both ways. Leaving the room and coming back works.
  - Host tests 138 of 140, the same two known failures. Settings, architecture, docs and whitespace checks clean. 11 of 11 protected files unchanged. The format check needs clang-format 18, which is not installed.
- Evidence. `remaster-work/runs/20261225-c1`: casa.png (1997 above, new below), game-hd-4x.png, sil.png, packs.txt, review.txt, scripts.
- Risks. Not tested: a live window, sound, frame time in a window, and the bedroom door open (it is locked at the start of the game). The wrong-grid pack is not reported in the log. The SDL3 GPU backend still draws the bricks. Characters, the door and the hall's painting are 1997 and stand out. Rooms whose blocks change need a bake per state.
- Rollback. `hdscene 0`, move the pack away, or revert the engine commits. No save, launcher or original build was touched.

**Next TODO.** H3: draw a skinned character from the engine's bones, first with the exported 1997 Twinsen.

## 2026-12-25 · H3 session

- Started H3 (a skinned character). Scope: a pack for a body, drawn in the engine with its own bone matrices in place of the 1997 polygons, behind `HdScene`. Test asset: the exported 1997 Twinsen (body 0), which has to cover the original outline within one pixel in idle, walk, run, jump and throw. No new art in this task.
- **H3 completed.** The engine draws a skinned model in place of an animated 1997 body, moved by the engine's own group matrices. New in the engine: `SOURCES/HDBODY.CPP` (loads, poses, lights), `SOURCES/HDSKIN.H` (file layout, check, skinning with up to four groups a vertex), `GpuRenderer_DrawBody` (OpenGL), and the hook `Obj_DrawBody` in `AFF_OBJ.CPP`. New here: `assets/pack_body.py`, from a GLB with one joint per group to `body_NNN.hdp`; `export.py body` now also writes the body's spheres and lines. The 1997 body is still posed as before, so its box, points and everything that reads them are the same.
- Checks.
  - Outline of the copy against the 1997 body over a flat backdrop, 152 frames: idle, walk, run, jump and throw, from two sides. At 1x every frame is within one pixel. At 4x 151 are; one running frame has a ball of hair 1.25 pixels off. The polygons are never over 1.0. State dumps are the same in every run.
  - Control: with the 1997 rounding put into the copy (a temporary build, not kept), the polygons' outline is the original's to a quarter of a pixel. What differs normally is that rounding, which moves 1997 points by up to a pixel. The hair and hands are flat discs in 1997, drawn half a row higher than the polygons, so the model is placed a quarter of a row between the two.
  - The first throw runs were wrong: the key was let go too soon and Twinsen stood idle. The final script holds it, checks which animation each run shows, and its pictures show the ball leaving.
  - Hidden by the new house as the 1997 body is: 151 places, 147 without a pixel more than one off, the worst 11 pixels.
  - Missing, altered, cut, empty, old-version, foreign and other-skeleton body packs: one log line and the 1997 body, 0 pixels different. Switching live equals starting with it, both ways. `HdScene 0` with the pack in place: 0 pixels.
  - `review.py --replay --self-test`: 45 of 45. Host tests: all but the two known failures (`test_console_script`, `test_crash_report`), with a new test `hd_skin`. Settings, architecture, docs and whitespace checks clean. 11 of 11 protected files unchanged. The format check needs clang-format 18, which is not installed.
- Evidence. `remaster-work/runs/20261225-h3`: animaciones.png (1997, copy, difference), lanzar.png, outline.txt, occlusion.txt, packs.txt, review.txt, scripts.
- Risks. The copy is a test asset, not art: the jumper's moving 1997 sheen is a plain colour. Its pack is in `remaster-work/packs-copy`, apart from `packs`, so the house still shows the 1997 Twinsen. Smooth weights are proven only by the host test, as the copy is rigid; C1.4 will be their first real use. Not tested: a live window, frame time, fades, dialogue and menus over an HD body (H5), other bodies than 0, and SDL3 GPU, which draws none. Outdoors and darts keep 1997 bodies.
- Rollback. `hdscene 0`, no body pack, or revert the engine commit. No save, launcher or original build was touched.

**Next TODO.** C1.4: Twinsen's new model on body 0's 19 groups, with smooth weights at the joints.

## 2026-12-25 · Repository on GitHub

- Started and completed: one public repository, https://github.com/javitr/lba2_remaster, at the user's request. No change to the game.
- `lba2-classic-community` is now an ordinary folder of this repository, no longer one of its own. Its files are those of its last commit, `831e294` on branch `remaster`, which starts from `32bd3a6` of https://github.com/LBALab/lba2-classic-community. Its Git folder is kept in `remaster-work/backup-20261225/engine.git`, the only place with the engine's step-by-step commits. Changes from upstream now need a merge by hand.
- The author email of the commits here was changed to GitHub's noreply address, so their identifiers changed. The commit identifiers in earlier entries are the old ones, found in `remaster-work/backup-20261225/root.bundle` and `engine.git`.
- Not published, by `.gitignore`: the game's files, saves and profiles, builds, and everything in `remaster-work`, with the models, bakes and packs made from the game. They have no copy outside this computer.
- `check-arch.py` and `check-docs-links.sh` now find the engine from their own place. The release scripts in `scripts/dev` and the engine's pre-commit hook still expect it at the top of a repository, and its GitHub workflows do not run from a subfolder.
- Rollback. Move `engine.git` back to `lba2-classic-community/.git`, and clone `root.bundle` for the old history.

## 2026-12-25 · C1.4 session

- Started C1.4 (Twinsen), first round. Scope: a new mesh for body 0 on its 19 groups with smooth weights, as a sketch for the user to judge before polishing. The user also asked that finished work is pushed to GitHub at the end of each task.
- **C1.4, round 1 done; the task stays open.** A first Twinsen of 22,465 triangles with a 1024 texture, on body 0's 19 groups with smooth weights. The face follows the portraits in the game's own `SCREEN.HQR` (egg head, large blue eyes, ball nose, orange hair band); clothes and proportions follow the 1997 body, with its marbled sheen read as a marled wool jersey. No medallion, as body 0 has none.
- New: `assets/twinsen.py` (shapes and bone weights as distance fields), `blender/twinsen.py` (thins, unwraps, bakes, exports), `blender/twinsen_paint.py` (colours). To rebuild: `twinsen.py`, then Blender, then `pack_body.py`. No engine change.
- Checks. In the engine at 4x, beside the 1997 body, from the front and from behind: idle, walk, run, jump, throw and hit (8 of the frames of each looked at). No open joints. Two faults found and fixed: the jersey left the belt when running, and the heels came through the trousers. An earlier "fixed" was wrong, as the test script had skipped rebuilding the shapes; the final pictures are from a rebuilt pack. In the house, state dumps are equal to 1997's at 4x and 1x. The hit is Twinsen in a damage zone of cube 2, over 1997 bricks. `review.py` and the host tests were not repeated: the engine is the same.
- Known. One or two faint odd pixels at 4x on a cheek, the neck and a trouser leg. When he leans far back in a run the belly swells a little. His light is still the engine's single light, not the lamps' (H4). Not judged at 1x or in a live window.
- Evidence. `remaster-work/runs/20261225-c14-round1`. The pack is in `remaster-work/packs-twinsen` with the room; `packs` is unchanged, so normal play still shows the 1997 Twinsen.
- Rollback. Delete `packs-twinsen` or revert the commit.

**Next TODO.** The user's opinion on the face, jersey and colours, then round 2 of C1.4.

## 2026-12-25 · C1.4, round 2

- Started. Scope: the face, after two pictures from the user: no eyebrows, heavy skin-coloured eyelids, bulging eyes, a longer head, egg nose, small open mouth, taller smooth hair. Clothes and body stay.
- **Round 2 done; C1.4 stays open.** The head is a longer egg with skin-coloured lids over larger eyes, a smaller deep blue iris, an egg nose, small ears, an open mouth, a plain band and one smooth lock of hair that stands about 20 units higher than round 1's. No eyebrows, no blush. 23,063 triangles.
- The odd pixels of round 1 on the face came from the texture: steep sides are drawn from small copies of it, where a neighbouring piece's colour leaked in. The pieces now lie further apart. A few faint ones remain on the trousers.
- Checks. Beside the user's picture from the same side. In the engine at 4x: eight turns, and idle, walk, run, jump, throw and hit from the front and from behind, with no open joints. State dumps in the house equal 1997's at 4x and 1x. No engine change, so `review.py` and the host tests were not repeated.
- Known. The game looks down on him, so the lids hide more of the eye than in a portrait, and all of it when he bends. The upper teeth barely show. The hair creases when it whips round in a throw. The belly still swells in the run. Not judged at 1x or in a live window.
- Evidence. `remaster-work/runs/20261225-c14-round2`. The pack in `remaster-work/packs-twinsen` is the new one.
- Rollback. Revert the commit and rebuild, or delete `packs-twinsen`.

**Next TODO.** The user's opinion on the face, then polish: hair crease, belly, trousers, 1x and a live window.

## 2026-12-25 · C1.4, round 3

- Started. Scope: the user likes the face, but the eyes look at the nose; make them look ahead.
- **Round 3 done; C1.4 stays open.** Each iris moved out to the middle of the visible white, so he looks ahead. The user approved the rest of the face. Only the texture changed: same mesh and weights as round 2.
- Checks. Four portraits and eight turns in the engine at 4x. The animations were not repeated, as nothing that moves changed.
- Evidence. `remaster-work/runs/20261225-c14-round3`. `remaster-work/packs-twinsen` has the new pack. Rollback: revert the commit and rebuild. Known faults are those of round 2.

**Next TODO.** Polish C1.4: hair crease, belly in the run, trouser pixels, then 1x and a live window.

## 2026-12-25 · C1.4, round 4

- Started. Scope: the hair's crease, the belly in the run, the dots on the trousers, then 1x and a live window.
- **Round 4 done; C1.4 stays open** until the user has seen him in a window.
- Changes. The hair is three solids that meet round at the joints, as its first joint turns up to 136 degrees and one bending skin pinched flat. Trousers, belt and jersey share one blend between hips and chest, so the belly no longer swells or hides the belt. The dots were texels half off their piece, painted from an averaged place; they now count as empty and are filled from their neighbours. The texture is 2048 with narrower margins. 23,865 triangles, 17.5 MB pack.
- Checks. Six animations, front and behind at 4x, next to 1997: no open joints. Eight turns: no dots left; what a dark-dot counter still finds is the side seam. The gaps a hole counter finds were viewed in four samples and are the space between arm and body. In the first frame of the hit, scenery hides part of a leg, and it does so with the 1997 body too. In the house, the state equals 1997's at 4x and 1x (0 differences). At 1x he is recognisable.
- Window. A visible window ran a 1,180-tick session in real time at 60 fps, with no sound, and the engine's own capture is right. Nobody has seen it: the PC was locked, so pictures of the screen were black or refused. `remaster-work/Probar-Twinsen.cmd` opens it with its own profile.
- Found. The top and bottom 40 rows of the house keep the 1997 picture after the start, probably from the cutscene bars. Noted in H5, not investigated.
- Not done. `review.py` and the host tests, as the engine is unchanged. Sound was not tested.
- Evidence. `remaster-work/runs/20261225-c14-round4`, with the scripts. Rollback: revert the commit and rebuild with `--size 1024`.

**Next TODO.** The user's opinion in a window. Then tick C1.4 and start C1.5 (Zoé and doors), or H4 for the lamps' light on characters.

## 2026-12-25 · H5, first part: the 1997 bands in the house

- Started. Scope: the top and bottom 40 rows of the house keep their 1997 picture after the start. The user asked for GPT 6.3 Astra (Codex, high) to do the work in an isolated copy, with the public code only; Claude reviews, tests in the game and integrates.

- **Done; the rest of H5 stays open.** Written by GPT 6.3 Astra, reviewed and tested by Claude.
- Cause. When the bars open, `RestoreCinemaMode` copied the software plate of 1997 bricks into Log's top 40 and bottom 41 rows, and Log is drawn over the HD room. Those rows are now cleared to index 0, so the room shows, when the room is drawn from a pack. A modal that needs its copy in Screen, `HdScene 0` and rooms without a pack keep the old copy.
- Checks. New test `test_cinema_restore`; it and the three HD tests pass. Old and new program in the house, 26 frames each at 1x and 4x: only those rows change (and one row of 4x pixels beside each), state differences 0. With `HdScene 0` no pixel changes. 110 frames of the bars closing and opening at 1x: no 1997 rows, state differences 0. Not tested: bars together with dialogue or the inventory, and other resolutions.
- Evidence. `remaster-work/runs/20261225-h5-bands`. Brief, answer and event log in `remaster-work/astra`. Rollback: revert the commit.
- Working with Astra. `codex exec` with `--ignore-user-config` also needs `-c windows.sandbox='"elevated"'`; without it every command is refused, as in the first try. The run took 6 minutes.

## 2026-12-25 · H6, instant switch

- Started. Scope: a key and a menu setting that toggle 1997 and HD in play. Also by Astra (high), in its own copy, as the user wants its weekly quota used before it renews on 2026-12-26. Claude reviews, tests in the game and integrates.
- **H6 completed.** Written by GPT 6.3 Astra in 18 minutes, reviewed, corrected and tested by Claude.
- Changes. The top-row 8 key (`HdSceneToggleKey` in `lba2.cfg`) and a new row in both display menus, in six languages, switch `HdScene`. Both save it, as does the console. A new frame mode repaints the background without the clock and rain effects of a camera cut.
- Corrected in review. A switch while the bars open painted only the rows between them, and the rest would have stayed empty: it now paints behind them. The key did change the saved setting where HD cannot be drawn: it now does nothing there.
- Checks. The real key pressed at five moments (bars closing, up and opening, standing, walking), both ways: at 1x all 14 later frames equal a run that was always in the other mode, and the state differs only in the count of key presses. At 4x the same, except two cases below. With no pack nothing changes on screen; with `GpuScene 0` and in software the key does nothing. The original Display menu shows the row with OpenGL and hides it in software. Host tests 140 of 142; `test_console_script` and `test_crash_report` fail as before. `review.py` passes. The SDL2 build compiles. Both launchers reach the title (their program is unchanged; `Test-Launchers.ps1` itself stops on PowerShell 5.1's handling of stderr, so its commands were run by hand). The repository checks that fail do so with the same output without this change.
- Found. In the 1997 picture with `GpuScene 1` at 4x, the bars' rows are softer than the rest until the next full redraw, the same copy that H5 fixed for HD rooms. A switch clears it, which is one of the two 4x differences. The other is the two pixel rows at the edge of the bars while they are up. The menus' backdrop is still the 1997 picture (H5).
- Not tested. The key by hand in a window, the row in the lba2cc menu, rain, and switching during dialogue.
- Evidence. `remaster-work/runs/20261225-h6-switch` and `20261225-174418-review`. Rollback: revert the commit.

**Next TODO.** The user's opinion on Twinsen in a window. The rest of H5, then H4 or C1.5.

## 2026-12-25 · H5, second part: everything that covers the HD scene

- Started. Scope: menus, inventory, dialogue, found objects, fades and flashes over an HD room and body. By Astra (high) in its own copy; Claude reviews, tests in the game and integrates.
- **Partial.** Astra's five-hour quota ran out at 18:01 with 17 files changed and its nine host tests passing. Nothing is integrated and nothing was tried in the game. The work is in `remaster-work/astra/covers`, with a copy in `covers-partial.patch`. The same session resumes by itself at 22:20, if the computer is on and this session is open.

## 2026-12-25 · H5, dialogue: characters vanish while Zoé speaks

- Started. Scope: reported by the user with a picture. During the introduction's dialogue Twinsen, Zoé and the door vanish, with 1997 rectangles in their place. By Claude, as Astra's quota is spent until 22:18.
- **Done; the rest of H5 stays open.**
- Cause. Older than today's work, and not from the HD art: the program before today's changes and the 1997 picture with `GpuScene 1` fail alike. (1) A dialogue copies the scene into Log and Screen only where they hold index 0. Indoors Screen held the room's plate, which has no actors, so cleaning a moving actor's box pasted bare 1997 room over it. (2) Doors and the speech bubble are drawn in the GPU target and leave index 0 in Log, which is opaque black while the copy is held: a black doorway, a black bubble. (3) On closing, the plate was copied whole into Log and the 1997 room flashed for one frame.
- Changes. Screen takes the copy wherever Log is the window, and gets back what it held (`GpuRenderer_FlattenScene`). New `GpuRenderer_FlattenObjects`, called round the object pass while someone speaks and after the bubble. `Dial` opens Log onto the room when it closes. The idea for the object pass comes from Astra's unfinished H5 work.
- Checks. The introduction's dialogue typing, waiting, closing and after: HD at 1x, 4x and 1144x480, 1997 with `GpuScene 1`, hybrid and software. Hybrid is pixel-identical to before. `GpuScene 1` differs from software in 190 pixels during the dialogue (over 40 levels), fewer than in play (1334). State differences 0. Dialogue, inventory, options and pause menus, in the house and outdoors: the bubble is right in all, the menus are unchanged. The inventory now has the HD room behind it; in the 1997 picture its backdrop has the actors, as it already had outdoors, where software has none (1081 pixels). Host tests 140 of 142, the usual two failing. The SDL2 build compiles.
- Not tested. The behaviour menu (its key does nothing in the introduction), the game in a window, SDL3 GPU, and `test_gpu_ui_parity.sh`. No automatic test covers this: it needs the game's data and a GPU.
- Evidence. `remaster-work/runs/20261225-h5-dialogue` (`dial2.py`, `cmp.py`, `other.py`). Rollback: revert the commit.

**Next TODO.** The user's opinion on Twinsen in a window. Astra's second part of H5 at 22:20, to be reconciled with this change, then H4 or C1.5.

## 2026-12-25 · C1.5 session, Zoé and the room behind the door

- Started, at the user's request, while C1.4 waits for their opinion. Scope: (1) Zoé, body 26 on its 23 groups, made as Twinsen was; (2) the room behind the bedroom door, cube 1 ("secret scene": target, statue, workbench), modelled whole and baked as the house was. It belonged to phase C2 and is brought forward. The two sprite actors (door, painting) stay for later. By Claude; the art is not given to Astra, as it derives from the game.
- **Both models done; C1.5 stays open** for the bedroom door and the painting, and for the user's opinion.
- Zoé. `zoe.py` (shapes) and `zoe_paint.py` (colours) after the 1997 mesh and two of the game's own drawings: 28,664 triangles, 2048 texture. What she shares with Twinsen moved to `assets/figure.py`, and `blender/twinsen.py` became `blender/figure.py twinsen|zoe`. Twinsen rebuilt with them is byte for byte the installed file.
- Room 1. `den.py`, with `gnome.py` and two new drawings in `look_textures.py` (poster, carton marks). Walls, furniture and bake moved from `house.py` to `house_parts.py`: the house's 935 objects and its depth are identical. The curved wall ends first bulged over the doorway and now follow 1997.
- Engine: no change. It already loads any body or room by number.
- Checks. Zoé in the introduction's dialogue and walking, at 1x and 4x: state differences 0 against 1997. Ten of her thirteen clips looked at in Blender from the front; the other three (214, 216 and 217) have 25 groups and were not. Room 1 with the hero in 16 places at 1x and 4x, plus 1997, and software: state differences 0, and he passes behind the same things. At 1144x480 only the camera differs, as the picture is wider. Out through the door to the bedroom, and in from it with the key from the cabinet: state differences 0.
- Installed in `remaster-work/packs-twinsen`, so `Probar-Twinsen.cmd` shows both. The room's own actors (ball, jug, and what stands on the table) are still 1997's.
- Not run: host tests and `review.py`, as no engine file changed. Not tried in a visible window, nor with SDL3 GPU.
- Evidence. `remaster-work/runs/20261225-c15` (`zoe_close.png`, `habitacion.png`, `room_game.py`, `doorwalk.py`, `enter.py`). Rollback: delete `body_026.hdp` and `room_001.hdp` from the pack folder; revert the commit for the tools.

**Next TODO.** The user's opinion on Twinsen, Zoé and room 1 in a window. Astra's second part of H5 at 22:20. Then H4 or the door and painting of C1.5.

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
