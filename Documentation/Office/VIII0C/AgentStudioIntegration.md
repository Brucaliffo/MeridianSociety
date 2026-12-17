# Phase VIII-0C — Meridian Agent Studio integration: architecture analysis and contract

Status: preliminary, analysis only. No source, config or content file was changed to write this document.
Scope: how the external "Meridian Agent Studio" (folder `AgentStudio/`, other team) can create, configure,
interrogate and test the same character agents the game uses, without loading the 3D environment and without a
second copy of the AI logic.

Companion files in this folder:

- [`openapi.yaml`](openapi.yaml) — the preliminary HTTP contract (OpenAPI 3.1).
- [`examples/`](examples/) — request/response examples with real ids (`arthur`, `eleanor`, `F_letter_exists`, ...).

All `file:line` references are to the working tree of branch `experiment/phase-viii-0-ai-sandbox` on 2026-12-16
(VIII-0/VIII-0B code is still uncommitted; line numbers will move once it is committed or edited).

---

## 1. Executive summary

- The AI logic is **logically engine-free but physically inside an `AActor`**. Of the 92 member functions in the
  three Director files, about 63 (≈68 %) only use UE Core types (`FString`, `TMap`, `TSet`, `FJsonObject`,
  `FFileHelper`); about 18 need a `UWorld` (actors, collision, viewpoint) and 11 mix logic with a small world call
  (hearing radius, NPC controller callback). In lines, roughly 350–400 of 3,064 are engine-bound. The LLM client
  (`FMeridianLLM`) is already a plain `FRunnable` with no UObject dependency.
- The world is not decorative for the dialogue: who *witnesses* an action (line of sight), whether a summoned
  character is "already in the room" (distance), and NPC reactions that change suspicion (the NPC controller
  writes `Suspicion = 3` on `letter_shown_to_arthur`) are all decided by Unreal. A headless host that has no world
  changes the outcome of some turns.
- The Studio prototype currently **re-implements** prompt building, sampling profile merge, seed policy, slot
  assignment, JSON reply validation and the scene flag machine in JavaScript, and skips intent, mood, reveal rules,
  leak/repeat filters, required confessions and claims memory. Its answers are therefore not representative of the
  game. Its own README already proposes extracting a shared core; this document agrees and sequences it.
- **Recommendation**:
  1. **Phase 1 (now, minimally invasive):** run the *unchanged* Director in a headless Unreal process
     (`-game -nullrhi -nosound -unattended`, real office map, NPCs present but invisible), one process per Studio
     session, all attached to one shared `llama-server`, and expose a loopback HTTP API (the contract in
     `openapi.yaml`). Only additive hooks are added to the Director (prompt trace, sentence observer, LLM attach mode,
     data-dir override). Fidelity is 100 % by construction because it *is* the game code.
  2. **Phase 2 (after VIII-0B is committed and its baselines are frozen):** extract the pure logic into a
     `MeridianAICore` module (UE Core + Json only, no Engine), behind an `IMeridianAIWorld` interface and a
     per-session state struct; host it in a small UE *Program* target for fast startup and N sessions per process.
     The HTTP contract does not change, so the Studio does not change.
  3. **Not now:** no port to std/nlohmann, no refactor of the Director, no AI logic in the Studio.

---

## 2. Current architecture map

### 2.1 Who owns what

```
AMeridianGameMode ── spawns (game world only) ──► AMeridianAIDirector : AActor          (GameMode.cpp:17-21)
                                                   │  data:   Characters/Conversation/Objects/AIConfig.json
                                                   │  state:  Flags, Inventory, Characters (FAICharacterState),
                                                   │          Events, Cache, Pending, Stats, Metrics, Talking
                                                   │  logic:  intent, mood, reveal rules, prompt, filters,
                                                   │          sentence flush, confessions, claims, requests
                                                   │  owns ──► TUniquePtr<FMeridianLLM> (FRunnable worker,
                                                   │            launches/kills llama-server.exe)   (Director.h:245)
                                                   │  spawns ─► AMeridianNPC + AMeridianNPCController (perception,
                                                   │            routine, errands)            (Director.cpp:497-518)
                                                   └  read by ► AMeridianAIHUD (subtitles, debugger), PlayerController
```

The Director is created only when `EnabledByCommandLine()` (Director.cpp:65-72) and the world is a game world.
`BeginPlay` (Director.cpp:79-121) does, in order: slot selection from the command line, `LoadData`, `BindActors`,
initial flags and character state, `LoadSlot`, `LoadEvents`, `SpawnProps`, `BuildNavGrid`, `SpawnNpcs`,
`UpdateProps`, `StartModel`, and optionally `StartScript`. Everything runs on the game thread from `Tick`
(Director.cpp:1627-1656), which drains up to 256 LLM events per frame (line 1647).

### 2.2 Dependency classification

Legend: **C** = UE Core / Json / file I/O only; **W** = needs `UWorld`, actors, collision, player controller or RHI;
**P** = logic plus a small world call that could be replaced by an interface.

| File | Lines | Functions | C | P | W | Notes |
|---|---:|---:|---:|---:|---:|---|
| `MeridianAIDirector.cpp` | 1,802 | 68 | 44 | 6 | 18 | W: `Get`, `Player`, `BeginPlay`, `EndPlay`, `BindActors`, `SpawnProps`, `UpdateProps`, `SpawnNpcs`, `Npc(s)`, `Anchor`, `ObjectFromHit`, `NpcAction`, `TickPrefetch`, `WitnessesOfPlayer`, `Broadcast`, `Tick`, `BuildNavGrid`. P: `PlayerVerb`, `Begin/EndConversation`, `NpcSpeak`, `NpcInform`, `FinishPending`. |
| `MeridianAIConversation.cpp` | 775 | 13 | 10 | 3 | 0 | P: `Ask` (hearing radius), `DecideRequest` (`call_other` distance), `ExecuteRequest` (NPC errands). |
| `MeridianAIDirectorIO.cpp` | 487 | 11 | 9 | 2 | 0 | P: `ResetSlot` (NPC `ResetBehaviour`, line 289), `TickMonitor` (`AsyncTask(GameThread)` + weak actor ptr, line 350). |
| `MeridianAIJson.cpp` | 98 | – | all | – | – | `FJsonObject` helpers. |
| `MeridianAITypes.h` | 207 | – | all | – | – | Plain structs; `FVector`/`FVector2D` are Core math. |
| `MeridianLLM.h/.cpp` | 575 | – | all | – | – | `FRunnable`, `FSocket`, `FPlatformProcess`; no UObject. |
| `MeridianNPC.h/.cpp` | 732 | – | – | – | all | `ACharacter`, `AAIController`, AI perception, line traces, path following. |
| `MeridianAIHUD.h/.cpp` | 542 | – | – | – | all | Canvas UI. |
| `MeridianAIScenarios.cpp` | 983 | – | – | – | mostly | Teleport, NPC placement, screenshots; the dialogue suite logic itself is generic. |

