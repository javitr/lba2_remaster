# Little Big Adventure 2 remaster plan

Version 2 · 25 December 2026 · Classic Community `32bd3a6` (`0.14.0-dev`) · Windows x64 · DotEmu data

## Direction

Rebuild the game's rooms, props and characters as new 3D models, drawn by the existing engine, one scenario at a time. The first scenario is Twinsen's house. The original game keeps running underneath: scripts, collisions, animation timing, camera and saves stay as they are, and one key switches between the 1997 picture and the new one.

Version 1 kept every change inside the 1997 picture. The first new effect it added, softer shadows, changed 24 to 51 pixels per frame out of 307,200. That approach was safe and gave us good test tools, but it cannot produce a change a player notices. This version spends the effort on models, materials and light instead.

**What the player should notice in the house:** real lamplight with shadows, rounded furniture and fabric with depth, a sharp picture at the monitor's full resolution instead of enlarged 640×480 pixels, and a Twinsen and Zoé with modelled faces, hair and clothes.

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

## Finished

Phases E (environment), H (HD layer in the engine) and C1.1 to C1.6 (the house), and C3.1 to C3.3, C3.5 and C3.8 to C3.11 (the island) are done. Their cards, the first probe and version 1's tasks are in [remaster-plan-done.md](remaster-plan-done.md): search it by ID, do not read it whole.

## Phase C1 · Twinsen's house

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

**Interiors under way (2026-12-27).** Installed: C7 rooms 10, 11, 12, 78 to 86, 93, 101, 104; C4 rooms 2, 3, 4, 5, 6, 16, 17, 18, 19, 20, 21, 26, 27, 28; C5 rooms 24, 25, 29, 30, 33, 34, 35, 36, 38, 39, 40; C6 rooms 13, 23, 31, 32, 41, 51, 52, 53, 54. **Paused on 28 December 2026** (see the journal); briefs ready: 106, 111, 113, 114 (its script serves 115). Interiors after them: 100, 112, 116 to 119, 121 to 129, 133 to 137, 139 to 194, 202, 207, 210, 214, 215, 217, 218, 220, 221; other numbers are exteriors. Room 1997 data: `py room_ref.py N`.

**C3, brought forward on 2026-12-26 at the user's request.** Both weathers of the island are drawn from `isle_NAME.hdp`.

- [ ] **C3.4 · The other bodies** · the statue, the spaceship, the tent, the dome, the barriers and the party's props still have 1997's shape in new materials.
- [ ] **C3.6 · Cliffs** · hard polygon edges on cliffs; crowns of the round trees a little dark. The seabed and the storm went into C3.8.
- [ ] **C3.7 · Play it** · the start of the game outdoors, on foot, in both weathers.

The next island is cheapest where bodies repeat: 126 are in more than one island.

## Risks

| Risk | Early test | If it fails |
|---|---|---|
| Characters look wrong or generic | C1.4 before any other body | Keep the original proportions with refined normals and materials. Try a hand-modelled or commissioned Twinsen. |
| Paused or partial frames leave old pixels | H1 and H5. The engine redraws only what moved. | Keep a list of current HD objects and redraw the whole HD scene each frame. |
| 1997 pieces clash with new ones | Gate 1 | Switch a room to HD only when it is complete. |
| Original depth is too coarse for new meshes | H1 | Rescale depth within the room. The present value steps once per cell. |
| Project loses momentum | Gate 2 | Every finished scenario remains playable. |

## Checks for every change

- Compare baseline, HD off and HD on with the same input, resolution and clock. Off must match pixels and state. On must match state: positions, animation, flags, inventory, health, camera and timers.
- Rerun both replays. Add a test for drawn flags and a real lightning target before the first outdoor scenario, since neither is covered today.
- Run host tests in groups that can go in parallel. Known failures from the first session stay listed in the journal until fixed.
- Look at the result moving, at normal size, before calling art finished. A still from Blender is not proof.
- Write the journal entry with task ID, evidence, open risks, rollback and next task. A checkbox means verified.
