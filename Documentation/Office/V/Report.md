# The Meridian Society • Phase V: Photorealistic vertical slice

[Open the gallery](index.html) · [Metrics](compare.json) · [Asset proposals](proposals.json) · [Cameras](cameras.json) · [Art Review IV](../IV/Report.md)

## Status

Phase V stops refining the whole room. It works only on the detective's desk, the chair, the objects on the desk and the window, in a separate experimental level:

- **Experimental level:** `/Game/Meridian/VSlice/L_DeskStudy`, a duplicate of the approved `/Game/Meridian/Maps/L_DetectiveOffice`.
- **Production level:** not modified. `git status` shows no change under `Content/Meridian/Maps`. The only new content is `Content/Meridian/VSlice/` and the four Megascans under `/Game/Fab/Megascans`.
- **Purchases:** none.
- **Acquisitions:** only the four free Megascans you approved, used only in the slice.
- **Curtain:** the claret material is unchanged in the slice as well.

The result is closer to architectural-visualisation quality on the desk itself, but it is not there yet for the whole frame:

- **Improved:** the scanned desk and chair, the paper details and the corrected glass.
- **Still below the target:** the window view, the green lamp shade and the repeating books. They need assets or materials that are not in the project (see *Diagnosis* and *Recommendations*).

## How the slice was built

All steps are scripts in `Scripts/V/`. They run inside the lab editor through the native MCP server. `py.py` prepends `lib.py` to every step.

1. **Level** (`s1_level.py`). `L_DetectiveOffice` was duplicated to `/Game/Meridian/VSlice/L_DeskStudy` and only the copy was opened. The 196 actors around the desk were listed (`Saved/slice_actors.json`).
2. **Cameras** (`s2_cameras.py`, `s6_macro.py`). Five shots: Wide 24 mm, Desk 50 mm, Brass 85 mm, Chair 35 mm, Window 35 mm. Each shot has two twin cameras, `C_*` (production post-process) and `M_*` (maximum Lumen), with the same 36 × 20.25 mm full-frame sensor, manual focus and manual physical exposure. The wide shots use f/4, 1/30 s, ISO 6400 (EV100 ≈ 2.9, which suits a lamp-lit interior at dusk). Four macro shots use 100 mm, f/8, 1/8 s, ISO 6400. The sequences are `LS_SliceProd`, `LS_SliceMax`, `LS_MacroProd` and `LS_MacroMax`. The settings are in `cameras.json`.
3. **Baseline** (`s3_before.py`). Before any change to the slice, the five shots were rendered at 3840 × 2160 in four configurations (see *Render configurations*). These are the `B_*` frames.
4. **Photogrammetry** (`s4_swap.py`).
   - The production desk (`SM_Desk_01a`) and armchair (`Mesh_Armchair_02`) are hidden in the slice only and tagged `VSliceRetired`, so they can be restored.
   - In their place are *Historic Mansion Desk Wood Old 03* and *Chair Mixed Old 03* (raw variant: 8K base colour, normal and ORM maps, Nanite on).
   - The scanned desk top was 0.9° out of level, so the props floated by up to 2.7 cm. `level_top()` fits a least-squares plane through 84 line traces and corrects pitch and roll. The top is now level to the scan's own relief (80.66–81.27 cm), so every original prop sits where it was.
   - The chair stands 122 cm from the desk, at a working distance.
   - *Chair Mixed Old 07* turned out to be a red velvet wing chair, not leather, and was rejected.
