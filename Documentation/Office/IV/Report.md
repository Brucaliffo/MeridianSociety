# The Meridian Society • Art Review IV: Photographic pass

[Open the visual review gallery](index.html) · [Asset audit](audit.html) · [Final inventory](../../Fab/office-inventory.json) · [Licence manifest](../../Fab/source-licences.json) · [4K film](Meridian-IV-UHD.mp4)

## Status

Phase IV builds on the approved Review III composition. The production level is `/Game/Meridian/Maps/L_DetectiveOffice`. The layout, colour palette, claret curtains (`MI_Meridian_Claret`) and cushion finish (`M_Bottle`) are unchanged. Gameplay was not implemented. Nothing was purchased, no new licence terms were accepted and no Megascans assets were downloaded.

The aim was a frame that could pass for a photograph, and the room is not there yet. The biggest gains are in paper, leather, exposure and the window view. The fire, the repeated stock textures and some low-detail props still look like computer graphics (see *Remaining limitations*).

## Backup and recovery

`ApprovedIII.zip` holds the pre-edit `Content/Meridian` (48 entries), the Review III `office-inventory.json` and `source-licences.json`, and `init_unreal.py`. Its CRC passes. To roll back, close the editor and move the current `Content/Meridian` to a private folder. Then extract the archive somewhere temporary and put its `Meridian` folder back at `Content/Meridian`. Restore the two JSON files to `Documentation/Fab`. Leave the vendor folders alone, because their bytes are identical to Review III (see *Inventory*). Zip archives are ignored by Git, so keep a private copy.

## Asset audit

`audit.json` is the approved input and `current.json` is the final level. Both list every static mesh placement with triangle count, LOD count, applied materials and the resolution of each exposed texture. Unreal read these values. `Scripts/IV/catalog.py` groups the placements and grades each group on geometry, surface, period fit and close-up suitability. The results are in [audit.html](audit.html), `current-rated.json` and `audit-rated.json`.

The final level has 1,660 static mesh placements in 107 groups, using 72 unique meshes. 1,433 of the 1,696 actors are `EXT_` street pieces that are only seen through the glass. Three groups qualify as hero: the new ledger leaf, the case sheet and the carved desk. The weakest groups for close-up work are:

- **Stock manuscripts and newspapers** (`Mesh_Manuscript_*`, `Mesh_Newspaper*`). The print goes soft and the text is unverified. Replace them in macro shots.
- **Book spines** (`SM_BookPile*`, `Mesh_Book`, `SM_Bookshelf_Double`). One atlas repeats along every shelf.
- **Facade modules** (`Mesh_Window_01`, `EXT_*`). The brick courses and paint repeat.
- **Logs and coals** (`Mesh_Logs`, `Mesh_Coals`). The geometry is low-poly. In close-up the wood reads as pale and glassy (see the Embers crop).
- **Modular shell** (`SM_Vintage_*`). The wall relief is flat and the wallpaper repeats at room scale.

The owned Fab library was checked again (`shortlist.json`). None of the owned packs has better replacements for these groups than what is already installed. The six packs inspected in Review III remain the full owned set that fits the period. Replacing these groups needs new acquisitions, and purchases need approval (see *Recommended asset replacements*).

## Work done

Eight scripted passes ran on the production map. Each one was rendered on the same 12 cameras in `LS_Plates` and reviewed before the next. The renders are `V1`–`V8` in `Saved/Reel`, at 1080p, with partial 4K checks in V4.

1. **Camera and light.** Manual physical exposure on every MS_ camera (ISO 12800, 1/48 s, f/4–7.1) with manual focus distances. Lumen final gather and reflection quality raised to 2. Kelvin colour temperatures and contact shadows on the room lights (`lighting.json`, `camera.json`). Renderer: hardware ray tracing, hardware Lumen, Lumen reflections, Virtual Shadow Maps, Path Tracer enabled (`renderer.json`).
2. **Paper.** The flat paper props were replaced with generated meshes that have folds, curl and real sheet thickness. `SM_LedgerLeaf` is an open register spread and `SM_CaseSheet` is a loose case sheet. Both have new art: `T_Registry` (4096 × 3072, two dated ledger pages) and the Review III memorandum. The materials are `M_Register` (fibre) and `M_Laid` (laid paper).
3. **Surfaces.** New materials for quarter-sawn walnut with pores and edge wear (`M_QuarterSawn`), worn brass with oxidation in recesses and polish where hands touch (`M_BrassWear`), desk leather (`M_Oxblood`, `MI_DeskHide`) and the lamp's green glass (`M_Emerald`). World-space grunge was kept at low amplitude to avoid the procedural look.
4. **Window and street.** Animated rain run-off on the panes (`M_Runoff`, three layers of drops at different speeds) and a wind-driven squall layer (`M_Squall`). Five interior-room variants were added behind the street windows (`M_Interior0`–`4`), along with Portland stone and wet slate. Together these break up the repeated facade.
5. **Fire and atmosphere.** The flame was rescaled. Cinders were rotated and scaled at random so they no longer read as copies. Ash (`M_Ash`) and an ember bed (`M_EmberBed`) were added. Volumetric fog extinction and start distance were tuned so the room air reads as haze, not smoke.
6. **Instance tuning.** Bank-lamp brass (`MI_Bank`), burnished trim (`MI_Burnished`), charred wood (`MI_Char`) and desk leather were tuned. Book bindings were varied. Attic and blind details were added to the street.
7. **and 8. Balance.** The Lumen diffuse colour boost was trialled at 1.09 and settled at 1.04. Shadow casting was removed from the table-lamp mesh so its own shade no longer blocks the bulb's light.

