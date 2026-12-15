# Phase VII-B: environmental quality assurance

Phase VII-B corrects the defects reported after the Phase VII playtest and audits the rest of the production office (`L_DetectiveOffice`) for the same kinds of fault. The reported defects were:

- paintings standing off the walls;
- the clock and candlesticks floating above the mantelpiece;
- loose "beams" above the buildings outside the windows;
- bright seams and pixels at the wall corners.

All corrections are geometric. They move existing actors, remove nine exterior roof slabs, or add opaque backing outside the room.

No changes were made to the following:

- lighting values;
- post-processing and exposure;
- materials of existing meshes;
- furniture choice and composition;
- gameplay;
- global rendering settings.

Three lights moved with the fittings they belong to (the sconce, the desk lamp and the pendant), so B4 is unchanged in look and intensity.

## Backup

| Copy | Location |
|---|---|
| In-engine duplicate | `/Game/Meridian/Backup/L_DetectiveOffice_PhaseVII` (`Content/Meridian/Backup/L_DetectiveOffice_PhaseVII.umap`). Open it in the editor to compare or restore. |
| File copy | `Saved/Backup/VII-B/L_DetectiveOffice_PhaseVII.umap`. Its SHA-256 matches the Phase VII map at commit `4ed3b0b` (`source_commit.txt`). |
| Git | The Phase VII map is also commit `4ed3b0b`. |

## Method

The brief asked for checks on the rendered geometry rather than on pivots, bounds or collision. Every check below therefore runs on the triangles the GPU draws (LOD 0, every material section, world-transformed, with two-sided and translucent sections marked), exported from the editor by `Scripts/VIIB/export_tris.py`. That covers 268 interior actors and 1,420 exterior actors.

| Check | Script | What it does |
|---|---|---|
| Support contact | `contact.py` | For every object, samples the lowest rendered vertices and casts rays down to the first front-facing surface of another actor. Records the minimum and median gap and the support. Wall-hung objects are measured horizontally to the wall behind them. |
| Targeted probes | `probe.py`, `settle.py` | Mantel height map, desk-top items stacked bottom-up, ceiling fittings. |
| Full-footprint intrusion | `intrude.py` | Rendered vertices of other actors inside each moved object's volume. This catches a moulding passing through a canvas where the contact rays did not sample. It found the overmantel case below. |
| Backing visibility | `backing_visible.py` | Rays from reachable eyes to every seam backer face, and through a 3 cm grid over both glass openings (54,912 rays from 26 eyes). Every triangle whose box meets the ray is an occluder. Any first hit on a `VIIB_` box is a failure. Final result: 0 of 29,988 seam-backer rays (17 eyes) and 0 of 54,912 window rays reach any `VIIB_` box (`backing_visibility.json`). |
| Z-fighting | `coplanar.py` | Triangles of different actors that lie in the same plane (within 0.5 mm), face the same way and overlap. |
| Seams and leaks | `behind.py` | Removes the room shell from the triangle soup and casts rays from player eye positions through points on every architectural joint (corners, module joints, wall-to-ceiling and wall-to-floor lines). Records what a crack at that joint would show. |
| Exterior | `exterior.py` | Casts 37,576 rays from 122 reachable eye positions through the two window apertures, ignoring the glass. Lists the 703 exterior actors that can actually be seen, then checks that each one touches the rest of the street, starting from the ground (1.5 cm tolerance). |
| First person | `shotlist.py`, `shots.ps1` | 42 static and 5 moving shots in the **packaged game** through the real player camera: 170 cm eye, 80° FOV, TSR, 1920×1080. Poses are snapped to cells the capsule can actually reach. They cover close range, looking up and down, oblique angles and both windows. The same pose file was replayed before and after the corrections. |

A new inspection mode in `AMeridianPlayerController` drives the shots: `-MeridianShots=<file> -MeridianShotTag=<tag>`. It teleports the pawn, sets the view and waits for TSR and Lumen to settle. Moving shots capture while the pawn is turning or walking. It is a test switch only and has no effect without the argument.