5. **Details, glass and light** (`textures.py`, `s5_details.py`). Everything was generated for this project; no stock textures were used:
   - **Blotting paper:** cotton-fibre teal with mirrored handwriting offsets in iron-gall blue-black, soaked blots and grubby edges.
   - **Desk-top dust:** a deferred decal that is denser in the corners, lighter where sleeves wipe the writing area, with occasional specks.
   - **Ink stain:** an old ink stain with a darker tide line and spatter beside the inkwell.
   - **Envelopes:** two posted envelopes on laid paper, hand-addressed, with a London W.C. postmark dated 9 November 1905 and an invented one-penny stamp design.
   - **Glass:** the vendor glass on the two desk photographs rendered as an opaque white sheet in the Path Tracer, so both frames looked blank. In the slice it is replaced by `M_VS_ThinGlass` (thin translucent, transmittance 0.9).
   - **Lights:** two non-physical fill lights (`MS_ClubBounce`, `MS_Portrait`) are off. The desk lamp is now a period carbon-filament bulb: 16 cd (16 candlepower), 2300 K, 2.5 cm source. The specular scale is 1.0 on every remaining light, so reflections are energy-conserving.
   - **Logs:** the changes are recorded in `changes-details.json`.
6. **Final renders** (`s7_after.py`). The same five shots and configurations (`A_*`), plus the four macros in Lumen, maximum Lumen and PT512 (`X_*`).
7. **Comparisons** (`compare.py`). These produce `Before/`, `Compare/`, `Crops/`, `Stills/`, `Macro/` and `compare.json`. `gallery.py` builds `index.html` and `proposals.json`.

**Two faults found and fixed during the work:**

- **Decal size.** In UE5 `DecalSize` is a half-extent, so the first dust decal box was twice the intended size and printed a pale rectangle on the curtain at desk height. This was found by tracing the pixel back to the actor. The box was halved and every after-render was redone; the first set is kept in `Saved/Reel/V/stale`.
- **Scans not saved.** Interchange imports are not saved automatically, and the four scans were lost when the first editor session closed. They were imported again from Fab's download cache and saved explicitly, and the slice was verified to resolve them before the final benchmark.

## Render configurations

The same cameras and frames were used throughout, at 3840 × 2160 PNG in Movie Render Queue (PIE executor). Texture streaming is off for the maximum and Path Tracer runs. Each time below covers the whole sequence of five 4K frames.

| Configuration | Settings | Before | After |
|---|---|---|---|
| Production Lumen | the project's renderer, camera Lumen quality 2, 8 temporal samples | 21 s | 29 s |
| Maximum HWRT Lumen | hit lighting, final gather/reflection/scene quality 4, full-resolution reflections, probe downsample 8, octahedron 16, VSM 16 rays, Nanite 0.5 px/edge, 16 temporal samples, 96 warm-up frames | 114 s | 231 s (439 s on the first run, with PSO compilation) |
| Path Tracer 512 | 512 spp, 24 bounces, denoiser | 199 s | 201 s |
| Path Tracer 1024 | 1024 spp, 24 bounces, denoiser | 384 s | 392 s |

The macros (four frames) take 25 s with Lumen, 229 s with maximum Lumen and 120 s with PT512.

## Results against the reference

In `compare.json` each configuration is measured against PT1024 for the same frame. MAE is on a 0–255 scale. ">10" is the share of pixels that differ by more than 10 levels. The luminance ratio compares mean luminance.

| Shot | State | Production Lumen | Maximum Lumen | PT512 |
|---|---|---|---|---|
| Wide | before | 4.72 · 7.6% · 0.935 | 4.73 · 7.5% · 0.937 | 0.37 · 0.0% · 0.998 |
| Wide | after | 5.20 · 9.9% · 0.976 | 4.97 · 9.4% · 0.991 | 0.40 · 0.0% · 0.998 |
| Desk | before | 11.09 · 21.6% · 0.924 | 10.87 · 19.5% · 0.907 | 0.21 · 0.0% · 0.998 |
| Desk | after | 5.98 · 18.0% · 1.043 | 5.55 · 16.9% · 1.035 | 0.21 · 0.0% · 0.998 |
| Brass | before | 4.90 · 10.7% · 0.895 | 5.65 · 17.5% · 0.894 | 0.09 · 0.0% · 0.999 |
| Brass | after | 6.70 · 20.6% · 0.897 | 6.53 · 22.1% · 0.930 | 0.10 · 0.0% · 1.000 |
| Chair | before | 0.98 · 0.2% · 1.060 | 0.95 · 0.2% · 1.027 | 0.14 · 0.0% · 0.997 |
| Chair | after | 1.95 · 1.8% · 1.034 | 1.80 · 1.7% · 1.035 | 0.15 · 0.0% · 0.999 |
| Window | before | 4.42 · 10.6% · 0.896 | 4.61 · 10.9% · 0.888 | 0.15 · 0.0% · 0.998 |
| Window | after | 4.50 · 10.7% · 0.888 | 4.70 · 11.0% · 0.891 | 0.16 · 0.0% · 1.000 |

