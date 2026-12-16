# Phase VIII-0: benchmark tables (generated)

Packaged Development build, 1920x1080 windowed, RTX 4080 SUPER 16 GB, i7-14700K, 32 GB. Frame figures come from the scripted Phase VII tour driven during each run (identical camera path), so runs are comparable with each other.

## Frame rate and memory

| Run | Avg FPS | Frame p50 ms | Frame p95 ms | Frame p99 ms | GPU p50 ms | FPS vs no-model | VRAM used (whole GPU) MB | llama-server RAM MB | Game RAM MB | Model load s |
|---|---|---|---|---|---|---|---|---|---|---|
| AI off (-MeridianAI=0) | 171.7 | | | | | | | | | |
| nomodel | 159.7 | 6.27 | 7.12 | 7.38 | 5.77 |  | 5299 | 0 | 1880 | 0.0 |
| idle_qwen3-1.7b | 161.3 | 6.18 | 7.17 | 7.56 | 5.70 | +0.9% | 8248 | 3476 | 1891 | 1.7 |
| ambient_qwen3-1.7b | 146.9 | 6.36 | 12.52 | 14.86 | 5.91 | -8.0% | 8257 | 3559 | 1891 | 1.7 |
| interrogation_qwen3-1.7b | 149.6 | 6.30 | 11.03 | 14.42 | 5.84 | -6.4% | 8269 | 3686 | 1904 | 1.7 |
| reaction_qwen3-1.7b | 159.4 | 6.11 | 6.76 | 12.52 | 5.54 | -0.2% | 8261 | 3513 | 1895 | 1.7 |
| prefetch_qwen3-1.7b | 154.9 | 6.24 | 7.63 | 13.76 | 5.76 | -3.0% | 8332 | 3741 | 1891 | 1.7 |
| idle_qwen3-4b | 161.8 | 6.17 | 7.17 | 7.65 | 5.72 | +1.3% | 9237 | 4420 | 1899 | 2.1 |
| ambient_qwen3-4b | 144.5 | 6.37 | 12.76 | 15.17 | 5.91 | -9.5% | 9187 | 4534 | 1897 | 1.9 |
| interrogation_qwen3-4b | 144.1 | 6.35 | 12.97 | 14.96 | 5.87 | -9.8% | 9197 | 4691 | 1907 | 1.9 |
| reaction_qwen3-4b | 158.7 | 6.10 | 6.81 | 12.67 | 5.54 | -0.7% | 9183 | 4465 | 1912 | 1.9 |
| prefetch_qwen3-4b | 153.6 | 6.25 | 7.97 | 14.15 | 5.78 | -3.8% | 9195 | 4760 | 1920 | 1.9 |
| idle_qwen3-8b | 161.3 | 6.19 | 7.20 | 7.70 | 5.76 | +1.0% | 11278 | 6543 | 1901 | 3.3 |
| ambient_qwen3-8b | 134.8 | 6.46 | 14.19 | 15.57 | 5.95 | -15.6% | 11291 | 6654 | 1900 | 2.7 |
| interrogation_qwen3-8b | 117.5 | 6.69 | 15.15 | 16.44 | 6.18 | -26.4% | 11308 | 6825 | 1910 | 2.7 |
| reaction_qwen3-8b | 152.7 | 6.15 | 11.71 | 13.91 | 5.55 | -4.4% | 11296 | 6589 | 1901 | 2.9 |
| prefetch_qwen3-8b | 140.3 | 6.40 | 13.91 | 15.25 | 5.90 | -12.2% | 11306 | 6901 | 1917 | 2.7 |

## Latency per response level (live requests: completed, not cancelled)

