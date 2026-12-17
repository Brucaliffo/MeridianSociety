# Playtest fix — Whitmore and the open drawer (17 Dec 2026)

**Source:** the user's playtest of `Builds\VIII0C`, 07:23–07:30, recorded in `Saved\AISandbox\default\events.jsonl` of
that build.

## What the player saw

1. The detective opens the drawer.
2. Whitmore interrupts and «asks» to close it, but does not close it.
3. Each time a conversation ends, he interrupts again with a new line (three times in two minutes).
4. Asked «who said I may not look in the drawer?», he answers «I never said that».

## Causes

| # | Cause | Evidence |
|---|---|---|
| 1 | A character's spontaneous lines (reactions, not answers) never entered its own conversation memory. The speech event listed the listeners, not the speaker. | `npc_speech` 07:29:34, then the denial at 07:30:02 |
| 2 | He could not reach the drawer because the detective was in the way. The close was refused at 213 cm (limit 170) without consequence, and his words still spoke of closing it. | `npc_action_refused` twice |
| 3 | After an intervention there was only a 6 s cooldown, which ran out during the conversation. At the end of each talk he saw the open drawer again and started over. | interventions 0.1 s and 0.3 s after `dialogue_end` |

## Changes

| File | Change |
|---|---|
| `MeridianAIDirector.cpp` | Each spontaneous line (live or authored) is added to the speaker's memory, as an answer is. New `NpcNotice`: a perception event visible only to the character. It records that he saw the open drawer and remarked on it. |
| `MeridianNPC.cpp/.h` | **One warning per opening of the drawer** (`bDrawerWarned`, reset when the drawer closes). If it is still open later, he goes back to close it without saying anything. After a conversation he waits at least 4 s before acting. If he stops short of the drawer and the detective is in the way, he asks **once** to step aside (`drawer_blocked`) and waits up to 15 s. He closes it as soon as there is room; otherwise he keeps watch and tries again after 25 s. The closing line is spoken only after a successful close. |
| `Characters.json` | New `drawer_blocked` situation and authored line for Arthur (behaviour text, not lore). |
| `MeridianAIScenarios.cpp` | Scenario **A2**: the detective stands between the butler and the drawer, talks to him and ends the talk. It checks that: <br>• he closes the drawer or asks the detective to step aside; <br>• he never speaks of closing without closing; <br>• his own words and the open drawer are in his prompt; <br>• there is one warning per opening; <br>• he closes the drawer once the detective steps aside. |

## Results

- **Scenario suite:** 21/21 (14 before, plus 7 new A2 checks).
- **Not reproduced by the test:** the case in which the detective truly blocks the only way to the drawer. In the
  test placements Whitmore walked round the detective and closed it (at 61–85 cm). The «step aside» branch is
  therefore compiled and reasoned through, but has only the playtest as evidence. It should be tried in play by
  standing in the narrow passage on the chair side of the desk.

## Seen in the same log, not changed here

- «Routine» repeated as a word: the repetition filter compares sentences, not single words.
- Pressing lines classified as small talk: «mi pare che lei sia sulla difensiva», «perché era così preoccupato che lo
  vedessi?». The intent lexicon lacks words such as «difensiva», «preoccupato» and «nascondere».
- «Lei» instead of «voi» in the spontaneous reactions.

## Regression after the fix

| Suite | Result |
|---|---|
| Legacy suites | knowledge 18/18, interrogation 20/20, consistency 8/8, persist 6/6 |
| Scenario | 21/21 |
| VIII-0B dialogue suites (seed 1905) | 41/41 |
| Multi-agent | 11/12 per seed: M7, overhearing, is not implemented, unchanged |

**Build:** `Builds\VIII0C_fix1\Windows\MeridianSociety.exe`. It is a new folder; `Builds\VIII0C` is untouched.
