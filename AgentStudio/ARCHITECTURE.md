# Architettura IX

## Confini

Browser → HTTP locale su 127.0.0.1:8766 → Python → SQLite e file locali. La UI è JavaScript nativo con script separati caricati in ordine, senza fase di build. In questa installazione erano disponibili Python e Node 24, ma npm e tsc non erano nel PATH. Il frontend non dipende da CDN, account o servizi remoti.

- app.py gestisce bootstrap dei dati, convalida di base, SQLite, esportazione e ciclo di vita del processo CPU facoltativo. Controlla Host e Origin sui POST. Non abilita CORS. Il servizio non ha autenticazione e presuppone una macchina locale fidata.
- providers.py definisce AIProvider, MockProvider e LlamaCppProvider. core.py implementa MeridianCoreProvider. L'endpoint di inferenza è POST /turn con risposta NDJSON. Gli eventi delta precedono il record conclusivo. Un errore non attiva altri provider.
- web/base.js gestisce rendering dei controlli, eventi delegati, salvataggi e versioni. web/editor.js contiene l'editor, web/chat.js il dialogo e Inspector, web/world.js gli strumenti narrativi, web/lab.js le verifiche e web/main.js la navigazione.
- web/capture.html è un'utilità locale per archiviare schermate JPEG Base64. Il server accetta nomi semplici e crea nuovi file senza sovrascrittura.
- Start-AgentStudio.bat è il punto di ingresso per chi usa lo Studio. Le risorse di runtime sono servite solo da web. Il prototipo precedente è indipendente.

## Modello dei dati

Il primo avvio legge Characters e Objects e ne conserva copie JSON complete. AIConfig e lo schema di Conversation vengono letti a ogni avvio. Il database contiene record JSON distinti per project, sessions, simulation e runs, con contatore di revisione. Aggiornamenti serializzati per record, ritardo di 300 ms e rifiuto delle revisioni obsolete. Le quattro scritture non sono una transazione unica. I record vengono riletti per intero. Il limite HTTP di 64 MiB per salvataggio e la duplicazione dei ritratti nelle versioni rendono opportuno contenere il numero di immagini e sessioni per progetto.

I campi non esplicitamente modificati rimangono negli oggetti nativi. extra raccoglie estensioni, ritratti, tratti e relazioni strutturate. knowledge raccoglie attributi della matrice. Una versione acquisisce scheda, estensioni, fatti, ambientazione testuale e limite token. Profili numerici effettivi e prompt si consultano nei singoli turni. La configurazione globale del modello non è ripristinata dal ripristino di un personaggio.

## Inferenza e simulazione

L'anteprima locale costruisce un prompt sperimentale e include gli ultimi tre scambi riusciti dello stesso provider. Usa i profili correnti del gioco, con limite JSON iniziale Studio di 320 token per ridurre i troncamenti. Valida la forma reply/claims e segnala gli ID non autorizzati. Il rilevamento di pertinenza confronta parole di almeno cinque lettere. Sinonimi, negazioni e flessioni possono produrre falsi positivi o negativi. I segnali non cambiano la risposta. La prima frase è una stima dal primo segno di fine frase nel flusso. Il primo frammento misura il primo contenuto, non la coda interna del modello.

Il simulatore locale applica if, set e clear degli oggetti e usa regole di vista e udito esplicite. Non calcola rumore fisico, navigazione, sospetto o confessioni. Con MeridianCore le azioni vengono delegate all'host, che decide testimoni e conseguenze. Non si applica al risultato ufficiale il filtro di anteprima. I test su Mock non producono metriche di inferenza.

Il backend blocca redirect e proxy per gli host AI. Solo due destinazioni fisse sono previste, 18089 per il modello Studio e 18101 per il Director. Non viene eseguito alcun comando di amministrazione del modello Unreal.
