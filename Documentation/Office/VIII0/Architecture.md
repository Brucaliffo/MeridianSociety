# Phase VIII-0: local AI investigation sandbox, architecture

This is an **experiment**, on the branch `experiment/phase-viii-0-ai-sandbox`. It adds no permanent change to the campaign architecture. The approved office (B4 lighting, materials, geometry and composition) is untouched:
- the production map is not modified;
- everything the sandbox adds (the two characters, the drawer, the letter, the glass and the spilled water) is spawned at runtime.

With `-MeridianAI=0` the game is the Phase VII prototype exactly.

## Overview

```
                 ┌─────────────────────────────── Game thread ───────────────────────────────┐
 player input ─► AMeridianAIHUD (indicator, radial verbs, question box, subtitles, F3 debugger)
                 │        │ finite verb catalogue / free-text question
                 ▼        ▼
          AMeridianAIDirector  (deterministic C++: world state, knowledge, events, cache, validation)
           │   │      │      │                          ▲
           │   │      │      └─ persistence: Saved/AISandbox/<slot>/{state.json, cache.json, events.jsonl}
           │   │      └─ agents = prompt builders + output validators (Scene, Arthur, Eleanor)
           │   └─ AMeridianNPC + AMeridianNPCController (perception, routine, reactions, grid routes)
           ▼
     FMeridianLLM  (own worker thread; urgent + prefetch queues; streaming HTTP over localhost)
           │
           ▼
     llama-server.exe (separate process, 127.0.0.1:8089, CUDA, one shared model, 2 slots)
```

**The Game Thread never waits on the model.**
- Requests are queued to a worker thread (`FRunnable`).
- Streamed tokens come back through a lock-free MPSC queue that the Director polls once per frame.
- The server is started and health-checked by the worker.
- Persistence writes and the `nvidia-smi` monitor run on the task pool.

## Source files

| File | Role |
|---|---|
| `MeridianAITypes.h`, `MeridianAIJson.cpp` | Data types (facts, characters, objects, actions, events, cache entries, metrics) and UTF-8 JSON helpers |
| `MeridianLLM.h/.cpp` | llama-server process (start, health, pid file, stale-process cleanup, model switch), request queues, streaming client |
| `MeridianAIDirector.h/.cpp` | Director: data loading, binding to level actors, props, response levels, agents' prompts and validation, NPC actions, witnesses, walkable grid and A* |
| `MeridianAIDirectorIO.cpp` | Save/load of state, narrative cache and chronological event log; system monitor; CSV/JSON metric export |
| `MeridianNPC.h/.cpp` | Mannequin character and its AI controller (sight perception, hearing, routine, butler and maid behaviour) |
| `MeridianAIHUD.h/.cpp` | Interface: object indicator, radial verb menu, inventory ring, interrogation box, subtitles, F3 debugger |
| `MeridianAIScenarios.cpp` | Automated tests (`-MeridianAITest=`) and benchmarks (`-MeridianAIBench=`) |
| `Content/MeridianAI/*.json` | Editable data: `AIConfig.json` (server, models, generation, prefetch), `Objects.json` (verbs, objects, pregenerated texts, action catalogue, props), `Characters.json` (facts, characters, situations, authored lines) |

## The Director

The Director owns everything that must be true:
- **World state.** Each object has a set of flags (`drawer: open`, `desk: wet`, `letter: in_drawer|held`, `glass: held+empty`), plus the detective's inventory. Only the action catalogue and authorised NPC actions change them.
- **Action catalogue.** The physical actions are finite (`Objects.json` → `actions`). Each one has:
  - a verb/object/item and its conditions (`if`);
  - its effects (`set`, `clear`, `give`, `take`);
  - its narration text;
  - a noise radius;
  - a "suspicious" flag;
  - a public description (what a witness perceives);
  - an optional consequent event.

  Unlisted combinations get a deterministic refusal text. There is no free-text physical action.
- **Chronological event log.** Every event has a sequence number, game time and wall clock. Events cover:
  - the player's actions and descriptions;
  - NPC speech, actions and decisions;
  - testimonies and dialogue (with a deception flag when the speaker was protecting a secret on that topic);
  - knowledge acquired;
  - object changes;
  - session events.

  It is appended to `events.jsonl` and is the record of the session.
