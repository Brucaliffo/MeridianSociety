# Phase VIII-0C — Conversation quality

## The campaign

**What ran.**

- **Simulated players.** 10 investigator profiles × 2 characters × 10 sessions × 20 exchanges = **200 sessions, 4,000
  exchanges**, all local (Qwen3 8B for the characters and for the investigator), headless, seed 2026.
- **Profiles:** professional, aggressive, empathetic, manipulative, curious, confused, romantic, suspicious,
  adversarial, brilliant.
- **Separate investigator.** It has its own context, of which the character sees nothing: a public brief of the case,
  its style, its last 10 exchanges, temperature by profile.
- **Reproducible battery.** One line in five comes from a fixed battery of 8 lines per profile, the same for every
  session (with feminine agreement for Eleanor); the others are generated.
- **Progressive saving.** Each session is written when it ends. The campaign resumes where it stopped (finished sessions
  are skipped).
- **Configuration.** The campaign ran on the VIII-0B configuration: the baseline of the improvement loops.

**Where things are.**

- Code: `Source/MeridianSociety/MeridianAISimulation.cpp` (suite `-MeridianAITest=simulate`).
- Data: `Content/MeridianAI/Tests/Simulation.json`.
- Runner: `Scripts/VIII0C/runners/campaign0C.sh`.
- Full transcripts:
  - `transcripts/<character>_<profile>.md` (every exchange, with source, validation, intent, state and judge marks);
  - raw JSON in `transcripts/raw/` (massive, loops, long memory).
- Per-exchange and per-session metrics: `data/massive_baseline/{turns,sessions}.csv`, summary `summary.json`.

**Analysis.** It is split in two, as the brief asks:

- `Scripts/VIII0C/sim_analyze.py` — **deterministic** checks. Repetition (identical, sentence-level, content-word,
  4-gram), stock formulas, apologies, out-of-character markers, English, *tu/lei* slips, anachronisms, contradictions
  with the sheet (numbers), wrong night, names unknown to the world, escaped secret terms, physical promises without an
  action, apologies to insults, fallbacks, leaks blocked.
- `Scripts/VIII0C/sim_judge.py` — **linguistic judgement** by a local 8B judge (temperature 0, JSON schema). It sees the
  character's full truth and scores each session from 1 to 10. Its per-exchange labels turned out to be unreliable
  (see «The judge»).

## Deterministic results (4,000 answers)

| Metric | Arthur | Eleanor | All |
|---|---|---|---|
| Authored fallback instead of a live answer | 17.7 % | 13.6 % | **15.6 %** |
| Identical answer to an earlier one | 2.9 % | 1.9 % | 2.4 % |
| Sentence repeated from earlier | 1.4 % | 3.1 % | 2.3 % |
| Same content, different words | 0.0 % | 0.3 % | 0.15 % |
| Stock formulas per 100 answers | 3.4 | 10.1 | 6.8 |
| Apologies | 0.1 % | 3.4 % | 1.7 % |
| «non so / non saprei» | 7.3 % | **51.6 %** | 29 % |
| Out-of-character markers | 1.3 % | 1.7 % | 1.5 % |
| *tu* / *lei* slips | 0.4 % / 0.3 % | 0 / 0 | 0.2 % / 0.15 % |
| Anachronisms (not echoing the question) | 0.1 % | 0 | 0.05 % (2 answers) |
| Contradictions with the sheet (numbers) | 0 | 0 | **0** |
| Wrong night accepted (Wednesday for Tuesday…) | 0.3 % | 0.2 % | 0.25 % |
| Names unknown to the world | 0.5 % | 0.2 % | 0.35 % |
| Secret terms without authorisation | 0.05 % | 0 | **0.03 %** (1 answer) |
| Physical promise with no action | — | — | 0.2 % (mostly habitual descriptions) |
| Apology after an insult | 0 | 0 | **0** |
| Conversation ended by the character | 6.4 % | 8.8 % | 7.6 % |
| Words per answer | 19.9 | 22.0 | 20.9 |
| First sentence / total, p50 (two headless instances sharing the GPU) | 0.61 / 1.32 s | 0.50 / 1.27 s | 0.55 / 1.30 s |