What the numbers show:

1. **PT512 is enough.** With the denoiser, PT512 differs from PT1024 by 0.1–0.4 levels on average and no pixel is off by more than 10. Doubling the samples doubles the time and is not visible.
2. **Maximum Lumen is barely closer to the reference than production Lumen.** In the Wide shot after the changes the MAE is 4.97 against 5.20. It costs 8× the render time. The remaining gap is not a matter of quality settings: it comes from effects Lumen does not reproduce (see *Diagnosis*).
3. **The Desk shot halved its error** (11.1 → 6.0) because the glass fix makes the Path Tracer show the photograph that Lumen already showed. Before the fix, the two renderers disagreed about content, not only about light.
4. **Brass and Chair got slightly worse against the reference.** In Brass, the fills were removed and the desk top under the lamp base is now the scan's leather, so more of the frame depends on indirect light, which is where Lumen differs most. In Chair, the leather chair now fills the frame where there used to be darkness.

## Diagnosis: where each limitation comes from

These come from the 100% crops (`Crops/`) and the macros.

| Area | What the 4K frame shows | Cause | Action |
|---|---|---|---|
| Desk photographs | Before: both frames empty and white in the Path Tracer | **Rendering/material**: the vendor `Mat_Glass` is an opaque sheet for the PT | Fixed in the slice: `M_VS_ThinGlass` |
| Second photograph | In the PT the glass reflects the dusk window and hides the picture; Lumen does not show it | **Rendering**: Lumen does not trace reflections on translucent surfaces. The PT is right (confirmed with a reflected-ray trace that hits `Window01`) | It is a staging choice: turn the frame by about 10° in production |
| Desk | Before: a smooth CG cabriole desk, uniform finish, no wear | **Geometry + material** | Fixed: photogrammetry scan (leather top, nails, worn edges) |
| Scanned desk top | Leather reads lilac-grey under the mixed lamp and window light; little relief at 4K | **Material** (8K scan albedo, but a 6,614-triangle mesh) and **lighting** (cold window light on the left) | Warm the tint of the MI to match the approved palette, or use the *Desk Old 01/02* variants |
| Chair | Before: tufted leather with uniform gloss | **Material + geometry** | Fixed: scanned nailed-leather chair |
| Blotter | Before: flat uniform teal | **Material** (no history) | Fixed: blotting paper with mirrored offsets, blots and dust |
| Desk top | No dust, stains or traces of use | **Material** | Dust decal, ink stain, envelopes |
| Green lamp shade | Reads as opaque plastic with blotchy highlights | **Material**: a single opaque layer, where a cased Emeralite shade has a white inner layer that glows | Not done: needs a two-layer material (Substrate would help here) |
| Curtain | Lumen: saturated claret. PT: lighter, with a pink sheen | **Rendering** (velvet sheen is treated differently) | Material kept as approved; choose which renderer is the reference before touching it |
| Window and street | Lumen blurs the street (raster depth of field); the PT renders it in focus; brick and facade repeat | **Geometry** (facade modules) and **rendering** (depth of field through translucent glass) | Not done: needs a historic window and a new backdrop |
| Books | One atlas repeated | **Geometry + material** | Not done: needs paid assets |
| Macros (Grain, Post) | Lumen is 10–13 MAE from the PT | **Rendering**: raster depth of field and bokeh at 100 mm f/8, and contact light on the nails | For macro work the reference is the PT |

