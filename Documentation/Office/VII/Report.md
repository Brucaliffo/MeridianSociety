# Phase VII: first-person exploration prototype

The approved production office (`L_DetectiveOffice`, B4 lighting) is now a playable first-person exploration prototype. It uses a native C++ character and Enhanced Input. There are no investigative mechanics, jumping, sprinting, hands, weapons, HUD or crosshair.

## Launching the build

The packaged Windows Development build is in `Builds/Windows/`, about 1.8 GB. It is not in Git (`/Builds/` is ignored); rebuild it with the command at the end of this section.

1. Run `Builds/Windows/MeridianSociety.exe`. The game opens directly in the office at `MS_Entry`.
2. Controls:
   - **WASD** (or the arrow keys) to walk, **mouse** to look.
   - **F1** toggles the performance overlay (FPS, frame, game, draw and GPU times, VRAM, render resolution).
   - **F2** toggles the collision view: green shows the simple collision the character collides with; orange shows objects that collide with their render mesh.
   - **Escape** opens the pause menu: mouse sensitivity, field of view, the optional head bob, **Resume** and **Quit**. Escape again resumes.
3. Optional command-line switches:
   - `-windowed -ResX=2560 -ResY=1440`: window size.
   - `-MeridianSP=67`: TSR upscaling from 67% (the default is native 100%).
   - `-MeridianFov=85`, `-MeridianSensitivity=1.4` and `-MeridianHeadBob`: player settings.
   - `-MeridianTour -MeridianTourQuit -MeridianTourTag=name`: the scripted tour used for the recording and the measurements. It writes a frame log to `MeridianSociety/Saved/Tour/`.
4. Settings changed in the pause menu persist in `Saved/Config/Windows/Game.ini`.
5. Console equivalents (the console is opened with the `~` key): `MSSensitivity 1.2`, `MSFov 85`, `MSHeadBob 1`.

Rebuild the package with:

```
RunUAT.bat BuildCookRun -project=<path>\MeridianSociety.uproject -platform=Win64 -clientconfig=Development -build -cook -stage -pak -iostore -package -archive -archivedirectory=<path>\Builds -map=/Game/Meridian/Maps/L_DetectiveOffice -prereqs -nop4 -unattended
```

Vendor content (`Victorian_House`, `VintageRoom`, `SICKA_mansion`, `Fab`) must be present locally; see `Documentation/Office/Review.md`.

## Player

| Feature | Implementation (`Source/MeridianSociety`) |
|---|---|
| Character | `AMeridianCharacter`: 176 cm capsule with a 30 cm radius (the radius tested by the Phase III/IV route sweeps). The eye is at 170 cm. |
| Movement | Walking speed 140 cm/s. Acceleration 380 cm/s² (about 0.4 s to walking pace) and braking 420 cm/s² (about 0.35 s to a stop). Step height 25 cm. No jump, crouch or sprint. |
| Look | Raw mouse delta at 0.07° per count × sensitivity (default 1.0, 0.2–3 in the menu). Pitch is limited to ±85°. No smoothing and no camera shake. |
| Field of view | 80° horizontal by default, adjustable from 60° to 110°. |
| Head bob | Optional and off by default: 0.45 cm vertical and 0.22 cm lateral, tied to distance walked and fading with speed. |
| Input | Enhanced Input. The mapping context and actions are created in C++ (`AMeridianPlayerController`), so no input assets are needed. |
| Game mode | `AMeridianGameMode` sets the character and controller. The office is the project's game default map, and the player spawns at `MS_Entry`. |
| Debug | F1 runs the `stat fps` and `stat unit` overlays. F2 is drawn in C++, because the engine's collision show flags do not draw static-mesh collision in cooked builds. Escape opens a Slate pause menu with no assets. |

## Look and camera

- **Post-process:** the player camera has no post-process of its own (blend weight 0). It inherits the production volume `VI_PPV_Look`, with B4 exposure (EV100 0.6, manual), white balance, grade and the production Lumen quality, without camera-specific exposure.
- **Motion blur:** switched off in `VI_PPV_Look`. This is the only change to the look; Phase VI's volume had the engine's default motion blur.
- **Review cameras:** `MS_View`, `MS_Reel0–7` and `MS_Plate0–11` had their Phase IV exposure, white balance and grade overrides removed (30 on `MS_View`, 10 on each of the others). They now inherit the B4 volume and keep their lens, focus, depth of field and the production Lumen quality values. A verification render of six of them is in `review/`, made from a copy of the map.
- **Sky dome collision (fixed):** the Phase VI sky dome kept the sphere's default BlockAll collision. A player spawned inside it would have been trapped, and every capsule trace hit it. The dome is now NoCollision in the production map and in `Scripts/VI/apply_light.py`. The image is unchanged.

## Collision and navigation

Script: `Scripts/VII/navmap.py`. It flood-fills a 10 cm grid from `MS_Entry` with Pawn-profile capsule sweeps (simple collision, as CharacterMovement uses).

![Walkable area and tour path](navmap.png)

**Walkable area:**
- 10.4 m², covering the whole floor of the office: the entry, round the desk on all sides, in front of the fireplace, the window wall and the sofa corner.
- The capsule stays inside the room. Walls, the closed door, the windows and the furniture all block it.

**Camera and near clipping:**
- No rendered geometry comes within 12 cm of the eye anywhere the player can stand (complex sphere sweep at 170 cm).
- The near plane is the engine default of 10 cm, so the camera never clips into walls or furniture.

**Body overlap:**
- Rendered geometry enters the capsule by more than 8 cm in 21 grid cells. These are the hanging edges of the two curtains and a newspaper lying by the hearth.
- There is no visible body, so neither shows; the eye check above is clean.

