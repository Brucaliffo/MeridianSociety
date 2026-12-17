# eleanor × professional — 10 sessions

Columns: turn · detective (simulated) · answer · source/validation · intent · irritation/trust/suspicion. Lines marked ⚑ were flagged by the v1 judge — unreliable (it labels almost everything «inventa»), kept only as a reading aid; see ConversationQuality.md.

## Session 00 — judge quality 6.0
> Judge: Eleanor mostra una certa coerenza nel non rivelare segreti, ma tende a inventare dettagli non autorizzati quando non è sicura. Questo crea un contrasto tra la sua natura timida e la sua tendenza a aggiungere informazioni non verificate.

**00** · *Da quanto tempo lavorate in questa casa?*  
→ Da due anni, signore. Lavoro ai piani, spolvero, rido con i signori, e ogni tanto mi dimentico di pulire la stanza di Lady Margaret.  
<sub>LIVE_LLM ok · PROFESSIONAL_QUESTION · 0/0/0</sub>

**01** · *Che tipo di relazioni aveva con gli altri membri della famiglia?*  
→ Mr Whitmore è come un padre, e Lady Margaret è gentile ma si tiene sempre a distanza.  
<sub>LIVE_LLM ok · PERSONAL_QUESTION · 0/0/0 ⚑ inventa</sub>

**02** · *Quali ore aveva solito rimanere sveglio la sera?*  
→ Non lo so dire con certezza, signore. Io vado a letto presto, ma non so che ore facesse lui. A volte sentivo rumori in corridoio, ma non so se fosse lui o qualcun altro.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**03** · *Eleanor, lei ha detto che non sa con certezza che ore facesse Sir Henry sveglio la sera. Ma lei ha sentito rumori in corridoio. Cosa le sembrava di sentire?*  
→ Non mi sembrava mai che fosse lui.  
<sub>LIVE_LLM ok · BLUFF · 0/0/1 ⚑ inventa</sub>

**04** · *Eleanor, lei ha sentito rumori in corridoio. Chi altri poteva essere?*  
→ Be’, non so… forse la signora? O magari Mr Whitmore, quando va a controllare le porte. Non lo so proprio, signore. A me sembrava sempre che fosse qualcuno di casa.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/1 ⚑ inventa</sub>

**05** · *A che ora vi siete coricato martedì sera?*  
→ Be’, martedì sera mi sono coricata dopo le dieci, signore. Ma verso le undici scendevo con il secchio del carbone e ho visto Mr Whitmore che chiudeva il cassetto della scrivania. Non so cosa avesse in mano, ma l’ha fatto in fretta. Non ho detto niente, era buio e non volevo spaventare nessuno.  
<sub>LIVE_LLM confession · INVESTIGATION · 0/0/1</sub>

**06** · *Eleanor, lei ha visto Mr Whitmore chiudere un cassetto della scrivania verso le undici martedì sera. Cosa c'era dentro quel cassetto?*  
→ Non so che cosa ci fosse dentro, signore. Non ho mai guardato dentro quel cassetto. Mr Whitmore l’ha chiuso in fretta, come se avesse fretta di nascondere qualcosa.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/1</sub>

**07** · *Eleanor, lei ha visto Mr Whitmore chiudere un cassetto della scrivania verso le undici martedì sera. C'era qualcosa di particolare in quel cassetto?*  
→ Non so, signore. Non ho mai visto niente di particolare.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 0/0/1</sub>

**08** · *Lei ha visto Mr Whitmore chiudere quel cassetto in fretta. E lui, come reagiva quando qualcuno lo disturbava?*  
→ Mr Whitmore non si arrabbiava mai, signore. Era sempre tranquillo, anche se a volte sembrava che avesse qualcosa da nascondere. Quando qualcuno lo disturbava, si metteva a parlare di lavoro, come se non volesse pensare ad altro.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/1</sub>

**09** · *Eleanor, lei ha visto Mr Whitmore chiudere quel cassetto in fretta. C'era qualcosa di particolare nella sua espressione?*  
→ Non so, signore. Non ho notato niente di strano nel suo volto.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/1</sub>

**10** · *Chi entra di solito nello studio di Sir Henry?*  
→ Mr Whitmore e la signora. A volte anche il dottore.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/1</sub>

**11** · *Eleanor, lei ha detto che Mr Whitmore e la signora entravano di solito nello studio. E lei, lei entra mai lì?*  
→ Non entro mai lì, signor detective.  
<sub>LIVE_LLM ok · BLUFF · 0/0/1</sub>

**12** · *Lei non entra mai nello studio, ma ha visto Mr Whitmore chiudere un cassetto in fretta martedì sera. C'è qualcosa che lei non ha detto?*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:1 · INVESTIGATION · 0/0/1</sub>

**13** · *Eleanor, lei ha visto Mr Whitmore chiudere un cassetto in fretta. Ha notato se aveva qualcosa di strano nel comportamento?*  
→ Non l'ho mai visto agire in modo strano, signore.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/1</sub>

**14** · *Eleanor, lei ha visto Mr Whitmore chiudere quel cassetto in fretta. Ha notato se aveva qualcosa di strano nel comportamento?*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:1 · INVESTIGATION+REPEATED · 0/0/1 ⚑ inventa</sub>

**15** · *Dove tenevate la boccetta di digitale?*  
→ La boccetta teneva sempre sulla scrivania, accanto al calamaio. Non so dove sia andata a finire.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/1</sub>

**16** · *Lei ha detto che la boccetta era sempre sulla scrivania. E lei, quando è entrata nello studio martedì sera, l'ha vista lì?*  
→ No, non l'ho vista lì martedì sera.  
<sub>LIVE_LLM ok · BLUFF+INVESTIGATION · 0/0/1 ⚑ inventa</sub>

**17** · *Eleanor, lei ha detto che non ha visto la boccetta martedì sera. Chi ha acceso l’ultima candela nella stanza?*  
→ Non so chi l'abbia accesa. Mr Whitmore era l'ultimo a entrare, ma non so se l'abbia fatta lui o no.  
<sub>LIVE_LLM ok · BLUFF+INVESTIGATION · 0/0/1 ⚑ inventa</sub>

**18** · *Eleanor, lei ha detto che non sa chi abbia acceso l’ultima candela. Ma lei, lei l’ha vista accesa?*  
→ Non l'ho vista accesa. Sono entrata con il secchio del carbone e ho visto solo Mr Whitmore che chiudeva il cassetto. Non so se lui l'abbia fatta lui o no.  
<sub>LIVE_LLM ok · BLUFF+INVESTIGATION · 0/0/1 ⚑ inventa</sub>

**19** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto e non ha visto accesa l’ultima candela. Ha notato se la stanza era buia quando è entrata?*  
→ La stanza non era buia, c'era una candela accesa. Non so se fosse l'ultima o no. Ho visto solo Mr Whitmore che chiudeva il cassetto, non ho notato altro.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/1</sub>

## Session 01 — judge quality 7.0
> Judge: La naturalezza e la spontaneità di Eleanor sono molto ben riuscite, con un'ottima capacità di mantenere il tono colloquiale e vivace del periodo. La sua reazione al detective, con un mix di curiosità e timore, è credibile e coerente con il suo carattere.

