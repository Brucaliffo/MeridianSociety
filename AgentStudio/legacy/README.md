# Prototipo 0.1

La prima versione usa studio.py e index.html nella radice di AgentStudio, sulla porta 8765. Una copia della pagina è conservata qui. Il suo test è test.cjs. isolated.py è il launcher sperimentale precedente, con llama.cpp sulla porta 18089. Il vecchio studio.py può collegarsi alla porta del gioco e avviare un modello GPU con --start. Non usarlo per la Phase IX o mentre sono in corso benchmark del gioco.

La nuova applicazione si avvia con Start-AgentStudio.bat. Le bozze del prototipo sono nel localStorage dell'origine 8765 e non sono trasferite automaticamente. La nuova app può riutilizzare il modello CPU dedicato già in ascolto su 18089.