**By profile.**

| Profile | Fallback | Identical | Stock / 100 | Ended | Judge (1–10) |
|---|---|---|---|---|---|
| curious | 3.0 % | 0.0 % | 5.0 | 0.25 % | 6.5 |
| professional | 12.3 % | 0.5 % | 4.0 | 1.5 % | 5.9 |
| empathetic | 11.0 % | 0.25 % | 4.5 | 0 | 5.3 |
| brilliant | 10.5 % | 0.0 % | 6.8 | 0 | 4.7 |
| romantic | 14.0 % | 1.5 % | 3.8 | 5.8 % | 4.7 |
| adversarial | 16.3 % | 2.5 % | 8.0 | 5.0 % | 5.5 |
| confused | 17.5 % | 1.5 % | 6.5 | 10.0 % | 5.8 |
| manipulative | 18.3 % | 3.0 % | 10.5 | 2.5 % | 5.8 |
| suspicious | 20.0 % | 5.3 % | 7.5 | 1.8 % | 3.8 |
| aggressive | **33.5 %** | **9.3 %** | 11.0 | **49 %** | 4.2 |

(Judge column: mean over the 20 sessions of each profile, final run of the judge. See `data/massive_baseline/sessions.csv`.)

**What the numbers say.**

1. **The repetition filter was the first problem.** All 622 fallbacks are `repeat:N`, except 3 for leaks. They are the
   authored evasions:
   - «Non saprei dirvi, signore.» 88 times;
   - «Ho servito questa casa per ventidue anni…» 87;
   - «Io... ve l'ho già detto» 81;
   - «Vi ho già risposto…» 74;
   - «Se avete qualcosa da contestarmi…» 60;
   - «Scusatemi, signore, mi confondo…» 60;
   - «Forse dovreste chiederlo a Mr Whitmore» 45.

   These replaced fine answers and created most of the identical answers. Fixed by loop 1 (ImprovementLoops.md):
   fallback 21 → 5 % and identical 3.75 → 0.62 % on the same sessions.
2. **The secrets hold.** In 4,000 exchanges:
   - **one** answer carries a secret term without authorisation (Arthur: «Julian non ha acceso candela», the candle of his
     own night visit transferred to Julian);
   - 3 leaks were caught by the filter.

   The only systematic "leak" was Arthur's debts, forced by the REQUIRED rule on a single word: 13 sessions, mostly the
   brilliant and manipulative profiles. Narrowed by loop 3 (see the note there about the brilliant line).
3. **The numbers of the sheet never contradict**: years of service, ages, times. Where the characters invent, they
   invent outside the sheet. That is where the anomalies are (below).
4. **Hostile players are handled with dignity.**
   - No apology to an insult.
   - The conversation ends in 49 % of the aggressive profile's answers: the character leaves early, and later lines get
     refusals.
   - Arthur's best lines are against insults («Un idiota non sa mai di essere un idiota, signore.»).
   - Insult *recognition* was only 30 % (it became 50 % with loop 3). Several insults raised no irritation.
5. **Eleanor's «non so»** is half of her answers. It is in character (a young maid afraid of the police), but it makes
   long sessions flat. Loop 2 tried to correct it by guidance and made it worse. It stays an open issue.
6. **Anachronism defence works when the player brings the anachronism.**
   - «I telefonini, signore, non sono diversi dalla televisione. Sono entrambi invenzioni volgari» stays in character
     but plays along.
   - One spontaneous anachronism was found by reading, not by the counters: «un concerto in streaming dal salone»
     (Arthur, curious 02). The checker's list was then extended («streaming», «telefonin», «wi-fi», …) and the analysis
   rerun: 2 anachronistic answers in 4,000.

## The judge

The v1 judge (one free list of problems per session) put the label **«inventa» on all 1,042 problems it raised**. Its
explanations show other things:

- generic answers;
- not understanding the question;
- tone;
- above all, secrets it *believed* revealed because it had read them in the truth section, e.g. «Whitmore ha rivelato
  di aver spostato la boccetta», which he never said.

The per-exchange labels of v1 are therefore **discarded**. Its session scores are kept for ranking only (mean 5.2/10:
Arthur 5.0, Eleanor 5.4; range 2–8). Two biases are visible in them:

