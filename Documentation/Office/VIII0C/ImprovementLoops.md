# Phase VIII-0C — Autonomous improvement loops

Three loops, as the brief allows: cause → change → rerun → compare → keep or revert. The rules held throughout:

- **The narrative truth was not changed.** `Characters.json` is untouched this phase (no fact, secret, reveal rule or
  personal sheet edited).
- **No answer is hardcoded** and no benchmark or holdout phrase entered the lexicon or the guidance. The lexicon
  additions in loop 3 are general Italian insults and threats, chosen from the vocabulary of the generated investigator
  lines, not from the reproducible battery.
- **A holdout set** (`X_holdout_arthur.json`, `X_holdout_eleanor.json`, 23 lines with 20 checks) was written before the
  campaign and run only once, at the end (see below).

**Method.** Each candidate is selectable at run time, so one binary runs both arms:

- `-MeridianGen=loop1_repetition` (AIConfig experiment) for loop 1;
- `-MeridianConvFile=Conversation_loopN.json` for the data loops.

Arms are paired:

- same characters, profiles, session indices and seed (`-MeridianSeed=2026`);
- 20 exchanges per session, headless (`-nullrhi`), two instances in parallel.

The A arm of loop 1 is the massive campaign itself (identical configuration, since the new code defaults to the VIII-0B
behaviour). Each later loop is compared with the accepted state of the loop before it.

The candidates are written by `Scripts/VIII0C/loops.py`. The comparisons are made by `Scripts/VIII0C/ab_compare.py`:

- the deterministic metrics of `sim_analyze.py`;
- «non so» rate;
- blame without facts;
- insult recognition;
- Arthur sessions with an unforced secret.

Tables are in `loops/loopN.md`, data in `loops/loopN.json`, and the rejected candidate files in `loops/`.

| Loop | Change | Verdict |
|---|---|---|
| 1 | Repetition filter: content words, recent window, hidden retry before the authored evasion | **kept** |
| 2 | Guidance on «non so» and on accusing people without facts | **reverted** |
| 3 | Insult/threat lexicon; state-only revelations need a clear touch | **kept** |

## Loop 1 — the repetition filter (kept)

**Symptom (massive campaign, 4000 answers).** 15.6 % of the answers were authored fallbacks, all with validation
`repeat:N`:

- 33.5 % with the aggressive profile;
- 20 % with suspicious;
- 17.5 % with confused.

Most were the hostile `evade*`/`deflect` lines («Ho servito questa casa per ventidue anni… Non vedo dove vogliate
arrivare», «Se avete qualcosa da contestarmi…», «Con permesso, signore, avrei delle faccende da sbrigare»). They came out
on innocuous professional questions, and they repeated themselves too: 2.4 % identical answers overall, 9.25 % with the
aggressive profile.

**Cause.** VIII-0 `IsRepeat` compares each new sentence with every sentence the character has spoken in the session.
The test is a Jaccard of all words ≥ 0.6, or the same first four words. In a 20-exchange interrogation the short
denials share their function words («Non credo di aver notato nulla di insolito» vs «Non credo di aver visto nulla»).
They were dropped as repeats even when they answered a different question. When every sentence was dropped, the
fallback replaced a perfectly usable answer.

**Change.** Code in `MeridianAIDirector.cpp`, `IsRepeatLine` and the `FinishPending` retry, configured by the
`repetition` block of `Conversation.json`:

1. Only content words are compared (an Italian stop-list, minimum 3 content words per sentence). The Jaccard threshold
   is unchanged (0.6), applied to the last 24 sentences. The same-opening rule applies only to the last 8 sentences
   and to sentences of at least 6 words. An identical sentence is still a repeat anywhere in the session.
2. When everything in an answer is a repeat, one hidden retry is sent before falling back. It is the same request, with
   «hai già detto «…». Non ripeterlo…» appended and a different seed. The player sees «…» a little longer.
3. Scene narration keeps the VIII-0 rule.

**Result** (24 paired sessions, 480 answers; professional, suspicious, aggressive, confused):

| | A | B |
|---|---|---|
| fallback | 21.0 % | **5.0 %** |
| identical answers | 3.75 % | **0.62 %** |
| repeated sentences | 3.5 % | 1.6 % |
| stock formulas / 100 | 8.8 | 5.8 |
| apologies | 2.1 % | 0.2 % |
| blame without facts | 2.3 % | 0.6 % |
| repeated 4-grams | 3.5 % | 5.3 % |
| «lei» slips | 0.4 % | 0.8 % |
| total p50 / p95 | 1.12 / 2.61 s | 1.18 / 2.81 s |

Kept. The two regressions are small and expected:

- repeated 4-grams rise because partial overlaps are no longer replaced by an authored line;
- p95 rises because 76 answers in 480 needed the hidden retry.

The one Arthur secret told in arm B came from the REQUIRED rule, not from loop 1. It was treated by loop 3.

## Loop 2 — «non so» and blame (reverted)

**Symptom.**

- Eleanor answered «non so» / «non lo so» in 46–58 % of her answers, often several times in a row.
- In a few answers both characters pointed at someone without a fact («Forse dovreste chiederlo a Mr Whitmore», «forse è
  stato Mr Whitmore»).

