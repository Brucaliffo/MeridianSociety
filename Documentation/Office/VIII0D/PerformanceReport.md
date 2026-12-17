# Performance report — MetaHuman in the production office

Phase VIII-0D, 2026-12-17. All measurements are real and taken on this machine:
- Editor build in `-game` mode, 1600×900 windowed, frame rate not capped, approved B4 lighting and quality unchanged.
- GPU with 16 GB VRAM (nvidia-smi).
- Each segment is 10–12 s after 2 s of settling. Arthur is in front of the detective, at about 1.3 m.
- Scripts: `Scripts/VIII0D/lab_scripts/bench*.json`.
- Raw data: `Saved/PerfLab/bench*/bench.json` (copied to `bench/` next to this file).

"RAM" is the game process working set. "VRAM" is the whole card's usage from nvidia-smi, including the desktop and the
Codex llama-server (CPU-only, so it adds almost nothing to the card).

## The scenarios the brief asked for (front camera, close interrogation framing)

| Scenario | FPS avg | Frame p95 ms | p99 ms | Game thread ms | GPU ms | RAM MB | VRAM MB |
|---|---|---|---|---|---|---|---|
| Office without MetaHuman (`-MeridianNoMetaHuman`: Arthur is the old mannequin) | 146.1 | 7.36 | 7.56 | 1.45 | 6.31 | 3879 | 4778 |
| MetaHuman present, hidden | 158.9 | 6.81 | 7.01 | 1.50 | 5.78 | 4455 | 5544 |
| MetaHuman visible, performance off ("inactive": idle anim only) | 109.8 | 9.64 | 9.85 | 2.32 | 8.22 | 4478 | 5751 |
| MetaHuman, natural behaviour (breathing, blinks, gaze, idle) | 109.6 | 9.73 | 10.00 | 2.38 | 8.23 | 4480 | 5802 |
| MetaHuman, expressions and gestures (anxious preset, arms crossed) | 109.6 | 9.72 | 9.91 | 2.39 | 8.23 | 4482 | 5751 |
| MetaHuman, during Qwen3 8B inference (GPU) | 101.2 | **19.32** | **21.04** | 2.59 | 8.77 | 4532 | 11879 |
| Full interrogation (6 questions, local model) | 97.5 | **19.98** | **21.48** | 2.84 | 9.03 | 4519 | 11838 |
| Two MetaHumans at the same time | 99.0 | 10.81 | 11.32 | 2.76 | 9.25 | 4484 | 6170 |

The hidden-MetaHuman row is faster than "without MetaHuman" because, without the MetaHuman, the old grey mannequin
is drawn in its place (as in VIII-0C), and that was a separate launch. Treat ±0.5 ms between launches as noise.

Full-body camera (the MetaHuman smaller on screen): natural 119.0 fps, GPU 7.48 ms; hidden 153.4 fps; two MetaHumans
107.1 fps.

## What things cost

| Item | Cost | How it was measured |
|---|---|---|
| **Rendering the MetaHuman, close up** | about **2.4 ms GPU** and 0.9 ms game thread | visible vs hidden, same launch |
| **Groom (hair, moustache, eyebrows, eyelashes, fuzz)** | **1.8 ms GPU** of those 2.4, at close range; 0.9 ms at full body | groom hidden vs visible |
| **Face and behaviour model (our C++)** | **0.03 ms** per frame (p99 0.07 ms) on the game thread | `UMeridianPerformer` timer; same with performance on or off |
| RigLogic face evaluation and the anim graph | inside the game-thread difference; performance on vs off is within noise | — |
| Second MetaHuman | +1.0 ms GPU, +0.4 ms game thread, +370 MB VRAM | double step |
| MetaHuman memory | +600 MB RAM, +770 to 1000 MB VRAM | with vs without MetaHuman |
| Qwen3 8B loaded | +6.1 GB VRAM; total about 11.9 of 16 GB with one MetaHuman | VRAM idle vs model loaded |

## LOD (forced level, LODSync paused)

| Camera | auto | LOD 1 | LOD 3 | LOD 5 |
|---|---|---|---|---|
| front: fps / GPU ms | 109.2 / 8.26 | 113.0 / 8.02 | 113.9 / 7.93 | 116.4 / 7.76 |
| full: fps / GPU ms | 120.7 / 7.43 | 122.8 / 7.29 | 123.5 / 7.23 | 124.9 / 7.16 |

Forcing a lower LOD saves only 0.2 to 0.5 ms. It also **breaks the clothing**: when the body and the T-shirt are forced
separately, the skin shows through the shirt (screenshots `bench/front_lod3.jpg`, `front_lod5.jpg`). The face stays
readable down to LOD 5 at interrogation distance, but the eyes lose some wetness and the hair cards thin out.
**Recommendation: leave LODSync automatic.** The gain is too small to justify the risk.

## The local model and the frame rate

The real problem is not the MetaHuman, it is **inference on the same GPU**:
- The average frame rate stays about 100, but **p95/p99 double (9.7 → 19–21 ms) while Qwen3 8B generates**.
- During generation some frames take twice as long: a stutter you can feel at 100+ fps, though not a freeze.
- The game thread is not blocked: 2.6–2.8 ms, as required.
- This was already the case in VIII-0C without the MetaHuman. The MetaHuman adds nothing measurable to the spike.

LLM latency (question → full answer, Qwen3 8B Q4_K_M, local GPU), measured on the 14 live answers of the two runs:
- median **1.7 s**
- range 0.7–3.8 s

The face does not wait for it. The reaction (glance, micro-expression, posture) starts within 0.1–0.5 s of the
question, from the Director's classification. The words arrive later, as with a person who reacts first and answers
afterwards.

## Optimised configuration for the game (proposal, not applied)

Nothing below was changed: the approved quality stays as it is until you decide.

| Option | Saving | Effect on readability |
|---|---|---|
| Keep everything as is | — | about 110 fps close up, 100 during inference: already well above 60 |
| Frame cap at 60 fps | removes most of the inference spikes (there is headroom) | none |
| Groom: lower LOD or strand cards beyond 3 m | up to 1.8 ms when others are in the room | none at interrogation distance |
| Fewer RigLogic LODs for characters far away | small | none for the person being questioned |
| Qwen3 4B instead of 8B | –3.5 GB VRAM, shorter spikes | answer quality (VIII-0C) |

**Two MetaHumans plus the 8B model fit**: about 12.3 GB of 16. The space left is about 3.7 GB. Three or more full
MetaHumans with grooms would need the far ones on low LOD and without groom.
