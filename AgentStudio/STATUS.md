# Stato della Phase IX

## Disponibile

- Avvio offline, sidebar italiana, tema scuro, editor a tre colonne con divisori persistenti e nove schede. Ricerca, filtri, creazione, duplicazione, importazione, archiviazione, ritratto, valori numerici e slider, testi e JSON. Copie di Arthur, Eleanor, 12 fatti e 15 oggetti.
- Bozze locali, revisioni, confronto di schede e record, domanda A/B, ripristino della scheda e copie esportate. Campi sperimentali tenuti separati.
- Chat integrata, Playground, streaming, cronologia, reset, diramazioni, salvataggio, esportazione e Inspector. Mock esplicito, anteprima locale Qwen3 8B e segnalazione dei troncamenti.
- Editor dei fatti e matrice modificabile, ambienti e copertura dei verbi, scene, timeline, azioni condizionali, percezioni logiche, interrogazione di agenti e orologio locale.
- Test Lab sequenziale con sei profili, scelta di versione e scenario, domande, seed, controlli, interruzione, trascrizioni e importazione di benchmark. Monitor con metriche disponibili.
- Client MeridianCore conforme ai percorsi implementati della bozza VIII-0C. Vedere CONTRACT.md per la copertura verificata.

## Parziale

- Routine, condizioni complesse, interazioni e alcune relazioni sono modificabili in JSON. La validazione controlla forma e riferimenti principali, senza riprodurre LoadData di Unreal. Il ritratto accetta PNG, JPEG e WebP fino a 1,5 MB. Età dei due personaggi e luogo di nascita di Arthur sono stati inizializzati dalla biografia. Il luogo di nascita di Eleanor non è confermato.
- Gli slider e gli attributi Studio sono metadati di progettazione. L'anteprima invia un sottoinsieme della scheda del gioco e gli ultimi tre scambi. Non attua le condizioni di rivelazione. I controlli segreti, pertinenza, ripetizioni e contraddizioni sono euristici. Una risposta correttamente formattata può essere falsa.
- Il simulatore locale non calcola la fisica. Gestisce più testimoni e interrogazioni individuali. Non orchestra dialoghi autonomi tra personaggi. Il contesto del Test Lab locale usa eventi iniziali, posizione e obiettivo dell'agente. Il Director esterno usa Stage, non tutti i flag locali.
- L'A/B confronta i dati di versione e i record disponibili. Non ripristina automaticamente il database completo né replica uno stato interno del Director. I benchmark importati conservano il record originale, senza normalizzazione esaustiva di ogni formato.
- Il modello reale è vincolato a Qwen3 8B. Nessuna sostituzione del modello del gioco. Non è presente uno scheduler di benchmark concorrenti.
- Le sessioni SQLite sono recuperabili localmente. Ripresa di un turno interrotto e ripristino di processi Director esterni non garantiti.

## Dipendenze ancora aperte

- Host VIII-0C operativo e dedicato, prove end-to-end con identici dati, memoria, classificazione, filtri e stato del mondo. La parità comportamentale rimane da dimostrare.
- Ciclo di vita completo delle sessioni Director, clonazione dello stato per i rami, clock condiviso e funzioni successive al contratto preliminare.
- Qualifica di produzione su archivi di grande dimensione e benchmark ripetuti. Il prototipo 0.1 resta distinto, senza migrazione automatica.
