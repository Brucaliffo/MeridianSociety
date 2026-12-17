# Phase VIII-0C — Overnight AI testing, stabilization & integration

**Night of 16–17 December 2026, autonomous.** Branch `experiment/phase-viii-0-ai-sandbox`.

- VIII-0B is committed locally as `da5634b`. **No push.**
- VIII-0C is **not committed**: the brief authorised only the VIII-0B commit.
- Local inference only (Qwen3 8B Q4_K_M, llama.cpp); no external API.
- No change to the lore (`Characters.json` untouched), to the studio's graphics or rendering settings, to
  `AgentStudio/`, or to the power settings.

**Build:** `Builds\VIII0C\Windows\MeridianSociety.exe`. It is a new folder: `Builds\VIII0` and `Builds\VIII0B` are
untouched. It finds `LocalAI\` by walking up from the executable, as before.

## Summary

| Area | Result |
|---|---|
| Massive testing | **200 sessions, 4,000 exchanges** (10 simulated player profiles × 2 characters × 10 × 20), all transcripts kept, deterministic + linguistic analysis |
| Main defect found | The VIII-0 **repetition filter** replaced 15.6 % of the answers with authored evasions (33 % with aggressive players), causing most identical answers and many hostile non-answers |
| Improvement loops | 3 run, **2 kept**. Repetition filter: fallback 21 → 5 %, identical answers 3.75 → 0.62 %. Lexicon + forced-revelation threshold: insult recognition 32 → 50 %, unforced secret 1 → 0. Loop 2 («non so» guidance) **reverted**: it made it worse |
| Regression | Legacy suites 66/66 (knowledge 18, interrogation 20, consistency 8, persist 6, scenario 14); VIII-0B dialogue suites 41/41 |
| Holdout (never used while tuning) | 18/20 in both arms and all 3 seeds: no regression, no gain; two generalisation gaps found («leccapiedi» not an insult; «venite più vicino» not an approach request) |
| Secrets | 1 escaped secret term in 4,000 answers. Also **partial admissions** the filter cannot see («Come ogni sera ho controllato la stanza»; «Sono state spostate per motivi di ordine») — open issue |
| Most serious anomalies | Self-incriminating and evidence-fate **inventions under suggestion** (Eleanor «remembers» Arthur told her to take the bottle; Arthur says the letter «è stata bruciata»); invented alibis |
| Long memory (100 exchanges × 2, save + restart, 4 encounters) | The character's own facts and state persist across restart. **What the detective says about himself is lost after 3 exchanges** (structural). Lie coherence fails on repeated case questions. No RAM, prompt or latency growth |
| Multi-agent | 11/12 checks per seed. Perception, informing and knowledge separation work. **Overhearing and Arthur→Eleanor speech do not exist** (documented, not built) |
| Performance | **1080p + 60 FPS cap + model on GPU: perfect 60 FPS while characters speak, 0.83 s to the first sentence.** 90 FPS unreachable during speech. 1440p needs partial offload (28 layers) for a perfect 60. Prefetch doubles answer time: off by default. No leaks |
| Linguistic judge | The local 8B judge proved unusable for counts: v1 labelled every problem «inventa», v2 labelled every exchange «nessuno» (9/10 everywhere). All counts are deterministic and the selections were checked by reading |
| Agent Studio | Proposal, OpenAPI 3.1 contract and 31 examples. **NullRHI proof**: identical prompts and answers, −1.7 GB RAM. The **packaged build headless needs 444 MB and is ready in 5.4 s** |

## Documents

| File | Content |
|---|---|
| `ConversationQuality.md` | Campaign, deterministic results by character and profile, the judge, **10 best / 10 worst / 10 most surprising / 10 most serious anomalies** |
| `ImprovementLoops.md` | The three loops: cause, change, paired A/B, verdict; regression and holdout |
| `LongMemory.md` | The two 100-exchange conversations, probes, trends per 10 turns, interpretation |
| `MultiAgent.md` | M1–M8, what works, what is missing |
| `PerformanceReport.md` | 13-run matrix (resolution × cap × offload × prefetch), leaks, recommended settings |
| `AgentStudioIntegration.md` | Options, recommendation, contract, isolation, streaming, risks, plan, **§12 technical proof** |
| `openapi.yaml`, `examples/` | Preliminary OpenAPI 3.1 spec and JSON/SSE examples |
| `OpenIssues.md` | 16 open issues, ranked |
| `selections.json` | Machine-made selections and the ranked anomaly candidates (60 of 1,989) |
| `transcripts/` | Every exchange of the campaign in Markdown (20 files) and the raw JSON of the campaign, the loops and the long memory |
| `data/` | CSV/JSON metrics: `massive_baseline/` (turns, sessions, summary), `judge_massive.json`, `judge_v2_sample.json`, `long_memory.json`, `perf/`, `regression/`, `holdout/`, `multiagent/`, `nullrhi_proof/` |
| `loops/` | Per-loop A/B tables and data, rejected candidate files, the VIII-0B conversation file used as the holdout baseline |

## Changes made this night (uncommitted)

### Code (`Source/MeridianSociety/`)

| File | Change |
|---|---|
| `MeridianAIDirector.cpp/.h` | `IsRepeatLine`: content-word repetition over a recent window (24 sentences; same opening only within 8; identical sentences anywhere), configured by `Conversation.json` → `repetition`; scene narration keeps the VIII-0 rule. **Hidden repeat retry**: when every sentence of an answer is a repeat, one regeneration with «hai già detto … non ripeterlo» before the authored fallback (`Stats.RepeatRetries`). `RetryChain`/`FinalRequest` so the test records follow a retried request. `RepetitionNum` reads the block, overridable per experiment |
| `MeridianAIConversation.cpp` | Forced (REQUIRED) revelation for state-only reveal rules needs a clear touch (`required.min_score_without_evidence`, `required.pressing_intents`). `-MeridianConvFile=<file>` loads an alternative conversation file (A/B of data changes). The request of every NPC answer is kept for one hidden retry |
| `MeridianAISimulation.cpp`, `MeridianAIScenarios.cpp` | Records follow the retried request; repeat-retry counters in the session stats |

(The simulation suite itself, `-MeridianAIInstance`/`-MeridianAIPort`/`-MeridianGpuLayers`, `-MeridianPrefetch`,
`-MeridianMaxFPS`, `ClockOffset`, the `place`/`wait_event`/`check` dialogue steps and prefetch-off by default were
written for this phase before the VIII-0B commit and are part of `da5634b`.)

### Data (`Content/MeridianAI/`)

| File | Change |
|---|---|
| `Conversation.json` | New `repetition` block (`content_mode 1`, `retry 1`, window 24/8, Jaccard 0.6, min 3 content words). New `required` block (`min_score_without_evidence 2`, pressing intents). INSULT +9 general stems, SECRET_THREAT +3 terms |
| `AIConfig.json` | Experiment `loop1_repetition` (the loop-1 A/B switch) |
| `Characters.json` | **unchanged** |

### Scripts

`Scripts/VIII0C/` (new):

- `sim_analyze.py`, `sim_judge.py` (v1 and v2), `ab_compare.py`, `loops.py`, `long_memory.py`, `select_sessions.py`,
  `perf_summary.py`;
- `runners/`: copies of the shell runners from `Saved/AISandbox`, which is not versioned.

`dialogue.sh` accepts `conv_*` arms.

## Timeline (local time)

| Time | Step |
|---|---|
| ~22:30 | VIII-0B closed and committed (`da5634b`), harness smoke tests (two parallel headless instances) |
| 23:49–01:22 | Massive campaign, 200 sessions |
| 01:24–02:16 | Loop 1 (kept), loop 2 (reverted), loop 3 (kept), each a paired A/B of 24–36 sessions |
| 02:17–02:40 | Holdout (12 runs), legacy and VIII-0B regression suites, multi-agent (2 seeds); linguistic judge in parallel |
| 02:40–02:55 | Long memory, 2 × 100 exchanges with save/restart |
| 02:55–03:00 | NullRHI proof (rendered vs headless) |
| 03:11–03:27 | Performance matrix, 13 runs, GPU otherwise idle |
| 03:27–03:31 | Packaging `Builds\VIII0C` (BuildCookRun 85 s, exit 0); packaged headless smoke test (1/1, identical answers) |
| 03:30–04:00 | Judge retries and v2 sample; reports |

## What I would do next (for decision, not done)

1. **Post-check for inventions about case objects and people** (open issues 1–2): the highest investigative risk found.
2. **«What I know about the detective»** memory (open issue 3): cheap, and the most visible long-memory failure.
3. **Answer-polarity check** for protected yes/no questions (open issue 4).
4. **Agent Studio Phase 1** on the packaged headless build, as `AgentStudioIntegration.md` proposes. The proof says
   it will behave like the game.

## Processes

All the benchmark, simulation and judge processes started this night were stopped at the end (see the final check at
the bottom of this file). One CPU-only `llama-server` (port 18089, `-ngl 0`) running since 22:39 belongs to the Agent
Studio tools, outside this phase's scope. It was not started by this session and was left alone.

### Final process check (03:49)

`tasklist` shows no `UnrealEditor*`, `MeridianSociety.exe`, RunUAT/AutomationTool or judge process.

The only `llama-server.exe` left is PID 25512 (port 18089, CPU-only), started at 22:39 by the Agent Studio tools. It was
not started by this session and was left alone.

Every llama-server started this night was stopped by its owner: by the game process at exit, or by `sim_judge.py` in its
`finally` block.