| Model | Scenario | Kind | Source | n (+cancelled) | TTFT p50 | TTFT p95 | First sentence p50 | First sentence p95 | Total p50 | Total p95 | tok/s p50 | Prompt tok p50 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3-1.7b | ambient | scene | FALLBACK | 1 | 61 | 61 | 513 | 513 | 837 | 837 | 106 | 279 |
| qwen3-1.7b | ambient | scene | LIVE_LLM | 13 | 52 | 63 | 351 | 435 | 470 | 677 | 111 | 47 |
| qwen3-1.7b | interrogation | npc | LIVE_LLM | 16 | 99 | 146 | 243 | 340 | 363 | 586 | 103 | 433 |
| qwen3-1.7b | reaction | reaction | FALLBACK | 0 (+8) | - | - | - | - | - | - | - | - |
| qwen3-1.7b | prefetch | npc | LIVE_LLM | 6 | 90 | 139 | 236 | 275 | 433 | 602 | 103 | 626 |
| qwen3-1.7b | prefetch | prefetch | PREFETCH | 11 | 56 | 260 | 367 | 525 | 367 | 525 | 105 | 47 |
| qwen3-4b | ambient | scene | LIVE_LLM | 14 | 56 | 79 | 439 | 580 | 522 | 702 | 83 | 47 |
| qwen3-4b | interrogation | npc | FALLBACK | 1 (+1) | 162 | 162 | 383 | 383 | 533 | 533 | 71 | 302 |
| qwen3-4b | interrogation | npc | LIVE_LLM | 14 | 151 | 233 | 315 | 437 | 628 | 733 | 73 | 432 |
| qwen3-4b | reaction | reaction | FALLBACK | 1 | 66 | 66 | 246 | 246 | 359 | 359 | 72 | 135 |
| qwen3-4b | reaction | reaction | LIVE_LLM | 7 | 48 | 242 | 228 | 495 | 315 | 697 | 72 | 135 |
| qwen3-4b | prefetch | npc | FALLBACK | 1 | 130 | 130 | 301 | 301 | 412 | 412 | 75 | 332 |
| qwen3-4b | prefetch | npc | LIVE_LLM | 5 | 195 | 247 | 297 | 400 | 538 | 693 | 74 | 629 |
| qwen3-4b | prefetch | prefetch | PREFETCH | 11 | 64 | 293 | 501 | 753 | 501 | 753 | 81 | 47 |
| qwen3-8b | ambient | scene | LIVE_LLM | 14 | 59 | 70 | 291 | 464 | 802 | 1118 | 51 | 47 |
| qwen3-8b | interrogation | npc | LIVE_LLM | 16 | 273 | 354 | 473 | 651 | 1356 | 1482 | 52 | 581 |
| qwen3-8b | reaction | reaction | LIVE_LLM | 8 | 63 | 381 | 465 | 821 | 697 | 1002 | 50 | 135 |
| qwen3-8b | prefetch | npc | LIVE_LLM | 6 | 264 | 356 | 489 | 652 | 1186 | 1536 | 51 | 672 |
| qwen3-8b | prefetch | prefetch | PREFETCH | 11 | 63 | 322 | 737 | 1069 | 737 | 1069 | 49 | 47 |

## Background prefetch

| Model | Submitted | Stored | Preempted by urgent requests | Prefetched texts later used | Validation blocks (leak / invented) |
|---|---|---|---|---|---|
| qwen3-1.7b | 11 | 11 | 0 | 0 | 0 / 0 |
| qwen3-4b | 11 | 11 | 0 | 0 | 1 / 0 |
| qwen3-8b | 11 | 11 | 0 | 0 | 0 / 0 |

## Deterministic levels (Director time, from the test suites)

| Model | Level | n | p50 ms | p95 ms | max ms |
|---|---|---|---|---|---|
| qwen3-1.7b | CACHE | 3 | 0.014 | 0.015 | 0.015 |
| qwen3-1.7b | PREGENERATED | 19 | 0.024 | 0.108 | 0.113 |
| qwen3-4b | CACHE | 3 | 0.015 | 0.016 | 0.016 |
| qwen3-4b | PREGENERATED | 19 | 0.027 | 0.137 | 0.164 |
| qwen3-8b | CACHE | 3 | 0.014 | 0.181 | 0.181 |
| qwen3-8b | PREGENERATED | 19 | 0.028 | 0.687 | 0.831 |

