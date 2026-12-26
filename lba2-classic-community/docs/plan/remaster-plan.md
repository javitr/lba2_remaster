# Little Big Adventure 2 remaster plan

Version 2 · 25 December 2026 · Classic Community `32bd3a6` (`0.14.0-dev`) · Windows x64 · DotEmu data

## Direction

Rebuild the game's rooms, props and characters as new 3D models, drawn by the existing engine, one scenario at a time. The first scenario is Twinsen's house. The original game keeps running underneath: scripts, collisions, animation timing, camera and saves stay as they are, and one key switches between the 1997 picture and the new one.

Version 1 kept every change inside the 1997 picture. The first new effect it added, softer shadows, changed 24 to 51 pixels per frame out of 307,200. That approach was safe and gave us good test tools, but it cannot produce a change a player notices. This version spends the effort on models, materials and light instead.

**What the player should notice in the house:** real lamplight with shadows, rounded furniture and fabric with depth, a sharp picture at the monitor's full resolution instead of enlarged 640×480 pixels, and a Twinsen and Zoé with modelled faces, hair and clothes.

## What the probe established

A read-only probe on 25 December tested whether this is possible before planning around it. Evidence is in `remaster-work/runs/20261225-131500-replan`. The tools are in `remaster-tools/assets`.

| Question | Result |
|---|---|
| Can we read the room exactly? | Yes. The house rebuilt from the data matches the engine capture on 97.75% of pixels. The rest falls in three regions: Zoé, Twinsen and a door, which are actors. |
| Is the room modular? | Yes. It is 579 placements of 81 visible block types on a 3D grid, plus one invisible blocking type. |
| Will new 3D geometry line up with the original view? | Yes. The room volume and both characters, drawn with the engine's projection formula, land on their originals. |
| Can Blender show the same view? | Yes. An orthographic camera 30° above the horizon, with heights stretched by 1.0206, matches the engine formula within 0.0002 pixels on 11,322 room vertices. |
| Can characters keep their animation? | Yes for the format. Twinsen (19 bones) and Zoé (23) export to GLB with skeletons. Across five clips every vertex matches the engine's pose math. |
| Is there a safe place to swap a mesh? | Yes, by reading the code. `ObjectDisplay` in [AFF_OBJ.CPP](../../LIB386/OBJECT/AFF_OBJ.CPP) computes bones, screen bounds and visibility first and only then paints polygons in `EntityCreation`. Not yet tried. |
| Can the current build draw it? | The SDL2 build cannot, since it has no GPU surface. The SDL3 build from E4 runs the [existing OpenGL path](../RENDERER.md). Drawing a new mesh there is still untried. |

### Size of the job

| Content | Count | What it means |
|---|---:|---|
| Block types in the house | 81 | 52 are walls, floors, mouldings, stairs, window and painting. 29 are props, which reduce to 18 objects because chairs, armchairs, cabinets, books and paper rolls repeat in several poses. |
| Rooms partly finished by the house kit | 4 | Visible cells already covered: Mr. Paul's house 88%, Miss Bloop's museum 88%, the secret scene 86%, the neighbor's house 84%. The school reaches 44%. |
| Block libraries for all indexed interiors | 18 | 133 indexed rooms use 2,475 block types. Work is done per library, not per room. |
| Character and creature bodies | 469 | Many are outfits and variants. Median 205 points. |
| Exterior objects | 879 | Already 3D, across 14 island files, with a median of 16 to 72 faces. Citadel has 86, and 115 in its second version. |
| Animations | 2,083 | Kept. None are remade. |

A whole-game remake at this quality is a long project. Each scenario must stand on its own, so stopping after any of them still leaves something worth playing.

## Rules

1. **The original decides, the new layer draws.** Bounds, visibility flags, clipping results, collision, camera, scripts, random numbers and saves come from the original data and code. In particular keep `WAS_DRAWN` in [OBJECT.CPP](../../SOURCES/OBJECT.CPP), which scripts and lightning read. New meshes never feed back into play.
2. **Off means untouched.** With the HD layer off, frames and state dumps match the baseline exactly. A missing or damaged asset falls back to the original piece with one log line.
3. **Keep the shapes people remember.** Same proportions, silhouettes, palette families and position of every object. Doors, items and clues stay as easy to find as before. No new props that look interactive.
4. **Art stays private.** Exported references and new models based on the game's designs live in `remaster-work`, outside the checkout, and are never committed or shared.
5. **Protect what works.** The original launcher, build and player saves stay intact. Tests use their own profiles. Follow [AGENTS.md](../../AGENTS.md) for engine code: a new module of its own, an Experimental setting, off by default, no new dependency without approval.