**Close-out fix.** The register texture showed `?` in place of the middle dot and the apostrophe in "LINCOLN'S INN FIELDS". This came from an encoding fault in `ledger.py`. The text now uses Unicode escapes, the texture was regenerated and reimported over `T_Registry`, and every final deliverable was re-rendered after the fix.

## Deliverables

| Deliverable | Location |
|---|---|
| Updated production level | `/Game/Meridian/Maps/L_DetectiveOffice` and `/Game/Meridian/Review04` |
| Before/after with identical cameras | `Before/*.jpg` (Review III state, VBase) against `Stills/*.png`, with sliders in the gallery |
| Twelve 4K cinematic stills | `Stills/` (3840 × 2160 PNG, 4 temporal samples) |
| Material close-ups | `Closeups/` (100% crops): paper, leather, velvet, brass, clock, walnut, rain glass, embers, wallpaper |
| Lumen versus Path Tracer | `Compare/`, `compare.json` |
| 4K cinematic film | `Meridian-IV-UHD.mp4` (3840 × 2160, 24 fps, 28 s, 672 frames, H.264 CRF 14), `video.json` |
| Standalone benchmark | `Benchmark/1080p.csv`, `Benchmark/2160p.csv`, `Benchmark/summary.json` |
| Inventory and licence manifest | `../../Fab/office-inventory.json`, `../../Fab/source-licences.json`, `inventory-summary.json` |
| Gallery | `index.html` |

## Verification

The regression checks were repeated on the final map. The capsule route sweeps (radius 30 and 34 cm, 184 cm tall), the door, the floor probes, the seat heights, the stops, the dialogue marks and the furniture dimensions are all identical to the approved baseline in `../Textiles`. Map Check reported 0 errors and 0 warnings, and no placed mesh is missing its static mesh. The curtain and cushion materials match Review III. Only the leather seating changed: `MI_Meridian_Chester` became `MI_DeskHide` and `M_Club` became `M_Oxblood`.

The dependency closure has one unresolved soft reference, `/Game/ArchVis/Mesh/Test/Round_Table`. It was already present in Review III and nothing in the level shows it.

## Lumen and Path Tracer

The comparison uses camera `MS_Plate0`, frame 0, at 1920 × 1080. Lumen ran with 4 temporal samples; the Path Tracer ran at 256 and 512 spp. Two regions are masked out: the fireplace opening, because Niagara particles are not path traced, and the desk photographs, which come out blank in the Path Tracer.

| Measure | Value |
|---|---|
| Mean absolute difference, Lumen vs PT512 | 4.63 / 255 |
| Pixels differing by more than 10 levels | 8.7% |
| Lumen mean luminance as a share of the reference | 0.92 |
| PT256 vs PT512 | 0.58 / 255 (converged) |

Lumen is about 8% darker overall. The largest gaps are:

- **Right-hand wall near the sconce:** Lumen gets 0.56 of the reference luminance. Lumen loses part of the sconce's near-field indirect light and the bright shade's own emission.
- **Window:** 0.90, and 24% of pixels differ by more than 10 levels, from the translucent rain layers and the glass.
- **Rug:** Lumen is 1.13× brighter, from extra diffuse bounce on the saturated pile.

The bookcase and hearth surround agree within 1–9%. A Path Tracer reference can't judge the fire, the rain sheets, the volumetric fog or the photographs, so judge those on the Lumen frames only.

## Standalone performance

The benchmark ran uncooked in `-game` standalone. Hardware: RTX 4080 SUPER (driver 610.88), i7-14700K, D3D12 SM6. Settings: hardware ray tracing on, native 100% screen percentage, no upscaler, VSync off, camera `MS_View`. Each run captured 1,500 frames and the first 300 were discarded. The camera was static while rain and fire animated. The lab editor was closed before the runs.