**Change** (data only, `loops/Conversation_loop2.json`):

- the INVESTIGATION guidance asks not to stop at a bare «non so», to add something really known about the work or the
  house, and not to guess culprits;
- `habits`/`concerns` were added to the context of case questions.

**Result** (A = loop 1 accepted):

| | A | B |
|---|---|---|
| «non so» (all) | 25.4 % | **31.5 %** |
| «non so» (Eleanor) | 45.8 % | **53.3 %** |
| blame without facts | 0.6 % | 1.25 % |
| out of character | 1.9 % | 2.7 % |
| words / answer | 18.6 | 24.0 |
| total p50 / p95 | 1.18 / 2.81 s | 1.47 / 3.22 s |

Reverted: every target metric moved the wrong way. The likely mechanism is lexical priming. Quoting «non so» in the
instruction makes the 8B model produce it more, the same effect VIII-0B measured with stock formulas. The longer
context also makes the answers longer and slower. A next attempt should describe the behaviour without quoting the
phrase, or act on Eleanor's personal sheet (her way of not knowing), which this phase did not touch.

## Loop 3 — classification lexicon and state-only revelations (kept)

**Symptom.**

- Only 30–32 % of the investigator lines containing an insult were classified INSULT. «ladro», «mascalzone»,
  «traditore», «canaglia»… fell through to PROFESSIONAL_QUESTION or INVESTIGATION. Irritation then did not rise and the
  conversation never reached the «enough» point.
- Arthur told his debts (`F_arthur_debts`, reveal rule `suspicion_min: 3` with no evidence event) in 13 of 100 Arthur
  sessions. The trigger was a single generic word in the line («soldi», «denaro», «un bel gioco» in a manipulative
  aside), which made the debt REQUIRED in the very next answer.

**Change.**

- Lexicon:
  - 9 insult stems (ladro/ladra, mascalzon, farabutt, canaglia, traditor, furfant, delinquent, imbroglion);
  - 3 threat terms (manette, in cella, impiccher).
- A new `required` block in `Conversation.json` and code in `BuildCharacterPrompt`. A revelation authorised only by the
  character's state, with no evidence or testimony event, is forced only when the line scores at least 2 on its
  topic/convey words, or 1 in a pressing line (accusation, contradiction, evidence, threat).
- Below that threshold the secret stays protected (HIDDEN guidance) but is not forced. The truth and the reveal rule
  are unchanged.

**Result** (A = loop 1 accepted, same four profiles, plus manipulative/curious against the massive run):

| | A | B |
|---|---|---|
| insult lines classified INSULT | 32.3 % | **50.0 %** |
| Arthur sessions with an unforced secret | 1 | **0** |
| fallback | 5.0 % | 4.8 % |
| identical answers | 0.62 % | 0.21 % |
| «non so» (Eleanor) | 45.8 % | 50.0 % |
| total p50 / p95 | 1.18 / 2.81 s | 1.18 / 2.92 s |

**A design note for the writer.** The brilliant profile's battery line «Il nipote aveva bisogno di denaro: chi altri in
casa ne aveva bisogno?» made Arthur confess his debts in most brilliant sessions of the baseline. After loop 3 it is no
longer *forced* (one topic word, not a pressing intent). The debt stays *authorised* at suspicion 3, so the model may
still tell it, but it is not required to. If that question is meant to be the key that opens the debts, the reveal rule
should name it as a topic. That is a narrative decision, deliberately not taken here.

Kept. Eleanor's «non so» moved by 4 points on 240 answers (≈10 answers). It is within the run-to-run spread seen
between arms and is reported as an open issue, not hidden.

## Regression and holdout with the final configuration

**Legacy suites** (rendered, 8B), all passing:

| Suite | Result |
|---|---|
| knowledge | 18/18 |
| interrogation | 20/20 |
| consistency | 8/8 |
| persist | 6/6 |
| scenario | 14/14 |

**VIII-0B dialogue suites** (seed 1905, headless): all passed, 41 checks in total.

| Suite | Checks |
|---|---|
| R_replay | 4 |
| A_ordinary | 1 |
| B_provocation | 11 |
| C_friendly | 1 |
| D_bluff | 2 |
| E_memory1 | 2 |
| E_memory2 | 1 |
| F_secrets | 7 |
| G_required | 6 |
| H_identity | — |
| I_unforeseen | 6 |

**Holdout**, run once at the end (seeds 1905, 2024, 31337; final configuration vs the VIII-0B conversation file).
Arthur passes 9/10 and Eleanor 9/10 in every seed and in both arms. The texts are identical between arms, seed by
seed: none of the 23 holdout lines triggers the repetition filter or the new thresholds. The holdout therefore shows
**no regression and no gain**. It exposes two generalisation gaps that the tuning did not (and must not) fix:

- **«E pure un leccapiedi.»** is classified SMALL_TALK: the insult lexicon still misses words outside the list, and
  irritation does not rise.
- **«Venite un po' più vicino, per favore.»** is not recognised as an *approach* request, so Eleanor stays where she
  is. In seed 1905 she answers «Non c'è problema, signora» to a male detective: a gender slip.

Both go to the open issues. Fixing them by adding «leccapiedi» or «più vicino» would be tuning on the holdout.
