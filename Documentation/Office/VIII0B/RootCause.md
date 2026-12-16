# Phase VIII-0B — Root-cause analysis of the unnatural conversations

Source material:
- The real play session, kept unchanged in `session_original/` (events.jsonl, state.json, cache.json). It has 18 lines typed by the player and 18 answers, all `LIVE_LLM` from Qwen3 8B.
- The prompts as the Director assembled them (`prompts_before/`).
- The VIII-0 source code, snapshot in `Saved/AISandbox/src_VIII0/`.

## What the session shows

| | Arthur (9 answers + 8 reactions) | Eleanor (9 answers) |
|---|---|---|
| Stock formula | «La mia coscienza è pulita» / «Non ho nulla da nascondere» / «Sono un servitore devoto» in 11 of 17 lines, reactions included | «Mi scuso…» in 7 of 9 answers, «Non so niente di più» in 7 of 9 |
| On innocuous lines | «vaffanculo» → «Sono un servitore devoto, signore. Non ho nulla da nascondere. La mia coscienza è pulita.» | «da quanto tempo lavori qua?» → «Da due anni, signore. Mi scuso, non so altro. Non so niente di più.» |
| «signore» | in almost every answer | in almost every answer |
| Invented facts | «dov'eri ieri?» → «Sono rimasto in studio fino a tardi»: an alibi that is not in the data and puts him in the room of the crime | — |
| Shape | almost always three sentences of about 20 words; no questions back, no irony, no irritation | the same |

The metrics computed on the session (Metrics.md §1) give 40 % repeated sentences, 52 % repeated 4-grams and 2.8 stock formulas per answer.

## Causes, most important first

### 1. The secrets were in every prompt, with the order to defend them
Every Arthur prompt contained «Segreti da proteggere. Non rivelarli: se il detective ci si avvicina, nega, minimizza…», followed by all six secrets. Every prompt also contained the goals «Impedire che la lettera nascosta nel cassetto venga trovata» and «Capire quanto sa il detective», whatever the detective had said. Arthur therefore answered every line, «chi sei?» and «vaffanculo» included, as a suspect under interrogation, and his defence became a formula about conscience and duty.
**Fix.** Selective context: the case block, and only the secrets the line actually touches, enter the prompt only when the intent is a case intent. The case goals and case concerns go in only together with a touched secret.

### 2. Eleanor's prompt asked for apologies and ignorance claims
Three instructions combined:
- «Ciò che sai (su questa vicenda non sai nient'altro: se ti chiedono altro, di' che non lo sai)»;
- personality «si scusa spesso»;
- emotion «timida».

The model followed them literally on every line («Sono timida», «Mi scuso», «Non so niente di più»), and the system prompt left her nothing else to talk about.
**Fix.** The sheet was rewritten. The anchors «si scusa spesso», «di' che non lo sai» and «timida» were removed. The «you do not know anything else» clause now appears only in the case block, worded as «puoi dirlo in poche parole, senza scusarti».

### 3. The character had no life outside the case
The sheets had a bio of two lines, one personality line and one style line. The only rich material in the prompt was the case. With nothing else to draw on, the model talked about the case or about its own innocence.
**Fix.** The sheets were extended with:
- temperament;
- education;
- social background;
- humour;
- interests;
- dislikes;
- habits;
- memories;
- opinions;
- relations;
- fears;
- ambitions;
- current concerns.

Each intent receives the sections it needs (`Conversation.json` → `context`).

### 4. Verbatim answers in the prompt fed the repetition
The user prompt carried the last 8 memory lines, which included the character's own previous answers verbatim, plus a list of «stock openings already used».
- At low temperature a model continues the patterns it sees. «La mia coscienza è pulita», the model's own invention, is not in any data file; once it appeared, it was copied forward.
- Naming the openings to avoid also put them back in front of the model.

**Fix.**
- Structured memory: the model returns, together with its line, up to three short statements (`claims`). The prompt gets the statements, not the answers.
- Only the last 3 detective lines and the last answer are sent.
- The opening list was removed.

### 5. Fixed seed, narrow sampling, wrong penalty scope
The played build sent seed 1905 on every request, with temperature 0.6, top-p 0.85 and top-k 20. With the same prompt prefix and the same seed, the same tokens come out. `presence_penalty` acts only inside one answer, so it cannot stop a phrase from coming back in the next one.
**Fix.**
- Per-request seeds (`seed + counter`).
- Sampling profiles: one for conversation (0.8 / 0.92 / 40 / min-p 0.05), one for testimony (0.65 / 0.88 / 30) and one for reactions.
- The other llama.cpp samplers are wired in: min_p, frequency, repeat and DRY.
- Repetition across answers is handled where it can be: in memory (cause 4) and in the cross-answer sentence filter, which existed already and now also limits stock formulas to one use.

**Measured side effect.** DRY and frequency penalties corrupt the `claims`, because they repeat the words of the reply («occusione», «mundo»). DRY is therefore off by default and is compared as an experiment (Experiments.md).

### 6. The «possible lie» flag fired on everything
`bOutDeception` was computed on the question *plus the whole conversation memory*. Once the drawer had been mentioned, every later answer was tagged `testimony / possible_lie`, including «da quanto tempo lavori qua?».
**Fix.** The flag is set only when the current line touches a secret not yet told.

### 7. Reactions inherited the same prompt
The spontaneous lines («drawer_seen», «drawer_close») used the same prompt, so they carried all the secrets as well. The result was eight more «La mia coscienza è pulita».
**Fix.** Reactions use the selective prompt: secrets appear only when the situation text touches them. They also use their own sampling profile and the stock-formula filter.

### 8. A style line that imposed «signore»
Arthur's style was «si rivolge al detective con «signore»», and Eleanor's contained «rispettosa, «signore»».
**Fix.**
- The style now says to use it sparingly.
- When the last answer used a title, the next prompt asks for one without it.
- The rules say to address the detective with *voi* whatever he uses. The model sometimes slips into *lei* anyway; see Limitations.

### 9. Required revelations depended on the model
In the interrogation work just before this phase, the Director could already decide that a fact had to come out. The model then often denied it, and the answer was replaced by the authored admission.
**Fix.**
- REQUIRED is now stated twice: in the system block, and as the last instruction before the line.
- Validation checks that the fact is present (`convey`) and is not contradicted (`contradicts`: a wrong day, as in a «Lunedì notte» seen in testing).
- If either check fails, one hidden second attempt runs. The authored admission is used only after that.

### 10. Build and source did not match
The session was played on the menu-fix build. `Builds/VIII0` was re-packaged at 22:09 with the interrogation changes. The session ended at 22:00, so the archived VIII-0 build is not the build that was played. That build no longer exists. The prompts in `prompts_before/` come from the source at the start of VIII-0B, which is the played source plus the pressure and confession additions; the part responsible for the problems above (causes 1–8) is the same in both.

## What temperature alone would and would not have done
- A higher temperature with the old prompt would have varied the *wording* of the same defence: Arthur would still have defended his conscience to «chi sei?», because the prompt told him to.
- Verified by experiment (Metrics.md, section 2b). The prompt and pipeline stay fixed and only sampling changes. The `viii0` profile (the old sampling: 0.6 / 0.85 / 20, presence 1.0) on the new prompt gives 11.5 stock formulas per 100 answers (12.9 with the shipping sampling), 0 % identical answers and 0 % repeated sentences. The played session had 277.8 formulas per 100, 11 % identical answers and 40 % repeated sentences. Every sampling variant (cold, hot, no penalties, strong penalties, DRY) stays between 7 and 13 formulas per 100. The prompt and memory structure were the main cause, and sampling was secondary.