Every candidate found by a script was then confirmed or rejected in the first-person images.

> **Limitation.** An unlit Movie Render Queue pass (`leak_render.py`, magenta and green sky) was tried as an automated leak detector and rejected: the sky dome is not drawn in that pass, so it cannot see sky through a crack. It is kept in `LightStudy` only as a record. The leak verification relies on `behind.py` and the lit in-game shots.

## Defect inventory

Every value is measured on rendered triangles. Before is the Phase VII map; after is the corrected map. The complete per-actor log of applied changes is `applied.json`.

### Reported defects

| # | Actor(s) | Defect (before) | Correction | After |
|---|---|---|---|---|
| 1 | `MS_SM_PaintingLong` (StaticMeshActor_419), `MS_SM_PaintingMedium` (_420), `MS_SM_PaintingSquare` (_421) | North-wall paintings 6.9, 7.3 and 7.0 cm off the wallpaper, with a visible gap and shadow from the side. | Moved +6.5 to +6.9 cm in Y, flat against the wall. | 0.1 cm |
| 2 | `MS_Mesh_Wall_Lamp_01` (_456) + light `MS_Sconce` (PointLight_17) | Sconce backplate 7.55 cm off the wall. | Moved +7.15 cm; the light moved with it. | 0.1 cm |
| 3 | `MS_SM_PaintingMedium` (_443) | The overmantel painting floated 30.7 cm in front of the chimney breast (`MS_Mesh_Fireplace_03`). | Moved +29.6 cm in X, onto the overmantel's raised mouldings. A first move of +30.6 cm set it against the panel, and the mouldings, 0.9 cm proud, cut through the canvas (seen in the first-person shot). | Hangs on the mouldings, 0.1 cm clear |
| 4 | `MS_Mesh_Clock` (_444), `MS_Mesh_Candlestick_01` (_445, _446) | Standing 26–27 cm in front of the mantel shelf at z 141.2. The shelf's front edge is at x≈240, so they hung in the air 141 cm above the floor. | Moved +27 / +26 cm back onto the shelf and down 1.15 cm onto its top (z 139.8). | 0.02 cm on `MS_Mesh_Fireplace_03` |
| 5 | `EXT_Mesh_Roof_01` ×9: StaticMeshActor_13, _136, _259, _548, _671, _794, _917, _1040, _1163 | Thin, almost flat roof slabs (573×421×41 cm, masked) on top of the mansard blocks. Seen from the windows, only their sloped edge strip shows, and it reads as a loose timber beam. 7 of the 9 are visible from reachable positions. | Removed. The mansard blocks, slate courses, dormers and chimneys under them are complete and connected. No replacement asset was added. | Gone from every window view |
| 6 | 11 wall modules (StaticMeshActor_300–310) | Dotted bright vertical line at all four corners between the dado and cornice, and at in-plane module joints. Wall inner faces only touch at the corners, edge to edge; the 20 × 20 cm corner notch behind them was empty, and so was everything behind the walls. Rasterisation cracks therefore show the bright sky dome. | See *Seams and light leakage* below. | No sky behind any joint |

### Further defects found by the audit

