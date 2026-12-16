# Phase VIII-0B — Prompts, old and new

Full texts:
- `prompts_before/arthur.txt`, `prompts_before/eleanor.txt`: the VIII-0 prompt for «Cosa c'è nel cassetto della scrivania?». Every line got this same structure.
- `prompts_after/<character>_<kind>.txt`: the VIII-0B prompt as actually sent for four kinds of line: ordinary («Da quanto tempo lavorate qui?»), personal («Che cosa fate la domenica?»), case («Che cosa sapete di martedì notte?») and insult («Vaffanculo.»). Each file also gives the classified intent and the output filter.

The files are dumped by the knowledge test (`-MeridianAITest=knowledge`) from the code that runs in the game.

## Structure

| Part | VIII-0 (every line) | VIII-0B |
|---|---|---|
| Identity | name, role, a 2-line bio, 1 personality line, 1 style line («si rivolge al detective con «signore»») | name, role, full bio with explicit numbers, personality, style (sparing «signore», always *voi*) |
| Personal sheet | — | the sections the intent needs: 3 to 12 of temperament, education, origins, humour, interests, dislikes, habits, memories, opinions, fears, ambitions, concerns, relations |
| Goals | always the case goals («Impedire che la lettera … venga trovata», «Capire quanto sa il detective») | the household goals in the sheet; case goals only with a touched secret |
| Known facts | always, with «su questa vicenda non sai nient'altro: se ti chiedono altro, di' che non lo sai» | only for case intents; «se non sai, puoi dirlo in poche parole, senza scusarti» |
| Secrets | always all of them, «Segreti da proteggere… nega, minimizza» | only the ones the line touches, «puoi negare… senza proclamare la tua innocenza»; plus a reminder in the user message |
| Admissible / required | «Cose che hai già ammesso», «Sei messo alle strette e cedi» (system only) | the same three tiers, with REQUIRED repeated as the last instruction |
| Non-case lines | — | «Il caso adesso non c'entra: non tirarlo in ballo e non parlare della tua innocenza» |
| Mood | «stato d'animo: composto / timida» | stage of irritation and stage of rapport from the sheet; case emotion only for case lines |
| Memory | the last 8 memory lines verbatim, the character's own answers included, plus a list of the openings already used | up to 14 short statements (case statements only for case lines), the last 3 detective lines, the last answer |
| Guidance | one fixed rule block («da una a tre frasi brevi, al massimo 45 parole») | guidance for the classified intent; repetition count; unknown names; irritation stage; a length hint (very short / 1–2 / up to 3) and sometimes a shape hint (answer with a question, add a comment of your own), both chosen per line |
| Format | plain text | JSON `{reply, claims}` constrained by a JSON schema; `reply` streams to the screen |

## Size

| Prompt | Characters |
|---|---|
| VIII-0, Arthur, any line | ≈ 3 970 |
| VIII-0B, Arthur, insult | 4 000 |
| VIII-0B, Arthur, ordinary | 5 030 |
| VIII-0B, Arthur, personal | 5 450 |
| VIII-0B, Arthur, case | 6 290 |
| VIII-0B, Eleanor, insult / ordinary / personal / case | 3 730 / 4 560 / 4 980 / 5 620 |

The prompts are 0–60 % longer. Prompt processing on the RTX 4080 SUPER runs at several thousand tokens per second, so the cost is tens of milliseconds. Latency figures are in Metrics.md.

## Example: the same question

«Da quanto tempo lavorate qui?» to Eleanor:
- **VIII-0.** Her prompt contained the secret she must not tell, the instruction to say she knows nothing else, «si scusa spesso» and «timida». The answer in the real session was «Da due anni, signore. Mi scuso, non so altro. Non so niente di più.»
- **VIII-0B.** The intent is PROFESSIONAL_QUESTION. Her prompt contains her bio, education, habits, opinions, concerns and relations; no case and no secret; and «Domanda sul tuo lavoro: parlane con competenza e con il tuo carattere. Il caso non c'entra.» Answers in the replay: see Replay.md, line 16.
