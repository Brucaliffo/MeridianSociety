# Phase VIII-0C — Performance

**Machine.** RTX 4080 SUPER 16 GB, i7-14700K, 32 GB RAM. Display 3440×1440; the runs render off-screen at the listed
resolution.

**Model and graphics.**

- Qwen3 8B Q4_K_M with llama.cpp.
- The production office (`L_DetectiveOffice`) is used **with the approved graphics unchanged**: no scalability, lighting or
  post-process setting was touched. Only the viewport size, `t.MaxFPS` and the model's GPU offload vary.

**Runs.**

- Runner: `Scripts/VIII0C/runners/perf0C.sh` (13 runs, one at a time, nothing else on the GPU).
- Summary: `Scripts/VIII0C/perf_summary.py`.
- Raw data: `Saved/AISandbox/bench/0C_*.json` and the per-request CSVs in `Saved/AISandbox/metrics/`, copied to
  `data/perf/`.

**Scenarios.**

- **Idle.** The scripted camera tour of the office, no inference.
- **Interrogation.** The same tour while the detective asks a question every 2.5 s (Arthur and Eleanor alternately,
  characters walking). It is the worst realistic case: speech inference overlaps rendering continuously.
- **Prefetch.** The same tour with a question every 7 s, prefetch enabled vs disabled.

A CPU-only llama-server started by the Agent Studio tools (not by this session, `-ngl 0`, 4 threads) was resident
during the runs. It does not use the GPU and was idle; it was left running because `AgentStudio/` is outside this
phase's scope.

## Matrix

| Run | Viewport | FPS cap | GPU layers | Avg FPS | Frame p95 / p99 ms | GPU used MB | Answers | 1st sentence p50 / p95 ms | Total p50 / p95 ms | Tokens/s |
|---|---|---|---|---|---|---|---|---|---|---|
| idle | 1920×1080 | — | 99 | 162.3 | 7.3 / 8.1 | 10,069 | — | — | — | — |
| idle | 2560×1440 | — | 99 | 138.8 | 8.4 / 8.9 | 10,234 | — | — | — | — |
| interrogation | 1920×1080 | — | 99 | 89.1 | 16.8 / 17.6 | 10,090 | 16 | 956 / 1,787 | 2,068 / 3,092 | 39.9 |
| interrogation | 1920×1080 | **60** | 99 | **60.0** | **16.7 / 16.7** | 10,080 | 15 | **833 / 1,200** | **1,283 / 3,016** | 43.4 |
| interrogation | 1920×1080 | 90 | 99 | 72.2 | 17.0 / 17.7 | 10,083 | 13 | 940 / 1,607 | 2,552 / 3,719 | 39.7 |
| interrogation | 2560×1440 | — | 99 | 85.1 | 19.7 / 20.6 | 10,251 | 15 | 917 / 1,204 | 1,577 / 3,270 | 39.6 |
| interrogation | 2560×1440 | 60 | 99 | 57.5 | 19.9 / 20.9 | 10,312 | 16 | 947 / 1,681 | 1,814 / 3,285 | 40.2 |
| interrogation | 2560×1440 | 90 | 99 | 66.0 | 19.7 / 20.5 | 10,311 | 16 | 1,048 / 1,524 | 2,024 / 3,534 | 39.7 |
| interrogation | 1920×1080 | 60 | **28** | 60.0 | 16.7 / 16.7 | 8,827 | 9 | 1,567 / 2,600 | 4,583 / 6,766 | 22.3 |
| interrogation | 1920×1080 | 60 | **20** | 60.0 | 16.7 / 16.7 | 7,703 | 8 | 2,259 / 5,417 | 4,450 / 10,067 | 15.8 |
| interrogation | 2560×1440 | 60 | **28** | **60.0** | **16.7 / 16.7** | 8,991 | 12 | 1,542 / 2,350 | 2,700 / 5,416 | 21.6 |
| prefetch **off** | 1920×1080 | 60 | 99 | 60.0 | 16.7 / 16.7 | 10,079 | 6 | 892 / 2,050 | **1,567** / 3,083 | 44.8 |
| prefetch **on** | 1920×1080 | 60 | 99 | 60.0 | 16.7 / 16.7 | 10,080 | 6 | 892 / 1,383 | **3,425** / 4,217 | 43.4 |