| # | Actor(s) | Defect (before) | Correction | After |
|---|---|---|---|---|
| 7 | `MS_Mesh_Newspaper` (_448) | Floated 34.4 cm above the rug by the hearth. Its collision also blocked the player from 18 cells in front of the fire. | Dropped 33.7 cm onto the rug. | 0.02 cm; the hearth is now reachable |
| 8 | `MS_Mesh_Chandelier` (_425) + light `MS_Pendant` (PointLight_20, off in B4) | Ceiling rose 4.3 cm below the ceiling. | Raised 4.31 cm, with its light. | Touching the ceiling |
| 9 | `MS_SM_Desk_01a` (_426) | Claw feet 1.5–2.5 cm above the rug. | Lowered 2.47 cm with everything on it. The feet rest on the rug and press up to 1 cm into its pile where it rucks. | median −0.24 cm (in the pile) |
| 10 | Desk-top items (16 actors; see `applied.json`) | Items floating 0.3–1.4 cm above the desk or their support: `MS_SM_BookPile` 1.43, `MS_Mesh_Table_Lamp` 1.23, `MS_SM_MagnifyingGlass_01a` 0.90 on the ledger, `MS_Memorandum` 0.78, `MS_Mesh_Picture_07` / `MS_Mesh_Manuscript_05` / `MS_SM_BookPile16` 0.63, `MS_SM_Camera` 0.61, `MS_Mesh_Manuscript_04` 0.59, `MS_Blotter` 0.56, `MS_Register` 0.49, `MS_SM_Pipe_01a` 0.30. | Each one lowered by its own gap, bottom-up so stacks follow their supports. `MS_Desk` (desk light) moved with the lamp. | 0.02 cm each |
| 11 | Skirting and dado of adjacent wall modules | Coplanar overlapping trim faces at corners and joints: skirting top z 8.1, dado underside z 83.95. These flicker (z-fight) at a grazing view. | Alternate modules lowered 0.5 mm, the last one 1 mm. | 0 trim pairs (was 12) |
| 12 | `MS_Blotter` / desk top | After settling, the blotter's underside sheet lay in the desk-top plane. | Blotter and camera lifted 1 mm. | No coplanar pair |
| 13 | `EXT_Mesh_Street_light_01` ×4 (StaticMeshActor_1283–1286) | Lamp-post bases 17 cm above the pavement (base z −397, pavement −414). These were the only visible exterior pieces touching nothing. | Lowered 17 cm. | On the pavement |

### Checked and left as they are

| Actor(s) | Finding | Reason left |
|---|---|---|
| `MS_Mesh_Curtain_05/06` | Hems 12 cm above the floor, rod 20–28 cm below the ceiling. | The rod sits on its brackets on the window architrave (checked in `window_frame_*`). A hanging hem is period-correct. |
| Grandfather clock, bookshelf, `MS_Mesh_Fireplace_03` | 3.4–11 cm from the wall. | Freestanding furniture with its rear moulding against the skirting. The gap is not visible from any reachable position. |
| `MS_Ash`, `MS_Mesh_Coals`, `MS_Mesh_Logs` | Interpenetrate in the grate. | Intentional: a banked fire. |
| `MS_SM_BookPile6` (_372) | One book sunk 9.6 cm into the shelf (minimum); median 0.11 cm. | The sunk part is the back edge of a leaning book, behind the uprights. Not visible. |
| `MS_Mesh_Manuscript_02` (_437) | A loose sheet tucked under the notebook and ledger. | Intentional overlap of loose papers; left as composed. |
| `MS_Mesh_PaperFolder`, `MS_Mesh_Table_Lamp`, `MS_Blotter` | Negative minimum gap. | Measured at the folder flap, the lamp's foot ring and the blotter's leather corners, which wrap the edge of what they sit on. Median contact is 0.02–0.56 cm. |
| `MS_Mesh_Book` pairs on the shelves (8) | Coplanar book sides. | Spines pressed together; the shared faces are between the books and cannot be seen. |
| Ceiling module sides / wall end faces | Coplanar. | Hidden inside the joints, behind the cornice. Never rasterised as visible pixels. |
| `MS_SM_PersianCarpet_Big` | Its border dips through the floor plane in a few places. | A 1 mm lift was tried; the dip only moved, from 334 to 1,239 cm² coincident. The lift was reverted. The ring is hidden by the floor and not visible in the floor shots. |
| `MS_Surface` ×2 (rain on the glass) | Coplanar translucent planes. | Translucent sorting, not depth; behind the mullion. No artifact visible. |

## Seams and light leakage

**Cause.**

- The 11 wall modules meet only edge to edge.
- At each corner the east and west inner faces end exactly where the north and south faces end, and the 20 × 20 cm notch behind the joint is empty.
- In-plane joints (north x=0, east y=0, west y=±83.3, south x=0 and ±150) abut in the same way.
- Nothing stood behind the walls, ceiling or floor except the sky dome, 1.5 km away.

