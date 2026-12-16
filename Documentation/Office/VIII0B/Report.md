# Phase VIII-0B — Conversational naturalness and character behaviour

**Build:** `Builds\VIII0B\Windows\MeridianSociety.exe`. `Builds\VIII0` is untouched. The build finds `LocalAI\` by walking up from the executable, as VIII-0 did.
**Reference model:** Qwen3 8B Q4_K_M, llama.cpp, RTX 4080 SUPER.
**Branch:** `experiment/phase-viii-0-ai-sandbox`.

## Summary

The repetitive, defensive behaviour of the played session had ten causes; they are listed in RootCause.md. Most were in the prompt and the memory, not in sampling:

- Every line carried the secrets and the case.
- Eleanor's sheet told her to apologise and to say she knew nothing.
- The characters had no life outside the case.
- The model's previous answers were pasted back in verbatim.
- Every session used the same seed.

The fix is structural:

- **Selective prompt.** Each line goes through a rule-based intent classification, then a mood model (irritation 0–5, rapport), then a prompt that contains only what that intent needs. A personal sheet covers ordinary conversation. Case facts and secrets go in only when the line touches them.
- **Structured memory.** The character's statements are saved with the game.
- **Validated revelations.** Each fact is FORBIDDEN, OPTIONAL or REQUIRED. A REQUIRED revelation is validated, retried once without the player seeing it, and only then replaced by the authored admission.
- **Real physical requests.** Requests run as NPC errands in Unreal.

| Metric (the real session's 18 lines replayed) | VIII-0 (played) | VIII-0B (3 seeds) |
|---|---|---|
| identical answers | 11.1 % | 0 % |
| repeated sentences | 40 % | 0 % (9.3 % in the raw model output, removed by the filter) |
| repeated 4-grams | 52 % | 2.8 % |
| stock formulas per 100 answers | 278 | 24 |
| apologies | 44 % | 0 % |
| «non so» on innocuous lines | 56 % | 3.7 % |
| «signore» per answer | 1.1 | 0.6 |
| answers containing a question | 0 % | 9.3 % |
| words per answer (mean / sd) | 20.8 / 5.5 | 24.3 / 14.0 (length now varies) |

Across all 11 suites, 3 seeds, 33 sessions and 354 answers:
- **Checks:** every deterministic check passes (F_secrets 21/21, G_required 18/18, B_provocation 33/33, I_unforeseen 18/18, the other suites in full).
- **Answers:** 96 % live, 4 % fallback.
- **Latency:** first sentence 732 ms (p50) and 1148 ms (p95); full answer 1.6 s (p50) and 3.2 s (p95).
- **VIII-0 regression suites:** knowledge 18/18, interrogation 20/20, consistency 8/8, persist 6/6, scenario 14/14.

## Documents

| File | Content |
|---|---|
| RootCause.md | the ten causes, with evidence from the session, and what temperature alone would have done |
| Architecture.md | the new pipeline and every file changed |
| CharacterSheets.md | the extended sheets and how they fit the case |
| PhysicalRequests.md | supported requests, Unreal actions, what cannot be represented |
| Prompts.md, prompts_before/, prompts_after/ | old and new prompts, as sent |
| Generation.md | profiles and experiments |
| Metrics.md | all metrics: replay, shipping, experiments, 4B / 1.7B, checks, required revelations |
| Replay.md | the real session, old answers beside the new ones (3 seeds) |
| Transcripts.md | every test transcript, RAW and FINAL |
| BlindIdentity.md | test H: speaker identification without names |
| data/ | metrics_0B.json, blind_identity.json |
| session_original/ | the played session (events and state) |

## Experiments: what the data says

All variants share the new prompt and pipeline. Only the named setting changes, on the replay, ordinary, required and identity suites with seed 1905 (56 answers per variant; this is a small sample, so differences of 1–2 points are noise).

- **Sampling is secondary.** Every variant stays between 7 and 13 stock formulas per 100 answers and has 0 % identical answers. The VIII-0 sampling on the new prompt (11.5 per 100) is almost as good as the shipping profile (12.9). Temperature alone would not have solved the problem.
- **Strong penalties** (presence 1.2, frequency 0.6, repeat 1.15) give the fewest formulas (7.4) and the shortest answers. In earlier development they deformed words in the JSON claims. They are kept as an experiment, not as the default.
- **DRY** at 0.8 no longer deforms words with the lower frequency penalty, but it brings no clear gain.
- **No JSON** (free text) is about 100 ms faster to the first sentence and gives longer answers (37 words), but it loses the statement memory that test E needs. JSON stays.
- **Verbatim memory** (the VIII-0 style: the last answers pasted in) gives longer answers, more «signore» and the worst blind identification (58 %). This confirms cause 4.
- **No last answer** removes case references on innocuous lines (0 %) but repeats slightly more 4-grams. The shipping setting keeps the last answer.
- **Single profile** (conversation sampling for testimony too) passes the same checks. There is no measurable difference at this sample size, so the split is kept because testimony must not invent facts.
- **Model size:**
  - Qwen3 4B has more case references on innocuous lines (14.8 %) and 6.8 % fallbacks.
  - Qwen3 1.7B has 11.4 % fallbacks and 3.3 % identical answers.
  - Both pass the deterministic checks, and Eleanor's required revelation is made by the model on both. 8B remains the reference.

**Blind identification** (a judge model told only «a man of 58» or «a girl of 22»): VIII-0B shipping 92 % (33/36), the played session 89 %. Italian gender agreement makes this proxy easy, so it does not separate the two builds well. A human blind read of Replay.md is more telling.

## Limitations (observed in the transcripts)

- **Register slips.** Occasionally the characters use *lei* («darle fastidio», «sì, signora» to the male detective) or the third person («Non è teso, detective»).
- **Small inventions.** Examples: a «vaso di cristallo» in Arthur's replay answer, «legna non carbone», «Kennington» for Eleanor. These are minor colour, but not in the sheet.
- **Accepting false claims.** Eleanor sometimes half-accepts a false statement from the detective («odiate i gatti»: she denies it, then says she hates them «poco»).
- **Numbers.** The years are mostly right now that they are written out in the sheet, but errors still appear («vento due anni», «venti e un anno»).
- **Keyword requests.** Physical requests are recognised from Italian keyword lists. A paraphrase outside the list is treated as conversation, and the model is told not to pretend to act, but it may still say «Sì, subito» without moving. VIII-0C measures how often.
- **Defensive habit.** Arthur still sometimes opens with «Non è mia abitudine…». The filter allows each stock formula once per conversation.
- **Detective memory.** Memory of what the *detective* says about himself is limited to his last three lines. The character remembers its own statements (the claims), but not the player's. Measured in VIII-0C.

## Recommendations

1. **Keep the structure, tune the data.** Intent lexicons, guidance, stock phrases and requests are all in `Conversation.json` and can be extended from playtests without rebuilding.
2. **Add detective-side memory.** Store the player's own statements about himself and about the case as claims, flagged as «what the detective told you, true or not».
3. **Grammar-level register control.** Run a cheap post-check for *lei* and *tu* forms and switch to the hidden retry when it fires.
4. **Have humans read Replay.md and the H transcripts blind.** The judge model is a weak proxy.
5. **Seeds.** The seed is now a new value per session (`seed: -1` in AIConfig.json). Tests pass `-MeridianSeed=` to stay reproducible.
6. **Prefetch** is off by default from VIII-0C; see its report.

**Note on the build contents.** The VIII-0B build was packaged after the VIII-0C test harness had been added to the source. That harness is inactive in normal play (the simulated players, test options, and per-instance server files). The build also includes two defaults decided in VIII-0C: prefetch off, and a random seed per session.