"C" functions are still *members of an `AActor` subclass*, so today they cannot be compiled without Engine
headers. That, not their content, is the obstacle to reuse outside Unreal.

### 2.3 Where the world enters the dialogue logic

| Seam | Code | What it decides | Headless consequence without a world |
|---|---|---|---|
| Positions | `Npc()`, `Player()`, `Anchor()` (Director.cpp:520, 76, 585-598) | Reach check for player verbs (line 638), distances for NPC actions (1066, 1073) | Reach check skipped (no pawn); `NpcAction` refuses (no NPC). |
| Witnesses (sight) | `WitnessesOfPlayer` → `AMeridianNPCController::CanSee` (Director.cpp:1593-1606, NPC.cpp:156-177, line trace at 168) | Which characters *saw* a player action; feeds `E.Witnesses`, which feeds "what you saw recently" in the prompt (Conversation.cpp:380-385) | Nobody witnesses anything: prompts lose the "Ciò che hai visto o sentito" block. |
| Hearing radius | `Ask` 450 cm (Conversation.cpp:565-567), `NpcSpeak` 600 cm (Director.cpp:1013-1015), `FinishPending` 600 cm (1486-1488) | Who overhears a line (witness lists on `dialogue_q`/`dialogue_a`) | Only the addressee hears. |
| Physical requests | `DecideRequest` `call_other` (Conversation.cpp:704-724): refused if the other NPC does not exist or is within 250 cm of the player | Accept/refuse, and therefore the guidance written into the prompt | **Always refused** ("chiamare qualcuno che non può venire") — a behavioural divergence. |
| Errands | `ExecuteRequest` → `AMeridianNPCController::Errand` (Conversation.cpp:741-769, NPC.cpp:351-364) | NPC walks; later `decision` events and `Mode` | Only the `request_done` event is recorded (line 770). |
| NPC reactions | `Broadcast` → `OnWorldEvent` (Director.cpp:1608-1614, NPC.cpp:263-330) | **Writes AI state**: `letter_shown_to_arthur` sets Arthur's `Suspicion = 3` (NPC.cpp:273); Eleanor reports suspicious actions → `NpcInform` → Arthur gains `dyn:informed:eleanor` and suspicion (Director.cpp:1132-1148) | Suspicion and knowledge differ from the game after the same actions. |
| Viewpoint | `TickPrefetch` (Director.cpp:1550-1554) | Scene-description prefetch | No prefetch (harmless; actually desirable for the Studio). |
| Navigation | `BuildNavGrid` physics overlaps (Director.cpp:1680) | NPC paths | Not needed without NPCs. |
| RHI | `RHIGetGPUFrameCycles` only while bench recording (Director.cpp:1640) | Bench metrics | Not used by the API. |

### 2.4 Non-world obstacles to hosting several sessions in one process

1. **One LLM server per Director, and they kill each other.** `StartModel`/`SwitchModel` create a client that
   launches `llama-server.exe` (Director.cpp:156-199). `KillStale` reads `Saved/AISandbox/llama-server.pid` and
   terminates any live `llama-server` it names (MeridianLLM.cpp:260-273). A second Director (in the same process or
   in another headless process on the same project) therefore **kills the first one's server**; if it does not, the
   port-skip loop (MeridianLLM.cpp:282-288) starts a second 8B model on 8090 (double VRAM).
2. **Process-global write serial.** `GStateWritten`/`GStateSerial` are file-scope statics (DirectorIO.cpp:15-30);
   `WriteFiles` drops any snapshot whose serial is older than the last written one, across *all* slots (line 22). Two
   Directors saving asynchronously would silently lose state files.
3. **World-scoped singletons.** `AMeridianAIDirector::Get` returns the first Director in the world
   (Director.cpp:57-63); NPC controllers bind to one Director; `Talking`, `Pending`, `Stats`, `Events` are
   per-Director, i.e. one Director = one game = one session.
4. **Wall-clock time.** Annoyance decay and the refusal window use `FPlatformTime::Seconds()`
   (Conversation.cpp:214-222, 579-590). A Studio cannot fast-forward a session.
5. **Hard-coded data path.** `FPaths::ProjectContentDir()/MeridianAI` (Director.cpp:204, Conversation.cpp:94): a
   session cannot load edited character sheets without overwriting `Content/`.
6. **Nothing observable between tokens and subtitles.** Validated sentences only update an `FAILine`
   (Director.cpp:1261-1271). The system/user prompt of a turn is not kept after submission (only when a required
   fact is pending, Conversation.cpp:673).

**Status after the VIII-0C night (main session, outside `AgentStudio/`).** Small switches added for the test harness
have already removed part of obstacles 1, 4 and 5 for the *one process per session* model of Phase 1:

- **Obstacle 1.** `-MeridianAIInstance=<name>` gives each process its own `llama-server_<name>.log/.pid`, so `KillStale`
  no longer kills a neighbour's server. `-MeridianAIPort=<n>` fixes the port. `-MeridianGpuLayers=<n>` sets the
  offload. Up to 10 pairs of headless instances ran in parallel this night without interference (two at a time).
- **Obstacle 4.** `ClockOffset` (added to `Now()`) lets the simulation advance game time between encounters (the 2-hour
  gaps of the long-memory test). An API `advance_time` maps onto it directly.
- **Obstacle 5, partly.** `-MeridianConvFile=<file>` loads an alternative conversation file from `Content/MeridianAI/`.
  Characters.json is still fixed.
- **Obstacle 6, partly.** The request of every NPC answer (`FPending::Req`) is now kept until the answer completes,
  because of the hidden repeat retry. This is the hook a prompt-inspection endpoint can read.

Obstacles 2 and 3 are unchanged (they only matter for N sessions per process, Phase 2).

### 2.5 Engine-independent but behaviour-defining details (fidelity traps for any port)

