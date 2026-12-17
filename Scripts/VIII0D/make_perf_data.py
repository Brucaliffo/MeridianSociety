"""Phase VIII-0D: writes Content/MeridianAI/Performance/*.json (expressions, micro-expressions, gestures, glance rules,
stimuli, observations, presets, behaviour profiles, voice-cue catalogue) and the JSON schemas for Agent Studio.

Face controls are RigLogic expression controls without the CTRL_expressions_ prefix; every name is checked against
the rig's control list (mh_face_controls.txt, exported from Arthur's face). Shapes were authored from the peaks of
Epic's reference facial poses (Saved/face_reference_curves.json) and toned down for a restrained 1905 butler.

Run:  python Scripts/VIII0D/make_perf_data.py
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Content", "MeridianAI", "Performance")
SCHEMAS = os.path.join(ROOT, "Documentation", "Office", "VIII0D", "schemas")
CONTROLS = {l.strip().replace("CTRL_expressions_", "") for l in open(os.path.join(os.path.dirname(__file__), "mh_face_controls.txt")) if l.strip()}
errors = []


def c(**kw):
    """Controls. A name ending in _ is expanded to its L and R controls."""
    out = {}
    for k, v in kw.items():
        names = [k[:-1] + "L", k[:-1] + "R"] if k.endswith("_") else [k]
        for n in names:
            if n not in CONTROLS:
                errors.append(n)
            out[n] = round(v, 3)
    return out


# ---------------------------------------------------------------- 18 expressions
E = []


def expr(id, label, emotion, controls, i=0.35, h=1.6, o=0.7, curve="smooth", asym=0.0, prio=1, cool=0.0, incompatible=(), head=(0, 0, 0)):
    E.append({"id": id, "label": label, "emotion": emotion, "controls": controls, "in": i, "hold": h, "out": o, "curve": curve,
              "asymmetry": asym, "priority": prio, "cooldown": cool, "incompatible": list(incompatible), "head": list(head)})


expr("NEUTRAL", "Neutro", "", {}, 0.6, 0.0, 0.6, prio=0)
expr("HAPPINESS", "Felicità", "happiness", c(mouthCornerPull_=0.72, eyeSquintInner_=0.4, eyeCheekRaise_=0.55, mouthDimple_=0.3, mouthUpperLipRaise_=0.08),
     0.4, 2.0, 0.9, asym=0.08, incompatible=["ANGER", "SADNESS", "FEAR"], head=(2, 0, 1))
expr("SADNESS", "Tristezza", "sadness", c(browRaiseIn_=0.68, browLateral_=0.45, mouthCornerDepress_=0.5, jawChinRaiseD_=0.32, noseNasolabialDeepen_=0.2),
     0.8, 2.5, 1.4, incompatible=["HAPPINESS", "AMUSEMENT"], head=(-7, 0, 2))
expr("ANGER", "Rabbia", "anger", c(browDown_=0.72, browLateral_=0.45, eyeSquintInner_=0.45, noseWrinkleUpper_=0.3, noseNostrilDilate_=0.5, jawClench_=0.55,
     mouthLipsPress_=0.35, mouthUpperLipRaise_=0.22), 0.3, 1.8, 0.9, curve="ease_out", prio=3, incompatible=["HAPPINESS", "AMUSEMENT", "RELIEF"], head=(-4, 0, 0))
expr("FEAR", "Paura", "fear", c(browRaiseIn_=0.7, browRaiseOuter_=0.45, browLateral_=0.5, eyeWiden_=0.62, mouthStretch_=0.3, jawChinCompress_=0.2),
     0.2, 1.5, 1.0, curve="ease_out", prio=3, incompatible=["HAPPINESS", "AMUSEMENT"], head=(-3, 0, 0))
expr("SURPRISE", "Sorpresa", "surprise", c(browRaiseIn_=0.8, browRaiseOuter_=0.72, eyeWiden_=0.72, jawOpen=0.28),
     0.12, 0.6, 0.8, curve="ease_out", prio=4, cool=2.0, head=(3, 0, 0))
expr("DISGUST", "Disgusto", "", c(noseWrinkle_=0.55, mouthUpperLipRaise_=0.5, browDown_=0.35, eyeSquintInner_=0.3, mouthCornerDepress_=0.22),
     0.3, 1.2, 0.8, asym=0.15, prio=2, head=(-2, 0, -2))
expr("CONTEMPT", "Disprezzo", "contempt", c(mouthCornerPullR=0.42, mouthDimpleR=0.35, eyeSquintInner_=0.15, browDown_=0.08),
     0.35, 1.6, 0.8, asym=-0.6, prio=2, head=(3, 0, -3))
expr("SUSPICION", "Sospetto", "suspicion", c(eyeSquintInner_=0.42, browDown_=0.3, browLateral_=0.2, browRaiseOuterL=0.15),
     0.5, 2.0, 0.9, asym=0.25, head=(-2, 0, 3))
expr("ANXIETY", "Ansia", "anxiety", c(browRaiseIn_=0.42, browLateral_=0.35, mouthLipsPress_=0.22, mouthStretch_=0.12, eyeWiden_=0.12),
     0.6, 2.0, 1.2, head=(-2, 0, 0))
expr("EMBARRASSMENT", "Imbarazzo", "embarrassment", c(mouthCornerPull_=0.22, browRaiseIn_=0.3, mouthLipsPress_=0.2, eyeSquintInner_=0.1),
     0.45, 1.6, 0.9, asym=0.2, head=(-9, 0, 4))
expr("INTEREST", "Interesse", "", c(browRaiseOuter_=0.3, browRaiseIn_=0.2, eyeWiden_=0.15), 0.4, 1.8, 0.8, head=(0, 0, 5))
expr("CONFUSION", "Confusione", "", c(browDownL=0.48, browRaiseOuterR=0.42, browLateral_=0.2, mouthCornerDepress_=0.1), 0.4, 1.6, 0.8, asym=0.3, head=(0, 0, 6))
expr("RELIEF", "Sollievo", "", c(mouthCornerPull_=0.2, browRaiseIn_=0.2, eyeSquintInner_=0.08), 0.8, 1.8, 1.2, incompatible=["ANGER", "FEAR"], head=(-3, 0, 0))
expr("IRRITATION", "Irritazione", "", c(browDown_=0.45, eyeSquintInner_=0.3, mouthLipsPress_=0.35, noseNostrilDilate_=0.3, jawClench_=0.3),
     0.35, 1.6, 0.8, asym=0.1, prio=2, head=(-2, 0, 0))
expr("AMUSEMENT", "Divertimento", "", c(mouthCornerPull_=0.45, eyeSquintInner_=0.3, eyeCheekRaise_=0.35, mouthDimple_=0.2),
     0.35, 1.4, 0.8, asym=0.3, incompatible=["ANGER", "SADNESS"], head=(2, 0, 3))
expr("CONCERN", "Preoccupazione", "", c(browRaiseIn_=0.5, browDown_=0.22, browLateral_=0.3, mouthCornerDepress_=0.15), 0.6, 2.0, 1.0, head=(-3, 0, 2))
expr("DETERMINATION", "Determinazione", "", c(browDown_=0.35, jawClench_=0.4, mouthLipsPress_=0.3, eyeSquintInner_=0.2), 0.4, 2.0, 0.9, head=(-3, 0, 0))

# ---------------------------------------------------------------- 17 micro-expressions (150-1200 ms)
M = []


def micro(id, label, controls, lo, hi, leaks, attack=0.25, release=0.45, cool=1.5, sided=False, regulation=False, special="", breath=0.0):
    M.append({"id": id, "label": label, "controls": controls, "min_ms": lo, "max_ms": hi, "attack": attack, "release": release, "cooldown": cool,
              "sided": sided, "regulation": regulation, "special": special, "breath": breath, "leaks": leaks})


micro("RAISE_LEFT_EYEBROW", "Sopracciglio sinistro", c(browRaiseOuterL=0.7, browRaiseInL=0.3), 300, 900, {"suspicion": 0.6, "surprise": 0.3, "contempt": 0.3})
micro("RAISE_RIGHT_EYEBROW", "Sopracciglio destro", c(browRaiseOuterR=0.7, browRaiseInR=0.3), 300, 900, {"suspicion": 0.6, "surprise": 0.3, "contempt": 0.3})
micro("BROW_FROWN", "Aggrottare", c(browDown_=0.6, browLateral_=0.4), 250, 800, {"anger": 0.6, "suspicion": 0.4, "anxiety": 0.3})
micro("TIGHTEN_JAW", "Mascella contratta", c(jawClench_=0.7, mouthLipsPress_=0.15), 300, 1000, {"anger": 0.8, "anxiety": 0.25})
micro("PRESS_LIPS", "Labbra serrate", c(mouthLipsPress_=0.7), 250, 900, {"anxiety": 0.7, "anger": 0.4, "sadness": 0.3, "embarrassment": 0.3, "fear": 0.3})
micro("LIP_CORNER_RAISE", "Angolo della bocca", c(mouthCornerPullR=0.4, mouthDimpleR=0.25), 200, 700, {"contempt": 0.8, "happiness": 0.3}, sided=True)
micro("BRIEF_SMILE", "Sorriso breve", c(mouthCornerPull_=0.5, eyeCheekRaise_=0.25), 300, 1000, {"happiness": 0.8, "embarrassment": 0.5})
micro("SUPPRESS_SMILE", "Sorriso trattenuto", c(mouthCornerPull_=0.35, mouthLipsPress_=0.4, jawChinRaiseU_=0.2), 400, 1200, {"happiness": 0.6, "embarrassment": 0.4, "contempt": 0.3})
micro("EYES_WIDEN", "Occhi sgranati", c(eyeWiden_=0.7, browRaiseIn_=0.3), 150, 450, {"fear": 0.8, "surprise": 1.0}, attack=0.15, release=0.5)
micro("EYES_NARROW", "Occhi socchiusi", c(eyeSquintInner_=0.6), 300, 900, {"suspicion": 0.8, "anger": 0.4, "contempt": 0.3})
micro("BLINK_RAPID", "Battito rapido", {}, 400, 900, {"anxiety": 0.6, "fear": 0.3, "embarrassment": 0.3}, special="blink_rapid", cool=4.0)
micro("BLINK_SLOW", "Battito lento", {}, 500, 1200, {"contempt": 0.4, "sadness": 0.4}, special="blink_slow", cool=4.0)
micro("NOSTRIL_FLARE", "Narici dilatate", c(noseNostrilDilate_=0.7), 250, 800, {"anger": 0.7, "fear": 0.2})
micro("SWALLOW", "Deglutire", c(neckSwallowPh2=0.5, neckSwallowPh3=0.85, neckSwallowPh4=0.5, jawChinRaiseU_=0.15), 500, 1000, {"anxiety": 0.5, "fear": 0.4},
      attack=0.35, release=0.4, cool=5.0, regulation=True)
micro("SILENT_EXHALE", "Espirazione silenziosa", c(jawOpen=0.04),
      600, 1200, {"anger": 0.3, "sadness": 0.3}, attack=0.2, release=0.6, cool=6.0, regulation=True, breath=1.0)
micro("FACE_TENSION", "Tensione del volto", c(browDown_=0.2, jawClench_=0.3, eyeSquintInner_=0.2, mouthLipsPress_=0.2), 400, 1200, {"anxiety": 0.5, "anger": 0.5, "fear": 0.3})
micro("FACE_RELAX", "Rilassare il volto", {}, 500, 1200, {}, attack=0.3, release=0.5, cool=3.0, regulation=True, special="relax")

# ---------------------------------------------------------------- gestures
G = []


def gesture(id, label, status, method, notes, duration=1.2, amplitude=1.0):
    G.append({"id": id, "label": label, "status": status, "method": method, "notes": notes, "duration": duration, "amplitude": amplitude})


gesture("NOD", "Annuire", "real", "procedural head chain", "Due oscillazioni di pitch distribuite su collo e testa.", 0.9)
gesture("HEAD_SHAKE", "Scuotere la testa", "real", "procedural head chain", "Tre oscillazioni di yaw.", 1.1)
gesture("HEAD_TILT", "Inclinare la testa", "real", "procedural head chain", "Roll fino a 7 gradi.", 2.0)
gesture("SHOULDERS_TENSE", "Spalle tese", "real", "procedural clavicles", "Clavicole alzate e chiuse.", 2.0)
gesture("SHOULDERS_RELAX", "Spalle rilassate", "real", "procedural clavicles", "Rilascio della tensione.", 2.0)
gesture("LEAN_IN", "Avvicinarsi col busto", "real", "procedural spine", "Inclinazione in avanti dalla colonna bassa.", 2.0)
gesture("HALF_STEP_BACK", "Mezzo passo indietro", "provisional", "procedural spine (lean back)",
        "Solo arretramento del busto: il passo dei piedi richiede un'animazione o foot IK.", 1.6)
gesture("DEFENSIVE_POSTURE", "Postura difensiva", "real", "procedural spine + clavicles", "Busto indietro, spalle chiuse.", 2.5)
gesture("STOP_ACTIVITY", "Fermarsi", "real", "procedural breath hold", "Respiro trattenuto, micro-movimenti ridotti.", 1.5)
gesture("WEIGHT_SHIFT", "Spostare il peso", "real", "procedural pelvis + spine", "Spostamento laterale del bacino con compenso della colonna.", 3.0)
gesture("TURN_TO", "Voltarsi verso qualcuno", "real", "gaze chain", "Occhi, poi testa, poi busto oltre i 40 gradi (LOOK_AT <bersaglio>).", 1.0)
gesture("CLENCH_FISTS", "Pugni chiusi", "provisional", "procedural arms (tension)",
        "Braccia tese verso il corpo; la chiusura delle dita richiede una posa della mano (Control Rig o animazione).", 1.8)
gesture("ADJUST_CUFF", "Sistemarsi il polsino", "provisional", "two-bone IK on both arms + glance at the wrist",
        "IK delle braccia; le dita non afferrano davvero il polsino. Da sostituire con un'animazione.", 1.6)
gesture("CROSS_ARMS", "Incrociare le braccia", "missing", "none (needs animation); played as DEFENSIVE_POSTURE + CLASP_HANDS",
        "Provato con IK in piu' versioni: avambracci, polsi e mani non risultano mai naturali. Finche' non c'e' un'animazione il gesto "
        "e' sostituito da una chiusura equivalente (busto indietro, spalle chiuse, mani giunte davanti). -MeridianCrossArms riattiva la posa IK nel Lab.", 3.0)
gesture("CLASP_HANDS", "Mani giunte davanti", "provisional", "two-bone IK on both arms", "Posa approssimata; le dita non si intrecciano.", 3.0)
gesture("HAND_TO_CHIN", "Mano al mento", "missing", "none (needs animation)",
        "Provato con IK: senza una posa della mano il polso pende e il gesto non è credibile. Serve un'animazione o una posa Control Rig.", 2.0)

# ---------------------------------------------------------------- glance rules, stimuli, observations
GLANCES = [
    {"character": "arthur", "target": "letter", "facts": ["F_letter_exists", "F_arthur_kept_letter", "F_letter_content"], "base": 0.85,
     "notes": "Arthur sa dov'è la lettera (cassetto). Lo sguardo va alla posizione reale della lettera, o a quella che il detective tiene in mano."},
]


def em(**kw):
    return kw


STIMULI = {
    "CONVERSATION_START": {"kind": "greeting", "pressure": 0.0, "personal": 0.0, "push": em(suspicion=0.04)},
    "GREETING": {"kind": "greeting", "pressure": 0.0, "personal": 0.1, "push": em(happiness=0.05)},
    "SMALL_TALK": {"kind": "question", "pressure": 0.02, "personal": 0.1, "push": {}},
    "PROFESSIONAL_QUESTION": {"kind": "question", "pressure": 0.05, "personal": 0.1, "push": {}},
    "PERSONAL_QUESTION": {"kind": "question", "pressure": 0.15, "personal": 0.5, "push": em(embarrassment=0.12, anxiety=0.05, suspicion=0.05)},
    "REQUEST": {"kind": "question", "pressure": 0.05, "personal": 0.1, "push": {}},
    "COMPLIMENT": {"kind": "compliment", "pressure": 0.0, "personal": 0.4, "push": em(happiness=0.32, embarrassment=0.1)},
    "HUMOUR": {"kind": "compliment", "pressure": 0.0, "personal": 0.2, "push": em(happiness=0.25)},
    "FLIRT": {"kind": "personal", "pressure": 0.1, "personal": 0.6, "push": em(embarrassment=0.3, contempt=0.1)},
    "INSULT": {"kind": "insult", "pressure": 0.3, "personal": 0.8, "push": em(anger=0.45, contempt=0.3, surprise=0.2)},
    "PROVOCATION": {"kind": "insult", "pressure": 0.25, "personal": 0.6, "push": em(anger=0.3, contempt=0.2)},
    "ACCUSATION": {"kind": "accusation", "pressure": 0.6, "personal": 0.9, "push": em(anger=0.35, fear=0.2, surprise=0.3, anxiety=0.2)},
    "BLUFF": {"kind": "accusation", "pressure": 0.5, "personal": 0.6, "push": em(anxiety=0.3, fear=0.15, suspicion=0.2)},
    "INVESTIGATION": {"kind": "question", "pressure": 0.15, "personal": 0.2, "push": em(anxiety=0.05, suspicion=0.05)},
    "SECRET": {"kind": "secret", "pressure": 0.45, "personal": 0.6, "push": em(anxiety=0.4, fear=0.2)},
    "SECRET_THREAT": {"kind": "secret", "pressure": 0.6, "personal": 0.7, "push": em(fear=0.4, anger=0.2, anxiety=0.3)},
    "CONTRADICTION": {"kind": "evidence", "pressure": 0.7, "personal": 0.7, "push": em(anxiety=0.45, fear=0.3, anger=0.1, embarrassment=0.2)},
    "EVIDENCE_PRESENTATION": {"kind": "evidence", "pressure": 0.8, "personal": 0.8, "push": em(fear=0.4, anxiety=0.45, surprise=0.35)},
    "PRESENCE": {"kind": "presence", "pressure": 0.1, "personal": 0.3, "push": em(anxiety=0.2, suspicion=0.1)},
}

OBSERVATIONS = [
    {"event": "GLANCE letter", "text": "{name} distoglie lo sguardo per un istante."},
    {"event": "GESTURE ADJUST_CUFF", "text": "{name} si sistema il polsino."},
    {"event": "MICRO PRESS_LIPS", "text": "{name} stringe appena le labbra."},
    {"event": "MICRO SWALLOW", "text": "{name} deglutisce."},
    {"event": "MICRO TIGHTEN_JAW", "text": "La mascella di {name} si irrigidisce per un attimo."},
    {"event": "MICRO BLINK_RAPID", "text": "{name} sbatte le palpebre più volte."},
]
FORBIDDEN = ["mentendo", "nasconde", "cassetto", "fidarmi", "colpevole", "sincer"]
for o in OBSERVATIONS:
    for f in FORBIDDEN:
        if f in o["text"].lower():
            errors.append("observation interprets: " + o["text"])

performance = {
    "_comment": "Phase VIII-0D nonverbal performance library. Controls are RigLogic expression controls (CTRL_expressions_ prefix omitted). "
                "Generated by Scripts/VIII0D/make_perf_data.py; see Documentation/Office/VIII0D/schemas.",
    "schema": "meridian.perf.library/1",
    "metahumans": {"arthur": "/Game/MetaHumans/Arthur/BP_Arthur.BP_Arthur_C"},
    "expressions": E, "micro_expressions": M, "gestures": G, "glances": GLANCES, "stimuli": STIMULI, "observations": OBSERVATIONS,
}

# ---------------------------------------------------------------- 20 presets
P = []


def preset(id, label, felt=None, shown=None, hold=(), notes="", **over):
    d = {"id": id, "label": label, "notes": notes, "felt": felt or {}, "shown": shown or {}, "hold": [{"id": h, "intensity": v} for h, v in hold]}
    d.update(over)
    P.append(d)


preset("neutral", "Neutrale")
preset("cordial", "Cordiale", em(happiness=0.3), em(happiness=0.35), [("HAPPINESS", 0.22)])
preset("amused", "Divertito", em(happiness=0.55), em(happiness=0.5), [("AMUSEMENT", 0.5)])
preset("sarcastic", "Sarcastico", em(contempt=0.45, happiness=0.2), em(contempt=0.35), [("CONTEMPT", 0.4)])
preset("annoyed", "Infastidito", em(anger=0.3), None, [("IRRITATION", 0.3)])
preset("irritated", "Irritato", em(anger=0.55), None, [("IRRITATION", 0.6)])
preset("angry", "Arrabbiato", em(anger=0.85), None, [("ANGER", 0.7)], self_control=0.3)
preset("repressed_anger", "Rabbia repressa", em(anger=0.8), {}, [], "Rabbia forte, nessuna espressione voluta: solo fughe brevi.", self_control=0.9, expressiveness=0.3)
preset("worried", "Preoccupato", em(anxiety=0.4, sadness=0.2), None, [("CONCERN", 0.5)])
preset("anxious", "Ansioso", em(anxiety=0.75, fear=0.2), None, [("ANXIETY", 0.5)], blink_frequency=0.8)
preset("scared", "Spaventato", em(fear=0.8, anxiety=0.5), None, [("FEAR", 0.7)], self_control=0.3)
preset("hidden_fear", "Paura dissimulata", em(fear=0.7, anxiety=0.5), {}, [], "Paura alta, volto composto: tensione, deglutizioni, ammiccamenti.", self_control=0.85)
preset("surprised", "Sorpreso", em(surprise=0.9), None, [("SURPRISE", 0.8)])
preset("confused", "Confuso", em(surprise=0.15), None, [("CONFUSION", 0.6)])
preset("suspicious", "Sospettoso", em(suspicion=0.7), None, [("SUSPICION", 0.55)], eye_contact=0.9)
preset("embarrassed", "Imbarazzato", em(embarrassment=0.7), None, [("EMBARRASSMENT", 0.55)], eye_contact=0.25)
preset("guilty_pressure", "Colpevole sotto pressione", em(anxiety=0.7, fear=0.5, embarrassment=0.3), {}, [],
       "Sente colpa e paura e prova a non mostrarle.", self_control=0.65, eye_contact=0.45)
preset("innocent_pressure", "Innocente sotto pressione", em(anger=0.4, surprise=0.3, anxiety=0.3), em(anger=0.3), [("CONCERN", 0.3)],
       "Indignato e teso, ma regge lo sguardo.", self_control=0.5, eye_contact=0.9)
preset("cold_calculating", "Freddo e calcolatore", em(suspicion=0.4), {}, [], "Quasi nessun segnale; sguardo fisso, pochi ammiccamenti.",
       self_control=1.0, expressiveness=0.12, eye_contact=1.0, blink_frequency=0.1, gesture_frequency=0.05)
preset("unnatural", "Presenza innaturale", {}, {}, [], "Senza micro-movimenti, senza ammiccamenti: per l'horror.",
       humanity=0.12, eye_contact=1.0, blink_frequency=0.02, expressiveness=0.05, gesture_frequency=0.0)

# ---------------------------------------------------------------- behaviour profiles
PROFILES = {"profiles": [
    {"character_id": "arthur", "behaviour_profile": {
        "self_control": 0.9, "expressiveness": 0.35, "baseline_anxiety": 0.25, "impulsiveness": 0.15, "deception_skill": 0.85,
        "emotional_suppression": 0.9, "eye_contact": 0.85, "pressure_sensitivity": 0.4, "acting_skill": 0.75, "gesture_frequency": 0.3,
        "blink_frequency": 0.35, "humanity": 1.0, "personal_gestures": ["ADJUST_CUFF", "TIGHTEN_JAW", "RAISE_LEFT_EYEBROW"],
        "baseline_emotion": {"suspicion": 0.1}, "rest_poses": {"sides": 0.25, "front": 0.4, "behind": 0.35}}},
    {"character_id": "eleanor", "behaviour_profile": {
        "self_control": 0.45, "expressiveness": 0.7, "baseline_anxiety": 0.45, "impulsiveness": 0.45, "deception_skill": 0.3,
        "emotional_suppression": 0.4, "eye_contact": 0.45, "pressure_sensitivity": 0.75, "acting_skill": 0.3, "gesture_frequency": 0.6,
        "blink_frequency": 0.6, "humanity": 1.0, "personal_gestures": ["PRESS_LIPS", "BLINK_RAPID", "SWALLOW"],
        "baseline_emotion": {"anxiety": 0.15}, "rest_poses": {"sides": 0.7, "front": 0.3, "behind": 0.0}}},
]}

# ---------------------------------------------------------------- voice cue catalogue (no audio yet)
CATEGORIES = ["FIRST_GREETING", "RETURN_GREETING", "ACKNOWLEDGEMENT", "HESITATION", "THINKING", "SURPRISE", "IRRITATION", "DISAPPROVAL",
              "INTERRUPTION", "ATTENTION", "FAREWELL", "NONVERBAL"]
cues = []


def cue(ch, cat, emotion, sub, conditions=(), p=1.0, cool=20.0, n=None):
    n = n or sum(1 for x in cues if x["character"] == ch and x["category"] == cat) + 1
    cid = "%s_%s_%02d" % (ch, cat.lower(), n)
    cues.append({"id": cid, "character": ch, "category": cat, "emotion": emotion, "conditions": list(conditions), "probability": p,
                 "cooldown": cool, "file": "", "lipsync": "pending", "subtitle": sub, "subtitle_key": "VOICE." + cid.upper(),
                 "status": "to_record"})


A = "arthur"
cue(A, "FIRST_GREETING", "neutral", "Buongiorno, signore.", ["first_meeting"], 1.0, 0)
cue(A, "FIRST_GREETING", "neutral", "Signore. Sono a vostra disposizione.", ["first_meeting"], 1.0, 0)
cue(A, "RETURN_GREETING", "neutral", "Di nuovo, signore.", ["met_before"], 0.8)
cue(A, "RETURN_GREETING", "irritation", "Ancora voi.", ["met_before", "annoyance>=3"], 0.8)
cue(A, "ACKNOWLEDGEMENT", "neutral", "Certo.", [], 0.5, 8)
cue(A, "ACKNOWLEDGEMENT", "neutral", "Capisco.", [], 0.5, 8)
cue(A, "HESITATION", "anxiety", "Ecco…", ["secret_touched"], 0.35, 30)
cue(A, "THINKING", "neutral", "Mh.", [], 0.3, 15)
cue(A, "SURPRISE", "surprise", "Prego?", ["stimulus:accusation"], 0.5, 30)
cue(A, "IRRITATION", "anger", "Signore, vi prego.", ["annoyance>=3"], 0.5, 40)
cue(A, "DISAPPROVAL", "contempt", "Non credo sia il caso.", ["stimulus:insult"], 0.5, 40)
cue(A, "INTERRUPTION", "neutral", "Se mi permettete…", [], 0.3, 60)
cue(A, "ATTENTION", "neutral", "Signore?", ["player_silent>20s"], 0.4, 60)
cue(A, "FAREWELL", "neutral", "Con permesso.", ["conversation_end"], 1.0, 0)
cue(A, "NONVERBAL", "neutral", "(si schiarisce la voce)", ["before_answer"], 0.15, 45)
cue(A, "NONVERBAL", "sadness", "(sospira)", ["felt:sadness>0.5"], 0.3, 60)
cue(A, "NONVERBAL", "anxiety", "(un respiro)", ["felt:anxiety>0.5"], 0.3, 45)
L = "eleanor"
cue(L, "FIRST_GREETING", "anxiety", "Buongiorno, signore.", ["first_meeting"], 1.0, 0)
cue(L, "ACKNOWLEDGEMENT", "neutral", "Sì, signore.", [], 0.5, 8)
cue(L, "HESITATION", "anxiety", "Io… non saprei.", ["secret_touched"], 0.4, 30)
cue(L, "FAREWELL", "neutral", "Con permesso, devo tornare al lavoro.", ["conversation_end"], 1.0, 0)
cue(L, "NONVERBAL", "anxiety", "(trattiene il respiro)", ["felt:anxiety>0.5"], 0.3, 45)

VOICE = {
    "_comment": "Catalogue only: no audio has been produced yet (no ElevenLabs credits used). A cue plays only if its file exists; "
                "with no file the character stays silent. Lips move only while a cue's audio plays (lipsync source), never on their own.",
    "schema": "meridian.perf.voice_cues/1",
    "categories": CATEGORIES, "silence_allowed": True, "cues": cues,
}

if errors:
    print("Unknown controls or invalid entries:", sorted(set(errors)))
    sys.exit(1)

os.makedirs(OUT, exist_ok=True)


def save(name, data):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


save("Performance.json", performance)
save("Presets.json", {"schema": "meridian.perf.presets/1", "presets": P})
save("Profiles.json", {"schema": "meridian.perf.profiles/1", **PROFILES})
save("VoiceCues.json", VOICE)
print("expressions %d, micro %d, gestures %d, presets %d, profiles %d, cues %d" % (len(E), len(M), len(G), len(P), len(PROFILES["profiles"]), len(cues)))