Where two triangle edges meet, the rasteriser can leave single pixels uncovered. Through them the camera saw the bright overcast sky, as a dotted line that crawls when the player moves. Lumen and VSM add to it: with no geometry behind the joint, the joint is also lit from outside.

**Corrections, in order of preference.**

1. **Geometry.** All 11 wall modules moved 3 mm into the room, so the inner faces of neighbouring walls now overlap at every corner instead of meeting on an edge. The things fitted in those walls moved with them:
   - the door leaf;
   - both curtains;
   - the rain planes;
   - the two `VI_WindowSoft` window lights.

   The 3 mm loss of room size does not change any route (see *Regression*).
2. **Opaque backing.** Box backing outside the shell: `VIIB_Backing_00`–`15`, folder `VIIB_Backing`, material `M_VIIB_Backing` (near-black, rough). It has no collision and casts shadows. It is placed:
   - 1 cm beyond the outermost trim of the north, east and west walls;
   - above the ceiling and below the floor, ending flush with the window wall's outer face;
   - in the four corner notches between the wall ends.

   The doorway stays open into a closed dark vestibule behind the door, so the doorway keeps its Phase IV clearances and a crack round the leaf shows a dark passage, not sky.

   **The window wall has no backing sheet.** Three versions were tried and each one could be seen through the glass, in the first-person shots or in `backing_visible.py`:
   - a deep slab 13 cm out, seen looking up or down from the window;
   - a flush sheet around the openings, seen at the sides;
   - a flush sheet on the plain end modules, seen at grazing angles.

   The cause is that the window modules have no outer skin: from inside, everything beyond the glass plane can be seen. An earlier 48 cm overhang of the ceiling and floor slabs also shaded the outer window reveals, which looked darker from inside; the slabs now end flush with the wall.

   The window wall's cracks are covered without a sheet:
   - its corners, by the corner fillers;
   - its wall-to-ceiling and wall-to-floor lines, by the ceiling and floor slabs;
   - its module joints, by the seam backers below.
3. **Seam backers.** Each in-plane joint has one, `VIIB_Seam_00`–`20`. They are 4 cm wide and start 0.5 mm behind the wallpaper. Each band uses the wall's own colour (`M_VIIB_SeamPaper` for the paper, `M_VIIB_SeamWood` for the dado and skirting), so a sub-pixel crack shows wall colour rather than black or sky.
   - On the north, east and west walls they fill the joint through the wall's thickness (29.5 cm). Shallower backers left oblique rays through the hollow modules to the sky.
   - On the window wall they sit behind the deeper of the two paper planes (−250.39, the window modules). They stop at y −260, in front of the glass plane, where no sightline through the glass can reach them.
   - A first version used the plain modules' paper plane and stood 6 mm proud of the paper on the pier between the windows, as a visible strip.

No light, exposure, post-process or decorative object was used to hide any seam.

**Verification (`behind_joints.json`).** Rays from five eye positions to 66 points on every joint, with the shell removed:

| Joint | Before: what a crack showed | After |
|---|---|---|
| 4 corners (160 rays) | sky 160/160 | corner backing, 160/160 |
| In-plane wall joints (260) | sky 260/260 | seam backers 252, painting in front 8 |
| Wall-to-ceiling line (70) | sky 70/70 | ceiling backing 70/70 |
| Wall-to-floor line (60) | sky 60/60 | floor backing 60/60 |


**Pixel measurement.** The corner shots were scanned for isolated bright pixels, more than 45 levels above their 7×7 median, in a 120 px strip around the line found in the before image:

| Shot | Before | After |
|---|---|---|
| `corner_ne_up` | 332 | 0 |
| `corner_nw_up` | 92 | 0 |
| `corner_se_up` | 367 | 0 |
| `corner_sw_up` | 640 | 0 |

