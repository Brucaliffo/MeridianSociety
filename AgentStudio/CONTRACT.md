# Integrazione richiesta al Director

Riferimento letto nel repository il 16 dicembre 2026: [OpenAPI VIII-0C](../Documentation/Office/VIII0C/openapi.yaml), 0.1.0-preliminary, e [analisi del team Unreal](../Documentation/Office/VIII0C/AgentStudioIntegration.md). Questa implementazione è un client della specifica preliminare. L'esistenza del file non prova la disponibilità del server.

## Percorso implementato

Host dedicato già in esecuzione su http://127.0.0.1:18101/v1 senza bearer token. Richieste JSON UTF-8 limitate a 256 KiB. La scelta MeridianCore è esplicita. Lo Studio non avvia il processo UE, non seleziona un modello nell'host e non cerca altre porte.

1. POST /data/overlays con files.Characters e files.Objects completi. Le altre definizioni restano quelle dell'host. POST /data/overlays/{id}/validate deve rispondere con ok. Gli errori fermano l'avvio.
2. POST /sessions con data_overlay, seed, model qwen3-8b, options.prefetch false e stage ove disponibile. GET /sessions/{id} fino a ready. Conservare lo stesso ID per turni successivi della stessa versione.
3. POST /sessions/{id}/turns con to e say oppure situation. Nessun system prompt costruito dallo Studio in questa modalità. La classificazione e il campionamento spettano al Director.
4. GET /sessions/{id}/turns/{tid}/stream in SSE. Mostrare le sentence, poi sostituire il testo con answer di GET /sessions/{id}/turns/{tid}. In caso di stream indisponibile si legge il risultato con polling. Lo Studio non reinvia automaticamente una domanda fallita.
5. GET /sessions/{id}/turns/{tid}/prompt per system, user, sampling, revealable e regole. Inspector conserva trace e TurnResult integrali. Valori mancanti o metriche -1 restano non disponibili.
6. Il simulatore può inviare POST /sessions/{id}/actions con verb, object, item opzionale. L'host restituisce accepted, witnesses, eventuali eventi e differenze di stato. Stage usa coordinate del gioco, senza conversioni automatiche dalle posizioni testuali.

## Da verificare insieme al team del motore

- Disponibilità e ciclo di vita dell'host, riconnessione, scadenza degli ID e limiti di concorrenza. Attualmente un ramo Director nuovo riparte da una sessione nuova, senza ricostruire lo stato precedente. Le versioni diverse possono richiedere più sessioni di quante l'host consenta. Non vengono cancellate sessioni esterne.
- Autenticazione opzionale, porte dinamiche, snapshot/restore, ripresa SSE tramite Last-Event-ID e compatibilità di /clock. L'orologio locale e i filtri di percezione non sostituiscono il mondo di gioco.
- Parità su domanda professionale, lettera sconosciuta, confessione richiesta e risposta sostituita. A parità di data_version, seed, Stage, memoria e sequenza di azioni confrontare intent, prompt effettivo, sampling, revealable, answer, validation, claims_added, state_diff e testimoni. Ripetere con stream interrotto e overlay non valido.

Le fixture di Documentation/Office/VIII0C/examples verificano il formato del client. Non rappresentano una verifica end-to-end con l'eseguibile Unreal.