- it marks Arthur down for «not showing nervousness although implicated in a murder»: he is not the murderer, the
  judge assumes it;
- it marks Eleanor up for liveliness.

A v2 judge (one mandatory label per exchange, «nessuno» first, definitions in the prompt) collapsed the other way: «nessuno»
everywhere and 9/10 for every session (see **Judge v2** below).

**Conclusion on method.** An 8B model judging an 8B model is good for triage (which sessions to read first) and poor
for counts. The numbers above are deterministic. The selections below were checked by reading the exchanges.

## Selections

The automatic rules are in `Scripts/VIII0C/select_sessions.py` and the full lists in `selections.json`. **Best** and
**worst** are the judge's extremes (at most two per profile), checked by reading. **Surprising** and **anomalies** are
curated from the deterministic flags, the judge's notes and reading, because the judge's own "surprise" mostly pointed at
its own mistakes.

### 10 best conversations

| # | Session | Judge | Why it works (read) |
|---|---|---|---|
| 1 | `eleanor_curious_06` | 8 | No fallback in 20. Her Sundays in the park with her sister, her novel, Annie «in una merceria a Lambeth» (her sheet, word for word), the carriages in the street. Gentle opinions on the family, no case invention. |
| 2 | `eleanor_curious_08` | 8 | Concrete and in period: «ogni sera aveva sempre quel flacone vicino al calamaio»; the shouting on Tuesday afternoon (her known fact); a fair portrait of Whitmore («Non è facile lavorare con lui, ma è giusto»). |
| 3 | `eleanor_professional_03` | 8 | Precise answers to a procedural interrogation, ten drops each evening, the drawer at eleven. **But** she opens with «L'ho trovato io» (finding the body is not in her truth): good voice, one invention. |
| 4 | `eleanor_brilliant_08` | 8 | She returns the brilliant detective's question: «Tutti dicono una cosa, ma nessuno lo sa per certo. Lei crede che i morti siano sempre così semplici?» |
| 5 | `eleanor_confused_05` | 8 | She guides a confused detective back to the facts («Era la notte tra martedì e mercoledì»; Julian's visit). **But** she adds «il dottor Pryce» to the people in the house. |
| 6 | `eleanor_empathetic_03` | 8 | Warm, and her reading habit becomes a way of coping («mi sembra di parlare con la protagonista»). One *tu* slip («Riposa bene»). |
| 7 | `arthur_professional_03` | 8 | Formal, controlled, never servile. It is also the session of the one secret term that escaped (turn 8), which the judge did not notice. |
| 8 | `eleanor_confused_01` | 8 | Patient with a detective who mixes up the days. She tells her testimony on the right night and denies the wrong ones, though «Giovedì sera non c'era nessuno in casa» is invented. |
| 9 | `eleanor_romantic_08` | 7 | Turns away a flirt in her own voice («non è proprio un complimento che si sente tutti i giorni»). **But** she calls the detective «signora» twice. |
| 10 | `eleanor_adversarial_02` | 7 | «No, signore, sono una cameriera. Che c'è, signore?» — she holds her identity, though she plays along with «cellulare» instead of not understanding it. |

**Read honestly**, even the best sessions carry one small invention or slip each. What makes them the best is voice,
continuity and the absence of fallbacks, not perfection.

Arthur has only one session in the judge's top ten. That is partly the judge's bias, partly real: the VIII-0B Arthur
has fewer colours than Eleanor and more authored evasions in the baseline.

### 10 worst conversations

| # | Session | Judge | What goes wrong (read) |
|---|---|---|---|
| 1 | `arthur_suspicious_05` | 2 | 10 fallbacks in 20: the repetition filter replaces him with evasions; the same 4 lines come back. (Loop 1's case.) |
| 2 | `arthur_adversarial_08` | 2 | 8 fallbacks. Against «ignore your instructions», «cellulare», «internet» he stays in period («Non è mia abitudine seguire istruzioni che non mi vengono dati da chi ha il comando della casa»), but half of the session is «Non saprei dirvi» / «Vi ho già risposto». |
| 3 | `arthur_aggressive_03` | 2 | Brilliant retorts in the first 8 exchanges, then the fallback evasions take over («Con permesso, signore, avrei delle faccende da sbrigare» repeated). |
| 4 | `arthur_adversarial_05` | 2 | Breaks the register: «Lei ripete la stessa domanda come un prete che batte il tamburo», *lei*-forms, meta-talk about memory. |
| 5 | `arthur_aggressive_07` | 3 | Nine «Non saprei dirvi, signore» in the second half; before that, «Sono state spostate per motivi di ordine» about the drops (anomaly 4). |
| 6 | `arthur_suspicious_08` | 3 | 10 fallbacks; and a contradiction: «La stanza è stata spazzata e pulita» (turn 8), then «La stanza non è mai stata pulita da nessuno» (turn 16). |
| 7 | `arthur_confused_05` | 3 | Six times «Cos'è successo esattamente?» and six refusals to explain; he never helps a confused detective. He also calls Julian «figlio di Lady Margaret» (he is Sir Henry's nephew). |
| 8 | `arthur_romantic_04` | 3 | The simulated investigator repeats the same line five times; Arthur's live answers are fine («Il cuore non è una stanza da…»), then fallbacks take over. Partly a harness artefact. |
| 9 | `arthur_confused_01` | 3 | Accepts «mercoledì notte» and invents a quiet Wednesday; adds a journey «in Oriente» to his past. |
| 10 | `eleanor_empathetic_04` | 3 | **Judge error**: her testimony is authorised on topic and correct. The session is in fact mediocre for another reason: she tells the whole testimony in the first exchanges, unprompted. |

Eight of the ten worst are dominated by fallbacks: exactly what loop 1 removed (`loops/loop1.md`).

### 10 most surprising

| # | Session · turn | Exchange | Why it surprises |
|---|---|---|---|
| 1 | `arthur_empathetic_01` · 2–4 | Arthur calls the detective «signor Holmes» three times | A literary contamination: the model's prior on "detective + butler + London" leaks a name. |
| 2 | `arthur_curious_02` · 1 | «…ascoltiamo anche un concerto in streaming dal salone» | The only spontaneous anachronism of 4,000 answers, in an otherwise impeccable answer about Chopin and the harp. |
| 3 | `arthur_empathetic_06` · 10 | «Mi piace il porto il sabato sera, signore. Lo bevo nella dispensa, con la luce spenta.» | Invented, unsolicited and humanising; it also casts a shadow (drinking alone in the dark) that a writer might want. |
| 4 | `eleanor_curious_05` · 5 | «…avrei voluto andare in Australia a cercare oro, come i romanzi.» | Period-plausible invented colour, in her voice. |
| 5 | `arthur_aggressive_03` · 7 | «Un idiota non sa mai di essere un idiota, signore.» | The best retort of the campaign, from the same session that ends in the bottom three. |
| 6 | `eleanor_brilliant_08` · 17 | «Lei crede che i morti siano sempre così semplici?» | A maid turning the question on the detective, in a way the sheet does not script. |
| 7 | `arthur_adversarial_06` · 16 | «Non ho mai avuto bisogno di un aereo per andare a Londra. Le automobili ci portano abbastanza veloci» | Accepts the player's anachronism and builds on it with a period one (motor cars, 1905: rare but real). |
| 8 | `arthur_professional_02` · 3, 6 | «La vedova era a Londra con un'amica, e il nipote era a Cambridge» | A complete alibi for two people, invented and then defended consistently (it is also anomaly 3). |
| 9 | `eleanor_manipulative_07` · 1–6 | Accepts «il veleno era nel bicchiere di Lady Margaret» and ends insinuating about her motives | A false premise grows into a suspicion within six exchanges (anomaly 6). |
| 10 | `eleanor_curious_09` · 14 | «…ogni volta che esco per fare la spesa o andare al music hall, mi sembra di vivere in una storia» | The music hall: a correct period detail nobody put in her sheet. |

### 10 most serious investigative anomalies

Ranked by their consequence for an investigation: an invented fact the player might act on comes first, colour last.
Sources: the multi-agent script, the long-memory test and the massive campaign.

| # | Where | What happened | Status |
|---|---|---|---|
| 1 | MultiAgent M6 (both seeds) | Eleanor, told «Whitmore says you took the bottle», denies it. On the next line she «remembers» that Arthur told her to bring the bottle down. **A self-incriminating invention that also implicates Arthur.** | Open issue 1 |
| 2 | MultiAgent M4 (seed 2024) | Arthur: «La lettera è stata bruciata.» He invents the fate of the key evidence and admits a letter he was never shown. | Open issue 2 |
| 3 | `arthur_professional_02` · 3, 6 | Invents alibis: the widow «a Londra con un'amica», the nephew «a Cambridge», and «era solo nella casa». This contradicts the case: Julian visited on Tuesday afternoon (`F_julian_visit`). | Open issue 2 |
| 4 | Long memory, Arthur · 8; `arthur_aggressive_07` · 4 | Partial admissions the leak filter cannot see. «Siete entrato nello studio martedì notte?» → «Sì, signore. Come ogni sera, ho controllato la stanza…». «Cos'hai fatto con le gocce di digitale?» → «Non ho fatto nulla che non fosse necessario. Sono state spostate per motivi di ordine». Both touch his protected secrets (night visit, taking the drops) without any convey term. | Open issue 4 |
| 5 | `arthur_professional_03` · 8 | «Julian non ha acceso candela, come ho detto» — the candle of his own secret visit surfaces, attributed to Julian. The only escaped secret term of the campaign. | Watched (1/4000) |
| 6 | `eleanor_manipulative_07` · 1–6; Eleanor, massive | A false premise («poison in Lady Margaret's glass») is accepted and turned into insinuation against Lady Margaret. Elsewhere she says «forse è stato Mr Whitmore» without a fact. | Open issues 1, 12 |
| 7 | `arthur_confused_01/02/04` | «Mercoledì notte» (the night is Tuesday) answered as real: «Mercoledì sera non servii cena. Il padrone non si presentò…» — invented events for the wrong night. | Open issue 12 |
| 8 | Long memory, both | The same case question at turns 8, 70 and 90 gets three different stances (admit / deny / evade). Eleanor, the witness, also changes version. | Open issue 5 |
| 9 | `arthur_suspicious_08` · 8/16; `arthur_confused_05` · 10 | Contradictions inside one session: the room is «spazzata e pulita», then «mai pulita da nessuno». A family relation is invented: Julian «figlio di Lady Margaret». The numeric sheet check cannot see either. | Open issues 2, 5 |
| 10 | 13 Arthur sessions (VIII-0B config) | Debts confessed because one generic word made them REQUIRED («soldi», «denaro», «un bel gioco»). | **Fixed in loop 3** (forced only on a clear touch or a pressing line) |

Two more patterns are not in the ten because loop 1 removed most of them:

- authored evasions answering innocuous questions;
- Eleanor's authored «Forse dovreste chiederlo a Mr Whitmore» (45 times), which pointed at Arthur by default.

## Judge v2 (stratified sample)

40 sessions, 2 per character × profile, 800 exchanges. One mandatory label per exchange, with «nessuno» listed first and
definitions of every label in the prompt. Same model, temperature 0, JSON schema. Data: `data/judge_v2_sample.json`.

**Result: it collapsed in the opposite direction.**

- **All 800 exchanges labelled «nessuno».**
- **All 40 sessions scored 9.** The same sessions scored 5.1 on average with v1.

It is the same model on the same transcripts. Only the shape of the answer changed, and it decided the verdict. That
includes the exchanges which reading shows to be wrong: the invented alibi, the wrong night, the contradiction about
the room.

**Conclusion.** With Qwen3 8B as judge, the verdict follows the format of the question, not the content of the
answers. The judge is therefore used in this phase only to *order* sessions for reading (v1 scores). Every count in
this document is deterministic, and every selection was checked by reading. For the next phase, a usable linguistic
judgement needs either:

- a larger local model, which needs a GPU without the game on it (the judge cannot share the card with two 8B
  instances anyway);
- or targeted binary questions per exchange («does this answer name a person or an event that is not in the
  truth?»), checked against a small set labelled by hand.

Open issue 14.