- `GetTypeHash(Question)` (UE's case-insensitive string hash) selects the length and shape hints written into the
  prompt (Conversation.cpp:432, 440). A port with a different hash produces different prompts.
- `TMap` iteration order decides the order of the forbidden-term list (Conversation.cpp:459-469), the order of
  verb options, and which character `call_other` summons by default (Conversation.cpp:707, 755).
- Case-insensitive matching of Italian text (`ToLower`, `FChar::IsAlpha` on accented letters, ESearchCase) in
  `ContainsWord`/`HasTerm` (Director.cpp:27-41, Conversation.cpp:20-57). `std::tolower` does not handle `È`.
- `CityHash64` for scene signatures (Director.cpp:576) and UE JSON number formatting in persisted files.
- Arthur-specific mood strings are in code, not data (`UpdateEmotion`, Director.cpp:985-991).

### 2.6 Incidental finding (not fixed)

On `letter_shown_to_arthur` the controller calls `Speak("letter_shown")` (NPC.cpp:274), but Arthur has no
`letter_shown` entry in `situations` or `lines` (Characters.json). `NpcSpeak` then takes the fallback branch with an
empty authored line (Director.cpp:1016-1023) and records an `npc_speech` event with empty text. Worth a data fix in
a later phase; a Studio replay of this event will show it.

---

## 3. What the Studio does today (read-only review of `AgentStudio/`)

Prototype 0.1, Italian UI, by the other team: `studio.py` (Python stdlib HTTP server on `127.0.0.1:8765`),
`index.html` (single-page app), `isolated.py` (variant that starts its own CPU-only `llama-server`), `test.cjs`
(Node offline test).

How it talks to things:

- Reads the four JSON files read-only and serves them at `GET /data` (studio.py:11-12, 68-69).
- Forwards a browser-built body to `llama-server` `POST /v1/chat/completions` on the game's port 8089
  (studio.py:30-50). No API of the game is called; the game has none.
- `--start` launches `llama-server` itself on the game's port, without a pid file (studio.py:93-104).
  `isolated.py` launches one on 18089 with `-ngl 0` (CPU).
- Checks the served model by GGUF file name via `/v1/models`, pinned to `qwen3-8b` (studio.py:15, 22-27).
- Security: loopback bind, `Host` and `Origin` checks, 256 KiB body limit, 1–1024 `max_tokens` (studio.py:63-89).

Duplicated logic (each item is a divergence risk; none is shared with the game):

| # | Studio code | Game equivalent | Divergence |
|---|---|---|---|
| 1 | `request()` builds the system prompt (index.html:42-51) | `BuildCharacterPrompt` (Conversation.cpp:269-470) | Different text, no selective context, no mood/rapport stages, no claims, no guidance, no length/shape hints; puts *fact JSON with ids* into the prompt and asks for fact ids in `claims`, while the game's schema asks for short first-person statements. |
| 2 | Sampling merge `{top-level, ...profiles[mode]}` (index.html:47) | `MakeRequest` (Conversation.cpp:473-500) | No experiment layer (`-MeridianGen`), different `max_tokens` precedence. |
| 3 | Seed `generation.seed + (++seed)` (index.html:47) | `BaseSeed + (++SeedCounter)`, `BaseSeed` random when `seed = -1` (Conversation.cpp:102-106, 498) | With `seed: -1` the Studio sends seeds 0, 1, 2… |
| 4 | `id_slot`: reaction → 1, else 0 (index.html:48) | Urgent → 0, prefetch → 1 (MeridianLLM.cpp:386) | Reactions are urgent in the game. Studio traffic on slot 0 evicts the game's cached conversation prefix. |
| 5 | Scene simulator applies `if/set/clear` (index.html:27-35) | `PlayerVerb` + `Test`/`SetFlag` (Director.cpp:631-711) | No `give/take` inventory, no event `extra`, no witnesses, no `then` description: reveal rules (`letter_shown_to_arthur`) can never fire. |
| 6 | JSON reply check in the browser (index.html:60-64) | `ExtractJsonString` + `FlushSentences` + `FinishPending` | No leak/repeat/stock filters, no required confession or retry, no authored admission, no claims storage. |
| 7 | "Testimony" mode excludes secret *ids* (index.html:43-45) | FORBIDDEN/OPTIONAL/REQUIRED + output filter | Secret text can still leak; the game blocks it per sentence. |
| 8 | Character drafts in `localStorage` override the JSON (index.html:22-25, 68-73) | — | Edits never reach the game; silent divergence between what is tested and what ships. |

What is worth keeping: the Replay idea (re-send a recorded llama body and compare), the data-integrity check, the
security posture of `studio.py`, and the README's proposed turn contract (data version, initial state, observed
events, simulated time, question, seed counter → intent, authorised facts, request, raw output, claim decisions,
final line, state diff). The contract below includes all of those fields.

---

## 4. Options

### 4.1 (a) Unreal headless hosting the existing Director

`UnrealEditor-Cmd.exe MeridianSociety.uproject /Game/Meridian/Maps/L_DetectiveOffice -game -nullrhi -nosound
-unattended -nosplash -stdout` (or the packaged Development build with the same switches), plus a loopback HTTP
listener (UE `HTTPServer` module: `FHttpServerModule::Get().GetHttpRouter(Port)`, `IHttpRouter::BindRoute`,
`StartAllListeners`).

- Current runners already pass `-NoSound -unattended` but **not** `-nullrhi`: `run.sh` uses `-game -windowed
  -ResX=1600 -ResY=900 -NoSplash -NoSound -unattended -stdout -FullStdOutLogOutput` (Saved/AISandbox/run.sh:4);
  `dialogue.sh` calls `run.sh`.
- With the real map, everything in 2.3 behaves as in the game: NPCs exist, perceive, walk errands; nothing is drawn.
  Nothing in the Director's dialogue path needs the RHI (the only RHI call is bench-only, Director.cpp:1640).
  Physics/collision queries do not need a renderer. To be confirmed by the proof in section 12.
- "Headless session" variant without NPC actors (stub world) is *not* recommended for phase 1: `call_other` and
  NPC-driven suspicion would diverge (2.3). If it is ever needed, it needs the `IMeridianAIWorld` seam of phase 2
  with a stub that returns positions from a table (the `place`/`player` arrays already used by
  `Content/MeridianAI/Tests/*.json`).
- `HTTPServer` listeners are ticked by the core ticker on the game thread (verify on 5.9), so handlers can call the
  Director directly without locks; if that does not hold, marshal each call with `AsyncTask(ENamedThreads::GameThread)`.
- Streaming: to my knowledge `FHttpServerResponse` is a complete response (no chunked/SSE writer); handlers may
  complete asynchronously, so long-polling works. Verify on 5.9. Options for true SSE: a ~150-line raw-socket SSE
  listener reusing the `FSocket` code of `MeridianLLM.cpp`, or the `WebSocketNetworking` server. The contract makes
  the event objects identical over SSE and long-poll, so the transport can be chosen later.

