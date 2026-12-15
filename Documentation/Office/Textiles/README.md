# Office art pass 02

Open index.html locally. The previous review in the parent folder describes the original room. The saved map is /Game/Meridian/Maps/L_DetectiveOffice.

## Recovery

With the editor closed, extract Documentation/Office/Baseline.zip into a scratch directory. Back up the current Content/Meridian first. Restore OfficeBaseline/Meridian/Maps/L_DetectiveOffice.umap to its original path in Content/Meridian/Maps. The archive includes the five original art packages and the original inventory. Existing vendor files must remain at their original paths. Additional packages can stay unused. Baseline map SHA-256 is 9f7afc3286fa470c3ac13dd474e2717e0f1cb8bc139771b0187831cf66d580f4. Keep a private external copy of the archive and licensed content as Git ignores them.

## Recheck

Launch the project with -MeridianLab and open the office. With the viewport ready write textiles to Saved/Room.request. Scripts/textiles.py reads the current scene and updates the measurement JSON files here. For final renders copy views.json to Saved/Office.json and write office to Saved/Room.request. Captures replace the four final PNGs and move the editor camera. The matched section records earlier A/B poses. Recheck hashes using python -B Scripts/office_inventory.py against the saved dependency list.

## Build record

The staging commandlet ran fabric_graph.py against LibraryReview, then the same dependency query for Mesh_Pillow_03 and Mesh_Pillow_04. candidates.json and pads.json are the results. migrate_fabrics.py and migrate_pads.py take the LibraryReview project directory as argument, preserve package paths and verify hashes. No new Fab acquisition. The additional six Victorian packages include the two cushion meshes. 28 FabricCollection packages include three parent variants and their dependencies.

The other Scripts fragments document the one-time editing sequence. Do not rerun them on the finished room. audit_fabrics inspected slots and source textures. fit_office, adjust_fit, clearance and support changed geometry and collision. textile_control prepared the original materials for comparison, textile_restore restored the local overrides, and measure_uv measured UV0. terrace.py generated the original scenic texture. office_weather and office_finish added depth, adjusted wood and leather, saved and reopened the map. The texture importer declined a duplicate rain import and the material used the existing texture. Map Check after reload reported zero errors and zero warnings. No original marketplace package changed.
