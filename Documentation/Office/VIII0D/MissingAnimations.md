# Gestures: real, provisional, missing

Phase VIII-0D. Arthur's body runs on one of Epic's MetaHuman idle loops (`AS_Arthur_StandIdle`, copied from the
MetaHumanCharacter plugin) and a walk loop. Everything else is procedural, in C++ (`UMeridianPerfAnimInstance`): a layer
on top of the idle that rotates the spine, neck, head and clavicles, solves the arms with two-bone IK, and writes the
RigLogic face controls.

The brief's order of preference was procedural > Control Rig > IK > additive > montage > existing assets. Nothing was
bought or downloaded.

| Gesture | Status | How | Limits |
|---|---|---|---|
| Breathing (chest, shoulders, throat, nostrils) | real | procedural, rate and depth from arousal | — |
| Carriage (tall chest and shoulders back when composed, sunken with sadness or shame), narrower stance | real | procedural on spine, neck, clavicles, thighs | — |
| Relaxed arms (elbows soft, close to the body, following breath and weight shift) | real | procedural | — |
| Fingers (relaxed half-closed hands, closing with tension) | real | procedural flexion of index, middle, ring and little finger, axis measured on the hand | the thumb does not move |
| Resting poses: hands clasped in front, hands behind the back (hands behind are brought out to the sides before any arm gesture; hand paths arc round the hips; the forearm takes the roll of the hand) | real | two-bone IK plus hand orientation, chosen by the profile's `rest_poses` | the fingers of the two hands touch without true contact (slight interpenetration in front) |
| Weight shift | real | pelvis slide and roll, spine compensation | the feet do not move |
| Posture micro-variations, head noise | real | procedural | — |
| NOD, HEAD_SHAKE, HEAD_TILT | real | head chain (spine_05, neck_01, neck_02, head) | — |
| Head turn, eyes leading head and torso (TURN_TO / LOOK_AT) | real | eyes first, head beyond 6°, torso beyond 40°, anatomical limits | — |
| SHOULDERS_TENSE / SHOULDERS_RELAX | real | clavicles | — |
| LEAN_IN, DEFENSIVE_POSTURE | real | spine | — |
| STOP_ACTIVITY | real | breath held, idle movement reduced | — |
| HALF_STEP_BACK | provisional | the torso leans back | **missing**: a real half step (feet), which needs an animation or foot IK |
| CLENCH_FISTS | real | the arms come down (a resting pose is released first) and the fingers close | the thumb does not fold over the fingers |
| ADJUST_CUFF | real | right forearm forward, palm in; the left fingers come over the right cuff from above | no contact: the left fingers hover on the wrist |
| CROSS_ARMS | **missing** | played as DEFENSIVE_POSTURE + CLASP_HANDS (same meaning: closing up) | tried with two-bone IK in several versions: the forearms, wrists and hands never read as natural, so the pose is off. Needs an authored animation (mocap or hand-keyed). `-MeridianCrossArms` brings the IK pose back in the Lab |
| CLASP_HANDS | real | the same pose as the resting "clasped in front": two-bone IK plus hand orientation | the fingers do not interlace |
| HAND_TO_CHIN | **missing** | tried with IK, removed: without a hand pose the wrist hangs and the gesture looks wrong | animation or Control Rig pose |
| Hands during speech (beats) | **missing** | — | animation set |
| Sitting, standing up, walking to an object, picking up and handing over objects | **missing** | — | animations |

## Animations to source (not bought: needs approval)

| Need | Possible sources |
|---|---|
| Butler idle set (hands behind the back, hands clasped in front), cuff adjust, hand to chin, finger poses | mocap of our own (Rokoko or a phone-based capture), or an animation pack from Fab |
| Conversational gestures with hands (beats, "after you", refusal) | Fab / ActorCore conversation packs; Mixamo (free, needs retargeting to the MetaHuman skeleton and a licence check for this use) |
| Half step back, turning on the spot, walk to an object and pick up | Fab locomotion packs, or the MetaHuman animator samples already in the plugin (check the licence) |
| Lip sync for prerecorded voice cues | MetaHuman Animator from audio (in the plugin; needs the audio files first) |

## Clothing (not an animation, but it limits the close-ups)

The MetaHuman Creator wardrobe used for Arthur is the default **T-shirt and shorts**. A 1905 butler needs a tailcoat,
waistcoat, stiff collar and trousers. These are not in the free Creator wardrobe. Options: a garment from Fab (to be
bought), or modelling one (Marvelous Designer / Blender), then fitting it in the Creator. Until then the lab shows the
face and posture faithfully, but the costume is placeholder.