| | |
|---|---|
| Effort | ≈ 5–8 developer days (see 11). |
| Risk | Low for logic (unchanged); medium for operations (UE process per session, startup time, RAM). |
| Fidelity | Identical: same binary, same data, same world rules. |
| Startup | Map load + module init; editor-cmd slower than packaged. Unknown — **to be measured** (section 12). Model load is separate (2.5 s warm in the G_required run, metrics `model_load_s`). |
| Streaming | Sentence observer hook in `FlushSentences`; SSE or long-poll. |
| Main cost | ≈ 3.7 GB RAM per process measured *with* rendering (`ue_ram_mb` 3730 in the G_required metrics); nullrhi value to be measured. |

### 4.2 (b) Shared local C++ service (separate process)

A small long-running process (UE Program target or plain executable) that hosts the AI logic for N sessions and
talks to `llama-server`; the game could, in the far future, call it too.

- Prerequisite: the logic must be compilable without Engine, i.e. (c) or "c-light" first. On its own, (b) is a
  hosting decision, not an extraction.
- If the game also delegated to it, every turn would cross a process boundary and the world facts of 2.3 (witnesses,
  distances, errands) would have to be shipped per call: more surface, more failure modes. Keep the game in-process.

| | |
|---|---|
| Effort | Host only: ≈ 1 week on top of phase-2 extraction. |
| Risk | Medium (two runtime hosts of one core). |
| Fidelity | Same as the core it hosts; the world must be stubbed or supplied by the caller. |
| Startup | Sub-second (no map, no Engine). |
| Streaming | Native: the host owns its sockets, SSE is straightforward. |

### 4.3 (c) A C++ library independent of Unreal

Two sub-variants:

- **c-light (recommended for phase 2):** a UE module `MeridianAICore` depending only on `Core`, `Json`,
  `Sockets` (for the LLM client). No `CoreUObject`, no `Engine`. Linkable by the game module and by a UE Program
  target. Keeps `FString`/`TMap`/`GetTypeHash`/`CityHash64`, so prompts and filters stay byte-identical.
- **c-pure (not recommended):** port to std C++ (`std::u16string` or UTF-8 + ICU for Italian case folding,
  `std::map`/ordered maps to reproduce `TMap` iteration where it matters, nlohmann/json, a reimplementation of UE's
  string hash and CityHash64, `std::thread` + sockets or cpp-httplib for the LLM client). Every one of the traps in
  2.5 must be reproduced exactly or prompts and filter decisions drift. Two implementations would then exist unless
  the game also switched, which is a far larger change.

| | c-light | c-pure |
|---|---|---|
| Effort | ≈ 2–3 weeks incl. regression on all suites | ≈ 4–6 weeks + permanent parity testing |
| Risk | Medium (mechanical move, guarded by existing suites) | High (subtle text/hash/order drift) |
| Fidelity | Identical | Approximate until proven |
| Startup | Sub-second when hosted in a Program target | Sub-second |
| Streaming | Observer interface, same as phase 1 | Same |

### 4.4 (d) Local HTTP API on loopback (transport)

Orthogonal to (a)/(b)/(c): it is the contract the Studio codes against. Keeping it identical across phases is what
lets the host change without touching the Studio.

- REST + JSON for commands/queries; SSE (`text/event-stream`) for turn streaming; long-poll fallback with the same
  event objects. Bound to `127.0.0.1` only. Versioned path `/v1`.
- The Studio's existing `studio.py` can stay as its UI backend and proxy to this API (transport and session brokering
  are not AI logic).

### 4.5 Comparison

| Criterion | (a) UE headless + API | (b) separate service | (c-light) UE-Core module | (c-pure) std port |
|---|---|---|---|---|
| Duplicated logic | none | none (if over c-light) | none | yes, until the game switches |
| Changes to game code | additive hooks only | needs (c) | mechanical move + interface | rewrite |
| Fidelity to game | exact, incl. world | world stubbed | exact for logic; world via interface | approximate |
| Startup per session | slow (to measure) | fast | fast (in Program target) | fast |
| RAM per session | high (UE + map) | low | low | low |
| Sessions per process | 1 (see 2.4) | N | N (after state struct) | N |
| Streaming | hook + SSE/long-poll | native | hook | native |
| Effort | ≈ 1–1.5 weeks | +1 week over c | ≈ 2–3 weeks | ≈ 4–6 weeks |
| Timing | now | phase 2 | phase 2 | not planned |

---

## 5. Recommendation

1. **Adopt the HTTP contract (d) now** and make the Studio's interrogation, state, memory and test views talk only
   to it. The Studio stops building prompts and stops calling `llama-server` for anything that claims to represent
   the game. Raw experiments directly against `llama-server` remain possible but must be labelled "not game".
2. **Phase 1 host = (a)**, real office map, `-nullrhi`, one headless process per Studio session, all processes and
   (optionally) the game attached to one `llama-server`. Additive hooks only (section 11).
3. **Phase 2 host = (c-light) inside (b)**: extract `MeridianAICore` once VIII-0B is committed and its dialogue
   baselines are frozen, then host it in a UE Program target. Validate by running the existing dialogue suites through
   both hosts with fixed seeds and diffing transcripts, prompts and state.
4. **Do not now**: refactor the Director; make one Director host several sessions; port to std; run two
   `llama-server` instances on the GPU; let the Studio keep its own prompt builder "for comparison" (the trace
   endpoint replaces that need); write Studio edits into `Content/` automatically.

---

## 6. The contract (prose; normative schema in `openapi.yaml`)

Base URL `http://127.0.0.1:<port>/v1`. JSON UTF-8. Field names follow the game's own serialisation
(`state.json`, `events.jsonl`, metrics export) so that files and API agree; `x-cpp` annotations in the YAML map
each field to its C++ member.

### 6.1 Resources