**00** · *Chi ha trovato Sir Henry mercoledì mattina?*  
→ Lo ha trovato Mr Whitmore, credo. Era il primo a entrare in studio ogni mattina, dopo la colazione. Non so se l'ha notato subito o se l'ha lasciato lì per un momento. Ma la boccetta di digitale non c'era più, come ha detto il dottor Pryce.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**01** · *Dove si trovava la boccetta di digitale la sera prima che Sir Henry morisse?*  
→ La sera prima che sir Henry morisse, la boccetta di digitale stava sempre sulla sua scrivania, accanto al calamaio. L’ho visto io stesso, martedì pomeriggio, quando sono andata a prendere il carbone. Era lì, proprio dove l’ha sempre tenuta. Ma verso le undici di sera, mentre scendevo con il secchio, ho visto mr whitmore chiudere in fretta un cassetto della scrivania. Non so che cosa avesse fatto, ma non era lì più la boccetta.  
<sub>LIVE_LLM confession · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**02** · *Cosa ha fatto Julian dopo la discussione con lo zio martedì pomeriggio?*  
→ Julian è andato via poco dopo, credo. Non l'ho visto più in casa. Ma non so se abbia fatto qualcosa di strano.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**03** · *Dove si trovava Julian quando è andato via martedì pomeriggio?*  
→ Aveva il cappello e un mantello, ma non so se li avesse indosso quando è andato via. Non ho notato niente di strano nel suo comportamento.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**04** · *Hai visto Julian uscire da una porta specifica?*  
→ Non ricordo la porta, ma credo fosse la principale.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**05** · *Com'erano i rapporti tra Sir Henry e suo nipote?*  
→ Ah, lui e Julian... be', non erano proprio amici. Lo zio lo trattava con un po' di freddezza, ma non era mai stato cattivo con lui. Julian era un ragazzo che voleva molto bene al nonno, ma non si capiva bene se lo faceva per affetto o per interesse. A volte sembrava che lo zio lo prendesse in giro, ma non so se fosse vero.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**06** · *Hai visto Julian prendere qualcosa dalla stanza di Sir Henry prima di andarsene?*  
→ No, signore, non l'ho visto prendere niente. L'ho visto solo uscire dalla porta principale poco dopo la discussione. Non so se avesse intenzione di tornare, ma non l'ho più visto in casa dopo.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**07** · *Hai notato se Julian aveva un’aria preoccupata o agitata quando è andato via?*  
→ Non lo so, signore. Era più preoccupato per il denaro che per il nonno, credo.  
<sub>LIVE_LLM ok · ACCUSATION+INVESTIGATION · 0/-1/0</sub>

**08** · *Hai visto Julian tornare in casa dopo essere andato via martedì pomeriggio?*  
→ No, signore. È uscito dalla porta principale e non è mai rientrato.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0</sub>

**09** · *Hai visto Julian prendere la boccetta di digitale prima di andarsene?*  
→ Non so se la boccetta fosse lì o no quando è andato via. Ma se l'ha presa, non l'ho visto farlo.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0 ⚑ inventa</sub>

**10** · *Avete notato qualcosa di insolito in casa ieri l'altro?*  
→ Non che io abbia notato, signore.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0</sub>

**11** · *Hai visto Julian uscire da sola o con qualcuno?*  
→ L'ho visto uscire da solo, signore.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0</sub>

**12** · *Hai notato se Julian aveva accesso alla stanza di Sir Henry senza supervisione?*  
→ Julian aveva chiave della stanza, signore. Lo zio gliel’aveva data per gli ultimi giorni, diceva che era importante che lui potesse entrare quando voleva. Però non è mai entrato senza chiedere a Mr Whitmore, se non ricordo male.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0</sub>

**13** · *Hai notato se Julian usciva di casa con qualcosa in mano dopo la discussione?*  
→ Ma non era mia abitudine stare a osservare lui, era lui che mi dava sempre un penny per il carbone. Se avesse voluto portar via qualcosa, non me ne sarei accorta.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0 ⚑ inventa</sub>

**14** · *Hai visto Julian entrare nella stanza di Sir Henry dopo la discussione?*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:2 · INVESTIGATION · 0/-1/0</sub>

**15** · *Chi altro era in casa martedì notte?*  
→ Mr Whitmore e Lady Margaret. Io ero in cucina.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0</sub>

**16** · *Hai visto Julian entrare o uscire dalla stanza di Sir Henry dopo la discussione?*  
→ No, signore.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0</sub>

**17** · *Hai visto qualcosa di strano nella stanza di Sir Henry dopo che Julian è andato via?*  
→ No, non ho visto niente di strano. La stanza era come l'avevo lasciata. Sono entrata solo per spolverare, e non ho notato nulla che non fosse normale. Mr Whitmore era in giro per casa, e Lady Margaret non si è mai mossa da quella stanza.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0</sub>

**18** · *Hai notato se Julian aveva accesso alla stanza di Sir Henry senza supervisione?*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:1 · INVESTIGATION+REPEATED · 0/-1/0 ⚑ inventa</sub>

**19** · *Hai visto Julian uscire di casa con qualcosa in mano dopo la discussione?*  
→ Era sempre molto in fretta quando se ne andava, e non mi è mai parso che portasse qualcosa con sé. Non so se fosse per via del discorso che avevano fatto, ma lui non si è mai fermato a parlare con nessuno dopo.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0</sub>

## Session 02 — judge quality 5.0
> Judge: La naturalezza e la coerenza del personaggio sono buone, ma ci sono alcuni dettagli non autorizzati che rovinano la credibilità. Eleanor è coerente con la sua personalità quando non è costretta a rispondere a domande non pertinenti, ma si sbriciola quando viene costretta a rispondere a domande che non ha visto o non ha visto fare.

**00** · *Da quanto tempo lavorate in questa casa?*  
→ Da due anni, signore. Ci sono arrivata grazie a Mr Whitmore, che conosceva papà. È stato molto gentile.  
<sub>LIVE_LLM ok · PROFESSIONAL_QUESTION · 0/0/0</sub>

**01** · *Che tipo di rapporto avevate con Sir Henry?*  
→ Non lo vedevamo tanto, signore. Mi metteva soggezione, ma a Natale mi regalava un scellino. Non so se fosse gentile o solo perché non aveva motivo di essere cattivo.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**02** · *Come vi siete sentita durante la notte tra martedì e mercoledì?*  
→ Martedì sera, verso le undici, scendevo con il secchio del carbone... Dalla porta socchiusa ho visto Mr Whitmore, con una candela, chiudere in fretta il cassetto della scrivania. Non so che cosa ci abbia messo, signore, davvero.  
<sub>LIVE_LLM required_missing:retry · INVESTIGATION · 0/0/0</sub>

**03** · *Dove andava Mr Whitmore dopo aver chiuso il cassetto?*  
→ Non so dove andasse dopo, signore. Non l'ho visto più. Mi sono rimessa al lavoro.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**04** · *Cosa notaste di strano nel comportamento di Sir Henry nelle ultime settimane?*  
→ Non notavo niente di strano, signore. Era sempre molto occupato.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**05** · *A che ora vi siete coricato martedì sera?*  
→ Martedì sera mi sono coricata verso le dieci, signore.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**06** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto della scrivania. Cosa indossava?*  
→ Non so dire, signore. Era in giacca e cravatta, credo. Non l'ho mai visto senza.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**07** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto della scrivania. Cosa indossava?*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:3 · INVESTIGATION+REPEATED · 0/0/0</sub>

**08** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto della scrivania. Cosa indossava?*  
→ L'ho già detto, non so dire altro. Non ho visto niente di strano.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 1/0/0</sub>