- **Witnesses.** When the detective acts, each character is tested at that moment:
  - sight: field of view 65°, range 15 m, line of sight from the eyes, furniture blocks;
  - hearing: the action's noise radius.

  Only witnesses receive the event, as its *public* text. A character with no perception gets nothing: no reaction can come from knowledge it does not have.
- **Knowledge.**
  - Each character has a `Known` set of fact ids. Facts it does not know are never put in its prompt.
  - Knowledge only grows through events:
    - perceiving something;
    - being told by another character;
    - discovering a state, e.g. `dyn:letter_missing` when the butler checks the drawer;
    - the detective's own questions, which the character heard.
- **Revelation.** Each secret has release rules:
  - a game event (`letter_shown_to_arthur`);
  - topics plus a trust threshold (for Eleanor's testimony).

  Until a rule fires, the Director puts the secret in the prompt only as "protect this", and adds its leak terms to the output filter.

### Knowledge separation is not left to the prompt

1. **What the agent receives** is assembled by the Director from that character's `Known` set, its perceived events and its own conversations. Unknown facts are not in the context at all. The knowledge test checks that each prompt contains no text or leak term of an unknown fact.
2. **What the agent says** is filtered:
   - the stream is cut into sentences;
   - each sentence is checked against the forbidden terms of every fact the speaker must not reveal (unknown, or secret and not yet authorised);
   - a violating sentence is never shown, the request is cancelled, and the authored fallback line is used;
   - the block is counted in the debugger and recorded in the metrics.
3. **What the agent does** goes through `NpcAction`, which re-checks the world:
   - closing the drawer requires standing at it with the drawer open;
   - checking the drawer requires being within reach;
   - nothing can take an item from the detective.

## Agents

All agents share **one** llama-server process and one loaded model. They are logical agents: a prompt builder and a validator each.

| Agent | Receives | Must not |
|---|---|---|
| Scene | Setting, the object, the verb, the perceivable facts the Director selects for the current state (each object has facts per verb and per state token) | Deduce, interpret, or add objects, smells, sounds or clues that are not in the facts. Clue words not present in the facts are filtered |
| Arthur Whitmore (butler) | Bio, personality, style, goals, known facts, secrets to protect (as such), beliefs (some wrong), emotion, relationship, what he perceived, his conversation with the detective | Reveal his secrets before the Director authorises it; he may lie, and lies are flagged in the log |
| Eleanor Price (maid) | The same structure, with her own (smaller) knowledge: she saw Arthur at the drawer on Tuesday night, and does not know what is in it | Mention anything she does not know; she reports only what she saw |

Each character also has a deterministic state:
- emotion, updated by the tone of questions and by events;
- suspicion and trust;
- mode and goal, shown in the debugger.

The characters' behaviour is **not** decided by the model:
- the controllers run deterministic state machines;
- the model only voices a situation the controller chose (for example `drawer_seen`);
- every situation has an authored line as fallback.

## Response levels

For a perception verb (Esamina, Annusa, Ascolta) on an object in a given state, levels are tried in order:

1. **Pregenerated.** `Objects.json` → `texts["verb|statekey"]`, Italian, London 1905, editable. Example: `esamina|default` for the desk and `esamina|open+letter.in_drawer` for the drawer. Served in microseconds.
2. **Narrative cache.**
   - Keyed by the context signature `CityHash64("v1|object|verb|statekey")`.
   - The state key holds the object's own flags plus those of the objects it declares as dependencies (the drawer depends on the letter).
   - So an unrelated event (moving the painting, talking to Eleanor) leaves the signature unchanged, while a relevant change (water on the desk) produces a new one.
   - The first text generated for a signature is stored and returned identically afterwards. This includes fallbacks, for consistency.
   - The cache is persisted with the save.
3. **Background prefetch.**
   - Every 0.4 s, when no urgent request is pending, the Director picks the best uncached object/verb pair. Candidates are within 4.5 m, in a 55° view cone, and weighted by distance and angle.
   - It submits a low-priority request on llama-server slot 1.
   - An urgent request arriving while a prefetch is generating **preempts** it: the prefetch is cancelled and the urgent one starts at once.
   - Prefetched text goes into the cache and is shown as `PREFETCH` the first time it is used.
4. **Live LLM.** An urgent request on slot 0. Text is streamed and validated sentence by sentence, then displayed.
5. **Fallback.** Used when the model is not running, errors, times out (20 s), or the output is rejected.
   - Scene: a deterministic composition of the perceivable facts.
   - Characters: their authored line for the situation.

Interrogations (free text) always go live, because the question is free. Character reactions go live with the authored line as fallback.

## The scenario

The letter (from J.C., Julian Calloway) is hidden in the drawer of the south pedestal of the desk.
- **Arthur** knows it and wants it undiscovered.
  - Routine: bookshelf → fire → desk (checks the drawer) → window → door.
  - If he **sees** the detective open the drawer:
    1. he stops, turns and speaks (`drawer_seen`);
    2. he walks to the detective, then to the drawer, and **closes it** (an allowed action);
    3. he stays on guard for 20 s.
  - If he notices it open with the detective beside it, he does the same (`drawer_open_seen`).
  - A noise makes him turn towards it. What he then sees decides the rest.
  - If the letter was taken unseen, he finds out only when his routine brings him to the drawer (`check_drawer`). He then looks for the detective and confronts him.
  - Shown the letter (Usa con → Arthur), the Director authorises his confession facts.
- **Eleanor** does not know what the drawer holds.
  - If she sees a suspicious action, she reacts. A few seconds later she walks to Arthur and tells him only what she saw (`NpcInform`).
  - Arthur, told, goes to check the drawer.
  - Asked kindly about Tuesday night, she gives her testimony (trust threshold or topics).

### Navigation

The brief asks for Unreal navigation.
- The production map has no NavMesh and no NavMeshBoundsVolume, and editing the map is outside this phase.
- A runtime-generated Recast navmesh was tried with invoker generation, then with bounds registered from code by a navigation-system subclass. It came out fragmentary: 3 tiles, almost all paths failing.
- The characters therefore use a deterministic **walkable grid**:
  - 15 cm cells over the floor;
  - each cell tested at load with a 30 cm capsule against static and dynamic geometry, in about 2 ms;
  - A* with string pulling.

  The AI controllers walk each route with `MoveToLocation`. A route that cannot be found falls back to a straight walk and is counted (`nav-fallback` in the debugger).
- `Saved/AISandbox/navgrid.txt` is an ASCII picture of the grid.

Proper navmesh support needs a NavMeshBoundsVolume saved in the map. That is a map change, to be decided after this evaluation.

## Persistence

- Slot directory: `Saved/AISandbox/<slot>/`.
  - `default` normally; `-MeridianAISlot=name` to choose another.
  - Tests and benchmarks use their own slots.
- `state.json` holds:
  - flags and inventory;
  - game clock;
  - per character: known facts, memory, emotion, relationship, goal, mode, suspicion, trust.

  It is written about every second while dirty, on a worker thread, to a temp file then renamed.
- `cache.json`: the narrative cache (signature → text, context, source, model, time).
- `events.jsonl`: the event log, append-only.
- To start a new game in the slot: console `MSAIReset`, or the `-MeridianAIReset` switch. `MSAISave` forces a save.

## Debugger (F3) and export (F7)

**F3** shows:
- FPS and frame time, plus GPU time;
- model, server state and load time;
- RAM of the game and of llama-server;
- VRAM of the whole GPU, from `nvidia-smi`. Per-process VRAM is not available under Windows WDDM; the benchmark derives it from runs with and without the model;
- active agents;
- urgent and prefetch queues, the active request, completed requests;
- cache entries, hits and misses;
- counts of prefetch hits, pregenerated, live and fallback responses;
- prefetch submitted / stored / preempted, and filter blocks;
- the last response: origin, kind and agent, validation, TTFT, first sentence, total, tokens/s, prompt tokens (and how many came from llama.cpp's prompt cache);
- each character's mode, emotion, suspicion, trust and goal;
- the target object, with its state key and context signature;
- the navigation grid summary.

**F7** writes `Saved/AISandbox/metrics/<time>.json` and `.csv`: every request with all its timings and texts, per-level summaries (median and p95), system figures and the agents' state.

The engine's development viewmode shortcuts on F3/F4 are removed in `Config/DefaultInput.ini` so that F3 is free. F1, F2 and Escape keep their Phase VII roles.