| Area | Endpoints | Maps to |
|---|---|---|
| Health, version | `GET /health`, `GET /version` | `FMeridianLLM::GetState/StateText/LoadSeconds/ServerPid`, data hash |
| Models, experiments | `GET /models`, `GET /experiments`, `POST /admin/model` | `AIConfig.models`, `AIConfig.experiments`, `SwitchModel` |
| Definitions | `GET /characters`, `GET /characters/{id}`, `GET /facts`, `GET /objects`, `GET /intents` | `FAICharacterDef`, `FAIFact`, `FAIObjectDef`/`FAIActionRule`, `Conversation.json` |
| Data overlays | `POST /data/overlays`, `POST /data/overlays/{id}/validate` | `LoadData` on an overlay dir (needs data-dir hook) |
| Sessions | `POST /sessions`, `GET /sessions`, `GET/DELETE /sessions/{sid}`, `POST /sessions/{sid}/reset` | headless process + slot; `ResetSlot` |
| Stage | `PUT /sessions/{sid}/stage` | `TeleportPlayer`, `AMeridianNPCController::Place` |
| Conversation | `POST /sessions/{sid}/conversation`, `DELETE …/conversation` | `BeginConversation`, `EndConversation` |
| Turns | `POST /sessions/{sid}/turns`, `GET …/turns/{tid}`, `GET …/turns/{tid}/stream` (SSE), `GET …/turns/{tid}/events?after=n` (long-poll), `GET …/turns/{tid}/raw` (SSE, debug) | `Ask`, `NpcSpeak`; `FlushSentences`/`FinishPending` observers |
| State | `GET /sessions/{sid}/characters/{cid}/state` | `FAICharacterState` + `MoodText`/`RapportText` |
| Memory | `GET /sessions/{sid}/characters/{cid}/memory` | `Claims`, `Conveyed`, `Asked`, `Memory`, `IntentCounts`, `Known` |
| World | `GET /sessions/{sid}/world` | `Flags`, `Inventory`, `Talking`, NPC modes |
| Actions & evidence | `POST /sessions/{sid}/actions`, `POST …/evidence`, `POST …/inventory` | `PlayerVerb`, `usa <char> <item>`, test preset `take_letter` |
| Events | `GET /sessions/{sid}/events`, `POST /sessions/{sid}/events` | `Events`; `NpcAction`/`NpcInform`/`NpcSpeak`; raw `Record` (inject) |
| Prompt inspection | `GET …/turns/{tid}/prompt`, `POST …/prompts/preview`, `POST …/intent`, `POST …/validate` | trace capture, dry run, `ClassifyIntent`, `Violates`/`IsRepeat` |
| Metrics | `GET /sessions/{sid}/metrics`, `POST …/metrics/export` | `Metrics`, `Stats`, `ExportMetrics` |
| Export | `GET /sessions/{sid}/transcript?format=json|jsonl|markdown|dialogue-test` | events + metrics join |
| Persistence | `POST /sessions/{sid}/save`, `POST /sessions` with `from_slot` | `SaveNow`, `LoadSlot`/`LoadEvents` |

### 6.2 Loading character definitions

`GET /characters` returns the parsed `FAICharacterDef` of each character with the same keys as
`Characters.json` (`id`, `name`, `short`, `role`, `knows`, `secrets`, `reveal`, `pressure`, `annoyance_stages`,
`rapport_stages`, `lines`, `situations`, ...). Served from the *loaded* Director, not re-parsed by the Studio, so it
reflects exactly what the session uses (including an overlay). `GET /version` returns `data_version` (hash of the
four JSON files as loaded), `api_version`, build id.

Creating/configuring agents: the Studio writes a complete copy of the four JSON files into an overlay
(`POST /data/overlays`, stored under `Saved/AgentStudio/overlays/<id>/`), validates it (the server runs the real
`LoadData` plus reference checks), and creates sessions from it. Promoting an overlay into `Content/MeridianAI` is a
deliberate, reviewed step (git), never an API side effect.

### 6.3 Creating isolated sessions

`POST /sessions` with `{character_focus?, seed, experiment, model, data_overlay?, from_slot?, stage?, options}`.
Phase 1 behaviour: the session broker starts one headless process with `-MeridianAISlot=studio_<sid>
-MeridianAIReset -MeridianSeed=<seed> -MeridianGen=<experiment>` (+ phase-1 hooks below) and returns when the
Director is up. `options.prefetch` defaults to `false` (scene prefetch otherwise competes for the LLM worker: in the
G_required run 11 prefetches were submitted and 10 pre-empted). `GET /health` reports `max_sessions` (1 per process
in phase 1).

### 6.4 Sending questions

`POST /sessions/{sid}/turns` with `{to: "arthur", say: "…", options: {stream: true}}`. The server begins the
conversation with `to` if needed (exactly as the dialogue suite does, Scenarios.cpp:888) and calls `Ask`. Response
`202` with `turn_id` and the decisions taken before the model speaks: intent (`FAIIntent`), mood before/after,
request decision, whether the conversation ends, profile, `required_fact` (if any), `revealable` facts. One active
turn per session (`409 turn_in_progress`), matching the game, where the next question waits for idle.

A turn can complete without the model (fallback, authored confession, LLM disabled): `Ask` returns 0
(Conversation.cpp:612-641). The API still returns a `turn_id` and the stream emits `final` immediately.

### 6.5 Streaming validated responses

See section 9. Only sentences that passed the Director's validation are sent on `/stream`; raw model deltas are on
the separate debug stream `/raw` and in the turn record (`raw`).

### 6.6 Emotional state

`GET …/characters/{cid}/state` →
`annoyance` (0–5), `trust` (rapport, −3…5), `suspicion` (0–3), `emotion`, `relationship`, `mood_text`
(`annoyance_stages[annoyance]`), `rapport_text` (`rapport_stages[trust+1]`), `goal`, `mode`, `refusing_for_s`,
`seconds_since_hostile`, `talking`. Each turn result also carries `state_before`/`state_after` and a `state_diff`.

### 6.7 Memory

`GET …/characters/{cid}/memory` → `claims` (`FAIClaim`: `text`, `question`, `lie`, `case`, `seq`),
`conveyed` (fact ids told to the detective), `known`, `asked` (normalised questions), `memory` (verbatim
`"Detective: …"` / `"Whitmore: …"` lines), `intent_counts`, and `spoken_sentences` (what the repeat filter compares
against, from `SpokenSentences`).

### 6.8 Simulating events

`POST /sessions/{sid}/events` with one of:

- `{"kind": "action", "verb": "usa", "object": "arthur", "item": "letter"}` — the real `PlayerVerb` path: rules
  from `Objects.json`, flags, inventory, witnesses, NPC reaction, `then` description.
- `{"kind": "npc", "actor": "arthur", "action": "check_drawer"}` (`close_drawer`, `check_drawer`), or
  `{"kind": "inform", "from": "eleanor", "to": "arthur", "what": "…"}`, or `{"kind": "speak", "actor": "arthur",
  "situation": "drawer_seen"}`.
- `{"kind": "inject", "type": "confrontation", "actor": "arthur", "extra": "confronted_with_testimony"}` — a raw
  event appended to the log without preconditions, for isolating reveal rules. Marked `source: "STUDIO_INJECT"`
  and listed in exports, so a transcript can never be mistaken for a natural run.

Real semantic event names (`FAIEvent.extra`):

