# Phase VI integration: B4 lighting in the production map

B4 ("window-led realism", see [B4 against B1](B4-vs-B1.html)) is approved as the default artistic and lighting configuration of the detective's office. Its lighting and atmosphere are now in `/Game/Meridian/Maps/L_DetectiveOffice`.

## Backup of the Phase IV map

- **In the project:** `/Game/Meridian/Backup/L_DetectiveOffice_PhaseIV`, an in-editor copy taken before integration. To restore, open it and *Save Current Level As* over `L_DetectiveOffice`, or duplicate it back.
- **As a file:** `Saved/Backup/VI-Integration/L_DetectiveOffice_PhaseIV.umap`, a byte copy with SHA-256 `cfd79512…ab1cf`. `source_commit.txt` holds the commit it was taken at.
- **In Git:** the Phase IV map is unchanged in commits `89687af`–`a51ecb4`. `git checkout a51ecb4 -- Content/Meridian/Maps/L_DetectiveOffice.umap` restores it.

## What changed in the production map

The same code builds the study levels and the production map: `Scripts/VI/apply_light.py` is shared by `study.py` and `integrate.py`.

| Change | Detail |
|---|---|
| Fill lights switched off (kept in the level, hidden) | `MS_Bounce`, `MS_ClubBounce`, `MS_Portrait`, `MS_Dusk`, `EXT_Fill` ×3 |
| Emissive sky card hidden | `EXT_Cube` with `M_Pearl`; replaced by `VI_SkyDome` (calibrated sky, 2.6 cd/m² at the horizon, 8000 K pulled 40% to grey) captured by the movable `VI_SkyLight` |
| Window soft light | `VI_WindowSoft` ×2: one soft source the size of the glass in each window opening, 4.5 cd, cool grey, barn doors 88° |
| Practicals | desk lamp `MS_Desk` 9 cd, 2400 K, 8 cm source; wall bracket `MS_Sconce` 14 cd, 2350 K; chandelier off |
| Fire | `MS_HearthGlow` 2.4 cd at 2550 K, `MS_Embers` 2.4 cd at 2350 K (about −47% from B1, amber instead of red) |
| Street | gas lamps `VI_GasLamp` 60 cd at 2900 K; rain sheets `EXT_Shower` hidden; run-off on the glass kept |
| Atmosphere | `EXT_Mist`: B4 exterior fog, room haze with volumetric extinction 0.10, scattered only by the practicals and the window light |
| Fittings | green shade casts shadow; unlit chandelier globes use milk-glass `MI_VI_UnlitGlobe_B4`; unlit glass not emissive |
| Look | `VI_PPV_Look`, an unbound post-process volume: the production Lumen quality values from `MS_View`, manual exposure EV100 0.6, white balance 4100 K, the B4 grade and local exposure. No depth of field, so it applies to the player camera |

Materials used by the production map are in `/Game/Meridian/Lighting`, independent of the study folder.

**Unchanged:**
- **Actors:** `integrate.py` checks that every existing actor has the same class, transform and collision profile before and after: 1,696 actors, no differences. No actor was removed. Furniture, geometry, the player start (`MS_Entry`) and the review cameras are as they were.
- **Global settings:** Config and project rendering settings are unchanged. All changes are actors in the level.

## Verification

`Scripts/VI/verify_prod.py` copies the saved production map to `/Game/Meridian/LightStudy/L_Verify_Prod`, so the cameras are never added to production. It adds the three Phase VI cameras with lens and focus only. The look comes from the map's own post-process volume; only the window shot keeps the study's −0.3 EV offset. The frames are rendered at 1920 × 1080 with production Lumen.

| Shot | B4 mean luma | Production mean luma | Mean abs. difference (0–255) |
|---|---|---|---|
| Wide | 42.8 | 43.1 | 0.56 |
| Desk | 37.2 | 37.2 | 0.39 |
| Window | 41.5 | 41.5 | 0.02 |

The remaining difference is the animated fire, which flickers differently between renders.

![B4 (left) against the production map (right)](verify/B4-vs-Prod.jpg)

## Notes

- **Review cameras:** the Phase IV review cameras `MS_View`, `MS_Reel*` and `MS_Plate*` keep their own post-process, with Phase IV exposure at ISO 10,500. Renders from them will not show the B4 exposure until those cameras are updated or their exposure overrides removed.
- **Other configurations:** all earlier lighting configurations (A–D, B1–B4) remain in `/Game/Meridian/LightStudy` for narrative use. `Scripts/VI/integrate.py '{"cfg":"C"}'` would apply another one the same way, after a fresh backup.
