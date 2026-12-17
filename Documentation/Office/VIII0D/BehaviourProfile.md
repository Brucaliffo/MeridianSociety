# Behaviour profile — parameters and their effect

Phase VIII-0D. File: `Content/MeridianAI/Performance/Profiles.json` (`profiles[].behaviour_profile`), schema
`schemas/profile.schema.json`. Values are 0–1. The model is in `Source/MeridianSociety/MeridianPerformance.cpp`.

The profile never decides *what* a character feels. The Director (and the lab) sets the felt emotion. The profile
decides how much of it reaches the face and body, how fast, and how it leaks.

## The emotional pipeline (no lie detector)

| Layer | Meaning | Where it comes from |
|---|---|---|
| **Felt** (internal emotion and intensity) | What the character feels now, on 9 channels: anger, fear, anxiety, suspicion, sadness, happiness, contempt, embarrassment, surprise | Director: the stimulus of each line (intent → `stimuli` in Performance.json), plus a slow drift back to the mood derived from the character state (annoyance, suspicion, exposed secrets) |
| **Shown** (desired emotion) | What the character tries to show (a polite face, calm) | Presets or the lab; empty = "show nothing" |
| **Control** | Self-control right now | `self_control`, lowered by pressure and arousal (below) |
| **Visible** | What reaches the face | `max(felt × (1 − control × suppression), shown × acting) × expressiveness` |
| **Involuntary reactions** | Short micro-expressions, glances, swallowing, blink bursts | Leaks: probability rises with the gap between felt and shown, with pressure, and with low control |

Nothing is shown to the player: no sincerity indicator, no stress percentage, no suspicion notification. A leak is a
physical event (lips pressed for 400 ms, a glance), never a label. There is no rule like "lie → gesture". The same
micro-expression comes from anxiety, from anger held back, or from embarrassment. A controlled liar often shows
nothing at all.

## Parameters

| Parameter | Effect in the model | Arthur | Eleanor |
|---|---|---|---|
| `self_control` | Base of *Control*. Suppresses the felt emotion on the face (× suppression); lowers the probability of micro-leaks and involuntary glances; enables the "recompose" actions (FACE_RELAX, SWALLOW, SILENT_EXHALE) after a leak | 0.90 | 0.45 |
| `expressiveness` | Gain of the whole visible layer (0.2 + 1.05 × value): how wide an expression is when it does show | 0.35 | 0.70 |
| `baseline_anxiety` | Floor of the anxiety channel (× 0.6); adds tension to shoulders and arms, more blinks | 0.25 | 0.45 |
| `impulsiveness` | Lowers control (− 0.08 × value); raises the probability of an immediate micro-reaction to a stimulus | 0.15 | 0.45 |
| `deception_skill` | How well a shown emotion covers the felt one (acting slip: leaks while showing something false fall as skill rises) | 0.85 | 0.30 |
| `emotional_suppression` | How much control actually hides the felt emotion (felt × (1 − control × suppression)) | 0.90 | 0.40 |
| `eye_contact` | Share of time looking at the detective's eyes; length of each eye-contact phase; how soon the gaze returns after an aversion | 0.85 | 0.45 |
| `pressure_sensitivity` | How much each question, accusation or piece of evidence raises *pressure*; pressure lowers control (× 0.35) and raises the anxiety floor | 0.40 | 0.75 |
| `acting_skill` | How fully the shown emotion is produced (0.35 + 0.65 × value) | 0.75 | 0.30 |
| `gesture_frequency` | Rate of habit gestures and of listening nods | 0.30 | 0.60 |
| `blink_frequency` | Base blink rate (6 + 22 × value per minute, raised by anxiety, fear and pressure, lowered while staring) | 0.35 | 0.60 |
| `personal_gestures` | Gestures and micro-expressions this character prefers; they are chosen twice as often when a leak or a habit gesture fires | ADJUST_CUFF, TIGHTEN_JAW, RAISE_LEFT_EYEBROW | PRESS_LIPS, BLINK_RAPID, SWALLOW |
| `humanity` | 1 = human. Below 1 the idle loses breathing variation, weight shifts and micro-movements ("Presenza innaturale" preset, horror) | 1.0 | 1.0 |
| `baseline_emotion` | Emotions felt at rest | suspicion 0.1 | anxiety 0.15 |
| `rest_poses` | Relative weights of the resting arm poses: arms relaxed at the sides, hands clasped in front (the butler's rest), hands behind the back. The character settles into one for 14–34 s, then may change; fear favours the arms at the sides; any arm gesture takes the arms over | sides 0.25, front 0.4, behind 0.35 | sides 0.7, front 0.3 |

Dynamics: the felt emotion rises with τ ≈ 0.7 s and fades with τ ≈ 6 s (surprise 0.15 s / 1.2 s). Pressure fades with
τ ≈ 30 s. In the game the felt emotion drifts back to the mood of the character state; in the lab the sliders hold it.

## The involuntary glance (mandatory scenario)

`Performance.json → glances`: Arthur, target `letter`, facts `F_letter_exists`, `F_arthur_kept_letter`,
`F_letter_content`, base 0.85.

- It is evaluated only when the Director's intent classification says the line **touches one of those secrets that
  Arthur knows and has not yet revealed**. A word alone does not trigger it: "Vi piace scrivere lettere?" names letters
  but touches no secret, and gave 0 glances in 8 trials at the lowest self-control.
- Probability: `base × (1 − control)^0.7 × (0.45 + arousal) × (0.6 + 0.6 × pressure)`, at most 0.9.
- Target: the **real position** of the letter in the scene (inside the drawer). If the detective is holding the letter,
  the glance goes to the letter in the detective's hand instead.
- It starts 250–500 ms after the line and lasts 0.3–0.75 s. The eyes lead and the head follows only a little (8–22 %).
  Then the gaze returns to the detective.
- With Arthur's profile (control 0.9) it is rare on a first question and becomes possible under pressure.

Measured (lab, `-MeridianNoLLM`, a fresh case for every trial, the same question «Sapete dove si trova la lettera?»).
These numbers are from base 0.6, before it was raised to 0.85:

| self_control | trials | glances | delay |
|---|---|---|---|
| 0.9 (Arthur) | 10 | 0 | — |
| 0.6 | 10 | 2 | 0.39–0.50 s |
| 0.3 | 10 | 2 | 0.37–0.51 s |
| 0.3, «Vi piace scrivere lettere?» | 8 | 0 | — |
| 0.3, neutral question | 8 | 0 | — |

After this measurement the base was raised from 0.6 to 0.85. At control 0.3 the probability on a first question was
0.31, too low for a character who has lost control. See `Report.md` for the repeated measurement.
