# Meridian Agent Studio · Phase IX

Strumento locale di authoring per The Meridian Society. Avvio su Windows con doppio clic su **Start-AgentStudio.bat**. L'indirizzo della Phase IX è http://127.0.0.1:8766/. Il vecchio prototipo sulla porta 8765 rimane separato e non condivide lo storico.

## Installazione e avvio

- Conservare AgentStudio accanto a Content e LocalAI. Usare Python 3.10 o successivo con il comando python nel PATH, SQLite della libreria standard e un browser Chromium recente.
- Nessun pacchetto da scaricare. Non occorrono Node o npm per l'applicazione. Node 24 è utilizzato per i test frontend.
- Da terminale in AgentStudio eseguire `python -B app.py --open`. Senza --open il server resta accessibile alla stessa porta. Lasciare aperto il terminale. Ctrl+C arresta il servizio e l'eventuale processo CPU che ha avviato personalmente. Non arresta istanze preesistenti. Se la porta è occupata da una precedente esecuzione usare la pagina già aperta.
- Il server non avvia automaticamente Unreal o llama.cpp. Il provider Mock funziona senza modello. Per prove reali scegliere llama.cpp e, solo se disconnesso, usare **Impostazioni → Avvia CPU** e poi **Verifica stato**. Il caricamento richiede il GGUF Qwen3 8B Q4_K_M originale e llama-server.exe. Quattro thread CPU, priorità sotto la normale, porta 18089, nessun layer del modello trasferito sulla GPU. La CPU e la RAM restano risorse condivise. Evitare carichi prolungati durante misurazioni del gioco.
- MeridianCore presuppone un host già avviato espressamente per Studio. Non selezionarlo per utilizzare una sessione di gioco altrui. Vedere [contratto](CONTRACT.md).

## Primo utilizzo

1. Personaggi apre le copie locali di Arthur ed Eleanor. Trascinare i divisori per adattare le tre colonne. I campi con etichetta Studio non sono inclusi nella scheda Unreal. Negli elenchi usare una riga per valore. I campi JSON si applicano all'uscita dal controllo se validi.
2. Il pulsante + crea un personaggio. Importa JSON accetta una scheda o Characters.json e assegna nuovi ID in caso di collisione. I fatti con lo stesso ID restano quelli del progetto. Per duplicati verificare manualmente i riferimenti interni. Archivia esclude la scheda da Characters.json. Riattivarla dal filtro Archiviati.
3. Le bozze vengono salvate in locale. **Applica** registra una versione se ci sono differenze. L'invio in chat applica anche la bozza. Versioni consente confronto, domanda A/B con seed uguale e ripristino della sola scheda. I fatti globali restano invariati. In Dati tecnici è disponibile il JSON integrale.
4. Scrivere in chat e premere Invio. Maiusc+Invio inserisce una riga. In anteprima Conversazione e Testimonianza cambiano il campionamento, entrambe includono i fatti conosciuti non segreti. Reazione genera testo breve. Con il Director usare Auto oppure una chiave situazione per Reazione. Inspector mostra i dati di ogni turno. Cronologia riapre una sessione. Reset memoria conserva la precedente e ne crea una vuota. Rigenera conserva l'originale e crea un ramo.
5. Conoscenze gestisce fatti e matrice. Segreto implica conoscenza. Testimone alimenta knows con un attributo Studio. Convinzioni, prove collegate e stati del detective sono annotazioni locali. Aggiornare anche le regole reveal quando si cambiano i segreti.
6. In Ambienti la matrice verifica la presenza di almeno una risposta per verbo, senza controllare ogni variante di stato. In Scene scegliere l'ambiente e impostare le presenze. Premere Simula per applicare la configurazione iniziale. Per la prova della lettera aprire il cassetto, prendere la lettera e mostrarla al destinatario. Riavvia azzera solo lo scenario in esecuzione.
7. Test Lab esegue domande a rotazione, con un massimo locale di 100 turni per lancio. Usare Mock per il collaudo. Un errore interrompe il lotto. Importare CSV metriche, JSON con requests o JSONL di eventi in UTF-8 fino a 8 MB. Monitor mostra tempi e record disponibili.

## Archivio ed esportazioni

SQLite in data/studio.sqlite. Le copie di partenza sono data/Characters.original.json e data/Objects.original.json. Per un backup completo chiudere il servizio e copiare data. Le bozze del prototipo 0.1 nel browser non sono migrate. Per evitare revisioni concorrenti usare una sola finestra di modifica. Aspettare “Salvato in locale” prima di chiudere. In caso di conflitto conservare le modifiche locali tramite esportazione della scheda e ricaricare.

Esporta nella barra superiore crea exports/<identificativo temporale>/ con Characters.json, Objects.json del primo ambiente e Studio.json. Quest'ultimo contiene le definizioni, le versioni e i metadati, escluse le sessioni e i test. Impostazioni permette il ripristino di Studio.json, preceduto da una copia del progetto corrente. Le esportazioni puntuali di scheda, sessione e test usano il download del browser. I dati contengono spoiler e prompt in chiaro. L'applicazione non scrive nei file di Unreal.

## Materiali

- [Architettura e responsabilità](ARCHITECTURE.md)
- [Contratto con MeridianCore](CONTRACT.md)
- [Rapporto di collaudo e schermate](TEST-REPORT.md)
- [Stato delle funzionalità](STATUS.md)
- [Documentazione del prototipo precedente](legacy/README.md)