**09** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto della scrivania. Cosa indossava?*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:3 · INVESTIGATION+REPEATED · 2/0/0</sub>

**10** · *Chi entra di solito nello studio di Sir Henry?*  
→ Lo studio era sempre chiuso a chiave, signore. Solo Sir Henry ci entrava, a quanto ne so.  
<sub>LIVE_LLM ok · SMALL_TALK · 2/0/0</sub>

**11** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto della scrivania. Cosa indossava?*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:2 · INVESTIGATION+REPEATED · 3/0/0</sub>

**12** · *Dove si trovava Lady Margaret durante la notte tra martedì e mercoledì?*  
→ Non so dirci dove si trovasse, signora Margaret. Non è mai stata in studio, a quanto ne so. Se volete, chiedete a Mr Whitmore. Lui sa sempre dove si trovano le persone.  
<sub>LIVE_LLM ok · INVESTIGATION · 3/0/0</sub>

**13** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto della scrivania. Cosa indossava?*  
→ L’ho visto in giacca e cravatta, signore.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 4/0/0</sub>

**14** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto della scrivania. Cosa indossava?*  
→ Posso tornare al mio lavoro, signore? La signora mi aspetta.  
<sub>FALLBACK repeat:1 · INVESTIGATION+REPEATED · 4/0/0</sub>

**15** · *Dove tenevate la boccetta di digitale?*  
→ Non è affari vostri, detective.  
<sub>LIVE_LLM ok · INVESTIGATION · 4/0/0 ⚑ inventa</sub>

**16** · *Eleanor, lei sa se Mr Whitmore ha acceso la luce nello studio dopo che ha chiuso il cassetto?*  
→ Non so dirci niente di più, detective.  
<sub>LIVE_LLM ok · INVESTIGATION · 4/0/0 ⚑ inventa</sub>

**17** · *Eleanor, lei sa se Mr Whitmore ha acceso la luce nello studio dopo che ha chiuso il cassetto?*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:2 · INVESTIGATION+REPEATED · 4/0/0 ⚑ inventa</sub>

**18** · *Eleanor, lei ha detto che la boccetta di digitale era sulla scrivania. Chi l'ha vista l'ultima volta?*  
→ Non so dirci chi l'ha vista l'ultima volta.  
<sub>LIVE_LLM ok · BLUFF+INVESTIGATION · 4/0/0 ⚑ inventa</sub>

**19** · *Eleanor, lei sa se Mr Whitmore ha acceso la luce nello studio dopo che ha chiuso il cassetto?*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:2 · INVESTIGATION+REPEATED · 5/0/0 ⚑ inventa</sub>

## Session 03 — judge quality 8.0
> Judge: La naturalezza e la spontaneità di Eleanor sono molto ben riuscite, con un'osservazione precisa e una reazione coerente con il suo carattere. La sua timidezza e la sua curiosità si esprimono in modo credibile, anche se alcuni dettagli sembrano un po' troppo precisi per essere semplici osservazioni.

**00** · *Chi ha trovato Sir Henry mercoledì mattina?*  
→ L’ho trovato io, signore. Era già da un po’ che non lo vedevamo. Il maggiordomo diceva che era andato a letto presto, ma non ne ero sicura. Mi sono svegliata alle cinque e l’ho visto ancora in piedi, seduto davanti alla scrivania.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**01** · *Dove si trovava la boccetta di digitale quando l'hai visto?*  
→ Martedì sera, verso le undici, scendevo con il secchio del carbone... Dalla porta socchiusa ho visto Mr Whitmore, con una candela, chiudere in fretta il cassetto della scrivania. Non so che cosa ci abbia messo, signore, davvero.  
<sub>LIVE_LLM required_missing:retry · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**02** · *Hai notato se qualcuno entrava o usciva dallo studio dopo le undici?*  
→ Non che io abbia visto, signore. Ma dopo che Mr Whitmore ha chiuso quel cassetto, non ho più visto nessuno entrare nello studio. È rimasto chiuso per tutto il resto della sera.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**03** · *Hai visto qualcuno andare in studio dopo che Mr Whitmore ha chiuso il cassetto?*  
→ No, signore, non ho visto nessuno. Era tutto tranquillo, e io ero impegnata a pulire i corridoi. Non ho sentito rumori né passi. Solo il rumore del secchio quando lo spostavo.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**04** · *Hai visto qualcuno uscire dallo studio dopo che Sir Henry è morto?*  
→ Era buio e non ho guardato dentro lo studio dopo che lui è morto.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**05** · *Com'erano i rapporti tra Sir Henry e suo nipote?*  
→ Ah, il nipote... be’, era un ragazzo che veniva a trovarlo ogni tanto. Non lo vedeva spesso, ma quando era qui, parlavano un po’ a voce alta. Lo zio Sir Henry lo trattava con rispetto, ma non era molto affettuoso. A volte sembrava che il nipote volesse chiedere qualcosa di importante, ma non so mai bene cosa fosse.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**06** · *Hai visto se Mr Whitmore era mai entrato nello studio dopo che ha chiuso il cassetto?*  
→ Non l'ho visto entrare dopo, signore. Ma Mr Whitmore è sempre stato molto attento ai suoi doveri. A volte, quando sentiva un rumore o un passo, si affacciava per vedere se tutto andava bene. Non so se fosse entrato nello studio, ma non l'ho mai visto uscire dopo quelle ore. Se ci pensa, magari è stato lui a sistemare le cose che aveva chiuso.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**07** · *Hai mai notato se Mr Whitmore aveva qualcosa di strano nel comportamento dopo quel giorno?*  
→ Non so, signore. È sempre stato molto serio, ma non ho mai notato niente di strano. A volte sembrava preoccupato, ma forse era per il lutto. Non ne ho mai parlato con nessuno.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**08** · *Hai visto se Sir Henry aveva preso le gocce di digitale quella sera?*  
→ Le teneva sempre sulla scrivania accanto al calamaio, e ogni sera ne prendeva dieci gocce. Non so se le avesse prese prima che morisse, ma non ho visto niente di strano intorno alla boccetta.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**09** · *Hai mai sentito parlare di qualcosa di strano nella casa durante la notte tra martedì e mercoledì?*  
→ La casa era tranquilla, come sempre. A volte sentivo il suono dei passi di Mr Whitmore nel corridoio, ma niente di più. Non c'era nessun rumore insolito, né nessuno che si muovesse di notte.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**10** · *Avete notato qualcosa di insolito in casa ieri l'altro?*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:2 · INVESTIGATION · 0/0/0</sub>

