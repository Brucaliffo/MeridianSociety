# Examples for openapi.yaml

Realistic payloads for the preliminary contract. Ids, facts, events, lines and numbers come from the game data
(`Content/MeridianAI/*.json`) and from real runs in `Saved/AISandbox` (G_required, seed 2024). Values that only exist
once the API is implemented (session ids, turn ids, ports, data hashes) are invented but consistent across files.
Keys starting with `_` are explanatory notes, not part of the contract.

One session, `s01`, slot `studio_s01`, seed 1905, shipped profiles, Qwen3 8B:

| File | Endpoint |
|---|---|
| `health.response.json` | `GET /health` |
| `version.response.json` | `GET /version` |
| `characters.response.json` | `GET /characters` (Arthur in full, Eleanor shortened) |
| `session_create.request.json` / `.response.json` | `POST /sessions` |
| `turn_ask.request.json` / `turn_ask.accepted.json` | `POST /sessions/s01/turns` (Arthur, ordinary question) |
| `turn_ask.stream.sse.txt` | `GET /sessions/s01/turns/t0001/stream` |
| `turn_ask.result.json` | `GET /sessions/s01/turns/t0001` |
| `turn_confession.result.json` | Eleanor's REQUIRED fact: sentences held, then the confession |
| `turn_confession.stream.sse.txt` | its stream (`held`, then `final`) |
| `turn_request_refused.result.json` | Arthur refuses to leave the detective alone (`stays_while_secret`) |
| `turn_request_accepted.result.json` | Eleanor agrees to wait at the door (errand executed in the invisible world) |
| `prompt_trace.response.json` | `GET /sessions/s01/turns/t0001/prompt` |
| `intent.request.json` / `.response.json` | `POST /sessions/s01/intent` |
| `validate.request.json` / `.response.json` | `POST /sessions/s01/validate` |
| `character_state.response.json` | `GET /sessions/s01/characters/arthur/state` |
| `memory.response.json` | `GET /sessions/s01/characters/arthur/memory` |
| `evidence.request.json` / `.response.json` | `POST /sessions/s01/evidence` (letter shown to Arthur) |
| `event_simulate.inject.request.json` / `.response.json` | `POST /sessions/s01/events` (inject `confronted_with_testimony`) |
| `event_simulate.npc.request.json` / `.response.json` | `POST /sessions/s01/events` (Arthur checks the drawer) |
| `reset.response.json` | `POST /sessions/s01/reset` |
| `metrics.response.json` | `GET /sessions/s01/metrics` (abridged) |
| `transcript.response.json` | `GET /sessions/s01/transcript?format=json` (abridged) |
| `transcript.dialogue-test.json` | `GET /sessions/s01/transcript?format=dialogue-test` |
| `error.turn_in_progress.json` | a `409` problem |
