# Rapporto di collaudo · 16 dicembre 2026

Ambiente Windows, Python 3.10, Node 24, browser integrato. Servizio Phase IX realmente avviato con python -B app.py sulla porta 8766. Start-AgentStudio.bat richiama lo stesso script con --open. Il doppio clic Windows non è stato provato separatamente.

## Verifiche ripetibili

Dalla cartella AgentStudio eseguire `python -B -m unittest discover -s tests -v` e `node tests/frontend.cjs`. Il primo comando usa database temporanei sotto AgentStudio e richiede le fixture VIII-0C. Il secondo legge il primo campione CSV disponibile in VIII0/data. Non avviano modelli.

- 8/8 test Python superati. Import/export e conservazione di un campo sconosciuto, riapertura e conflitto di revisione, riferimenti e ID non validi, Mock, troncamento JSON, turni con fixture SSE e risposta VIII-0C, azione simulata, identificativi di percorso non validi.
- Suite Node superata. Nove tab su entrambi i personaggi, nessuna nuova versione alla sola lettura, versioni distinte dopo modifica, profili, seed, esclusione dei segreti espliciti, segnalazione di pertinenza, CSV con virgole, visibilità e udibilità. Controllo sintattico dei file web con node --check superato.
- Mock nel browser. Creata scheda Collaudo Locale, professione Archivista, due versioni. Chat e rigenerazione su ramo. Dopo ricaricamento risultavano presenti scheda, versione e risposta. La scheda è archiviata e i due dialoghi Mock restano nello storico. Test Lab completato 2/2 scambi Mock su Arthur. Nessun benchmark GPU.
- Verificati i titoli delle dieci sezioni e delle nove schede, finestra A/B, disponibilità degli strumenti e assenza di errori o avvisi di console osservati. Non è stato svolto un collaudo esaustivo di ogni controllo.
- Simulatore. Apertura del cassetto, raccolta della lettera, avanzamento di cinque minuti, recupero dello stato dopo ricarica, presentazione ad Arthur e riavvio della scena. Corretta l'etichetta dell'azione che ripone la lettera.
- Esportazione reale dalla barra superiore in exports/1797459414493669300. I documenti Characters e Objects, confrontati come strutture JSON, coincidono con gli originali salvati all'importazione. È escluso il personaggio archiviato. Nessuna importazione nel gioco.
- Verificati editor e larghezza del contenuto senza scorrimento orizzontale principale alle tre dimensioni richieste. 1440×900 con area principale 1238 px, 1920×1080 con 1718 px, 3440×1440 con 3200 px. La cattura ultrawide prodotta dal browser è limitata a 2174×1440. Corretto il problema di tab verticali presente alla prima revisione.

## Inferenza dal vivo

Istanza dedicata llama.cpp con Qwen3 8B Q4_K_M sulla porta 18089, profilo testimony, nessun Director e nessuna azione su Unreal.

| Personaggio | Token ingresso | Token uscita | Tempo totale | Risultato |
|---|---:|---:|---:|---|
| Arthur Whitmore | 1111 | 37 | 30 125 ms | Da ventidue anni, signore. |
| Eleanor Price | 1018 | 44 | 45 203 ms | Non so niente del contenuto del cassetto, signore. Non ho aperto né guardato dentro. |

Arthur arrotonda l'anzianità di servizio, che arriverà a ventidue anni ad aprile. Ha elencato F_death, F_widow e F_julian_visit senza che la battuta li dichiarasse. L'avviso di pertinenza aggiunto dopo questo test li evidenzia tutti e tre anche sul turno salvato. Eleanor non cita la lettera né dichiara fatti. Questi due campioni non dimostrano protezione sistematica dei segreti o parità. I tempi CPU sono osservazioni su due richieste, non un benchmark comparativo.

## Schermate dell'applicazione

[Arthur](screenshots/editor.jpg) · [Eleanor](screenshots/eleanor.jpg) · [Psicologia](screenshots/psicologia.jpg) · [Inspector](screenshots/inspector.jpg) · [Playground](screenshots/playground.jpg) · [Conoscenze](screenshots/conoscenze.jpg) · [Ambienti](screenshots/ambienti.jpg) · [Scene](screenshots/scene.jpg) · [Simulatore](screenshots/scena-lettera.jpg) · [Test Lab](screenshots/test-lab.jpg) · [Editor a 1440](screenshots/editor-1440.jpg) · [Ultrawide parziale](screenshots/ultrawide.jpg).

## Non verificato dal vivo

Host Director, autorizzazioni e validazione narrativa Unreal, caricamento nell'editor UE dei file esportati, avvio di un nuovo processo CPU a macchina fredda, importazione manuale di ogni formato benchmark, test di durata e recupero dopo interruzione forzata. I test del client HTTP Director usano fixture e trasporto simulato.