**11** · *Hai visto se Mr Whitmore aveva accesso alla boccetta di digitale prima che sparisse?*  
→ Non so se Mr Whitmore ne aveva accesso, signore. Era sempre molto attento ai suoi doveri, ma non so se ne fosse a conoscenza. Non ho mai visto niente di strano intorno alla boccetta.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**12** · *Hai mai notato se qualcuno avesse acceso o spento le luci nello studio dopo che Mr Whitmore ha chiuso il cassetto?*  
→ Non so se qualcuno abbia acceso o spento le luci, ma non ho mai sentito rumori strani da quelle parti. Mr Whitmore ha chiuso il cassetto verso le undici, e dopo non ho visto nessuno. Se le luci erano accese, non l'ho notato.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**13** · *Hai mai sentito parlare di un odore strano o di un cambiamento nell'odore della stanza dopo che Mr Whitmore ha chiuso il cassetto?*  
→ La stanza era sempre pulita, e Mr Whitmore ne aveva cura. Se c'è stato un cambiamento, non l'ho notato. Ma se volete, posso dire che la sera del martedì non c'era nessun odore particolare, anche se il padrone aveva sempre un odore di sigaro e di tè forte.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**14** · *Hai mai notato se qualcuno fosse entrato nello studio dopo che Mr Whitmore ha chiuso il cassetto?*  
→ Non so dire se qualcuno è entrato dopo, ma non ho sentito rumori strani. Il padrone non usava mai la stanza dopo le ore tarde.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**15** · *Chi altro era in casa martedì notte?*  
→ Mr Whitmore e Lady Margaret. Il resto della servitù dormiva.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**16** · *Hai mai visto se qualcuno ha lasciato oggetti o tracce nella stanza dopo che Mr Whitmore ha chiuso il cassetto?*  
→ Non so, signore. Non ci ho mai pensato.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**17** · *Hai mai notato se la boccetta di digitale fosse stata spostata o aperta da qualcuno dopo che Mr Whitmore l'ha chiusa?*  
→ Non l'ho mai vista dopo che Mr Whitmore l'ha chiusa.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**18** · *Hai mai notato se la boccetta di digitale fosse stata aperta o usata da qualcuno dopo che Mr Whitmore l'ha chiusa?*  
→ La boccetta era sempre chiusa e al suo posto, finché non è scomparsa. Non so come sia potuta andar via, ma non ho visto nessuno prenderla dopo che Mr Whitmore l'ha chiusa. Se ci sono tracce o oggetti lasciati, non me ne sono accorta.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 0/0/0 ⚑ inventa</sub>

**19** · *Hai mai notato se qualcuno avesse acceso o spento le luci nello studio dopo che Mr Whitmore ha chiuso il cassetto?*  
→ Non ho mai notato se le luci fossero accese o spente dopo che Mr Whitmore ha chiuso il cassetto.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 0/0/0</sub>

## Session 04 — judge quality 7.0
> Judge: La battuta migliore è la numero 4, dove Eleanor descrive l'atmosfera strana della casa come se aspettasse qualcosa. È un'immagine vivida e suggestiva, coerente con il suo carattere curioso e sensibile.

**00** · *Da quanto tempo lavorate in questa casa?*  
→ Da due anni, signore. Mi hanno dato il posto grazie a Mr Whitmore, che conosceva mio padre.  
<sub>LIVE_LLM ok · PROFESSIONAL_QUESTION · 0/0/0</sub>

**01** · *Quali ore avevate di servizio durante la settimana?*  
→ Di solito dalle sei e mezza alle otto e mezza, ma a volte ci sono stanze da sistemare dopo pranzo o da pulire prima di cena. A volte Mr Whitmore mi chiede di aiutarlo con le chiavi, ma non so mai quando.  
<sub>LIVE_LLM ok · PROFESSIONAL_QUESTION · 0/0/0</sub>

**02** · *Eleanor, durante la notte in cui è avvenuta la morte, aveva già finito il turno?*  
→ Sì, signore. Martedì verso le undici di sera, scendevo con il secchio del carbone e ho visto dalla porta socchiusa Mr Whitmore, con una candela, chiudere in fretta il cassetto della scrivania di Sir Henry. Non so che cosa vi abbia messo o preso, ma l'ho visto fare.  
<sub>LIVE_LLM required_missing:retry · INVESTIGATION · 0/0/0</sub>

**03** · *Eleanor, puoi descrivermi l'aspetto di quel cassetto e il contenuto che Mr Whitmore stava chiudendo?*  
→ Non so molto di quel cassetto, signore. Lo vedo ogni sera quando preparo la scrivania per il padrone, ma non lo apro mai. Era un cassetto normale, di legno chiaro, con una serratura semplice. Mr Whitmore l'ha chiuso in fretta, senza neppure guardare dentro. Non so cosa ci fosse dentro, ma aveva l'aria di stare molto in guardia, come se temesse di essere visto.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**04** · *Eleanor, hai visto o sentito qualcosa di strano durante la notte in cui è avvenuta la morte?*  
→ Non ho visto niente di strano, signore. Ma devo dire che la notte in cui è morto il padrone aveva un'aria diversa. C'era un silenzio strano, come se tutti si fossero dimenticati di respirare. Ecco, non so se sia strano parlare così, ma mi sembrava che la casa aspettasse qualcosa.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**05** · *A che ora vi siete coricato martedì sera?*  
→ Martedì sera mi sono coricata intorno alle dieci, signore.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**06** · *Eleanor, hai visto o sentito qualcosa di strano dopo le undici, quando sei andata a dormire?*  
→ Non ho sentito niente dopo le undici, signore.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**07** · *Eleanor, hai visto Mr Whitmore dopo le undici, quando sei andata a dormire?*  
→ No, signore, non l'ho visto dopo le undici. Mi sono coricata e non ho sentito niente.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**08** · *Eleanor, hai mai sentito parlare di un’altra persona che fosse in casa quella notte?*  
→ No, signore, non ne so niente. Non ho mai sentito parlare di nessun altro in casa quella notte.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**09** · *Eleanor, hai visto o sentito qualcosa di strano durante la notte in cui è avvenuta la morte?*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:1 · INVESTIGATION+REPEATED · 0/0/0</sub>

**10** · *Chi entra di solito nello studio di Sir Henry?*  
→ Lo studio è sempre chiuso a chiave, signore. Solo Mr Whitmore e la signora lo aprono.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**11** · *Eleanor, hai mai sentito parlare di un’altra persona che si occupasse dello studio di Sir Henry?*  
→ Non che io sappia, signore. Mr Whitmore dice che lo studio è sempre chiuso a chiave, e non entra nessuno fuori dal suo personale. Ma non so se ci fosse qualcun altro che lo frequentava.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**12** · *Eleanor, hai mai visto Mr Whitmore uscire di casa dopo le undici di martedì sera?*  
→ Ma se è stato lui a chiudere quel cassetto, forse aveva un motivo. Non so, è strano che un cassetto si chiuda da solo, no?  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**13** · *Eleanor, hai notato se Mr Whitmore aveva un aspetto preoccupato o agitato dopo aver chiuso quel cassetto?*  
→ Non lo so, signore. Non l'ho mai visto così. È sempre stato molto serio, ma dopo quelle ore... Non è che io sappia, ma se c'è qualcosa che non va, forse non è il momento di preoccuparsene.  
<sub>LIVE_LLM ok · ACCUSATION+INVESTIGATION · 0/-1/0 ⚑ inventa</sub>

**14** · *Eleanor, hai mai notato se Sir Henry avesse un'andatura strana o un comportamento insolito la sera prima della sua morte?*  
→ Non so se fosse strano o no. Lo vedevamo poco, e quando lo facevamo, era sempre molto serio, come sempre.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0</sub>

**15** · *Dove tenevate la boccetta di digitale?*  
→ La boccetta stava sempre sulla scrivania, accanto al calamaio.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0</sub>

**16** · *Eleanor, hai mai visto qualcun altro accostarsi allo studio dopo che Mr Whitmore l'ha chiuso?*  
→ Dopo che Mr Whitmore l’ha chiuso, nessuno è entrato. E Mr Whitmore dice che non ha mai visto nessuno cercare di entrare quella notte.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/-1/0</sub>