The first-person corner and seam shots (below, enlarged ×3 and brightened ×2.5 in both halves for the reader) show the result in the game.

## Before and after

Each image shows the same first-person pose in the packaged game, before (left) and after (right). Seam pairs add an enlarged crop, brightened ×2.5 in both halves for the reader only. Numbers refer to the defect inventory.

- **North-wall paintings and sconce (1, 2)**: [`BeforeAfter/paint_north_oblique_w.jpg`](BeforeAfter/paint_north_oblique_w.jpg)
- **Painting from the side (1)**: [`BeforeAfter/paint_medium_side.jpg`](BeforeAfter/paint_medium_side.jpg)
- **Overmantel painting (3)**: [`BeforeAfter/paint_fireplace_side.jpg`](BeforeAfter/paint_fireplace_side.jpg)
- **Overmantel painting, second angle (3)**: [`BeforeAfter/paint_fireplace_side2.jpg`](BeforeAfter/paint_fireplace_side2.jpg)
- **Clock on the mantel shelf (4)**: [`BeforeAfter/mantel_front.jpg`](BeforeAfter/mantel_front.jpg)
- **Mantel from the south (4)**: [`BeforeAfter/mantel_oblique_s.jpg`](BeforeAfter/mantel_oblique_s.jpg)
- **Mantel from below (4)**: [`BeforeAfter/mantel_low.jpg`](BeforeAfter/mantel_low.jpg)
- **West window: roof slabs gone (5)**: [`BeforeAfter/window_w_level.jpg`](BeforeAfter/window_w_level.jpg)
- **East window (5)**: [`BeforeAfter/window_e_level.jpg`](BeforeAfter/window_e_level.jpg)
- **West window looking up (5, backing not visible)**: [`BeforeAfter/window_w_up.jpg`](BeforeAfter/window_w_up.jpg)
- **East window looking up**: [`BeforeAfter/window_e_up.jpg`](BeforeAfter/window_e_up.jpg)
- **NE corner seam (6)**: [`BeforeAfter/corner_ne_up.jpg`](BeforeAfter/corner_ne_up.jpg)
- **NW corner seam (6)**: [`BeforeAfter/corner_nw_up.jpg`](BeforeAfter/corner_nw_up.jpg)
- **SE corner seam (6)**: [`BeforeAfter/corner_se_up.jpg`](BeforeAfter/corner_se_up.jpg)
- **SW corner seam (6)**: [`BeforeAfter/corner_sw_up.jpg`](BeforeAfter/corner_sw_up.jpg)
- **North module joint (6)**: [`BeforeAfter/seam_north_mid.jpg`](BeforeAfter/seam_north_mid.jpg)
- **East module joint (6)**: [`BeforeAfter/seam_east_mid.jpg`](BeforeAfter/seam_east_mid.jpg)
- **Skirting and dado (11)**: [`BeforeAfter/skirting_north.jpg`](BeforeAfter/skirting_north.jpg)
- **Door frame**: [`BeforeAfter/door_frame.jpg`](BeforeAfter/door_frame.jpg)
- **Newspaper by the hearth (7)**: [`BeforeAfter/floor_overview.jpg`](BeforeAfter/floor_overview.jpg)
- **Chandelier (8)**: [`BeforeAfter/ceiling_centre.jpg`](BeforeAfter/ceiling_centre.jpg)
- **Desk and desk items (9, 10)**: [`BeforeAfter/desk_close.jpg`](BeforeAfter/desk_close.jpg)

Three after shots (`paint_fireplace_side`, `corner_sw_down`, `ceiling_centre`) were recaptured at the exact before pose. The shot list aims at object centres, and those objects had moved. The aimed versions are kept as `*_aimed.png` in the shot folder.


## First-person verification

All 47 poses of `Shots/shots.txt` were replayed in the packaged build after the corrections (`poses_after.csv`):

