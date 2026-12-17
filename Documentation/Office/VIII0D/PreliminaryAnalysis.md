# Phase VIII-0D — Preliminary analysis

**Date:** 17 December 2026. Engine: UE 5.9 (`C:\Program Files\Epic Games\UE_5.9`).
**Machine:** RTX 4080 SUPER 16 GB, i7-14700K, 32 GB RAM.

## 1. What the installation offers

| Component | Location | Status in the project | Use in this phase |
|---|---|---|---|
| **MetaHuman Creator** (in-editor, beta) | `Plugins/MetaHuman/MetaHumanCharacter` | not enabled | Create Arthur (face, body, skin, groom, wardrobe) and assemble him into the project |
| MetaHuman SDK / RigLogic | `Plugins/MetaHuman/MetaHumanSDK`, `Plugins/Animation/RigLogic` | pulled in by the Creator | Runtime face rig: control curves → joints + blend shapes |
| Face Control Board rig | `MetaHumanCharacter/Content/Face/Face_ControlBoard_CtrlRig` | — | Reference for the control names; manual posing in Sequencer |
| Head movement IK | `MetaHumanCharacter/Content/Face/CR_MetaHuman_HeadMovement_IK_Proc` | — | Procedural head and neck |
| MetaHuman Animator, Live Link Face | `Plugins/MetaHuman/MetaHumanAnimator`, `MetaHumanLiveLink` | not enabled | Performance capture: not needed now (later, optional) |
| Control Rig, IK Rig / Retargeter | engine | available | Procedural body gestures; retargeting future mocap |
| Template animations | `MetaHumanCharacter/Content/Animation/TemplateAnimations` | — | To be inspected after assembly |

**Not installed locally.** These come from Epic's servers through the Creator and need the user's Epic sign-in:

- the preset library (heads and bodies);
- grooms (hair, moustaches, eyebrows);
- wardrobe items;
- high-resolution skin textures;
- the **auto-rigging service**, which turns the sculpted face into a rigged face.

So this step is manual (see `ArthurCreationGuide.md`).

## 2. Runtime face control: the chosen approach

The MetaHuman face is driven by **RigLogic**, which reads named control curves (`CTRL_expressions_*`) and produces
joint and blend-shape deformation. **276 controls** were extracted from the 5.9 Face Control Board. They include every
movement the brief asks for:

| Brief | Native controls |
|---|---|
| Raise one eyebrow / frown | `browRaiseInL/R`, `browRaiseOuterL/R`, `browDownL/R`, `browLateralL/R` |
| Jaw tension | `jawClenchL/R`, `jawChinCompressL/R`, `jawChinRaise*` |
| Pressed lips, suppressed smile | `mouthLipsPressL/R`, `mouthLipsTighten*`, `mouthPress*`, `mouthCornerPullL/R`, `mouthDimpleL/R`, `mouthCornerSharpen*` |
| Eyes widen / narrow, blinks | `eyeWidenL/R`, `eyeSquintInnerL/R`, `eyeBlinkL/R` |
| Gaze | `eyeLookLeft/Right/Up/DownL/R` (plus head and neck bones) |
| Nostril flare, disgust | `noseWrinkleL/R`, `noseWrinkleUpperL/R` |
| **Swallow** | `neckSwallowPh1…Ph5` (a five-phase swallow) |
| **Breathing, silent exhale** | `neckThroatInhale`, `neckThroatExhale` |
| Neck tension | `neckMastoidContractL/R`, `neckStretchL/R`, `neckDigastricUp/Down` |

**Approach.** A C++ *performance controller* computes, every frame, the value of each control. It sums:

- the base emotion;
- the micro-expressions;
- the blinks;
- the gaze.

It then applies the character's concealment and the limits of the controls. The values are written as animation
curves into the face's animation graph, before the RigLogic node.

- No mesh deformation of our own.
- Works in a packaged build, because RigLogic is the runtime path MetaHumans use in games.
- No second LLM call.

The gaze is computed from the **real world position** of its target (the drawer anchor, the detective's camera, an NPC's
head). The eyes lead and the head follows: the head as a bone rotation clamped to anatomical limits, and the torso only
for large angles.

**Rejected alternatives:**

- Sequencer animations per expression: not composable at runtime.
- Morph targets set directly: they bypass RigLogic and break correctives.
- Live Link at runtime: needs a capture source.

## 3. Body

| Need | Solution | Available now |
|---|---|---|
| Breathing, weight shift, posture micro-variation, head tilt, shoulder tension, a half step back or forward, turning towards someone | Procedural: bone offsets added on top of the idle, plus existing locomotion | yes |
| Hands clasped, fists, arms crossed, adjusting the cuffs, hand to chin, nodding, shaking the head | Nodding and head shakes are procedural. The hand gestures need **animation assets** (Fab, Mixamo, ActorCore or mocap), retargeted with IK Retargeter. They can be approximated with Control Rig poses, at lower quality | partly |

The NPCs currently use the engine's tutorial mannequin (`TutorialTPP`). A MetaHuman body uses its own skeleton, so the
idle and walk need either the MetaHuman template animations or a retarget. To be verified after assembly.

## 4. GPU budget (with Qwen3 8B on the same card)

From VIII-0C, whole-card use:

| Situation | Whole card |
|---|---|
| Game + 8B fully on the GPU, during an interrogation | about **10.1 GB of 16.4 GB** |
| Idle desktop | 1.7 GB |

That leaves about **6 GB** for a MetaHuman. As an order of magnitude to be measured: a high-LOD MetaHuman with strand
grooms takes 1–2.5 GB of VRAM, and strand hair is the largest GPU cost at close range. Mitigations if needed:

- card-based or optimised grooms beyond the close-up;
- the «Optimized» assembly pipeline;
- 2k textures;
- partial offload of the model (28 layers was smooth at 1440p in VIII-0C).

The approved lighting and graphics settings will not be touched.

## 5. Dependencies requiring the user

1. Sign in to the Epic account inside the MetaHuman Creator and accept its terms.
2. Create, rig and assemble Arthur (`ArthurCreationGuide.md`), about 30–60 minutes.
3. Later, optionally: choose animation packs for hand gestures (none will be downloaded or bought without approval).

ElevenLabs is **not** used in this phase: the voice-cue catalogue is prepared without spending credits.

## 6. What proceeds without the MetaHuman

- The behavioural model: profile, internal emotion, self-control, intended and involuntary emotion, visible result.
- The micro-expression and gaze scheduler, which outputs control values against the real control names.
- The JSON schemas and presets.
- The voice-cue catalogue.
- The Director hooks: reactions that start while the LLM is generating.
- The debugger fields and the Lab UI.

All of this is testable headless with deterministic tests on the produced control values.
