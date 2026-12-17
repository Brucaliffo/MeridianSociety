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
| Weight shift | real | pelvis slide and roll, spine compensation | the feet do not move |
| Posture micro-variations, head noise | real | procedural | — |
| NOD, HEAD_SHAKE, HEAD_TILT | real | head chain (spine_05, neck_01, neck_02, head) | — |
| Head turn, eyes leading head and torso (TURN_TO / LOOK_AT) | real | eyes first, head beyond 6°, torso beyond 40°, anatomical limits | — |
| SHOULDERS_TENSE / SHOULDERS_RELAX | real | clavicles | — |
| LEAN_IN, DEFENSIVE_POSTURE | real | spine | — |
| STOP_ACTIVITY | real | breath held, idle movement reduced | — |
| HALF_STEP_BACK | provisional | the torso leans back | **missing**: a real half step (feet), which needs an animation or foot IK |
| CLENCH_FISTS | provisional | the arms tense toward the body | **missing**: the fingers closing (hand pose) |
| ADJUST_CUFF | provisional | IK on both arms (right forearm forward, left hand to the right wrist) and a glance at the wrist | **missing**: the fingers pulling the cuff; to be replaced by an animation |
| CROSS_ARMS | provisional | IK on both arms | forearms cross, hands do not tuck in; the T-shirt sleeve shows the arm through the cloth |
| CLASP_HANDS | provisional | IK on both arms | the fingers do not interlace |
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