## Substrate and Nanite displacement

The editor was restarted with `-ini` overrides (`r.Substrate=1`, `r.Nanite.Tessellation=1`). The project configuration was not changed and the slice level was not saved in that session. `r.Nanite.AllowTessellation` does not exist in UE 5.9 (the log creates a dummy variable for it). Tessellation depends on the material flag and on `r.Nanite.Tessellation`.

- **Substrate:**
  - **Effect:** on these single-layer materials (paper, leather, wood) it shifts the image by 1–5 levels on average, slightly warmer and darker, with no visible gain in realism. The exception is the paper next to the inkwell in the PT (MAE 11, a tonal shift).
  - **Cost:** the first Lumen job took 65 s against 29 s because of shader compilation. Enabling it for the whole project means a full recompile.
  - **Recommendation:** use it only for the materials that need layers: the cased-glass lamp shade, varnish over wood, wet glass.
- **Nanite displacement** (`M_VS_MSDisplaced`, a copy of `M_MS_Base` with tessellation, 1 cm magnitude, applied to the desk and chair):
  - **Raster:** it changes the image (MAE 9.7 on the Grain macro) but distorts the leather edge and the nail heads. The Megascans height maps describe relief that is already in the mesh, so displacing again doubles it.
  - **Path Tracer:** displacement is ignored entirely (difference 0.00).
  - **Recommendation:** do not use it on these scans. Use it only on tiling surfaces with a calibrated height map, such as the floor, wood panelling or brick, and only for real-time output.

The crops are in `Substrate/` and the numbers in `substrate.json`.

## Standalone performance

The same wide view was measured in both maps (`BugItGo` and a FOV equal to the 24 mm lens) as a `-game` standalone with the editor closed: 1250 frames, the first 300 discarded. The CSVs and `summary.json` are in `Benchmark/`.

| Map · tier · resolution | Mean fps | Median frame | p95 | Median GPU |
|---|---|---|---|---|
| Production · production · 1920 | 126.3 | 7.90 ms | 8.49 ms | 7.40 ms |
| Slice · production · 1920 | 116.8 | 8.56 ms | 9.16 ms | 8.00 ms |
| Production · production · 3840 | 39.5 | 25.30 ms | 26.12 ms | 24.69 ms |
| Slice · production · 3840 | 39.6 | 25.26 ms | 25.98 ms | 24.56 ms |
| Slice · maximum · 1920 | 32.8 | 30.42 ms | 31.66 ms | 29.67 ms |
| Slice · maximum · 3840 | 8.7 | 114.08 ms | 224.76 ms | 113.07 ms |

Performance findings:

- **Scans:** the scans and decals cost about 0.6 ms of GPU at 1080p and nothing measurable at 4K.
- **Maximum tier:** it is not suitable for real time (4× the GPU cost at 1080p) and only makes sense for offline frames, where PT512 is better anyway.
- **Memory:** the three 8K textures per scan take 1.1 GB on disk for four objects. Extending this to the whole room needs the 4K/2K tiers or virtual textures.

## Asset proposals

The full table, with previews, prices for both licences and links, is in the gallery (section 07) and in `proposals.json`.