- **Paintings, mantel, desk, shelves and ceiling:** [`Shots/after_static_1.jpg`](Shots/after_static_1.jpg).
- **Corners up and down, joints, skirting, both windows, and the window wall:** [`Shots/after_static_2.jpg`](Shots/after_static_2.jpg).
- **Moving shots, captured while turning and walking:** [`Shots/after_moving.jpg`](Shots/after_moving.jpg) (before: [`before_moving.jpg`](Shots/before_moving.jpg)).

Findings:

- **Corners and joints.** No dotted line, bright pixel or crawling seam at any corner or module joint, at any pitch or while moving. In the before set, all four corners show the dotted sky line.
- **Windows.**
  - The view out is unchanged apart from the removed roof slabs and the lowered street lamps.
  - The window reveals are lit as before.
  - No backing is visible through the glass, looking level, up, down or sideways.
- **Door.** The light specks in the door leaf's panel grooves are identical before and after, although what lies behind the leaf changed from sky to a black vestibule. They are highlights in the leaf's own texture, not see-through.
- **Lighting.** B4 is unchanged in every view. Exposure, sun, window and lamp pools match; the fire flicker and rain streaks differ by frame.


## Regression

The Phase IV and VII collision and navigation tests were repeated on the corrected map (`Scripts/VIIB/regress.py` and `navmap.py`; results in `regress/` and `navmap-after.json`).

| Test | Result against Phase IV / VII |
|---|---|
| Capsule route sweeps (radius 30 and 34 cm) through the room and the open doorway | Identical. |
| Floor probes, furniture dimensions, dialogue marks | Identical. |
| Doorway clearance (rays across the opening, door ignored) | Same clear width (49 of 61 rays) and height (129 of 151). Hit points are 3 mm further in, because the wall moved 3 mm. |
| Seat-height probes | 7 of 8 identical. The desk probe now meets the ledger at 79.96 instead of the notebook at 82.58: the desk group is 2.5 cm lower and the ledger is the top item there. |
| Stop sweeps | 3 of 5 identical. Toward the desk, the hit is 2.5 cm lower (desk lowered). Toward the mantel, the sweep now passes where the candlestick used to float and meets the fire irons at the hearth. |
| Walkable area (10 cm grid, 30 cm capsule) | No cell lost; 30 gained, from 1,044 to 1,074 cells (10.74 m²). The floating newspaper and the clock's collision had blocked the hearth, and the paintings' 7 cm stand-off had blocked a strip along the north wall. |
| Visual-mesh clipping at reachable cells | Newspaper (18 cells) and clock (5) clipping gone. Curtains unchanged (they hang in the window reveals). FireplaceItems and armchair: 3 cells each at the newly reachable hearth edge. Body grazes only; no eye clipping anywhere. |
| Backing and seam backers | No collision (`NoCollision`). None is inside the walkable area. |


## Build

The editor module was also rebuilt, so the editor includes the new `-MeridianShots` inspection mode.


The packaged Windows build in `Builds/Windows/` was rebuilt from the corrected map with the Phase VII command (see `../VII/Report.md`). Packaging succeeded with 0 errors.

## Files

- `Scripts/VIIB/`: every audit, correction and verification script named above. `backing.py` produces the final backing layout and `build_backing.py` builds it in the map.
  - `fix_prod.py`, `build_backing.py`, `fix_lamps.py`, `fix_coplanar.py` and `revert_rug.py` are the edits applied to the production map, in that order.
- `Documentation/Office/VIIB/`:
  - `applied.json`: every change, with actor and offset.
  - `contact_before/after.json`, `coplanar_before/after.json`, `behind_joints.json`, `exterior.json`, `survey.json`.
  - `navmap-after.json` and `regress/`.
  - `BeforeAfter/`: comparison images.
  - `Shots/`: first-person sheets.
- New assets:
  - `/Game/Meridian/LightStudy/Materials/M_VIIB_Backing`, `M_VIIB_SeamPaper`, `M_VIIB_SeamWood`.
  - Audit-only: `M_VIIB_OpaqueBlack`, `MI_VIIB_SkyM/G`, `L_Audit_LeakM/G`, `LS_Audit_LeakM/G`.