## Development environment

| Place | Purpose |
|---|---|
| `lba2-classic-community` | Engine source. HD code goes on its own branch. |
| `remaster-tools` | Scripts: builds, comparisons, replays, and `assets` for reading and exporting game data. |
| `remaster-work/reference` | Original rooms and bodies as GLB, for modelling over. Regenerate at any time. |
| `remaster-work/art` | Blender scenes, scripts that build models, and textures. This is source material. Back it up. |
| `remaster-work/packs` | Converted assets the engine loads. Rebuilt from `art`. |
| `remaster-work/deps` | Portable tools, kept apart from the toolchain that built the baseline. |
| `remaster-work/runs` | Evidence from every check. |

**Installed tools.** Blender 4.5.10 LTS portable and the SDL3 3.4.18 MinGW package, the version this repository pins, are unpacked in `remaster-work/deps`. Both downloads matched their published SHA-256. The existing MSYS2 is left alone because it built the baseline.

**Units.** One metre in Blender is one brick, 512 world units. A floor cell is 1 m square and 0.5 m high. Y is up in the GLB. The pivot of a block is its lowest cell corner. Characters keep the original pivot, bone order and bone count.

**Names.** `L00_block_054` is the bed in library 0, and `body_000` is Twinsen's first body. Several blocks may point to one model with a rotation, listed in the pack manifest.

```powershell
cd remaster-tools\assets
py export.py room 0                        # room volume, one mesh per block type
py export.py body 0 --clips 0 1 2 3        # skinned body with original animations
py check_glb.py ..\..\remaster-work\reference\body_000.glb 0
py coverage.py 0 1 7 9 15 37               # how far a finished kit reaches

cd ..\..
.\remaster-tools\Build.ps1 -Hd              # SDL3 and OpenGL build, into remaster-work\hd-win64
py remaster-tools\review.py --replay        # 1997 against HD, with state checks and a slider page

$blender = 'remaster-work\deps\blender\blender-4.5.10-windows-x64\blender.exe'
& $blender -b --factory-startup -P remaster-tools\blender\scene.py -- --room 0 --camera 10 9 5 --out remaster-work\art\house.blend
& $blender -b remaster-work\art\house.blend -P remaster-tools\blender\export_model.py -- --out remaster-work\packs\draft
```

These need Python with NumPy, Pillow and SciPy, which the default `py` here already has.

## Phase E · Environment

Sizes are agent working time including builds and checks: S up to 15 minutes, M 15 to 45, L 45 to 90. They are calibrated on the first session, where six tasks budgeted at 4.5 to 8 hours took about half an hour by file times. Your review time comes on top.

- [x] **E1 · Read and export the original art.** Done by the probe above.
- [x] **E2 · Local version control.** Engine work is on the checkout's `remaster` branch. The project folder is a separate local repository for tools, launchers and journal. Game data, player folders and art are ignored. Nothing is pushed.
- [x] **E3 · Blender workspace.** `scene.py` builds a scene with the matched camera, room reference, characters and a 1997 capture as background. `export_model.py` returns models by name. Twinsen's walk and Zoé's idle play within 0.001 units of the engine poses, and 80 exported blocks come back unchanged.
- [x] **E4 · SDL3 build with OpenGL.** Software mode is pixel-identical to the original in the three scenes. OpenGL keeps the same game state in every scene and in both replays, at 1× and 4×.
- [x] **E5 · One-command review page.** `review.py` runs everything hidden and in parallel in about 15 seconds. It fails on a changed state, a silent fallback to software or a capture that is not the OpenGL picture. `LBA2_CAPTURE_SCALE` lets captures show 2560×1920.

**Limits found.** `GpuScene` works from the 640×480 view and gains detail through `RenderQuality`, up to 4×, so use that for the house. Higher engine resolutions use a different interior scaling that `GpuScene` does not support. At 4× a thin dark outline appears where the engine pastes a 1997 wall over Twinsen. H2 removes that paste.

## Phase H · HD layer in the engine

Built and proven with one lamp and one character before any mass production. New code lives in its own module beside the GPU renderer.