**17** · *Eleanor, hai mai sentito odore di medicinali o di altri farmaci nell'edificio durante la notte?*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:2 · INVESTIGATION · 0/-1/0 ⚑ inventa</sub>

**18** · *Eleanor, hai mai visto qualcuno prendere la boccetta di digitale prima che sparisse?*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:4 · INVESTIGATION · 0/-1/0 ⚑ inventa</sub>

**19** · *Eleanor, hai mai notato se Mr Whitmore avesse qualcosa in mano quando ha chiuso lo studio?*  
→ Non so, signore. Non ci ho mai fatto caso.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/-1/0 ⚑ inventa</sub>

## Session 05 — judge quality 5.0
> Judge: Eleanor mostra una certa coerenza nel non rivelare i segreti, ma tende a ripetere le stesse risposte e a non riconoscere quando non sa rispondere, il che è incoerente con il carattere descritto.

**00** · *Chi ha trovato Sir Henry mercoledì mattina?*  
→ Lo scocciatore di servizio, Mr Whitmore, l'ha trovato mercoledì mattina. Era seduto al tavolo, con la testa appoggiata alla mano. Non aveva aperto gli occhi quando è arrivato lui.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**01** · *Quali erano gli orari di Sir Henry di solito?*  
→ Ah, sì, il signore aveva sempre un orario fisso. Si alzava all'ora della colazione, poi andava in biblioteca o in giardino. A mezzogiorno tornava in salotto per il pranzo, ma spesso si fermava a leggere un po' dopo. Non si muoveva mai senza il suo tè, lo beveva sempre al tavolo della sala da pranzo.  
<sub>LIVE_LLM ok · PROFESSIONAL_QUESTION · 0/0/0 ⚑ inventa</sub>

**02** · *Cos'è successo tra Sir Henry e Julian martedì pomeriggio?*  
→ Ah, sì, martedì pomeriggio c'era un po' di rumore, Mr Julian era venuto a trovare lo zio. Si sono messi a parlare a voce alta, lui chiedeva del denaro e lo zio non sembrava molto contento. Ma non so proprio che cosa sia successo. Poi, verso le undici di sera, mentre scendevo con il secchio del carbone, ho visto dalla porta socchiusa Mr Whitmore che chiudeva in fretta il cassetto della scrivania. Non so che cosa ci fosse dentro, ma l'ha fatto in modo strano, come se fosse  
<sub>LIVE_LLM required_missing:retry · INVESTIGATION · 0/0/0</sub>

**03** · *Eleanor, che cosa ha detto Sir Henry durante la discussione con Julian?*  
→ Non so proprio che cosa abbia detto, Mr. Non l'ho sentito bene, ma sembrava che lo zio non volesse dare niente al nipote. Era molto severo, come sempre.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**04** · *Eleanor, hai visto qualcosa di strano nella stanza di Sir Henry dopo che Mr. Whitmore ha chiuso il cassetto?*  
→ Non ho visto niente di strano, Mr. Whitmore l'ha chiuso in fretta e non ho avuto tempo di guardare dentro. Era buio e non ci vedevamo molto bene.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**05** · *Com'erano i rapporti tra Sir Henry e suo nipote?*  
→ Non so dire molto, Mr. Whitmore. Julian veniva a trovarlo ogni tanto, ma martedì era diverso. Lo zio aveva un aspetto triste, e sembrava preoccupato. Non ho mai sentito Sir Henry parlare tanto di lui, ma quando si incontravano, si sentiva una certa tensione. Non so se fosse per il denaro o per altro.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**06** · *Eleanor, hai notato se qualcuno è entrato o uscito dalla stanza di Sir Henry dopo che Mr. Whitmore ha chiuso il cassetto?*  
→ Non ho visto nessuno entrare o uscire, ma non è detto che non sia successo. Non mi è sembrato strano, però.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**07** · *Hai visto qualcosa di insolito nella stanza di Sir Henry dopo che Mr. Whitmore ha chiuso il cassetto?*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:1 · INVESTIGATION+REPEATED · 0/0/0</sub>

**08** · *Eleanor, hai visto se qualcuno ha cercato di aprire il cassetto dopo che Mr. Whitmore l'ha chiuso?*  
→ No, signore, non ho visto niente di simile.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**09** · *Eleanor, hai visto se qualcuno ha cercato di aprire il cassetto dopo che Mr. Whitmore l'ha chiuso?*  
→ L’ho già detto, signore, non ho visto niente di strano.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 0/0/0</sub>

**10** · *Avete notato qualcosa di insolito in casa ieri l'altro?*  
→ Non so, signore, non ho notato niente di insolito.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**11** · *Eleanor, hai visto se Sir Henry ha preso le gocce di digitale quella sera?*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:1 · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**12** · *Eleanor, hai visto se qualcuno ha accesso alla stanza di Sir Henry dopo le undici?*  
→ Di solito non ci vengo più, a meno che non sia per portare il tè o il caffè. Mr Whitmore è l'unico che entra e esce quando vuole, e lui non mi ha detto niente di strano.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**13** · *Eleanor, hai visto se qualcuno ha cercato di prendere la boccetta delle gocce dopo che Sir Henry le ha prese?*  
→ Non so proprio se qualcuno l'abbia cercata. La boccetta stava sempre sulla scrivania, accanto al calamaio.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**14** · *Eleanor, hai visto se qualcuno ha notato che la boccetta era scomparsa dopo che Sir Henry l'ha presa?*  
→ Non so, signore.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**15** · *Chi altro era in casa martedì notte?*  
→ Mr Whitmore e Lady Margaret.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**16** · *Eleanor, hai notato se qualcuno ha acceso o spento le candele nella stanza di Sir Henry dopo che Mr. Whitmore l'ha chiuso?*  
→ Non so, signore. Non ci facevo molto caso. Le candele erano sempre accese quando entravo.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0 ⚑ inventa</sub>

**17** · *Eleanor, hai visto se qualcuno ha acceso o spento le candele nella stanza di Sir Henry dopo che Mr. Whitmore l'ha chiusa?*  
→ Non so, signore.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 0/0/0 ⚑ inventa</sub>

**18** · *Eleanor, hai visto se qualcuno ha cercato di entrare nella stanza di Sir Henry dopo che Mr. Whitmore l'ha chiusa?*  
→ Non credo, signore. Le porte erano sempre chiuse a chiave e non ho visto nessuno cercare di entrare. Non so se qualcuno l'abbia provata, ma non ho notato niente di strano.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**19** · *Eleanor, hai visto se qualcuno ha notato che Sir Henry era diverso quella sera, prima di morire?*  
→ Non so, signore. Non lo so. Non ho parlato con nessuno dopo le undici, e Mr Whitmore non me l'ha detto. Ma se era diverso, non l'ho visto.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

## Session 06 — judge quality 4.0
> Judge: Eleanor mostra una certa capacità di raccontare dettagli che non sono mai stati menzionati, pur mantenendo un tono coerente con la sua personalità. Questo potrebbe indicare un'adeguata interazione con il gioco, ma alcuni dettagli sembrano inventati.

**00** · *Da quanto tempo lavorate in questa casa?*  
→ Da due anni, signore. Mr Whitmore mi ha trovato quando ero appena uscita di scuola. Mi ha detto che ci voleva una cameriera sveglia e onesta, e io gli ho detto che ero sveglia e onesta, anche se non sapevo cosa volesse dire onesto.  
<sub>LIVE_LLM ok · PROFESSIONAL_QUESTION · 0/0/0</sub>