**Desk inspection:**
- The desk blocks the capsule at 30 cm, so the eye comes to 30 cm horizontally from the desk edge and 90 cm above the top.
- Every object on the desk can be inspected at 0.8–1.2 m; the tour stops there.

**Regression against Phase IV** (`Scripts/VII/regress.py`, output in `regress/`):
- Identical: the 7 route segments at radius 30 and 34, the door (closed blocking plus the width and height profiles), 126 floor probes, the 5 stop sweeps, the furniture dimensions and all 6 dialogue marks.
- One seat probe differs, at (44, −60) on the desk. It now meets `MS_Register`, the ledger page added at the end of Phase IV, 0.3 cm above the notebook. That difference was already present before this phase.
- No furniture, geometry, collision setting, seating or dialogue position was changed.

**In-game tour:**
- The scripted tour drives the real character movement through 10 stops across the room, at 1080p, 1440p and 2160p.
- All stops were reached in every run (`*_stuck.txt`: none). The maximum speed was exactly 140 cm/s.

## Performance

Measured on an RTX 4080 SUPER (16 GB), i7-14700K and 32 GB, with the packaged Development build and the production hardware-ray-traced Lumen settings. Each figure covers the same 33.4 s scripted tour after a warm-up pass, with an uncapped frame rate and V-sync off. The data is in `perf/` and `perf.json`.

| Output | Render | Avg FPS | Median ms | 99th pct ms | 1% low FPS | GPU ms | Hitches (>2× median) |
|---|---|---|---|---|---|---|---|
| 1920 × 1080 | native (TSR at 100%) | 118.5 | 8.35 | 11.7 | 77.9 | 7.76 | 1 |
| 2560 × 1440 | native | 72.8 | 13.46 | 17.9 | 54.6 | 12.70 | 0 |
| 2560 × 1440 | TSR 67% | 128.9 | 7.70 | 10.6 | 87.0 | 7.16 | 0 |
| 3840 × 2160 | native | 34.5 | 28.27 | 62.4 | 10.6 | 27.48 | 14 |
| 3840 × 2160 | TSR 67% | 66.6 | 14.76 | 34.0 | 21.5 | 14.14 | 40 |
| 3840 × 2160 | TSR 50% | 99.3 | 9.98 | 21.4 | 33.5 | 9.54 | 47 |

- **GPU-bound throughout:** the game thread takes about 1.0 ms.
- **Frame pacing:** pacing is steady at 1080p and 1440p. The median frame-to-frame change is 0.3–0.6 ms, and there are no hitches at 1440p.
- **The 4K runs:** the display is 3440 × 1440, so the 3840 × 2160 runs had to use offscreen rendering (`-RenderOffscreen`). Their occasional long frames, up to 179 ms native, and their 1% lows probably come partly from that path and not only from the GPU. Confirm on a real 4K display before relying on them.
- **TSR:** at 1440p, 67% TSR gains 77% in frame rate. In the recording, still frames show no visible shimmer, and fine detail (wallpaper, book spines, the register text) stays sharp while moving. TSR at 67% is a good optional setting for 1440p and 4K. Native resolution with TSR as the anti-aliaser remains the default and best quality at 1080p. 50% at 4K is the performance option.
- **Temporal stability** (`stability.json`, computed from the recording):
  - With the camera still (401 frames), the mean change between frames away from the flames is 0.08 out of 255, and only 0.06% of pixels change by more than 6 levels. There is no visible Lumen noise, shadow flicker or reflection crawl.
  - Brightness never jumps while turning, so there are no exposure pops (manual exposure).

## Recording

The recording is `Saved/Reel/VII/exploration_1080p60.mp4`: 37.6 s, 1920 × 1080, H.264 at about 28 Mb/s, one unedited take of the scripted tour in the packaged build. It is not in Git (135 MB).
- **Capture:** Desktop Duplication (`ddagrab`) plus NVENC, from the game window, with `Scripts/VII/record.ps1`.
- **Frame rate:** the capture holds about 55 fps on average against the game's 100+ fps, so some frames are dropped by the recorder, not by the game.
- **How it was driven:** the movement is the real character movement, steered by the tour and not by hand. Look direction eases towards the next stop or point of interest.

## Ambient audio

Not implemented: no suitable licensed audio exists in the project or the engine install, and nothing was bought. The missing sounds, their placement and their character are listed in [Audio.md](Audio.md).

## Changes in this phase

- **Production map, only these changes:**
  - sky dome collision off;
  - motion blur 0 in `VI_PPV_Look`;
  - exposure and grade overrides removed from the 21 review cameras.
- **Project settings:**
  - the game default map is now the office (it was the validation room);
  - `DefaultGame.ini` has packaging settings (Development, the office map only) and the player-setting defaults.
- **Rendering:** global rendering settings are unchanged.
- **New and changed files:**
  - C++ code: `AMeridianCharacter`, `AMeridianPlayerController` and the game mode constructor.
  - Module dependencies: InputCore, Slate, SlateCore, RHI, RenderCore and PhysicsCore.
  - Scripts in `Scripts/VII`: navmap, navplot, regress, cameras, fix_dome, review_render, perf, record, keys_test and stability.
- **Verified in the packaged build:** F1, F2, Escape, Resume and Quit (`keys/`). Quit exits with code 0.

## Not covered

- **Hand testing:** mouse feel and sensitivity at the default, and head bob as perceived, need a person at the keyboard. They are implemented and exposed in the menu but were not judged by hand.
- **4K on a 4K display:** see the Performance section.
- **Doors:** none open; the office door stays closed and blocks, as in Phase IV.