- **Already installed, free.** Desk Old 03 and Chair Mixed Old 03 are used. Chair Old 07 was rejected (velvet). Cushion Leather Old 01 was not placed.
- **Priority 1, paid, not purchased:**

  | Asset | Personal | Professional | Why |
  |---|---|---|---|
  | [Scanned Antique Books](https://www.fab.com/listings/602d10f9-706b-44fa-9c11-f57f646612b4) | €22.69 | €28.37 | ends the book repetition |
  | [Historic Sash Windows](https://www.fab.com/listings/47be3a08-2396-4428-9e87-17ab4cdbbba2) | €11.33 | €56.76 | a properly built period window |

  Total: €34.02 with Personal licences, or €85.13 with Professional licences (the one to use if the project is commercial).
- **Priority 2, paid:**
  - Old Books 16 (€10.19)
  - AAA Vintage Antique Museum Props (€11.33 / €56.76)
  - Sash Window 12 Pane (€22.69 / €27.24)
  - Wallpaper Materials (€11.33 / €10.19; this changes the approved look)
- **Priority 2, free:**
  - Chesterfield Chair Mixed Old 10
  - Decorative Clock
  - File Paper Stacked 01
- **Not recommended for photorealism:** the complete game-ready kits (DanStudios €45.40–113.54, Leartes €79.47–158.96, Nott Assets €80.60–113.54). They are modular and varied, but they are not photogrammetry.

## Recommendations for extending the quality to the whole environment

1. **Confirm the art direction for the furniture.** The scanned desk is more believable than the approved cabriole desk but plainer. If the cabriole shape is essential, keep it and give it the scan's wear and leather top through materials.
2. **Glass across the whole project.** Replace `Mat_Glass` with a thin-translucent material on every frame, the cabinet glass and the windows. This is free and fixes the Path Tracer.
3. **Physically plausible light across the room.** Switch off the hidden fills, use period bulbs (16 cp, 2100–2400 K), and set specular to 1.0 on every light. Exposure is set by the camera (EV100 ≈ 3), not by auto-exposure.
4. **Books and window first** (priority-1 purchases, €34–85). They are the two largest areas of the frame still made of repeated or flat geometry.
5. **Lamp shade:** a two-layer material (green cased glass over white). This is the place where Substrate earns its cost.
6. **Reference renderer:** PT512 for stills and cinematics (≈40 s per 4K frame on a 4080 SUPER). Production Lumen for real time. Maximum Lumen gives no advantage.
7. **Texture budget:** 4K tiers or virtual textures for scans that never appear in macro shots.
8. **Process:** keep the identical-camera harness (`Scripts/V`). Each extension to a new area gets a baseline, a change and PT/Lumen metrics.

## Deliverables

| Deliverable | Location |
|---|---|
| Separate experimental level | `/Game/Meridian/VSlice/L_DeskStudy` (+ `Materials/`, `Tex/`, `LS_*` sequences) |
| Before and after | `Before/` (PT1024 and Lumen, 5 shots), sliders in the gallery |
| Wide and macro renders | `Stills/` (5 × 4K PT1024 PNG), `Macro/` (4 × 4K PT512 PNG) |
| Asset proposals with previews, prices and links | gallery section 07, `proposals.json` |
| Render configuration comparison | `Compare/`, `Crops/`, `compare.json`, this report |
| Substrate and displacement | `Substrate/`, `substrate.json` |
| Standalone performance | `Benchmark/*.csv`, `Benchmark/summary.json` |
| Recommendations | this report |
| Gallery | `index.html` |

## Reproducing

Launch the editor with `-MeridianLab` and `-ExecCmds="ModelContextProtocol.StartServer 18759"`. Then:

```
python Scripts/V/py.py Scripts/V/s3_before.py
python Scripts/V/py.py Scripts/V/s7_after.py
PYTHONPATH=Saved/RenderTools python Scripts/V/compare.py
python Scripts/V/gallery.py
powershell -File Scripts/V/benchmark.ps1 -Map /Game/Meridian/VSlice/L_DeskStudy -Width 1920 -Tier prod
python Scripts/V/bench_report.py
```

The Megascans live in `/Game/Fab/Megascans` and are excluded from Git (`/Content/Fab/` added to `.gitignore`), like the other vendor folders. If they go missing, `Scripts/V/restore_scans.py` imports them again from Fab and `s0_restore_paths.py` puts them back at the paths the level uses.

## Decision

Approved as a technical experiment, not for integration into the production map. `L_DeskStudy` and all experimental results are kept. `L_DetectiveOffice` stays unchanged and keeps the original Phase IV desk, chair, curtains and cushions. Nothing from the priority-1 list was bought.