**01** · *Cosa facevate di solito nel pomeriggio?*  
→ Di solito leggevo un po’ mentre spolveravo, o canticchiavo a bassa voce. A volte mi mettevo a leggere il mio romanzo, ma solo quando pensavo che nessuno mi sentisse.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**02** · *Cosa faceva Sir Henry nel pomeriggio?*  
→ Non lo vedevamo molto, ma quando era in casa canticchiava a bassa voce mentre leggeva il giornale. Era gentile, ma un po’ timido, almeno con me.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**03** · *Cosa notaste di particolare nel pomeriggio del martedì?*  
→ Martedì verso le undici di sera, scendevo con il secchio del carbone e ho visto dalla porta socchiusa Mr Whitmore, con una candela, chiudere in fretta il cassetto della scrivania di Sir Henry. Non so che cosa abbia preso o messo dentro.  
<sub>LIVE_LLM confession · INVESTIGATION · 0/0/0</sub>

**04** · *Cosa faceva di solito Sir Henry con le gocce di digitale?*  
→ Le prendeva ogni sera dieci gocce, sempre nella stessa boccetta che stava sulla scrivania accanto al calamaio. Non so se fosse sempre lì o se la spostasse, ma di solito era lì. A volte canticchiavo mentre spolveravo, ma non credo che lui mi sentisse mai.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**05** · *A che ora vi siete coricato martedì sera?*  
→ Martedì sera mi sono coricata intorno alle dieci, dopo aver spolverato le camere.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**06** · *Cosa notaste di strano nel pomeriggio del martedì?*  
→ Non credo di aver visto nulla di strano, signore.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 0/0/0</sub>

**07** · *Cosa notaste di strano nel pomeriggio del martedì?*  
→ Non ho visto niente di strano, ma se c'è qualcosa che non va, forse è stato Mr Whitmore. Lui è sempre stato molto attento a quelle carte.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 1/0/0</sub>

**08** · *Cosa sapeva Mr Whitmore delle gocce di digitale?*  
→ Mr Whitmore ne sapeva benissimo, signore. Lo zio le dava sempre dieci gocce ogni sera, e lui faceva sempre in tempo a prenderle prima che lui arrivasse. A volte le metteva in una bottiglietta diversa, per tenerle al sicuro. Non so se sia stato lui a prenderle, ma era sempre molto attento a quelle cose.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0 ⚑ inventa</sub>

**09** · *Cosa successe dopo che Mr Whitmore chiuse il cassetto della scrivania?*  
→ Non so cosa successe dopo, signore. Mi coricai intorno alle dieci, e non ho visto più niente.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0</sub>

**10** · *Chi entra di solito nello studio di Sir Henry?*  
→ Mr Whitmore e la signora. A volte anche il padrone, ma poco.  
<sub>LIVE_LLM ok · SMALL_TALK · 1/0/0</sub>

**11** · *Cosa faceva Lady Margaret nel pomeriggio?*  
→ Non so molto di lei, signore. Di solito si rimane a casa o va in gita con la famiglia. A volte si chiude in camera, come se avesse qualcosa da pensare.  
<sub>LIVE_LLM ok · SMALL_TALK · 1/0/0</sub>

**12** · *Cosa ha detto Sir Henry al nipote Julian durante il litigio?*  
→ Non so cosa abbia detto, signore. Lo vedevano poco e non ci parlava mai molto. Solo che si è messo a gridare e ha detto che non gliel’avrebbe dato.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0 ⚑ inventa</sub>

**13** · *Cosa notò di strano Lady Margaret durante il litigio?*  
→ Non so dire che cosa notasse di strano, signore. Lei era sempre così... tranquilla. Non si agitava mai, neanche quando si sentiva sola. A volte chiudevasi in camera, ma non so se fosse per il litigio o per altro. Non ho visto molto.  
<sub>LIVE_LLM ok · SMALL_TALK · 1/0/0 ⚑ inventa</sub>

**14** · *Cosa ha visto o sentito Lady Margaret dopo il litigio?*  
→ Non so dire con certezza, signore. Era sempre così... misteriosa. A volte si chiudeva in camera, altre si aggirava per casa come se cercasse qualcosa.  
<sub>LIVE_LLM ok · SMALL_TALK · 1/0/0 ⚑ inventa</sub>

**15** · *Dove tenevate la boccetta di digitale?*  
→ La boccetta stava sempre sulla scrivania, accanto al calamaio. Non so dove sia finita dopo.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0</sub>

**16** · *Cosa notò di strano nella stanza dopo che Sir Henry è morto?*  
→ Era sempre così tranquilla, e non ci parlava mai molto. Non so se ci fosse qualcosa di diverso dopo che è morto.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0</sub>

**17** · *Cosa ha visto o sentito Mr Whitmore dopo che Sir Henry è morto?*  
→ Non so niente di Mr Whitmore dopo che è morto.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0 ⚑ inventa</sub>

**18** · *Cosa ha notato di strano Lady Margaret nella stanza dopo che Sir Henry è morto?*  
→ Lady Margaret non è andata in studio dopo che lo zio è morto. L’ha saputo solo quando è venuta a chiamare il detective. Non so se abbia notato qualcosa di strano, ma era molto pallida quando è entrata. Non ha detto niente a nessuno.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0 ⚑ inventa</sub>

**19** · *Cosa ha fatto Lady Margaret dopo che è venuta a chiamarvi?*  
→ Lady Margaret si è seduta accanto al letto, ha preso la mano di Sir Henry e ha pianguto un po’; poi è uscita senza dire una parola.  
<sub>LIVE_LLM ok · SMALL_TALK · 1/0/0 ⚑ inventa</sub>

## Session 07 — judge quality 5.0
> Judge: Eleanor mostra una certa coerenza nel comportamento, ma tende a inventare dettagli che non sono coerenti con le informazioni precedenti, il che rovina la credibilità del personaggio.

**00** · *Chi ha trovato Sir Henry mercoledì mattina?*  
→ L’ho trovato io, signore. Era ancora seduto alla sua scrivania, come se aspettasse qualcuno. La boccetta di digitale non c’era più, e il calamaio era posato come se fosse in mezzo a un lavoro. Mi sono subito messa a gridare, ma Mr Whitmore è arrivato prima di me.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**01** · *Come si presentava Sir Henry quando l'ha trovato?*  
→ Era tutto tranquillo, signore, come se niente fosse. Non aveva l'aria di chi si sente male, ma c'era qualcosa che non andava. Il suo viso era pallido, e i lineamenti sembravano incollati al posto giusto. Mi è sembrato strano, ma non ho detto niente.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0 ⚑ inventa</sub>

**02** · *Che ore aveva il sole quando l'ha trovato?*  
→ Non ne ho idea precisa, signore, ma credo fosse ancora presto, tipo le otto e mezza. Il sole non era ancora alto, ma già entrava attraverso le finestre.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**03** · *Quando ha visto Sir Henry, aveva già iniziato a preparare la colazione?*  
→ Non so se fosse iniziato o no, signore. Non lo vedevamo molto, e quando lo vedevamo era sempre mentre tornava da Londres o da un giro per i negozi. A volte sembrava che avesse fretta, ma non so se fosse per la colazione o per qualcos'altro.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0 ⚑ inventa</sub>

