"""Phase VIII-0D: JSON schemas (draft 2020-12) for Agent Studio, and an example performance sequence."""
import json, os
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "Documentation", "Office", "VIII0D", "schemas")
os.makedirs(OUT, exist_ok=True)
U = {"type": "number", "minimum": 0, "maximum": 1}
EMO = ["anger", "fear", "anxiety", "suspicion", "sadness", "happiness", "contempt", "embarrassment", "surprise"]
emotions = {"type": "object", "properties": {e: U for e in EMO}, "additionalProperties": False}
controls = {"type": "object", "description": "RigLogic expression controls without the CTRL_expressions_ prefix (e.g. browDownL), weight at intensity 1",
            "additionalProperties": {"type": "number", "minimum": 0, "maximum": 1}}
def schema(name, title, body):
    d = {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": "meridian.perf.%s" % name, "title": title}
    d.update(body)
    json.dump(d, open(os.path.join(OUT, name + ".schema.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
profile = {"type": "object", "properties": {k: U for k in ["self_control", "expressiveness", "baseline_anxiety", "impulsiveness", "deception_skill",
           "emotional_suppression", "eye_contact", "pressure_sensitivity", "acting_skill", "gesture_frequency", "blink_frequency", "humanity"]}}
profile["properties"]["personal_gestures"] = {"type": "array", "items": {"type": "string"}}
profile["properties"]["baseline_emotion"] = emotions
profile["properties"]["rest_poses"] = {"type": "object", "description": "relative weights of the resting arm poses", "properties": {"sides": {"type": "number", "minimum": 0}, "front": {"type": "number", "minimum": 0}, "behind": {"type": "number", "minimum": 0}}}
schema("profile", "Behaviour profile", {"type": "object", "required": ["profiles"], "properties": {"profiles": {"type": "array", "items": {
    "type": "object", "required": ["character_id", "behaviour_profile"], "properties": {"character_id": {"type": "string"}, "behaviour_profile": profile}}}}})
expr = {"type": "object", "required": ["id", "controls"], "properties": {
    "id": {"type": "string"}, "label": {"type": "string"}, "emotion": {"enum": EMO + [""]}, "controls": controls,
    "in": {"type": "number", "description": "seconds"}, "hold": {"type": "number"}, "out": {"type": "number"},
    "curve": {"enum": ["linear", "smooth", "ease_out", "ease_in"]}, "asymmetry": {"type": "number", "minimum": -1, "maximum": 1, "description": ">0 stronger on the character's left"},
    "priority": {"type": "integer"}, "cooldown": {"type": "number"}, "incompatible": {"type": "array", "items": {"type": "string"}},
    "head": {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3, "description": "head carriage [pitch, yaw, roll] degrees at intensity 1"}}}
micro = {"type": "object", "required": ["id", "min_ms", "max_ms"], "properties": {
    "id": {"type": "string"}, "label": {"type": "string"}, "controls": controls, "min_ms": {"type": "number", "minimum": 150}, "max_ms": {"type": "number", "maximum": 1200},
    "attack": U, "release": U, "cooldown": {"type": "number"}, "sided": {"type": "boolean"}, "regulation": {"type": "boolean"},
    "special": {"enum": ["", "blink_rapid", "blink_slow", "relax"]}, "breath": {"type": "number"},
    "leaks": {"type": "object", "description": "felt emotions this micro-expression can leak", "properties": {e: U for e in EMO}, "additionalProperties": False}}}
gesture = {"type": "object", "required": ["id", "status"], "properties": {"id": {"type": "string"}, "label": {"type": "string"},
    "status": {"enum": ["real", "provisional", "missing"]}, "method": {"type": "string"}, "notes": {"type": "string"},
    "duration": {"type": "number"}, "amplitude": {"type": "number"}}}
schema("expressions", "Facial expressions", {"type": "array", "items": expr})
schema("micro_expressions", "Micro-expressions", {"type": "array", "items": micro})
schema("gestures", "Gestures", {"type": "array", "items": gesture})
schema("gaze_targets", "Gaze targets and glance rules", {"type": "object", "properties": {
    "targets": {"type": "array", "items": {"enum": ["detective", "detective_mouth", "eleanor", "arthur", "drawer", "letter", "held", "door", "floor", "point", "cuff", "desk", "clock", "painting", "fireplace", "forward"]},
                "description": "Named points measured from the character's eyes every frame: the player camera, other characters' eyes, real object positions (Objects.json ids), fixed room points"},
    "glances": {"type": "array", "items": {"type": "object", "required": ["character", "target", "facts", "base"], "properties": {
        "character": {"type": "string"}, "target": {"type": "string"}, "facts": {"type": "array", "items": {"type": "string"}}, "base": U, "notes": {"type": "string"}}}}}})
schema("presets", "Emotional presets", {"type": "object", "properties": {"presets": {"type": "array", "items": {"type": "object", "required": ["id"], "properties": {
    "id": {"type": "string"}, "label": {"type": "string"}, "notes": {"type": "string"}, "felt": emotions, "shown": emotions,
    "hold": {"type": "array", "items": {"type": "object", "properties": {"id": {"type": "string"}, "intensity": U}}},
    "self_control": U, "expressiveness": U, "eye_contact": U, "gesture_frequency": U, "blink_frequency": U, "humanity": U}}}}})
schema("voice_cues", "Voice cue catalogue", {"type": "object", "properties": {"categories": {"type": "array", "items": {"type": "string"}}, "silence_allowed": {"type": "boolean"},
    "cues": {"type": "array", "items": {"type": "object", "required": ["id", "character", "category"], "properties": {
        "id": {"type": "string"}, "character": {"type": "string"},
        "category": {"enum": ["FIRST_GREETING", "RETURN_GREETING", "ACKNOWLEDGEMENT", "HESITATION", "THINKING", "SURPRISE", "IRRITATION", "DISAPPROVAL", "INTERRUPTION", "ATTENTION", "FAREWELL", "NONVERBAL"]},
        "emotion": {"type": "string"}, "conditions": {"type": "array", "items": {"type": "string"}}, "probability": U, "cooldown": {"type": "number"},
        "file": {"type": "string", "description": "audio file; empty = not recorded, the cue is silent"}, "lipsync": {"type": "string"},
        "subtitle": {"type": "string"}, "subtitle_key": {"type": "string", "description": "localization key"}, "status": {"enum": ["to_record", "recorded", "approved"]}}}}}})
schema("performance_sequence", "Performance sequence (exported by the lab with Esporta JSON, or authored)", {"type": "object", "required": ["character", "performance"], "properties": {
    "character": {"type": "string"}, "emotion": {"type": "string", "description": "dominant felt emotion"},
    "internal_intensity": U, "visible_intensity": U,
    "performance": {"type": "array", "items": {"type": "object", "required": ["action", "delay"], "properties": {
        "action": {"type": "string", "description": "GLANCE_AT, LOOK_AT, AVERT_GAZE, an expression, micro-expression or gesture id, or an emotion channel"},
        "target": {"type": "string"}, "delay": {"type": "number", "description": "seconds from the start of the sequence"},
        "duration": {"type": "number"}, "intensity": U}}}}})
example = {"character": "arthur", "emotion": "anxiety", "internal_intensity": 0.55, "visible_intensity": 0.12,
    "performance": [
        {"action": "LOOK_AT", "target": "detective", "delay": 0.0},
        {"action": "GLANCE_AT", "target": "drawer", "delay": 0.35, "duration": 0.45, "intensity": 0.15},
        {"action": "PRESS_LIPS", "delay": 0.8, "duration": 0.5, "intensity": 0.4},
        {"action": "LOOK_AT", "target": "detective", "delay": 1.0},
        {"action": "ADJUST_CUFF", "delay": 1.4, "duration": 1.6, "intensity": 0.8}]}
json.dump(example, open(os.path.join(OUT, "example_sequence.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(sorted(os.listdir(OUT)))
