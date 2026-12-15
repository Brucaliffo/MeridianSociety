# The Meridian Society • London, 9 November 1905

[Open the full-resolution review gallery](index.html) · [Final inventory](../Fab/office-inventory.json) · [Licence labels](../Fab/source-licences.json)

## Opening the room

Open MeridianSociety.uproject in Unreal 5.9. The editor startup path is /Game/Meridian/Maps/L_DetectiveOffice. The earlier validation map is still /Game/Validation/Room and remains the game default. Pilot MS_View for the review composition. The game module and input configuration were left alone. There is a player start but no gameplay implementation.

This office occupies a 600 × 500 cm footprint. Its ceiling plane is approximately 340 cm above the floor, with moulding extending lower. The fictional case, address and names are art direction for this review. A wet, frosted window texture stands in for exterior depth. The moisture is static.

## Acquisition and evaluation

The four addable packs went to a separate blank LibraryReview project through UE 5.9's native FabToolset.FabToolset InstallFabListing. The first test was Office Scene. Only signed-in My Library records marked owned were used, with the supplied unreal-engine asset_pack options. A handed-to-editor result means queued. The textile queue cancelled once and was restarted separately. Epic Games Launcher created the two complete projects in Documents/Unreal Projects, outside the repository. Their original Content folders were copied to staging under their original mount paths. No source project settings, controllers or marketplace game modes were migrated.

The following observations come from opening the actual demo maps and inspecting UE package thumbnails, geometry and material previews. Staging loads do not preserve every seller-specific rendering setting. The project versions below identify the source distributions.

| Source | Staging inspection | Decision |
|---|---|---|
| Vintage Room, 5.8 | Showcase has convincing dark wood, inset windows, matching panel tops and wallpaper. The source shot is underlit. Wall runs of 150 and 300 cm and 300 cm ceilings are practical for resizing. Some objects belong to much later decades. | Primary shell, carved desk, camera, pipe, tables and case. 87 packages. |
| Modular Victorian House, 5.8 | Demonstration_Map resolves in 5.9. A strong warm and cool light split, fire effects and period clutter. The large room shells are less convenient here. Several small props have modest topology and readable wear. | Hearth, lamps, chair, framed photos, manuscripts, individual volumes and fire. 194 packages. |
| SICKA MANSION, 5.9 | MAP_Mansion has dark carved timber, reflective brass, heavy drapery and atmospheric pools of light. Some assets are substantially oversized. The unscaled double bookcase is about 375 cm tall and the single tufted seat is 166 cm wide. | Scaled shelf, piled books, leather seating, rug, picture, gramophone and longcase clock. 66 packages. |
| Office Scene, 5.8 | The tests level shows clean hard surfaces and some 4096 px source textures. Its white desking, thin fixtures and swivel chairs read as contemporary. | Rejected after inspection. |
| Mediterranean Rustic Interior, 5.8 | Mediterranean has bright plaster, natural materials and a convincing daylight study. Its continuous pale hearth and region-specific finishes clash with the carved Victorian woodwork. | Rejected after inspection. |
| 56 Fabric & Textile Materials, 5.9 | TheFabricCollection-Scans shows a range of weave and sheen. The demo rendered successfully. The separate neutral swatch capture did not complete, so the shortlist uses embedded previews with unreliable colours. | Staging only. Retained the original upholstery to preserve seams and wear mapped to the furniture. |

The neutral mesh sheets normalize individual object sizes for comparison. The material sheet uses spheres, so atlas boundaries can appear where a mesh would have a seam. The room views show the actual applied finishes.

## Composition and iteration

The desk faces the entrance. Two rain-covered windows rake light across the working surface. The chair, photograph, camera and case file establish a human story without scripted interaction. The fireplace and portrait form a second focal point on the right. The warm and cool palette comes from the lamp, fire, dark wood, red textile and cooler window lights.

1. Base revealed a name collision between two fireplace meshes, reversed books and a cropped window. Pass 1 corrected the selection, changed book alignment and widened the lens.
2. Pass 2 changed the mantel and surround to Victorian House parts, turned the shelf and chair, shifted the visitor seating and softened the light balance.
3. Pass 3 added the portrait, mantel clock and additional desk dressing. A soot backing blocked visible wall paneling behind the grate.
4. Pass 4 introduced live fireplace particles, varied individual book bindings and reduced the portrait hotspot.
5. The first production Lumen frame lost too much shadow detail. Raising the bounce, pendant and fire contribution and adjusting exposure recovered the desk front and chair. The final close-up replaced the prominent newspaper with a bespoke English memorandum and refined the paper finish and clasp clearance.

## Verification and artistic limits

The saved level was unloaded and reloaded in MeridianSociety. Map Check returned zero errors and zero warnings. The editor counted 178 actors, 168 static mesh components and zero missing static meshes. All 353 project packages resolved on disk. [Reload inventory](loaded.json) and [performance sample](performance.json) record the checks. The sum of LOD0 mesh triangles across placed components was 283,117. This is not a GPU draw count.

The active editor averaged 60.0 ticks per second at a 60 cap over 180 samples after warm-up, with a median of 16.66 ms and a 95th percentile of 16.99 ms. This measures the Slate viewport loop. It is not a standalone benchmark, a 1080p GPU profile or a test of maximum throughput. Initial shader, texture and pipeline preparation caused hitches. No cooked build was tested.

The desk close-up and readable firelight are the strongest elements. The house needs more uneven grime and handling wear. The book rhythms, rug and wallpaper repeat, some shelves are too orderly, and the window lacks street parallax. The leather and desk sheen can look too uniform. The green glass lamp and folding camera are evocative but exact model dating is unverified. Any legible stock texts need a historical and language pass. The original paper is a flat surface. Review the space at walking height for intersections and collision before treating it as playable. Lighting and contact shadows still need shot-specific tuning for a modern AAA horror target.

## Production data

The Asset Registry supplied hard and soft /Game package references from the staged map. Scripts/office_dependencies.py is the staging helper. Scripts/migrate_office.py checks allowed roots and asset classes, rejects mismatched existing files and copies the original relative paths. Its migration-time inventory covers 351 packages. The two additional local memorandum assets and saved map changes appear in the final 353-package inventory from Scripts/office_inventory.py. The project owns six packages under Content/Meridian. The 347 marketplace packages remain in their original directories and are ignored by Git. No other project can reconstruct the room from Git alone. Keep a private local backup and restore missing third-party packages only from licensed sources at their recorded paths. Never replace the production map with the staging map.

Scripts/stage_office.py and Scripts/office_lineup.py are staging fragments for the editor bridge. The former regenerates staging geometry, so do not run it on the production map. Scripts/Art holds the original rain and case textures. To capture the production review again, open the office with -MeridianLab, wait for the viewport to load and copy Documentation/Office/views.json to Saved/Office.json. Write the single word office into Saved/Room.request. Scripts/review_office.py moves MS_View and overwrites each named PNG. The final Office shot saves the current level. Only use this on a clean editor. The validation lab commands are separate.

No purchases, new licence acceptance, source archives or marketplace plugins were required. The source manifest records the labels returned by My Library. Those labels do not identify which agreement applied to an individual historical acquisition.