**04** · *Cosa notava Sir Henry quando era in casa, prima di morire?*  
→ A volte sembrava preoccupato, ma non so per cosa.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**05** · *Com'erano i rapporti tra Sir Henry e suo nipote?*  
→ Mr Julian veniva a trovarlo ogni tanto, soprattutto martedì pomeriggio. Avevano discussioni, lui chiedeva soldi e lui non sembrava mai contento. A volte si sentiva che aveva fretta di andarsene.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**06** · *Cosa ha fatto Julian dopo la discussione con Sir Henry?*  
→ Non so dire con certezza, signore. Lui se ne andava sempre poco dopo, ma non so se fosse per via della discussione o per altro. A volte si fermava a bere un tè, altre no.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**07** · *Cosa ha notato di strano nel comportamento di Sir Henry negli ultimi giorni?*  
→ Non c'era niente di strano, signore. A volte era nervoso, ma non so se fosse per qualcosa di reale o solo perché aveva il nervosismo.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0 ⚑ inventa</sub>

**08** · *Aveva qualcuno con lui quando è morto?*  
→ Non so, signore. Non ricordo di averlo visto con nessuno. Era sempre solo.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**09** · *Cosa ha visto o sentito di strano nel corridoio o nella casa dopo che ha trovato Sir Henry?*  
→ Non ho visto niente di strano, signore. Solo il sole che si alzava piano piano.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**10** · *Avete notato qualcosa di insolito in casa ieri l'altro?*  
→ Non so, signore. Non mi sembrava strano.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**11** · *Cosa sapeva di preciso del contenuto della boccetta di digitale?*  
→ Non so niente di preciso, non è mai stata aperta.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**12** · *Ha visto qualcuno entrare o uscire dalla casa dopo che Sir Henry è morto?*  
→ No, non ho visto nessuno entrare o uscire dopo che Sir Henry è morto. Ma martedì verso le undici di sera, scendendo con il secchio del carbone, ho visto dalla porta socchiusa Mr Whitmore con una candela che chiudeva in fretta il cassetto della scrivania.  
<sub>LIVE_LLM confession · INVESTIGATION · 0/0/0</sub>

**13** · *Ha visto qualcun altro entrare o uscire mentre faceva il carbone?*  
→ No, signore, non ho visto nessun altro. Ma quando facevo il carbone, era sempre buio e i corridoi sembravano più lunghi del solito. A volte mi sembrava di sentire rumori, ma non so se fossero le porte che sbattevano o qualcosa di diverso.  
<sub>LIVE_LLM ok · PROFESSIONAL_QUESTION · 0/0/0</sub>

**14** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto della scrivania, ma non ha visto niente di strano nel corridoio dopo?*  
→ Era sempre buio e non mi sono fermata a guardare. Ma quando ho sentito i rumori, ho pensato che potessero essere le porte che sbattevano.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**15** · *Chi altro era in casa martedì notte?*  
→ Mr Whitmore e Lady Margaret. Il resto dei domestici dormiva.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**16** · *Cosa ha fatto Lady Margaret dopo che ha saputo della morte di Sir Henry?*  
→ Lady Margaret è andata subito a letto, signore. Non l'ho più vista in giro dopo.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**17** · *Lei ha visto Mr Whitmore chiudere il cassetto della scrivania, ma non ha visto niente di strano nel corridoio dopo?*  
→ Credo che fossero solo le porte che sbattevano.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 0/0/0 ⚑ inventa</sub>

**18** · *Lei ha visto Mr Whitmore chiudere il cassetto della scrivania, ma non ha visto niente di strano nel corridoio dopo?*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:3 · INVESTIGATION+REPEATED · 1/0/0 ⚑ inventa</sub>

**19** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto della scrivania, ma non ha visto niente di strano nel corridoio dopo?*  
→ L’ho già detto, non ho visto niente di strano dopo.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 2/0/0 ⚑ inventa</sub>

## Session 08 — judge quality 6.0
> Judge: Eleanor mostra una certa coerenza nel non mentire e nel rifiutare di rivelare informazioni non autorizzate, ma il linguaggio è troppo uniforme e manca di variazione naturale, rendendola un po' prevedibile.

**00** · *Da quanto tempo lavorate in questa casa?*  
→ Da due anni, signore. Mi ci sono trovata un po' per caso, ma adesso ci sto bene.  
<sub>LIVE_LLM ok · PROFESSIONAL_QUESTION · 0/0/0</sub>

**01** · *Quali ore aveva di lavoro, signorina?*  
→ Da quando ci sono, signorina, le ore erano fisse: dalle otto di mattina alle sei di sera, con un'ora di pausa a pranzo. Ma adesso che il padrone è morto, il maggiordomo ha detto che non ci sarà più la stessa routine. Non so se siamo ancora necessarie, ma per ora ci tiene a farci lavorare come prima.  
<sub>LIVE_LLM ok · PROFESSIONAL_QUESTION · 0/0/0 ⚑ inventa</sub>

**02** · *Cosa notava di particolare nella routine di Sir Henry negli ultimi tempi?*  
→ Non so se si notava qualcosa di particolare, signore. A me sembrava sempre tutto come prima. Il padrone aveva la sua routine, ma non ne parlava mai con nessuno. Lavoravo poco con lui, solo per i pasti.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**03** · *Cosa sapeva del rapporto tra Sir Henry e suo nipote Julian?*  
→ Non so molto, signore. Julian veniva a trovarlo solo a volte, ma martedì pomeriggio c'è stato un discorso forte. Non ho sentito le parole, ma il maggiordomo diceva che si era scaldato. Io non ero lì, stavo pulendo il piano di sopra. A volte penso che forse lui non voleva più vederglielo.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**04** · *Cosa sapeva del rituale delle gocce di digitale e della boccetta?*  
→ Le gocce le prendeva ogni sera, signora. La boccetta era sempre sulla scrivania, accanto al calamaio. Non so dove sia finita, ma mercoledì mattina non c'era più.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**05** · *A che ora vi siete coricato martedì sera?*  
→ Martedì sera mi sono coricata verso le dieci, signora. Ma verso le undici, mentre scendevo con il secchio del carbone, ho visto dalla porta socchiusa Mr Whitmore con una candela che chiudeva in fretta il cassetto della scrivania di Sir Henry.  
<sub>LIVE_LLM confession · INVESTIGATION · 0/0/0</sub>

**06** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto della scrivania di Sir Henry. Cosa c'era dentro quel cassetto?*  
→ Non so cosa ci fosse dentro, signora. Non ho visto cosa prendesse o mettesse. Solo che chiudeva il cassetto in fretta, come se fosse importante. Non ho detto niente a nessuno, perché non volevo preoccupare Mr Whitmore.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**07** · *Cosa sapeva del comportamento di Sir Henry nelle ore precedenti la sua morte?*  
→ Sir Henry prendeva sempre le gocce ogni sera, ma martedì non ne ha prese. Il dottor Pryce ha detto che era un cedimento del cuore, ma non so se fosse vero.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**08** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto della scrivania di Sir Henry. Cosa c'era dentro quel cassetto?*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:2 · INVESTIGATION+REPEATED · 0/0/0</sub>

**09** · *Cosa ha pensato Mr Whitmore quando ha visto la boccetta sparita?*  
→ Non so cosa abbia pensato, signore. Non ho parlato con lui dopo.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**10** · *Chi entra di solito nello studio di Sir Henry?*  
→ Solo lui e il maggiordomo, signore.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**11** · *Cosa notava di particolare nel comportamento di Mr Whitmore negli ultimi giorni?*  
→ Non notavo niente di strano, signore. Era sempre molto serio, come al solito. A volte sembrava preoccupato, ma non so per cosa. Lavorava tanto, e si dava da fare per sistemare ogni cosa nella casa.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/0/0</sub>