| Resolution | Mean fps | Frame median | p95 | p99 | GPU median | Game thread |
|---|---|---|---|---|---|---|
| 1920 × 1080 | 106.2 | 9.40 ms | 9.97 ms | 10.22 ms | 8.90 ms | 1.47 ms |
| 3840 × 2160 | 31.9 | 31.29 ms | 32.39 ms | 33.38 ms | 30.73 ms | 1.60 ms |

The GPU is the limit at both resolutions. At 1080p the room holds 60 fps with about 40% headroom. Native 4K does not reach 60. TSR at a 50–67% screen percentage would be the normal route to 60 fps at 4K, but that was not measured. These figures are not a cooked build and include no gameplay load, characters or audio. Per-pass GPU timing was not in the capture; `-csvCategories=GPU` would add it.

To repeat: close the editor and run `Scripts/IV/benchmark.ps1 -Width 1920` and `-Width 3840`. Copy the newest `Profile(*).csv` from `%LOCALAPPDATA%/UnrealEngine/5.9/Saved/Profiling/CSV` into `Benchmark/` and run `python Scripts/IV/bench_report.py`. The automatic screenshot fires on the first frame, during the camera cut, so it is motion-blurred and has no value as an image.

## Inventory and licences

`Scripts/IV/inventory.py` hashed the 469 packages in the closure of the map, `LS_Plates` and `LS_Meridian_Rain`. That is 1.76 GB in total: 49 project-owned packages, 248 Victorian House, 87 Vintage Room, 65 SICKA Mansion and 20 Fabric Collection. Every vendor package is byte-identical to the Review III inventory. 24 project packages under `/Game/Meridian/Review04` are new, and the map is the only modified package. The licence manifest is now at revision 04 with updated package counts, and it notes that this phase made no acquisitions.

## Remaining limitations

These are listed from most to least visible.

1. **Fire.** The flames are a looping flipbook sprite with visible soft edges at 4K. In close-up the logs read as white and glassy, not charred. This is the clearest sign of a render.
2. **Repeated stock textures.** The wallpaper motif, the book-spine atlas and the rug pattern repeat at room scale. The rug is still saturated and flat; it has no pile height or wear path.
3. **Street.** The facade has more variety now, but the brick and sash modules are still recognisable. The street has no parallax depth beyond the first facade and no activity: no figures, no cab, no moving light.
4. **Lumen versus reference.** The sconce corner is too dark and the window is too uniform (see above).
5. **Small props.** The camera, gramophone, inkwell and table lamp have reasonable silhouettes, but their topology is light and their exact 1905 models are unverified. The manuscripts and newspapers go soft at macro distance.
6. **Fabric and leather.** The velvet reads as sheen, not fibre. The Chesterfield and desk chair need stronger compression folds at the seat and arms.
7. **Path Tracer coverage.** The desk photographs render blank. The fire and the translucent rain layers have no reference.

## Recommended asset replacements

None of these are owned. Each one needs approval before acquisition.

- **Fire:** a volumetric or simulated fire with a scanned split-oak log and coal set.
- **Books:** a high-detail leather-binding kit with individual spines, so the shelves can be built from varied single volumes.
- **Rug:** a scanned Persian or Turkish rug with pile displacement and a worn traffic path.
- **Wallpaper:** a scanned or hand-authored late-Victorian design with roll seams, joins and staining.
- **Street:** a surveyed London terrace facade kit in brick, stucco and sash, or a photogrammetry street plate for the far depth layer.
- **Small props:** photogrammetry scans of period props (folding plate camera, inkstand, brass desk lamp, papers).
- **Megascans:** these are now distributed through Fab. Check each asset's licence terms before using it. Good fits are wood floor, brick, slate, soot and dust decals, and paper. None were added in this phase.

## Scripts

All scripts are in `Scripts/IV`.

- **Runner:** `run.py` runs inside the lab editor when it receives `-MeridianLab` and an `art4` request. Without a ticket it repeats the original render batch. With `Saved/Art04.json` set to `{"step":"close"}` it runs the close-out instead.
- **One-time history:** `pass1.py`–`pass8.py` record the edits made to the map. Do not replay them on the finished map.
- **Close-out and render helpers:** `close.py` reimports the texture, dumps the audit, runs the regression checks and queues the final renders. `queue.py` builds the sequences and submits renders. `ledger.py` generates the register texture.
- **Host-side tools:** `inventory.py`, `encode.py`, `deliver.py`, `bench_report.py` and `catalog.py`. Run them from the project root with `PYTHONPATH=Saved/RenderTools`.
- **Final renders:** in `Saved/Reel/F*`, which Git ignores.