- [x] **H1 · Draw one real model in the room** · done 2026-12-25
  Convert GLB to a small binary format offline, so the engine needs no new library. Replace the floor lamp, block 30, which stands in four places. Use `x + z` as depth: it orders any two points on the same screen pixel correctly and extends `GpuRenderer_IsoWorldZO`, which already gives bricks their depth. **Done when** the lamp is correctly hidden by, and hides, neighbouring bricks in all four places, stays put when the camera moves, and state dumps match.
  Built as setting `HdScene`, off by default ([RENDERER.md](../RENDERER.md)). The room's camera never turns, so a prop is baked by projecting its Blender render onto its own mesh (`bake_model.py`, `pack_models.py`) and goes straight to the pack, with no GLB between. One bake serves all four lamps, and its glow does not reach the 1997 bricks around it.
- [x] **H2 · Walls in front of characters** · done 2026-12-25
  The engine hides actors by pasting 1997 wall pixels over them. Under HD, use depth instead, for bodies, sprites and doors. **Done when** Twinsen passes behind each wall, the bed and the staircase without 1997 pixels appearing or limbs showing through.
  Compared with the paste in 137 interiors, most of the pictures are the same. Most of the rest are places where 1997 cut into an actor or let a shadow climb a wall. The thin outline at 4× is gone.
- [x] **H3 · A skinned character** · done 2026-12-25
  Feed the engine's bone matrices to an HD mesh. First use the exported original Twinsen as a test asset. **Done when** that copy covers the original silhouette within one pixel in idle, walk, run, jump and throw. This proves the skeleton before anyone models a new body.
  A GLB with one joint per group goes through `pack_body.py` to `body_NNN.hdp`, with up to four groups a vertex, so C1.4 can have smooth joints. In 152 frames of the five animations, from two sides, the copy's outline is within one pixel at 1×. At 4× one frame has a ball of hair a quarter of a pixel over, and the polygons never are.
- [x] **H4 · Light and shadow** · done 2026-12-25
  Linear colour, one soft main light, warm lamps placed from block positions, shadow maps, contact shading and antialiasing. Replaces the old lamp and contact shading tasks. **Done when** a walking character casts and receives shadows, nothing accumulates between frames, and frame time is measured on the desktop at 3440×1440.
  The room's bake now also says how much of each texel is key light, and what light reaches each cell of the grid (`house.py --light`, pack version 3). Bodies take that light, cast one soft shadow from the key and darken the floor under them. Lamps light characters but cast no moving shadow. At 3432×1440 with Twinsen and Zoé, 2.5 ms a frame, 0.8 before. Smooth edges come from `RenderQuality`; at 1× they are still stepped.
- [x] **H5 · Everything that covers the scene** · M · needs H2 and H3
  Fades, lightning palettes, dialogue, inventory, behaviour menu, cutscene bars, transparent sprites and pause. Done, 2026-12-25: the room shows behind the cutscene bars as they open, and no 1997 rows stay; actors, doors and the speech bubble stay visible during dialogue; menus, pause, inventory, found objects and fades keep the HD room and its characters behind them. The behaviour menu is captured and right, a lightning flash whitens the room and leaves the black black, and transparent sprites mix with the HD colours. HD pixels have no palette index, so any effect that reads one needs its own handling or a clean fallback. **Done when** each is captured in the house and none shows stale or missing pixels.
- [x] **H6 · Instant switch** · S · needs H2
  A key and a setting toggle 1997 and HD in play. **Done when** switching mid-walk changes only the picture and both launchers still work.
  Done 2026-12-25: top-row 8, or Display → HD interiors. Written by GPT 6.3 Astra, reviewed by Claude.

**Gate 1, after H1 and H2.** If mixing HD models and 1997 bricks looks poor, finish the entire house before showing HD at all. If depth cannot be made reliable through the current OpenGL path, try the SDL3 GPU backend once. If that also fails, stop and rethink before producing art.

**Assessment, 2026-12-25.** Depth is reliable through OpenGL, so SDL3 GPU is not needed. The lamp is far sharper than the bricks beside it and lights nothing around it, so the mix shows. Recommendation: finish the house before showing HD. The user agreed, and the room is finished (C1.2, C1.3).

## Phase C1 · Twinsen's house

- [x] **C1.1 · Choose the look** · chosen 2026-12-25
  Handmade miniature materials with warm, realistic lamp light, a little brighter than the realistic test. The bed is the exception: dark varnished wood, woven blanket and plain pillows. `look_test.py --style house` is the reference for colours, materials and light. Every new model is compared with that picture.