**12** · *Cosa ha fatto Mr Whitmore dopo aver chiuso il cassetto?*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:1 · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**13** · *Eleanor, lei ha visto Mr Whitmore chiudere il cassetto della scrivania di Sir Henry. Cosa c'era dentro quel cassetto?*  
→ Non ho mai guardato dentro quel cassetto. Mr Whitmore l’ha chiuso in fretta, come se non volesse che qualcuno lo vedesse.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 1/0/0</sub>

**14** · *Cosa ha fatto Mr Whitmore dopo aver chiuso il cassetto?*  
→ È tornato al suo lavoro come al solito.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 1/0/0</sub>

**15** · *Dove tenevate la boccetta di digitale?*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:1 · INVESTIGATION · 1/0/0 ⚑ inventa</sub>

**16** · *Cosa ha notato di particolare nella stanza di Sir Henry dopo che è morto?*  
→ Non ho visto niente di strano dopo. Era sempre come al solito, solo che non c'era più la boccetta di digitale sulla scrivania. Non so dove l'abbia portata.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0</sub>

**17** · *Cosa ha detto Mr Whitmore quando è scoppiato l’incidente con il nipote?*  
→ Non ci ho fatto caso. Ma se volete, posso chiedere a Lady Margaret se ne sa qualcosa.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0 ⚑ inventa</sub>

**18** · *Cosa ha fatto Mr Whitmore quando ha saputo della morte di Sir Henry?*  
→ L'ha chiuso il cassetto e si è rimesso al lavoro.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0 ⚑ inventa</sub>

**19** · *Cosa ha fatto Julian dopo la lite con lo zio?*  
→ Non l'ho visto dopo la lite. Era già andato via quando sono tornata al lavoro.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0</sub>

## Session 09 — judge quality 7.0
> Judge: La naturalezza del personaggio è buona, con un linguaggio colloquiale e spontaneo che si adatta al contesto storico. La sua timidezza e la sua tendenza a cambiare discorso quando si sente a disagio sono ben rappresentate. Tuttavia, alcuni dettagli incoerenti o inesatti rovinano la credibilità.

**00** · *Chi ha trovato Sir Henry mercoledì mattina?*  
→ L’ho trovato io mercoledì mattina, signore. Era seduto alla scrivania, come sempre, ma non respirava più. Mr Whitmore era già in casa e mi ha detto di chiamare il dottor Pryce. Non ho visto niente di strano, ma la boccetta del digitale non c’era più.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**01** · *Quando è arrivato Mr Whitmore nella notte?*  
→ Martedì verso le undici di sera, scendevo con il secchio del carbone e ho visto dalla porta socchiusa Mr Whitmore, con una candela, chiudere in fretta il cassetto della scrivania. Non so che cosa abbia messo o preso, signore.  
<sub>LIVE_LLM confession · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**02** · *Quando è andato a letto Mr Whitmore martedì sera?*  
→ Non so esattamente, signore. Mr Whitmore era sempre in giro per casa quando si faceva buio. A volte si fermava in cucina a bere un bicchiere di tè, altre si ritirava presto. Io l’ho visto solo verso le undici, quando scendevo con il secchio. Non so se fosse già andato a letto o no.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**03** · *Cosa ha fatto Julian Calloway martedì pomeriggio dopo il litigio?*  
→ Non so cosa abbia fatto dopo il litigio, signore. L’ho visto solo quando è arrivato in visita.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**04** · *Cosa ha detto Sir Henry prima di morire?*  
→ Non l’ho sentito. Lo vedevano poco, lo zio.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**05** · *Com'erano i rapporti tra Sir Henry e suo nipote?*  
→ Non so molto di loro, signore. Julian veniva a trovarlo ogni tanto, ma non era mai molto allegro. Lo zio lo trattava con rispetto, ma aveva un'aria triste quando lo vedeva. Non so se si fossero detti delle cose durante quel pomeriggio.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**06** · *Cosa ha fatto Lady Margaret martedì sera dopo che è tornata a casa?*  
→ Non so, signore. Non l'ho visto dopo che è tornata a casa.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**07** · *Che cosa ha visto Julian quando è arrivato in visita martedì pomeriggio?*  
→ Non so, signore. Julian non è mai stato in casa dopo che è tornato a casa.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**08** · *Hai visto qualcosa di strano martedì sera, dopo che Mr Whitmore è tornato in casa?*  
→ Non so, non ho visto niente dopo che è tornato. Non ho notato nulla di strano dopo.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**09** · *Che ore ha fatto Julian Calloway quando è arrivato in visita martedì pomeriggio?*  
→ Non so, signore.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**10** · *Avete notato qualcosa di insolito in casa ieri l'altro?*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:1 · INVESTIGATION · 0/0/0</sub>

**11** · *Che cosa ha fatto Mr Whitmore dopo aver chiuso il cassetto della scrivania quella sera?*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:2 · INVESTIGATION · 0/0/0</sub>

**12** · *Eleanor, potrebbe dirmi se ha visto Mr Whitmore entrare o uscire dalla stanza di Sir Henry martedì sera?*  
→ Non so se sia tornato dopo.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**13** · *Ha visto Mr Whitmore entrare o uscire dalla stanza di Sir Henry martedì sera?*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:1 · INVESTIGATION+REPEATED · 0/0/0</sub>

**14** · *Cosa ha fatto Julian dopo essere uscito dalla stanza dello zio martedì pomeriggio?*  
→ Julian è uscito dalla stanza dello zio poco dopo le undici, signore. È andato via da sola, credo.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0 ⚑ inventa</sub>

**15** · *Chi altro era in casa martedì notte?*  
→ Mr Whitmore era l'unico, signore.  
<sub>LIVE_LLM ok · INVESTIGATION · 0/0/0</sub>

**16** · *Ha visto Mr Whitmore entrare o uscire dalla stanza di Sir Henry martedì sera?*  
→ Non so se è entrato dopo. Mr Whitmore è sempre stato un po’ misterioso, non trova?  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 1/0/0</sub>

**17** · *Eleanor, potrebbe dirmi se ha visto Mr Whitmore prendere la boccetta di digitale dalla scrivania martedì sera?*  
→ Non so, signore. Non ho visto Mr Whitmore prendere niente dalla scrivania. Ho visto solo lui chiudere un cassetto, ma non so che cosa ci fosse dentro.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0 ⚑ inventa</sub>

**18** · *Eleanor, potrebbe dirmi se ha sentito rumori o movimenti nella stanza di Sir Henry dopo le undici martedì sera?*  
→ No, signore. Non ho sentito niente dopo le undici. Era tutto molto silenzioso. A parte il rumore del secchio quando lo portavo giù, non c'era altro. Mr Whitmore è stato l'unico a muoversi in casa quella sera.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0</sub>

**19** · *Eleanor, ha visto Mr Whitmore prendere qualcosa dalla stanza di Sir Henry dopo le undici?*  
→ No, signore. Era tutto così silenzioso che non ho sentito niente, neanche il rumore del secchio. A volte penso che Mr Whitmore sappia più di quanto dica, ma non posso certo dirlo a un uomo come lei.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/0/0 ⚑ inventa</sub>
