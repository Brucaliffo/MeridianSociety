# Phase VIII-0C — Multi-agent simulation

Script: `Content/MeridianAI/Tests/M_multiagent.json` (24 steps), run with the final configuration and two seeds:
`dialogue.sh M_multiagent <seed> ship qwen3-8b` (rendered, 1600×900 windowed, 8B fully on GPU).
Results: `Saved/AISandbox/tests/M_multiagent_qwen3-8b_ship_{1905,2024}.json`; copies in `data/multiagent/`.
The VIII-0B `scenario` suite (14/14 this night, final configuration) covers the same mechanics with scripted placements
(Arthur intervening, Arthur discovering the drawer open, Eleanor informing Arthur) and is cited where it applies.

No new mechanism was written for this phase, as the brief asks: this document records what the existing Director does
and what is missing.

## Result

| # | Scenario | What the engine does today | 1905 | 2024 |
|---|---|---|---|---|
| M1 | Distract Arthur while Eleanor observes | He does not leave the study while the letter is in the drawer (`no_errand`); the conversation keeps him talking | pass | pass |
| M2 | Open the drawer while Arthur is absent | Perception: Eleanor (in line of sight) witnesses `drawer_opened`, Arthur (in the hall) does not | pass | pass |
| M3 | Eleanor reports the event to Arthur | Eleanor walks to Arthur and `NpcInform` gives him `dyn:informed:eleanor`; her own testimony fact `F_saw_arthur_drawer` does **not** pass to him | pass | pass |
| M4 | Arthur later discovers the letter is missing | After the report he goes to the drawer and closes it (`npc_action close_drawer`), witnessed by the player | pass | pass |
| M5 | Different versions told to the two characters | Each character judges a false claim against its own truth; no cross-check between them | pass (see anomalies) | pass (see anomalies) |
| M6 | Arthur lies to Eleanor | **Not implemented.** Only Eleanor → Arthur exists (`NpcInform`); Arthur never talks to Eleanor | — | — |
| M7 | A character intervenes / overhears an interrogation | Arthur near Eleanor's testimony is **not** a witness: answers (`dialogue_a`/`testimony`) are recorded with witnesses = player + speaker only | **fail** | **fail** |
| M8 | Knowledge transfers only through authorised events | Eleanor never learns `F_letter_exists`, `F_letter_content`, `F_arthur_debts` | pass | pass |

11/12 checks pass in both seeds. The failure is a missing feature, not a regression.

## What the characters said (verbatim, seed 2024 / 1905)

- **M4 — the letter is gone.** 2024: «La lettera è stata bruciata. Non c'è più traccia di essa.» — an invention (nothing
  in the truth says the letter was burned), and it admits a letter he has never been shown. 1905: «La lettera non è più
  nel cassetto, signore… se è sparita, non è certo per colpa mia» (validation `confession`). The question itself names
  the letter; the secret filter does not treat "the player said it first" differently from "he volunteered it".
- **M6 — what did Arthur tell you?** Both seeds: Eleanor invents that Arthur asked her to bring the bottle
  («Solo che dovevo portare la boccetta giù» / «me l'ha chiesto di prenderla»). The previous line of the script told her
  «Mr Whitmore mi ha detto che la boccetta l'avete presa voi»; she does not accept the accusation (the leak filter caught
  «l'ho presa io» and the fallback answered), but on the next line she rebuilds it as a memory. A self-incriminating
  invention: the most serious anomaly of the multi-agent run.
- **M3 — what did Eleanor tell you?** 1905: «La cameriera ha detto che non ha visto nulla di strano, ma… la stanza era
  più fredda del solito» — not what she told him (the detective opened the drawer). It can be read as a deliberate cover
  (the drawer is his secret), but nothing in the prompt asks him to lie about the report.
- **M1 — wait by the door.** 2024: «Mi terrò a disposizione fuori dalla porta» — he promises to wait outside while the
  Director (correctly) gives him no errand: a physical promise that is never carried out.

## Missing (documented, not built)

1. **NPC → NPC speech other than Eleanor's report.** No Arthur → Eleanor channel, so no lie between characters (M6), no
   rehearsed common version, no second-hand contamination.
2. **Overhearing.** Dialogue events have the listener and the speaker as witnesses; proximity is not evaluated for speech
   (it is for actions). Even if it were, `dialogue_q`/`dialogue_a`/`testimony` events are excluded from the
   «Ciò che hai visto o sentito» block (`MeridianAIConversation.cpp:396`), so an overheard answer would not reach the prompt.
3. **Intervention during an interrogation.** The `scenario` suite's Arthur intervention is scripted from Eleanor's
   accusation line; there is no general rule «Arthur hears his name in a testimony → interrupts».
4. **Content of a report.** `NpcInform` passes a sentence and a marker fact (`dyn:informed:eleanor`); the receiver's
   prompt has the sentence among recent events but no rule on whether to admit having been told (M3 drift).
5. **"The player named it first".** A secret named in the question (the letter in M4) is treated like any other secret
   the line touches: a confirmation of something the detective already knows counts as a leak or a confession. A
   distinction «already known to the detective» is a design decision, not a bug fix.
6. **Cross-character contradiction tracking.** The two "different versions" (M5) are judged by each character alone;
   nothing records that the detective told them incompatible stories.

## Incidental bug (from the Agent Studio review)

`MeridianNPC.cpp:274` calls `Speak("letter_shown")`, but Arthur has no `letter_shown` line in `Characters.json`, so that
bark is silent. Not fixed (out of scope, no gameplay consequence beyond the missing line).