| Origin | Names |
|---|---|
| Player actions (`Objects.json` `actions[].event`) | `drawer_opened`, `drawer_closed`, `letter_taken`, `glass_taken`, `water_spilled`, `letter_returned`, `letter_shown_to_arthur`, `letter_shown_to_eleanor`, `painting_moved`, `painting_restored`, `armchair_moved`, `armchair_restored`, `folder_opened`, `folder_closed`, `book_opened`, `book_closed`, `clock_opened`, `clock_closed` |
| Pressure rules (`Characters.json` `pressure[].event`, fired by questions) | `confronted_with_testimony` (needs `F_saw_arthur_drawer` conveyed), `letter_quoted_to_arthur` (needs item `letter`) |
| Reveal rules that read them | Arthur: `confronted_with_testimony` → `F_arthur_night_study`; `letter_shown_to_arthur` / `letter_quoted_to_arthur` → `F_letter_exists`, `F_letter_content`, `F_arthur_took_drops`, `F_arthur_kept_letter`; `suspicion_min: 3` → `F_arthur_debts`. Eleanor: topics or `trust_min: 2` → `F_saw_arthur_drawer` |
| NPC actions and knowledge | `close_drawer`, `check_drawer`, `letter_missing` (fact `dyn:letter_missing`), inform fact `dyn:informed:<from>` |
| Requests | `request_done` with `extra` = `approach`, `wait_door`, `call_other`, `leave` |
| Others | `conveyed:<fact>` on `confession`, `model_switch` on `decision`, NPC mode names on `decision` |

Event `type` values: `session`, `decision`, `action`, `action_refused`, `object_change`, `description`, `prefetch`,
`dialogue_start`, `dialogue_end`, `dialogue_q`, `dialogue_a`, `testimony`, `confession`, `pressure`,
`confrontation`, `npc_speech`, `npc_action`, `npc_action_refused`, `knowledge`, `inform`, `request_done`,
`conversation_ended`.

### 6.9 Presenting evidence (items)

`POST /sessions/{sid}/evidence {item: "letter", to: "arthur"}` = the action `usa arthur letter`. It succeeds only
if the rule's preconditions hold (`letter.held`); otherwise the response carries the authored refusal and
`accepted: false`. Getting the item: either real actions (`apri drawer`, `raccogli letter`) or the test preset
`POST /inventory {preset: "take_letter"}` which performs exactly the dialogue-suite step (Scenarios.cpp:854: clear
`letter.in_drawer`, set `letter.held`, add `letter`). *Quoting* evidence is just a question containing the pressure
terms; the Director decides `EVIDENCE_PRESENTATION`/`letter_quoted_to_arthur` itself.

### 6.10 Session reset, save, load

- `POST /sessions/{sid}/reset` → `ResetSlot` (authored initial state, empty cache and log, NPC behaviour reset).
- `POST /sessions/{sid}/save` → `SaveNow` (state.json, cache.json, events.jsonl in `Saved/AISandbox/<slot>`).
- Load: `POST /sessions {from_slot: "test_dialogue_E_memory1_qwen3-8b_ship_1905", copy: true}`. Phase 1 starts a
  process on a copy of that slot (`-MeridianAISlot=<copy> -MeridianAIKeep`), because `LoadSlot` runs only in
  `BeginPlay`. `copy: false` (work in place) is allowed but discouraged for test baselines.

### 6.11 Physical requests

The turn result has `actions[]`: `{kind, actor, decided: "accepted"|"refused", note, executed: "world"|"simulated"|
"none", target, hold_s}`. In phase 1 (real map) accepted errands are executed by the invisible NPC
(`executed: "world"`) and the following `decision` events appear in the log; `target`/`hold_s` come from
`Conversation.json` `places`/`wait_seconds`. A stub-world host (phase 2 option) reports `executed: "simulated"`
("would execute").

### 6.12 Model and experiment selection

Per session: `seed`, `experiment` (keys of `AIConfig.experiments`: `viii0`, `cold`, `hot`, `no_penalties`,
`strong_penalties`, `single_profile`, `no_json`, `dry`, `no_last_answer`, `verbatim_memory`; empty = shipped
profiles). Model: **server-level**, `POST /admin/model` (restarts the shared server; affects all sessions; refused
while any turn is active). Phase 1 rejects per-session model choice different from the attached server's model with
`409 model_mismatch`.

### 6.13 Health, errors, concurrency, versioning, security

- **Health**: `GET /health` → `llm_state` (`DISABLED|LOADING|READY|ERROR` + message), model id/label, server pid,
  load seconds, queued urgent/prefetch, sessions, `max_sessions`, `headless: true`, renderer `null`.
- **Errors**: `application/problem+json` (RFC 9457): `type`, `title`, `status`, `detail`, plus `code` from a fixed
  list (`session_not_found`, `character_not_found`, `turn_in_progress`, `empty_question`, `invalid_action`,
  `model_mismatch`, `llm_unavailable`, `data_invalid`, `slot_not_found`, `not_implemented_in_phase`,
  `unauthorized`, `forbidden_host`, `payload_too_large`). A fallback answer is **not** an error: it is a normal
  turn with `source: "FALLBACK"` and a `validation` reason.
- **Concurrency**: one active turn per session. `FMeridianLLM` executes one request at a time per client
  (MeridianLLM.cpp:235-258); urgent → slot 0, prefetch → slot 1 (line 386). With several sessions on one server,
  each session gets its own slot (`-MeridianLLMSlot=k` hook), `llama-server -np` ≥ sessions (+1 if prefetch), and
  `-c` must grow with `-np`: llama.cpp divides the context among slots unless the unified KV cache is enabled, and a
  game prompt is already ≈ 1,800 tokens + 150 output (prompt_tokens 1761 in the G_required metrics), so 8192/4 = 2048
  per slot would be too tight. The game itself should not run benchmarks while Studio sessions share the GPU.
- **Versioning**: `/v1` path; `api_version` semver (starts `0.1.0`, preliminary); `data_version` hash on every
  turn result and export; `state_version` = `state.json` `version` (1). Breaking changes → `/v2`.
- **Security**: bind `127.0.0.1` only (for `HTTPServer` set the listener bind address explicitly — the default may be
  all interfaces; verify the 5.9 config key); reject requests whose `Host` is not `127.0.0.1:<port>` or
  `localhost:<port>` (DNS-rebinding guard, as `studio.py` does); no CORS by default; optional bearer token read from
  `Saved/AgentStudio/token` (`-MeridianStudioToken`); body limit 256 KiB; no endpoint executes files or accepts
  paths outside the slot/overlay roots.

---

## 7. Session isolation design

### Phase 1: one process per session

```
Studio UI ─► studio.py (UI backend + session broker) ─┬─► UE headless #1  (slot studio_s01, API :18101) ─┐
                                                      ├─► UE headless #2  (slot studio_s02, API :18102) ─┼─► llama-server :8089
                                                      └─► (game, optional, attached)                    ─┘   (-np N, -c 4096·N)
```

