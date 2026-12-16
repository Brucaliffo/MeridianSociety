# Phase VIII-0B — Generation parameters

The reference model is Qwen3 8B (Q4_K_M) with llama.cpp, in non-thinking mode. All parameters are in `Content/MeridianAI/AIConfig.json` and can be changed without rebuilding.

## Profiles

Conversation and testimony now have separate parameters. The profile is chosen per line by the Director: **testimony** for case intents and REQUIRED facts, **conversation** for everything else, and **reaction** for the short unprompted remarks.

| Parameter | VIII-0 (every line) | conversation | testimony | reaction |
|---|---|---|---|---|
| temperature | 0.6 | 0.8 | 0.65 | 0.75 |
| top_p | 0.85 | 0.92 | 0.88 | 0.9 |
| top_k | 20 | 40 | 30 | 40 |
| min_p | — (server default 0.05) | 0.05 | 0.05 | 0.05 |
| presence_penalty | 1.0 | 0.4 | 0.3 | 0.5 |
| frequency_penalty | — | 0.15 | 0.1 | 0.15 |
| repeat_penalty | — (1.0) | 1.0 | 1.0 | 1.0 |
| DRY | — | off | off | off |
| max_tokens | 110 | 150 (JSON overhead included) | 150 | 60 |
| seed | 1905 + counter, the same every session | per session seed + counter | same | same |
| output | free text | JSON schema `{reply, claims}` | same | free text |

The choices behind these numbers:

- **Temperature and top_p.** These were raised for conversation to get more varied phrasing. Testimony stays cooler, because it must not invent facts.
- **Presence penalty lowered from 1.0 to 0.3–0.5.** In llama.cpp the penalties count only the tokens generated in the current answer, plus the prompt with some samplers. At 1.0 the penalty pushed the model away from the words of the question and of its own sheet. It did not prevent repeating the previous answers, because those were not part of the generation, so it was the wrong tool for the repetition problem.
- **Repetition is handled in the Director:**
  - the previous answers are no longer pasted in verbatim (only the last one);
  - statements are stored as short facts;
  - sentences already said are dropped;
  - stock formulas are allowed once.
- **DRY stays off.** With DRY 0.8 plus frequency penalty the 8B started to write deformed words in the claims («occusione», «mundo»). The `dry` experiment measures this.
- **The seed is now per session.** In VIII-0 the counter restarted at the same seed at every launch, so the same question at the same point gave the same answer in every play-through. In the game the seed is now random; the tests pass `-MeridianSeed=` so that each run is reproducible.

## Experiments

Each experiment in `AIConfig.json → experiments` overrides one aspect. The rest of the pipeline is the shipping one. In the editor, run them with `-MeridianGen=<name>`.

| Experiment | What changes |
|---|---|
| ship | the profiles above |
| viii0 | the VIII-0 sampling (0.6 / 0.85 / 20, presence 1.0) on the new prompt and pipeline |
| cold | temperature 0.4, top_p 0.8 |
| hot | temperature 1.05, top_p 0.97, top_k 60 |
| no_penalties | presence, frequency and repeat penalties all neutral |
| strong_penalties | presence 1.2, frequency 0.6, repeat 1.15 |
| dry | DRY 0.8, frequency 0.3, repeat 1.05, presence 0.5 |
| single_profile | the conversation profile for everything, testimony included |
| no_json | free text instead of the JSON schema (no statement memory) |
| no_last_answer | the last answer is not sent back |
| verbatim_memory | the VIII-0 memory style: the last 4 questions and answers verbatim, no statements |

Results are in Metrics.md, section 2b. The conclusions and the choice of the shipping profile are in Report.md.