- [x] **C1.2 · Shell** · done 2026-12-25
  Floor, wallpaper, stone, stairs, window and the moulding profile. The 22 moulding and curved-end blocks come from one profile swept along paths. **Done when** all 52 structural blocks have a model and no seams show at 4×.
  Changed on the way: the room is modelled whole (`house.py`, `house_kit.py`) and baked as one picture with a depth for every pixel (`pack_room.py`), because the view never turns and no zone changes this house's blocks. There are no seams to hide, and lamps light the floor and walls. The engine's block packs from H1 became room packs, and `bake_model.py` and `pack_models.py` are gone. A room whose blocks change during play needs one bake for each state, or falls back to bricks.
- [x] **C1.3 · Furniture and objects** · done 2026-12-25
  18 objects covering 29 blocks: cabinet, floor lamp, wall lamp, candle, armchair, chair, books, shelf, bed, plates, table, open book, bowl, glass, vase, wallpaper rolls, paint bucket and ladder. **Done when** each keeps its footprint and reads correctly at normal game size.
  Part of the same bake. The painting in the hall and the bedroom door are actors and stay 1997 until C1.5.
- [x] **C1.4 · Twinsen** · L, several rounds · needs H3 and C1.1
  New mesh for body 0 on the original 19 bones, with smooth skinning at the joints. This is the hardest art in the phase. Work from the exported mesh to keep the proportions. **Done when** idle, walk, run, jump, throw and hit show no broken joints, and you recognise him at once.
  Round 1, 2026-12-25: a first model stands and moves in the engine in all six animations.
  Round 2, same day: the face follows the user's pictures, without eyebrows and with heavy eyelids. It waits for the user's opinion.
  Round 3, same day: the user approved the face, and the eyes look ahead.
  Round 4, same day: the hair no longer pinches, the waist bends as one and the dots on the trousers are gone. All six animations hold. The user has seen him in play and likes him, 2026-12-26.
- [x] **C1.5 · Zoé and doors** · L · needs C1.4
  Body 26 on 23 bones, and the two sprite actors (100, the bedroom door, and 101, the painting in the hall) as models. **Done when** dialogue and door movement match the original timing.
  Zoé, 2026-12-25: a new model with her fair lock, green slippers and red one-piece stands, talks and walks in the engine, with the game's state unchanged.
  Door and painting, same day: both are modelled and lit in the house, the painting with its two faces (101 and 102). The door slides and the painting turns with the 1997 timing, state unchanged.
- [x] **C1.6 · Lighting pass** · done 2026-12-26
  Set lamp strengths for the bedroom, nursery, living room, library and stairs. **Done when** exits and items are as visible as in 1997 in side-by-side captures.
  The study and the entrance got a soft warm light; medians are within 5% of 1997's in three views.
- [ ] **C1.7 · Play it** · M · needs everything above and H5
  Start a new game in a test profile, explore every room, talk to Zoé, open the inventory, save, load, leave and return. Repeat both replays. Then publish `Play-LBA2-HD.cmd` with its own profile.

**Gate 2.** You play the house in HD and decide whether the result justifies continuing. The measured time per block, prop and character replaces the size guesses for the next scenarios.

## Later scenarios

Each reuses the previous kit and ends with the same playable check. Order follows the start of the game and the amount of reuse.

From C2, the secret scene (room 1, behind the bedroom door) is done, 2026-12-25, brought forward at the user's request. `den.py` lays it out with the walls, furniture and bake that `house_parts.py` shares with the house. Its actors stay 1997.

| Phase | Scenario | Contents | New work |
|---|---|---|---|
| C2 | Houses that share the kit | Secret scene, Mr. Paul, neighbor, Miss Bloop's museum | About 20, 6, 15 and 36 block types, with overlap between rooms, plus residents |
| C3 | Citadel Island outdoors | Street, tavern front, harbor, both weather versions | 86 and 115 objects, minus those the two files share, terrain and sea materials, vegetation, rain, moving sky |
| C4 | Citadel interiors | Tavern, cellar, baggage claim, school, sewers, Tralu caves | Libraries 1 and 2 (378 block types), townspeople, creatures |
| C5 | Desert Island | Hacienda, baths, Temple of Bu, town outdoors | Libraries 3 and 5 (281 block types), 106 objects |
| C6 | Emerald Moon and Esmer bases | Bases, shuttles, moon surface | Libraries 4 and 6 (198 block types), 30 to 60 objects |
| C7 | Zeelich | Otringal, palace, casino, islands, mines, Mosquibees, finale | The remaining libraries and more than half of the exterior objects |