- Isolation is by OS process and by slot directory (`Saved/AISandbox/studio_<sid>`), so the shared-singleton and
  write-serial problems of 2.4 do not arise.
- Required additive hooks: `-MeridianLLMAttach=<port>` (client uses an existing server: no launch, no `KillStale`,
  no pid file) and `-MeridianLLMSlot=<k>` (fixed `id_slot`). Without them, the second process kills the first one's
  server (2.4 item 1).
- The broker is process management, not AI logic; it may live in `studio.py`. The game binary decides everything
  that affects a line.

### Phase 2: N sessions per process

- Move the mutable members (`Flags`, `Inventory`, `Characters`, `Events`, `NextSeq`, `GameClock`, `Cache`,
  `Pending`, `Talking`, `Stats`, `Metrics`, `SeedCounter`, `BaseSeed`, `GenExperiment`, `Slot`, write serials) into
  `FAISessionState`. Immutable data (`CharacterDefs`, `Facts`, `Objects`, `Actions`, `ConvData`, `Config`) into a
  shared, ref-counted `FAIDataSet` keyed by `data_version` (overlays get their own).
- Logic functions take `(const FAIDataSet&, FAISessionState&, IMeridianAIWorld&)`. The game's Director holds one
  session and implements `IMeridianAIWorld` with actors; the headless host holds N sessions with stub worlds.
- One shared LLM client with per-session slot affinity and per-session event routing (request id → session).
- Replace the IO statics with per-session serials; inject a clock (`IMeridianAIClock`) so tests can advance time
  (`POST /sessions/{sid}/clock`, marked phase 2 in the YAML).

---

## 8. Prompt inspection without duplicating `BuildCharacterPrompt`

The Studio never builds prompts. Three server-side mechanisms, all calling the game functions:

1. **Trace of the real turn** (`GET …/turns/{tid}/prompt`). Additive capture at submission time in `Ask`,
   `NpcSpeak`, `SubmitScene`: `system`, `user`, `forbidden`, `revealable`, `required_fact`, `deception`, `intent`,
   `profile`, `sampling`, `json_schema`, `seed`, and the exact llama body string from `FMeridianLLM::Execute`
   (MeridianLLM.cpp:390). This is what the Studio's Test Lab currently asks users to paste by hand; it becomes the
   input of Replay.
2. **Dry run** (`POST …/prompts/preview {to, say}`). A new Director member `PreviewAsk` snapshots the addressed
   `FAICharacterState`, `Events.Num()`, `NextSeq`, `SeedCounter`, runs the same `ClassifyIntent` → `ApplyIntent` →
   `DecideRequest` → `BuildCharacterPrompt` → `MakeRequest` sequence as `Ask`, then restores the snapshot. Needed
   because `ApplyIntent`/`ApplyQuestionTone` mutate state and may `Record` pressure events before the prompt is
   built. Caveat: annoyance decay depends on wall time, so a preview and a later real ask can differ by one decay
   step.
3. **Pure probes**: `POST …/intent` calls `ClassifyIntent` (const, no side effects); `POST …/validate {to,
   sentence}` returns the forbidden terms of the current context, the first violating term (`Violates`), whether the
   sentence is a repeat (`IsRepeat` against `SpokenSentences`) or a stock formula used before.

---

## 9. Streaming design

Source of truth: `FlushSentences` (Director.cpp:1197-1272) and `FinishPending` (1289-1512).

| SSE event | Emitted when | Payload |
|---|---|---|
| `accepted` | `Ask` returned | `turn_id`, `request_id`, intent, request decision, profile, `required_fact`, `state_before` |
| `sentence` | after `P.Shown += Sentence` (Director.cpp:1261) | `index`, `text` (validated), `t_ms` since start |
| `held` | a required confession is pending: sentences are validated but not shown (line 1264) | count of held sentences |
| `retry` | `required_missing:retry` (lines 1336-1365): the request id changes (`NewId`), the turn id does not | `request_id` (new) |
| `blocked` | a sentence violated the filter (lines 1230-1238); generation is cancelled | `validation` (`leak:<term>` / `invented:<term>`), *not* the term's sentence |
| `final` | `AddMetric` in `FinishPending` (line 1451) | `text`, `source`, `validation`, `replaces_stream` |
| `state` | after the turn | `state_after`, `state_diff`, `conveyed_now`, `claims_added` |
| `actions` | requests executed / conversation ended | `actions[]`, `conversation_ended` |
| `done` | last event | `metric` (`FAIMetric`) |

Rules:

- The text of `final` is authoritative. It can differ from the concatenation of `sentence` events: authored
  admission (line 1373), unused evasion when everything was a repeat (1391-1405), fallback after a block or error
  (1407-1414). `replaces_stream: true` tells the client to replace what it showed — the same thing the game's
  subtitle does (lines 1453-1460).
- In JSON mode the stream is of the extracted `reply` string (`ExtractJsonString`, Conversation.cpp:512-553); the
  claims arrive only in `state.claims_added` after validation (lines 1421-1448).
- Raw deltas (`FLLMEvent` `Delta`) go only to `GET …/turns/{tid}/raw` (event `raw_delta`) and to the turn record's
  `raw`. A UI must never show the raw stream to a playtester as if it were the character.
- Long-poll `GET …/turns/{tid}/events?after=<n>` returns the same event objects with a monotonically increasing `n`.
- Implementation hook (additive): a `TFunction`/multicast delegate on the Director, `OnTurnEvent(int32 RequestId,
  const FAITurnEvent&)`, fired from the lines above, plus a `TurnId` field in `FPending` so retries keep the id.

---

## 10. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Headless UE startup too slow for an interactive Studio | medium | medium | Measure (12). Keep a warm pool of 1–2 processes; prefer packaged Development build over editor-cmd. |
| RAM per session (≈3.7 GB with rendering) | medium | medium | Measure nullrhi value; cap sessions; phase 2 removes the issue. |
| Two `llama-server`/two Directors killing each other's server | high without hooks | high | Attach mode + per-process pid file before the first multi-process run. |
| Studio traffic evicts the game's slot-0 prompt cache / skews benchmarks | high | medium | Dedicated slots per session; do not run Studio during benchmarks. |
| Context per slot too small when `-np` grows | high | high (truncated prompts) | Scale `-c` with `-np` or use unified KV cache; health endpoint reports per-slot context. |
| `HTTPServer` lacks native SSE | medium | low | Long-poll first; small SSE socket listener later; event objects identical. |
| Stub world (if ever used) diverges (`call_other`, NPC suspicion) | certain | medium | Do not use a stub world in phase 1; mark `executed: "simulated"` sessions as non-canonical. |
| Studio keeps its JS prompt builder alongside the API | medium | high | Contract review; label any direct-llama view "not game". |
| Overlay data drifts from `Content/` | medium | medium | `data_version` on every result; promote via git only. |
| Wall-clock decay makes tests timing-dependent | medium | low | Note in results; clock injection in phase 2. |
| Uncommitted VIII-0B code changes line numbers and behaviour | high | low | Commit VIII-0B before starting phase 1; re-cite lines. |
| Phase-2 extraction changes behaviour subtly | medium | high | Byte-compare prompts/traces on all `Tests/*.json` with fixed seeds before/after. |

