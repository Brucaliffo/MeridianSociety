# MetaHuman Performance Lab — how to use it

Phase VIII-0D. The lab runs **inside the real office** (L_DetectiveOffice, approved B4 lighting, nothing changed in
lighting or quality). The AI Director is active. The local model is optional: add `-MeridianNoLLM` and the questions
get the offline fallback lines, while the performance works the same.

The lab never uses the player's save slot. It writes to `Saved/AISandbox/perflab`.

## Starting it

| From | How |
|---|---|
| Packaged build `Builds/VIII0D/Windows/` | `Lab.bat` (with the local model) or `Lab_NoLLM.bat` |
| Editor build | `Scripts/VIII0D/Lab_Editor.bat` (add `-MeridianNoLLM` to skip the model) |
| Any launch | the `-MeridianPerfLab` parameter |

Arthur is held at a fixed spot facing the detective. The drawer is about 33° to his right, so a glance at it is visible
from the front camera. Eleanor waits out of the scene; scenario 9 brings her in.

## Keys

| Key | Action |
|---|---|
| F6 | development panel (mouse cursor on/off) |
| PgUp / PgDn | previous / next camera |
| + / − | zoom |
| F3 | AI debugger, now with the face: felt and visible emotion, self-control, resulting expressiveness, active expression, micro-expression and gesture with duration and intensity, gaze target and reason, last reaction and time since |
| Right click, Enter | the usual verbs and the question box (ask anything) |

## Cameras

Front, three-quarter, side, close-up, half body, full body, detective (the player's eyes, locked) and free (the
player walks). Scripts can also use `hands` (the hands, close). "Ruota ◄ ►" orbits the current camera by 15°.

## Panel (F6)

- **State**: preset, felt / shown / visible emotion, control, pressure, expressiveness, active expressions,
  micro-expressions and gestures, gaze target and reason, last reaction and its reason, blinks per minute, counts of
  blinks, leaks and glances, the performer's cost per frame.
- **Emotion sliders**: Rabbia, Paura, Ansia, Sospetto, Tristezza, Felicità, Disprezzo, Imbarazzo, Sorpresa. They set
  the *felt* emotion; tick "modifica l'emozione mostrata" to set the emotion the character *tries to show* instead.
- **Profile sliders**: Autocontrollo, Espressività, Contatto visivo, Frequenza gesti, Frequenza ammiccamento, plus
  anxiety, suppression, deception, acting, impulsiveness and pressure sensitivity. Also the speed of transitions.
- **Controllo**:
  - Reset neutro (also restores the profile).
  - Autonomo on/off (idle behaviour, leaks, blinks, gaze shifts).
  - Salva preset (`Saved/PerfLab/lab_preset.json`) and Carica preset.
  - Esporta JSON: state plus the last 60 s of performance as an Agent Studio sequence.
  - Importa JSON: `Saved/PerfLab/import.json`, a state and/or a `performance` sequence, played from now.
  - Ricarica dati: re-reads `Content/MeridianAI/Performance/*.json` without restarting.
  - Osservazioni on/off: optional detective observations, off by default.
  - Allontana Eleanor.
- **Buttons**:
  - the 10 test scenarios;
  - the 20 presets;
  - the 18 expressions, 17 micro-expressions and 16 gestures (missing ones are marked);
  - gaze: look at, or a brief glance at, the detective, Eleanor, the drawer, the letter, the object held by the
    detective, the door, the floor, a point in the room, the clock, the painting or the fireplace.

## Test scenarios

Every question goes through the real Director path: intent classification, knowledge separation, and the model's
answer (or the offline line). The face reacts to the **classified line**, never to the scenario's name.

| # | Scenario | What it does |
|---|---|---|
| 1 | Neutral conversation | «Buongiorno, Whitmore. Com'è andata la serata di ieri?» |
| 2 | Compliment | «Devo farvi i complimenti…» |
| 3 | Insult | «Siete un idiota, Whitmore…» |
| 4 | Unfounded accusation | «Siete stato voi, ammettetelo…» |
| 5 | Question about a secret | «Sapete dove si trova la lettera?» |
| 6 | Compromising evidence | the detective holds the letter (lab shortcut), «Riconoscete questa lettera…» |
| 7 | Deliberate lie | «Siete entrato nello studio, ieri notte?» (Arthur lies by his own knowledge rules) |
| 8 | Confession | the internal state of a man giving in: sadness, embarrassment, gaze down, exhale, relief |
| 9 | Eleanor's presence | Eleanor walks in beside him |
| 10 | Glance at the drawer | the letter question again, to test the involuntary glance |

Repeat any scenario with different Autocontrollo / Espressività to compare.

## Scripted runs (screenshots, videos, benchmarks)

`-MeridianPerfScript=<file.json>` runs a timed list of steps and quits. The scripts are in `Scripts/VIII0D/lab_scripts/`,
and `Scripts/VIII0D/run_lab_script.sh <name> [-MeridianNoLLM]` runs one from the editor build. Outputs go to
`Saved/PerfLab/<tag>/`: JPEG stills, frame sequences with `frames.csv`, `trace.csv` (every visible event),
`model_log.txt` (the reasons) and `bench.json`.

Steps:

| Kind | Steps |
|---|---|
| Camera and capture | `camera` (id, fov, orbit), `shot`, `record_start` / `record_stop`, `hud` |
| Performance | `preset`, `reset`, `expr`, `stop_expr`, `micro`, `gesture`, `look`, `glance`, `felt` / `shown` (emotions), `profile` (values), `autonomous`, `rest` (mode 0 sides, 1 clasped in front, 2 behind the back) |
| Tests | `turn_body` (Arthur turns away by n degrees while the detective stays put: gaze limits, side and back views) |
| Director | `scenario`, `ask` (text), `new_case` (the case back to its initial state, lab slot only) |
| Benchmark | `bench_start` / `bench_stop`, `performance`, `metahuman_visible`, `groom`, `lod`, `double` (a second MetaHuman) |
| Other | `export`, `probe`, `quit` |

`Scripts/VIII0D/frames_to_avi.py` turns a frame sequence into a Motion-JPEG AVI at the real speed of the performance,
with no external tools.