## Test suites

| Model | consistency | persist (new process, no model) | knowledge | scenario | interrogation |
|---|---|---|---|---|---|
| qwen3-1.7b | 8/8 | 6/6 | 15/15 | 14/14 | 20/20 |
| qwen3-4b | 8/8 | 6/6 | 15/15 | 14/14 | 20/20 |
| qwen3-8b | 8/8 | 6/6 | 15/15 | 14/14 | 20/20 |

## Sample outputs (for the quality review)

### qwen3-1.7b

- [interrogation / arthur / ok] Da quanto tempo servite in questa casa? → Sono stato qui da ventidue anni, signore.
- [interrogation / eleanor / ok] Che cosa avete fatto martedì sera? → Sono scesa in camera da notte, signore. Ho visto Mr Whitmore da vicino, signore. Ha chiuso la boccetta di digitale in fretta, signore. Non so cosa abbia messo o preso.
- [interrogation / arthur / ok] Chi è venuto a trovare Sir Henry martedì? → Sono stato qui da ventidue anni, signore. Martedì sera, il nipote Julian Calloway è venuto in visita.
- [interrogation / eleanor / ok] La boccetta delle gocce dov'era mercoledì mattina? → Mercoledì mattina la boccetta delle gocce era sulla scrivania, signore.
- [interrogation / arthur / ok] Cosa tiene Sir Henry nel cassetto della scrivania? → La boccetta di digitale, signore.
- [ambient / scene / ok] lamp|annusa → La lampada a gas emette un odore di gas di città, mentre la polvere bruciata si staglia sul vetro caldo.
- [ambient / scene / ok] armchair|annusa → Sentì la pelle scuro e calda della poltrona, il tabacco bruciato nell'aria, e un lieve odore di acqua di colonia al bergamotto che si mescolava al fumo.
- [ambient / scene / ok] clock|annusa → Il detento annusa l'olio per orologi, sente un leggero ronzio del legno di noce lucidato.
- [ambient / scene / ok] painting|annusa → Sentì il leggero odore di olio di lino, accompagnato da un sapore amaro di vernice vecchia. La texture della vernice era molle, come se si fosse stesa su un supporto invecchiato.
- [ambient / scene / ok] fireplace|esamina → Il camino di marmo grigio, con mensola e due candelieri, mostrava braci basse sotto un velo di cenere. Il parafuoco d'ottone era stato spostato di lato, indicando un movimento recente.

### qwen3-4b

- [interrogation / arthur / ok] Da quanto tempo servite in questa casa? → Servo in questa casa da ventidue anni.
- [interrogation / eleanor / ok] Che cosa avete fatto martedì sera? → Martedì sera, io... io scendevo con il secchio del carbone. Ho visto Mr Whitmore uscire dalla stanza. Non so cosa abbia preso.
- [interrogation / arthur / ok] Chi è venuto a trovare Sir Henry martedì? → Chi è venuto a trovare Sir Henry martedì? Mr Julian Calloway.
- [interrogation / eleanor / ok] La boccetta delle gocce dov'era mercoledì mattina? → La boccetta non c'era. L'ho vista mercoledì mattina, ma non c'era. Non so perché.
- [interrogation / eleanor / ok] Vi fidate di Mr Whitmore? → Sì, signore. Ma... se lui è onesto, non capisco come possa essere. Sono timida, ma non posso dire niente di diverso.
- [ambient / scene / ok] desk|annusa → Annusa il legno di mogano della scrivania, senti odore di cera d'api, di tabacco da pipa ormai freddo e di inchiostro.
- [ambient / scene / ok] lamp|annusa → Annusa l'odore di gas di città che emana dalla lampada a gas da tavolo, senti la polvere bruciata sul vetro caldo.
- [ambient / scene / ok] armchair|annusa → Annusa la poltrona di pelle: sento il odore di tabacco da pipa e un lieve profumo di acqua di colonia al bergamotto.
- [ambient / scene / ok] clock|annusa → Annusa il legno di noce lucidato e l'odore di olio per orologi che emana dalla pendola a colonna.
- [ambient / scene / ok] painting|annusa → Annusa il quadro sopra il divano: odore di olio di lino e di vernice vecchia.
- [reaction / arthur / ok] drawer_seen → Signore, ho notato che il cassetto è stato aperto. Per favore, richiama l'attenzione su questa questione.
- [reaction / arthur / ok] drawer_seen → Signore, il cassetto era chiuso. Non c'era nulla dentro.
- [reaction / arthur / ok] drawer_seen → Signore, il cassetto era chiuso. Non c'era nulla dentro.
- [reaction / arthur / ok] drawer_seen → Signore, il cassetto era chiuso. Non c'era nulla dentro.
- [reaction / arthur / ok] drawer_seen → Signore, il cassetto era chiuso. Non c'era nulla dentro.