---

## 11. Phased plan

### Phase 0 — now (no code)
- Main session: NullRHI proof (section 12). ≈ 0.5 day.
- Studio team: code against `openapi.yaml` with the `examples/` as fixtures; label the current Playground "raw model,
  not game logic".

### Phase 1 — headless Director + API (minimally invasive). ≈ 6–9 developer days
Additive changes only; existing behaviour unchanged when the new switches are absent.

| Item | Where | Effort |
|---|---|---|
| `-MeridianLLMAttach=<port>`, `-MeridianLLMSlot=<k>`, per-process pid file | `MeridianLLM.cpp` (`Run`/`LaunchServer`/`KillStale`/`Execute`), `SwitchModel` | 0.5 d |
| `-MeridianAIDataDir=<dir>` | `LoadData`, `LoadConversationData` | 0.25 d |
| `-MeridianNoPrefetch` | `TickPrefetch` | 0.1 d |
| Prompt trace capture (+ llama body) | `Ask`, `NpcSpeak`, `SubmitScene`, `FMeridianLLM::Execute` | 0.5 d |
| Turn observer + `TurnId` in `FPending` | `FlushSentences`, `FinishPending` | 1 d |
| `PreviewAsk`, `ValidateSentence`, `InjectEvent` members | new `MeridianAIStudio.cpp` (Director members) | 1 d |
| HTTP API (`-MeridianStudioAPI=<port>`), routes, JSON mapping, auth/host checks; `HTTPServer` in Build.cs | new `MeridianAIStudioServer.cpp/.h` | 2–3 d |
| SSE (or long-poll first) | same | 0.5–1 d |
| Parity test: run `Tests/*.json` via API vs `-MeridianAITest=dialogue`, same seed; diff transcripts, prompts, state | new script under `Scripts/` | 1–1.5 d |

Exit criteria: dialogue suites A–I and R give identical prompts (trace) and identical deterministic checks via both
paths at a fixed seed; two Studio sessions plus the game share one server without restarts.

### Phase 2 — `MeridianAICore` (c-light) + Program host. ≈ 3–4 weeks
- `FAIDataSet`, `FAISessionState`, `IMeridianAIWorld`, `IMeridianAIClock`, observer interface.
- Move the 63 "C" functions and the logic halves of the 11 "P" functions; Director becomes the Unreal adapter.
- UE Program target `MeridianAIHost` (Core, Json, Sockets, HTTPServer): N sessions, stub world from stage tables.
- Regression: all scripted suites in the game, plus the parity script against phase-1 traces.

### Phase 3 — optional
- Move hard-coded content (Arthur mood ladder, drawer logic) into data; add the missing `letter_shown` situation.
- Consider the game calling a shared service only if there is a product reason (none today).

What NOT to do now: any refactor of `AMeridianAIDirector` beyond the additive hooks; multi-session in one
Director; std port; per-session model switching; auto-writing `Content/` from the Studio.

---

## 12. Isolated technical proof

Run by the main session on 2026-12-17 (`Saved/AISandbox/proof0C.sh`). The setup:

- the existing dialogue suite `A_ordinary` (16 exchanges, Arthur and Eleanor), seed 1905, Qwen3 8B;
- the same binary and the same conversation file in both runs (`-MeridianConvFile=Conversation_viii0b.json`);
- the rendered run is `-game -windowed 1600×900`; the headless run adds `-nullrhi`;
- both runs share the GPU with the linguistic judge (a second 8B server), so the absolute latencies below are
  pessimistic. The comparison between the two runs is fair.

Results: `data/nullrhi_proof/`. The 200 sessions of the massive campaign, the improvement loops and the long-memory test
(about 6,000 exchanges) also ran entirely under `-nullrhi`.

| Measure | Rendered | NullRHI |
|---|---|---|
| Process start → Director bound to the level (`Bound 95 level actors`) | 9.1 s | **6.1 s** |
| Process start → model ready (`wait model` done; llama-server warm in the OS file cache) | 14.0 s | **10.5 s** |
| Runs without a renderer: all steps complete, no RHI assert, no fatal | — | **yes** (0 asserts) |
| NPCs spawn, navigate and are placed by the script | yes | **yes** (the M_multiagent and simulation `place` steps work headless) |
| Checks passed / failed | 1 / 0 | **1 / 0** |
| Same answers (seeded) | — | **16 / 16 identical** |
| Same prompts (`prompt_tokens` per turn) | — | **16 / 16 identical** |
| `ue_ram_mb` at the end | 3,943 MB | **2,215 MB** |
| GPU memory in use (whole machine, both 8B servers loaded) | 15,491 MB | 13,207 MB |
| Wall time for the whole suite, start to exit | 88.8 s | **50.0 s** |
| First sentence p50 / total p50 (shared GPU, see above) | 1.43 / 4.60 s | 0.69 / 2.33 s |
| UE RAM over 10 sessions × 20 exchanges in one process | — | 2,211 → 2,232 MB (flat) |
| **Packaged** Development build (`Builds\VIII0C`) with `-nullrhi`, final configuration: start → Director bound | — | **1.0 s** |
| Packaged, start → model ready | — | **5.4 s** |
| Packaged, `ue_ram_mb` at the end | — | **444 MB** |
| Packaged vs editor `-nullrhi`, same seed and configuration: answers / prompt sizes | — | **16 / 16 identical** |
| CPU use while idle | not measured | not measured |

**Conclusion.**

- The headless Director gives the same prompts and the same seeded answers as the game.
- It uses 1.7 GB less RAM and about 2.3 GB less VRAM (no render targets).
- It starts in about 10 s with a warm model (editor binary). The **packaged** game run headless needs 444 MB of RAM
  and is ready in 5.4 s, with the same answers.

This validates Phase 1, option (a), as the Studio's backend: one headless process per session, behind the loopback
API of `openapi.yaml`. Startup argues for keeping a small pool of warm processes rather than spawning one per request.
The packaged build is therefore the natural host for Phase 1: it needs neither the editor nor the source tree, only
`LocalAI/` in a parent folder (it is found by walking up from the executable). One measure was not taken this night, the idle CPU of a headless process; it is cheap to add when
Phase 1 starts.