«GPU used» is the whole card (game + llama-server + desktop). The per-process VRAM probe of the bench reads 0 on this
driver model (WDDM), so the difference between rows stands in for the model's share:

- full offload of the 8B model ≈ 4.5–5 GB with its 8k context;
- 28 layers save ≈ 1.25 GB;
- 20 layers save ≈ 2.4 GB.

The number of answers differs between rows because the tour has a fixed length: slower answers mean fewer questions.

## Reading

1. **Inference halves the uncapped frame rate.** 162 → 89 FPS at 1080p and 139 → 85 at 1440p. The p95 frame time
   during speech is about 17 ms at 1080p and 20 ms at 1440p, whatever the cap.
   - At 1080p a **60 FPS cap holds perfectly** (p99 = 16.7 ms).
   - At 1440p the full-GPU model costs a few frames while it speaks: average 57.5, p95 20 ms. So 1440p/60 is not
     perfectly smooth with the whole model on the GPU.
2. **A 90 FPS cap is not reachable during conversation**: 72 at 1080p, 66 at 1440p, with the same p95 as uncapped. It
   buys nothing over uncapped and leaves less GPU to the model.
3. **The cap helps the model.** At 1080p/60 the model decodes faster than uncapped (43 vs 40 tokens/s). The first
   sentence arrives in 0.83 s p50 vs 0.96 s, because the renderer no longer takes every free GPU cycle.
4. **Partial offload trades latency for smoothness.**
   - With 28 of 36 layers on the GPU, 1440p/60 becomes perfectly smooth (p99 16.7 ms). The first sentence moves to
     1.5 s p50 and 2.4 s p95.
   - With 20 layers the first sentence reaches 2.3 s p50 and 5.4 s p95: too slow for conversation.
   - CPU decoding runs at 16–22 tokens/s against 40–45 on the GPU.
5. **Prefetch is a net loss** with one GPU shared by game and model. Total answer time doubles (1.6 → 3.4 s p50), because
   the speculative scene descriptions occupy the server when the player speaks. The first sentence is unchanged here
   only because the small sample often found the server free. Prefetch therefore stays **disabled by default**
   (`AIConfig.json` → `prefetch.enabled: false`) and can be enabled with `-MeridianPrefetch=1` or in the config.
6. **No memory leak in long sessions**:
   - UE RAM was flat over 10 consecutive sessions × 20 exchanges in one process (2,211 → 2,232 MB, headless);
   - flat over 100 exchanges with a save and restart (Arthur 2,215 → 2,234 MB, Eleanor 2,230 → 2,226 MB);
   - flat in the rendered bench runs (3.74 GB);
   - llama-server RSS stayed at 7.3–7.9 GB, mostly the memory-mapped model file.
   - Prompt size did not grow with conversation length (selective context: 450–1,050 tokens at turn 90).
   - Latency did not drift (see LongMemory.md).

## Recommended configuration

| Display | Setting | Why |
|---|---|---|
| 1080p (default) | **60 FPS cap, model fully on GPU (`gpu_layers` 99)** | Perfect 60 FPS during speech, the best latency of the matrix (0.83 s to the first sentence p50, 1.3 s total p50) |
| 1440p, smoothness first | 60 FPS cap, `gpu_layers` 28 | Perfect 60 FPS, first sentence 1.5 s p50 |
| 1440p, responsiveness first | 60 FPS cap, `gpu_layers` 99 | First sentence 0.95 s p50; ~57 FPS average and 20 ms p95 while a character speaks |
| any | no 90 FPS cap; prefetch off | Unreachable during speech; prefetch slows answers |

The cap and the offload are runtime switches (`-MeridianMaxFPS=60`, `-MeridianGpuLayers=28`) and were not made defaults
in the build. The project's rendering settings are untouched, as the brief requires. The recommendation is for the
next design decision on a settings menu.

## Two instances in parallel (test harness only)

The massive campaign ran two headless instances (one per character), each with its own 8B server. The whole-GPU usage
was 15.0–15.9 GB, near the 16 GB limit. Answer latencies in the campaign (first sentence p50 0.55 s, total p50 1.3 s)
are therefore representative of a loaded GPU without rendering, not of the game. A rendered game with its 8B server plus the
judge's 8B server reached 15.9 GB with no failure, but slowed everything. The NullRHI proof and the judge were measured under that
contention, as stated in their documents.