### qwen3-8b

- [interrogation / arthur / ok] Da quanto tempo servite in questa casa? → Da ventidue anni. Sir Henry era un padrone difficile, ma onesto. La casa è sempre stata in ordine, come si deve.
- [interrogation / eleanor / ok] Che cosa avete fatto martedì sera? → Martedì sera sono scesa a prendere l'acqua. Ho visto Mr Whitmore chiudere il cassetto. Non so che cosa abbia preso, ma lui diceva sempre di sistemare le carte. Sono andata via subito, non volevo disturbare.
- [interrogation / arthur / ok] Chi è venuto a trovare Sir Henry martedì? → Mr Julian Calloway, il nipote, è venuto a trovarlo martedì pomeriggio. Hanno discusso a voce alta, riguardo a questioni di denaro. Sir Henry era preoccupato, ma non ha detto nulla di strano.
- [interrogation / eleanor / ok] La boccetta delle gocce dov'era mercoledì mattina? → Mercoledì mattina la boccetta non c'era più. L'ho visto Mr Whitmore chiuderla dentro il cassetto, ma non so che cosa abbia preso. Non ho visto niente d'altro.
- [interrogation / arthur / ok] Cosa tiene Sir Henry nel cassetto della scrivania? → Non so che cosa tenga Sir Henry nel cassetto. Non è mia abitudine curiosare nelle sue carte. Sono sempre stato attento a sistemare ciò che gli apparteneva. La sua scrivania era sempre in ordine.
- [ambient / scene / ok] desk|annusa → Annusi la scrivania di mogano. Cera d'api, tabacco da pipa ormai freddo e inchiostro.
- [ambient / scene / ok] lamp|annusa → Noti l'odore di gas di città. Sul vetro caldo della lampada a gas c'è polvere bruciata.
- [ambient / scene / ok] armchair|annusa → Annusi la poltrona di pelle. Percepisci il profumo del tabacco da pipa. C'è anche un lieve odore di acqua di colonia al bergamotto.
- [ambient / scene / ok] clock|annusa → Noti l'odore di olio per orologi. Il legno di noce lucidato emana un profumo leggero e caldo.
- [ambient / scene / ok] painting|annusa → Noti l'odore di olio di lino e di vernice vecchia. Il quadro sopra il divano emana un odore secco e leggermente acre.
- [reaction / arthur / ok] drawer_seen → Mi dispiace, signore, ma non è permesso aprire quei cassetti. La stanza è in stato di conservazione.
- [reaction / arthur / ok] drawer_seen → Scusi, signore, ma il cassetto è già stato ispezionato. Non contiene nulla di interesse.
- [reaction / arthur / ok] drawer_seen → Scusi, signore, non è necessario aprir quel cassetto. La scrivania è in ordine. Non troverà nulla di interessante.
- [reaction / arthur / ok] drawer_seen → Non permetto che si tocchi nulla di cui non ha il permesso della famiglia. La scrivania è in ordine, come sempre.
- [reaction / arthur / ok] drawer_seen → La scrivania è stata chiusa con cura. Non è opportuno aprire cassetti senza permesso.