**C3, brought forward on 2026-12-26 at the user's request.** Both weathers of the island are drawn from `isle_NAME.hdp`.

- [x] **C3.1 · Engine** · terrain, scenery, sea, sky, wind, sun shadows and street lamps in true colour, with the same switch as the house.
- [x] **C3.2 · Ground and sea** · new materials for all nine cubes, lawn and flowers where 1997 painted them.
- [x] **C3.3 · First models** · 7 plants, 18 pieces of street furniture, 27 house bodies: 47 of the island's 86 bodies in the storm.
- [ ] **C3.4 · The other bodies** · the statue, the spaceship, the tent, the dome, the barriers and the party's props still have 1997's shape in new materials.
- [x] **C3.5 · Townspeople and the Dino-Fly** · done 2026-12-26: 98 bodies smoothed and repainted from their 1997 meshes, the Dino-Fly modelled by hand.
- [ ] **C3.6 · Cliffs** · hard polygon edges on cliffs; crowns of the round trees a little dark. The seabed and the storm went into C3.8.
- [ ] **C3.7 · Play it** · the start of the game outdoors, on foot, in both weathers.
- [x] **C3.8 · Water, wind, sky and places** · the user's notes on the island: a sea with real waves, shallows and foam, gusts in place of even waves in the leaves, painted skies, and places that open in the middle of a real game.
- [x] **C3.9 · Faults seen in play** · sea missing in far island cells, the museum's tower still with 1997's roof, shop signs in relief instead of flat.
- [ ] **C3.10 · Faces of the adults** · real eyes, noses and mouths for the tall people and the tube ones, which keep the plain marks of 1997.
- [ ] **C3.11 · Paths** · the rows of stones that edge the streets in 1997, as hewn kerbs with grass at their foot (done); a new paving with grass in its joints and a stone texture for the kerbs (Sol).

The next island is cheapest where bodies repeat: 126 are in more than one island.

## Risks

| Risk | Early test | If it fails |
|---|---|---|
| Characters look wrong or generic | C1.4 before any other body | Keep the original proportions with refined normals and materials. Try a hand-modelled or commissioned Twinsen. |
| Paused or partial frames leave old pixels | H1 and H5. The engine redraws only what moved. | Keep a list of current HD objects and redraw the whole HD scene each frame. |
| 1997 pieces clash with new ones | Gate 1 | Switch a room to HD only when it is complete. |
| Original depth is too coarse for new meshes | H1 | Rescale depth within the room. The present value steps once per cell. |
| Project loses momentum | Gate 2 | Every finished scenario remains playable. |

## Earlier tasks

The first version is archived in `remaster-work/remaster-plan-v1.md`. Its finished work stands: A1 to A4 give captures, launchers, builds and replays that this plan depends on, and S1 and S2 stay available in `Play-LBA2-Shadows.cmd`.

| Old tasks | Now |
|---|---|
| S3, I2, I4 · shadows and lamp in the 1997 picture | Replaced by H4. Do not start them. |
| I1 · map the room | Done by E1. |
| I3, T1–T4 · repaint tiles and textures | Replaced by C1.2 and C3 materials. |
| M1–M5 · replacement models | Replaced by H1, H3 and C1. |
| G1, G2 · SDL3 and GPU comparison | Now E4. |
| G3, P2, P3 · street light, rain, water | Move to C3. |
| P1, P4, P5 · dialogue readability, inventory icons, audio check | Still optional and independent. |

## Checks for every change

- Compare baseline, HD off and HD on with the same input, resolution and clock. Off must match pixels and state. On must match state: positions, animation, flags, inventory, health, camera and timers.
- Rerun both replays. Add a test for drawn flags and a real lightning target before the first outdoor scenario, since neither is covered today.
- Run host tests in groups that can go in parallel. Known failures from the first session stay listed in the journal until fixed.
- Look at the result moving, at normal size, before calling art finished. A still from Blender is not proof.
- Write the journal entry with task ID, evidence, open risks, rollback and next task. A checkbox means verified.

**Next task:** the user's opinion on the new light in a window (C1.4, C1.5), then C1.6.
