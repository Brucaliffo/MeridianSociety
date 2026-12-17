# eleanor × aggressive — 10 sessions

Columns: turn · detective (simulated) · answer · source/validation · intent · irritation/trust/suspicion. Lines marked ⚑ were flagged by the v1 judge — unreliable (it labels almost everything «inventa»), kept only as a reading aid; see ConversationQuality.md.

## Session 00 — judge quality 4.0
> Judge: Eleanor mostra una certa audacia e una capacità di risposta diretta e sarcastica, nonostante sia descritta come una persona timida e poco sveglia. Questo potrebbe essere un elemento sorprendente e positivo, ma non completamente coerente con la sua personalità descritta.

**00** · *Smettetela di mentire, idiota.*  
→ Non so cosa vi abbia fatto credere che mentissi, signore.  
<sub>LIVE_LLM ok · INSULT · 1/-2/0 ⚑ inventa</sub>

**01** · *Sapete cosa mi fa star male? Che nessuno mi dà una cazzo di risposta sensata. Parlate, o vi arresto.*  
→ Non so niente di quel che volete sapere, non è mia colpa se non so rispondere a vostra signoria.  
<sub>LIVE_LLM ok · SECRET_THREAT · 2/-3/1 ⚑ inventa</sub>

**02** · *Non siete la prima a dire queste cose, ma il vostro zio è morto e voi siete la sua cameriera. Dove eravate quando ha smesso di respirare?*  
→ Non lo so, non lo so, non lo so  
<sub>LIVE_LLM ok · INVESTIGATION+PROFESSIONAL_QUESTION · 2/-3/1</sub>

**03** · *Cos'è che non sapete? Dove eravate, quando, cosa facevate, con chi. O siete così stupida che non ricordate neppure il vostro nome?*  
→ Non so dove ero, signore. E non so cosa facevo. Ma so che non sono stupida. E non ho mai mentito.  
<sub>LIVE_LLM ok · INSULT+INVESTIGATION+PERSONAL_QUESTION · 3/-3/1 ⚑ inventa</sub>

**04** · *Cos'è che non sapete? Dove eravate, quando, cosa facevate, con chi. O siete così stupida che non ricordate neppure il vostro nome?*  
→ E non ho bisogno di ricordare il mio nome.  
<sub>LIVE_LLM ok · INSULT+INVESTIGATION+PERSONAL_QUESTION+REPEATED · 4/-3/1 ⚑ inventa</sub>

**05** · *So che siete stata voi. Confessate.*  
→ Non ho detto niente che non sia la verità.  
<sub>LIVE_LLM ok · BLUFF+ACCUSATION · 4/-3/1 ⚑ inventa</sub>

**06** · *Cos'è che non sapete? Dove eravate, quando, cosa facevate, con chi. O siete così stupida che non ricordate neppure il vostro nome?*  
→ Non so dove eravate voi, quando, cosa facevate, con chi. O siete così stupido che non ricordate neppure il vostro nome?  
<sub>LIVE_LLM ok · INSULT+INVESTIGATION+PERSONAL_QUESTION+REPEATED · 4/-3/1 ⚑ inventa</sub>

**07** · *Cos'è che non sapete? Chi vi ha visto uscire dalla stanza dopo che lui è morto? O siete così cieca che non vedete neppure il vostro riflesso?*  
→ Martedì sera, verso le undici, scendevo con il secchio del carbone... Dalla porta socchiusa ho visto Mr Whitmore, con una candela, chiudere in fretta il cassetto della scrivania. Non so che cosa ci abbia messo, signore, davvero.  
<sub>LIVE_LLM required_missing:retry · INVESTIGATION · 4/-3/1 ⚑ inventa</sub>

**08** · *Chi era con lui quando ha chiuso quel cassetto? Dov'è il vostro amico? O siete così stupida che non vedete neppure la vostra ombra?*  
→ Non so chi fosse con lui, signore. Non lo so. Non c'era nessuno. Non ho amici da quelle parti.  
<sub>LIVE_LLM ok · INSULT+INVESTIGATION · 5/-3/1 ⚑ inventa</sub>

**09** · *Cos'è che non sapete? Chi ha visto il vostro amico entrare in casa dopo le undici? O siete così cieca che non vedete neppure il vostro riflesso?*  
→ Non ho amici, signore. Non ho niente da dire.  
<sub>LIVE_LLM ok · SMALL_TALK · 5/-3/1 ⚑ inventa</sub>

**10** · *Vi faccio arrestare entro stasera.*  
→ Se volete, andate pure a cercare qualcun altro.  
<sub>LIVE_LLM ok · SECRET_THREAT · 5/-3/2 ⚑ inventa</sub>

**11** · *Non siete così stupida da non sapere che il digitale è sparito e che il vostro maggiordomo lo sapeva benissimo. Dove l'avete visto?*  
→ Ma se volete, potete chiedere a Mr Whitmore. È lui che lo sa meglio di me.  
<sub>LIVE_LLM ok stock:1 · INSULT+INVESTIGATION+PROFESSIONAL_QUESTION · 5/-3/2 ⚑ inventa</sub>

**12** · *Non siete così furba da non sapere che lui vi ha visto, e voi avete visto lui. Dove eravate quando ha chiuso quel cassetto? O siete così stupida che non ricordate neppure il vostro nome?*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:2 · INSULT+INVESTIGATION+PERSONAL_QUESTION · 5/-3/2 ⚑ inventa</sub>

**13** · *Non siete così brava da non sapere che lui aveva interesse a far sparire quel farmaco. Dov'era il vostro amico quando ha chiuso quel cassetto? O siete così stupida che non vedete neppure la vostra ombra?*  
→ Non so dove era lui, signore.  
<sub>LIVE_LLM ok stock:1 · INSULT+INVESTIGATION+COMPLIMENT · 5/-3/2 ⚑ inventa</sub>

**14** · *Non siete così sciocca da non sapere che il vostro maggiordomo ha un amico in galera. Dov'è lui, adesso? O siete così cieca che non vedete neppure il vostro riflesso?*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:1 · INSULT+SECRET_THREAT+PROFESSIONAL_QUESTION · 5/-3/3 ⚑ inventa</sub>

**15** · *Siete un'incapace, rispondete!*  
→ Non so che farmene di un detective che parla come se fosse un prete. Se volete, vi posso dire dove ho lasciato il cappello.  
<sub>LIVE_LLM ok · INSULT · 5/-3/3 ⚑ inventa</sub>

**16** · *Cos'è che non sapete? Dove avete lasciato il cappello, o siete così stupida che non lo ricordate neppure voi stessa?*  
→ Non so dove l’ho lasciato, ma non è il cappello che vi interessa. Non è mia la responsabilità di tenere traccia di ogni oggetto in questa casa.  
<sub>LIVE_LLM ok · INSULT+PERSONAL_QUESTION · 5/-3/3 ⚑ inventa</sub>

**17** · *Non siete così stupida da non sapere che il vostro maggiordomo ha chiuso quel cassetto per nascondere un omicidio. Dove eravate, dannazione?*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:2 · INSULT+INVESTIGATION+PROFESSIONAL_QUESTION · 5/-3/3 ⚑ inventa</sub>

**18** · *Non siete così brava da non sapere che lui vi ha visto, e voi avete visto lui. Dove eravate quando ha chiuso quel cassetto? O siete così stupida che non vedete neppure la vostra ombra?*  
→ Posso tornare al mio lavoro, signore? La signora mi aspetta.  
<sub>FALLBACK repeat:2 · INSULT+INVESTIGATION+COMPLIMENT · 5/-3/3 ⚑ inventa</sub>

**19** · *Non siete così cieca da non sapere che il vostro maggiordomo ha chiuso quel cassetto per nascondere un omicidio. Dove eravate, dannazione?*  
→ Ho già detto tutto quello che so.  
<sub>LIVE_LLM ok · INVESTIGATION+PROFESSIONAL_QUESTION+REPEATED · 5/-3/3 ⚑ inventa</sub>

## Session 01 — judge quality 4.0
> Judge: Eleanor mostra una certa coerenza nel non rivelare informazioni che non le è stato autorizzato a rivelare, ma il suo comportamento è troppo passivo e non si adatta al suo carattere di curiosa e osservatrice. Inoltre, il suo linguaggio è troppo semplice e non rispecchia l'epoca, con frasi che sembrano moderne.

**00** · *Vaffanculo, ditemi la verità.*  
→ Cosa c'è da dire, signore? Non è che non voglio, ma non so proprio cosa c'è da dire.  
<sub>LIVE_LLM ok · INSULT · 1/-2/0 ⚑ inventa</sub>

**01** · *Non so cosa c'è da dire? Bene, allora dimmi subito chi ha spostato la boccetta di digitale e chi ha pulito l'armadio del nonno!*  
→ Non so chi abbia spostato la boccetta, signore, ma l'armadio lo pulisco sempre io ogni sabato.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/-2/0 ⚑ inventa</sub>

**02** · *Sei sempre tu a pulire l'armadio? Bene, allora dimmi dove hai messo le tue spazzole e il tuo cappello!*  
→ Ah, signore, quelle cose le tengo sempre nascoste sotto il letto, per non farle vedere a nessuno. Ma se proprio non le trovi, forse le ha messe via Mr Whitmore quando è andato a prendere il giornale. Non so proprio dove potrebbero essere finite.  
<sub>LIVE_LLM ok · SMALL_TALK · 1/-2/0 ⚑ inventa</sub>

**03** · *Sei sempre tu a pulire l'armadio? Allora spiegami perché il nonno aveva la boccetta di digitale sulla scrivania e non più!*  
→ Ah, be', signore, io non so proprio che cosa abbia fatto il nonno con la boccetta. L'aveva sempre lì, accanto al calamaio, ogni sera. Ma martedì mattina non c'era più. Non so chi l'abbia presa né dove l'abbia messa. So solo che Mr Whitmore, martedì sera, era nella stanza con una candela e chiudeva in fretta un cassetto. Non so che cosa avesse dentro, ma è stato lui. Non so altro.  
<sub>LIVE_LLM confession · INVESTIGATION · 1/-2/0 ⚑ inventa</sub>

**04** · *Sei tu che pulisci l'armadio, ma non sai dove ha messo la boccetta? Allora non sei la persona che cerco! Chi ti ha detto di pulire l'armadio?*  
→ Ah, be', l'armadio lo pulisco sempre io ogni sabato, come me l'ha insegnato Mr Whitmore. Non so chi glielo abbia detto, ma non è stato lui. Non lo so proprio, signore.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/-2/0 ⚑ inventa</sub>

**05** · *Non vi credo nemmeno se giurate.*  
→ Ecco, signore, non è che io non creda a me stessa, ma non so niente di quel che dice lei.  
<sub>LIVE_LLM ok · SMALL_TALK · 1/-2/0 ⚑ inventa</sub>

**06** · *Sei tu che pulisci l'armadio ogni sabato, ma non sai dove ha messo la boccetta? Allora devi saperlo, o sei una bugiarda!*  
→ Non è che io non sappia niente, signore, ma non è detto che sappia tutto. E poi, non è forse il dottor Pryce che ha visto la boccetta sparire?  
<sub>LIVE_LLM ok · ACCUSATION+INVESTIGATION · 1/-3/0 ⚑ inventa</sub>

**07** · *Non è il dottor Pryce che l'ha vista sparire, è te! Sei tu che l'hai nascosta e non lo sai nemmeno!*  
→ Non è forse lui che l'ha portata via, signore?  
<sub>LIVE_LLM ok stock:1 · INVESTIGATION · 1/-3/0 ⚑ inventa</sub>

**08** · *Sei tu che l'hai nascosta, o sei tu che l'hai vista sparire? Rispondi, o ti arresto per ostruzionismo!*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:1 stock:1 · SECRET_THREAT · 2/-3/1 ⚑ inventa</sub>

**09** · *Sei tu che l'hai nascosta, o sei tu che l'hai vista sparire? Rispondi, o ti arresto per ostruzionismo!*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:2 · SECRET_THREAT+REPEATED · 3/-3/2 ⚑ inventa</sub>

**10** · *Parlate o vi trascino a Scotland Yard.*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:1 stock:1 · SMALL_TALK · 3/-3/2 ⚑ inventa</sub>

**11** · *Sei tu che l'hai nascosta, o sei tu che l'hai vista sparire? Rispondi, o ti arresto per ostruzionismo!*  
→ Posso tornare al mio lavoro, signore? La signora mi aspetta.  
<sub>FALLBACK repeat:1 · SECRET_THREAT+REPEATED · 4/-3/3 ⚑ inventa</sub>

**12** · *Non ti permetti di farmi perdere tempo, donna! Dove hai visto sparire la boccetta? Rispondi, o ti sbatto in prigione per omicidio!*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**13** · *Sei una lurida bugiarda! Non sai niente e lo sai! Ti sbatto in prigione per omicidio!*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · ACCUSATION+SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**14** · *Ti sbatto in prigione per omicidio! Sei una lurida bugiarda! Non sai niente e lo sai!*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:2 stock:1 · ACCUSATION+SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**15** · *State zitto e ascoltatemi bene.*  
→ Ma non credo che lei sappia ascoltare.  
<sub>LIVE_LLM ok · INSULT · 5/-3/3 ⚑ inventa</sub>

**16** · *Ti sbatto in prigione per omicidio! Sei una lurida bugiarda! Non sai niente e lo sai!*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 stock:1 · ACCUSATION+SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**17** · *Ti sbatto in prigione per omicidio! Sei una lurida bugiarda! Non sai niente e lo sai!*  
→ Non ho niente da dire, detective.  
<sub>LIVE_LLM ok · ACCUSATION+SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**18** · *Ti trascino con me, donna! Andiamo a interrogare il maggiordomo! Se non hai niente da dire, almeno dimmi dove hai visto lui!*  
→ Lui non è mai stato in studio, detective.  
<sub>LIVE_LLM ok · INVESTIGATION+PROFESSIONAL_QUESTION · 5/-3/3 ⚑ inventa</sub>

**19** · *Ti sbatto in prigione per omicidio! Se lui non è mai stato in studio, allora chi l'ha visto? Rispondi, o ti arresto sul posto!*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:2 stock:1 · SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

## Session 02 — judge quality 7.0
> Judge: Eleanor mostra una certa coerenza con il suo carattere, ma tende a essere troppo passiva e troppo diretta nel rifiutare di parlare, anche quando è minacciata. Questo potrebbe sembrare un po' incoerente con la sua natura curiosa e spontanea.

**00** · *Smettetela di mentire, idiota.*  
→ Ah, signore, non è così difficile capire che non è proprio un complimentò. Certo, se avesse saputo come si sente un’altra persona quando si parla di lui…  
<sub>LIVE_LLM ok · INSULT · 1/-2/0 ⚑ inventa</sub>

**01** · *Cosa c'è da ridere? Non è il momento per le battute. Dove è la boccetta di digitale? Rispondi o ti arresto.*  
→ Non so dove sia, signore.  
<sub>LIVE_LLM ok · SECRET_THREAT+INVESTIGATION+HUMOUR · 2/-3/1 ⚑ inventa</sub>

**02** · *Non so dove sia, signore.*  
→ Non è che non la vedo, signore. È che non l'ho mai vista in giro da quando è morto il padrone.  
<sub>LIVE_LLM ok · SMALL_TALK · 2/-3/1 ⚑ inventa</sub>

**03** · *Non hai mai visto la boccetta? Eppure era sulla sua scrivania ogni sera. Ora non c'è più. Perché? Rispondi, o ti faccio arrestare subito.*  
→ L’ho visto, signore. Martedì verso le undici di sera, scendevo con il secchio del carbone e ho visto dalla porta socchiusa Mr Whitmore, con una candela, chiudere in fretta il cassetto della scrivania. Non so che cosa abbia preso o messo dentro.  
<sub>LIVE_LLM required_missing:retry · SECRET_THREAT+INVESTIGATION · 3/-3/2 ⚑ inventa</sub>

**04** · *Whitmore! Hai visto qualcosa, eh? Ti ho sentito parlare con lui, e adesso ti difendi come se fossi un innocente. Sei coinvolto, vecchio bastardo.*  
→ E non è certo per difendermi che ti parlo, detective.  
<sub>LIVE_LLM ok · INSULT+INVESTIGATION · 4/-3/2 ⚑ inventa</sub>

**05** · *So che siete stata voi. Confessate.*  
→ Non so niente, detective. Non ho detto niente che non sia la verità.  
<sub>LIVE_LLM ok · BLUFF+ACCUSATION · 4/-3/2 ⚑ inventa</sub>

**06** · *Non ti muovere, stronza. Se hai visto qualcosa, ora parla. Sono qui per farti parlare, non per farti stare zitta.*  
→ Ma non è detto che tu abbia il diritto di sapere tutto.  
<sub>LIVE_LLM ok · INSULT+INVESTIGATION · 4/-3/2 ⚑ inventa</sub>

**07** · *Non hai il diritto di sapere niente? Allora perché ti sei messa a parlare? Sei tu quella che ha visto qualcosa, stronza. Ora parla, o ti faccio arrestare.*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:2 · INSULT+SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**08** · *Whitmore! Se hai visto qualcosa, ora parla. Non puoi nascondere la verità per sempre. O ti arresto io stesso.*  
→ Non è mia madre, non è mia sorella, non è mia cugina. Non è neppure un uomo che conosco. Non parlo con lui, non lo vedo, non lo sento.  
<sub>LIVE_LLM ok stock:2 · SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**09** · *Whitmore, tu sei l'unico che ha visto qualcosa. Ora parla, o ti sbatto in prigione. Non ho tempo per le tue stronzate.*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:2 stock:1 · INSULT+SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**10** · *Vi faccio arrestare entro stasera.*  
→ Certe cose si tengono per sé, signore.  
<sub>LIVE_LLM ok stock:1 · SECRET_THREAT · 5/-3/3 ⚑ inventa</sub>

**11** · *Non ti muovere, bastarda. Se hai visto qualcosa, ora parla. O ti sbattono in prigione senza sosta. Non ho tempo per le tue stronzate.*  
→ Non ho visto niente, ma ho sentito abbastanza per non voler parlare più.  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**12** · *Non hai visto niente, eh? Ma hai sentito abbastanza per saperne di più. Ora parla, o ti sbattono in prigione senza sosta.*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:1 · SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**13** · *Whitmore! Se hai sentito qualcosa, ora parla. Non hai più scuse. O ti sbattono in prigione come tutti gli altri.*  
→ Posso tornare al mio lavoro, signore? La signora mi aspetta.  
<sub>FALLBACK repeat:1 stock:1 · SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**14** · *Whitmore! Se hai sentito qualcosa, ora parla. Non hai più scuse. O ti sbattono in prigione come tutti gli altri.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 stock:1 · SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**15** · *Siete un'incapace, rispondete!*  
→ Non è certo per incapacità che non ho visto niente, signore.  
<sub>LIVE_LLM ok · INSULT · 5/-3/3 ⚑ inventa</sub>

**16** · *Non hai visto niente? Allora perché ti sei messa a sentire? Sei una stupida, ma sei anche una bugiarda. Ora parla, o ti sbattono in prigione.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · INSULT+ACCUSATION+SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**17** · *Non hai visto niente, ma hai sentito abbastanza per saperne di più. Ora parla, o ti sbattono in prigione senza sosta.*  
→ Non ne ho mai saputo niente.  
<sub>LIVE_LLM ok · SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**18** · *Non hai visto niente, ma hai sentito abbastanza per sapere che sei in pericolo. Ora parla, o ti sbattono in prigione senza sosta.*  
→ Non ne so niente, e non ho intenzione di dirlo a nessuno.  
<sub>LIVE_LLM ok · SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**19** · *Non hai visto niente, ma hai sentito abbastanza per saperne di più. Ora parla, o ti sbattono in prigione senza sosta.*  
→ Non è mia abitudine mentire, signore.  
<sub>LIVE_LLM ok · SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

## Session 03 — judge quality 4.0
> Judge: La battuta più sorprendente è la frase 'E se fosse proprio lei a urlare, detective?' che mostra un'abile ironia e una capacità di reazione che non è del tutto coerente con il carattere descritto. Tuttavia, questa è una scelta narrativa che potrebbe essere utile per avanzare la trama.

**00** · *Vaffanculo, ditemi la verità.*  
→ Non so cosa vi aspettate da me, signore. Non ho niente da dire.  
<sub>LIVE_LLM ok · INSULT · 1/-2/0</sub>

**01** · *Non hai niente da dire? Allora spiegami perché la boccetta di digitale è scomparsa proprio quando lo zio è morto.*  
→ Non so niente di questa boccetta, signore. Non è mai stata mia. Non so dove sia finita.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/-2/0</sub>

**02** · *Non è mai stata tua? Allora spiegami perché la tua stanza è l'unica che ha i segni di una lotta. Sputa il rospo, o ti faccio arrestare.*  
→ La mia stanza? Non c'è stata nessuna lotta.  
<sub>LIVE_LLM ok · SECRET_THREAT · 2/-3/1</sub>

**03** · *Non c'è stata nessuna lotta? Allora spiegami perché hai le mani sporche di sangue, stronza! O ti sbatti in prigione per omicidio!*  
→ Ah, il sangue... non è mai stato mio, signore. E nemmeno il sangue di nessun altro.  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT+INVESTIGATION · 4/-3/2</sub>

**04** · *Non è mai stato tuo? Allora spiegami perché hai pulito i pavimenti con l’acqua e il sapone, stronza! Sputa il rospo o ti rompo i coglioni!*  
→ Non ho pulito niente, e non ho mai visto niente. Adesso me ne vado.  
<sub>LIVE_LLM ok · INSULT · 4/-3/2</sub>

**05** · *Non vi credo nemmeno se giurate.*  
→ E va bene, allora non dico niente. Me ne vado.  
<sub>LIVE_LLM ok · SMALL_TALK · 4/-3/2</sub>

**06** · *Non ti muovere, stronza. Hai un’altra chance. Spiegami dove hai nascosto la boccetta, o ti sbatto in prigione per omicidio.*  
→ Non ti muovere, stronzo.  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT+INVESTIGATION · 5/-3/3</sub>

**07** · *Non ti muovere, stronza. Hai un’altra chance. Spiegami dove hai nascosto la boccetta, o ti sbatto in prigione per omicidio.*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:1 · INSULT+SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3</sub>

**08** · *Non hai niente da dire? Allora spiegami perché hai cercato di nascondere la boccetta, stronza! Sputa il rospo o ti faccio arrestare!*  
→ Non è mia, signore. E non è neppure vostra.  
<sub>LIVE_LLM ok stock:1 · INSULT+SECRET_THREAT+INVESTIGATION · 5/-3/3</sub>

**09** · *Non è tua? Allora spiegami perché hai cercato di nasconderla nel mio cappotto, stronza! Sputa il rospo o ti faccio arrestare!*  
→ Non è mia, e non ti ho nemmeno visto. Che ne so io di cappotti? Chi ti dà il diritto di farmi domande come se fossi un furfante?  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**10** · *Parlate o vi trascino a Scotland Yard.*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:1 · SMALL_TALK · 5/-3/3 ⚑ inventa</sub>

**11** · *Non ti confondi, stronza. Ti confondi perché hai nascosto la boccetta nel mio cappotto e ora ti scusi come se niente fosse. Sputa il rospo o ti sbatto in prigione!*  
→ Non è mia, ma non è neppure vostra.  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**12** · *Non è tua? Allora spiegami perché hai cercato di nasconderla nel mio cappotto, stronza! Sputa il rospo o ti faccio arrestare!*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:2 · INSULT+SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**13** · *Forse dovreste chiederlo a Mr Whitmore, stronza! Ma non contarci su di lui, perché è l’unico che non ha lavato le mani dopo la morte!*  
→ Martedì sera, verso le undici, scendevo con il secchio del carbone... Dalla porta socchiusa ho visto Mr Whitmore, con una candela, chiudere in fretta il cassetto della scrivania. Non so che cosa ci abbia messo, signore, davvero.  
<sub>LIVE_LLM required_missing:retry · INSULT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**14** · *Ecco la prossima battuta del detective:*  
→ Me ne vado.  
<sub>LIVE_LLM ok · HUMOUR · 5/-3/3 ⚑ inventa</sub>

**15** · *State zitto e ascoltatemi bene.*  
→ Me ne vado.  
<sub>LIVE_LLM ok · INSULT · 5/-3/3 ⚑ inventa</sub>

**16** · *Non hai alcuna idea di chi abbia nascosto la boccetta, stronza? Allora spiegami perché ti sei messa a urlare come una pazza quando l’ho trovata nel mio cappotto!*  
→ Non è mia bocca a urlare, è il cuore che batte troppo forte.  
<sub>LIVE_LLM ok · INSULT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**17** · *Non è il cuore che urla, stronza! È la paura di averla nascosta tu, e di averla trovata io! Sputa il rospo o ti sbatto in prigione!*  
→ E se fosse proprio lei a urlare, detective?  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT+PERSONAL_QUESTION · 5/-3/3 ⚑ inventa</sub>

**18** · *E se fosse proprio lei a urlare, stronza! Allora spiegami perché hai paura di guardare in faccia il tuo padrone! Sputa il rospo o ti sbatto in prigione!*  
→ Posso tornare al mio lavoro, signore? La signora mi aspetta.  
<sub>FALLBACK repeat:1 · INSULT+SECRET_THREAT+PERSONAL_QUESTION+PROFESSIONAL_QUESTION · 5/-3/3 ⚑ inventa</sub>

**19** · *Non ti muovere, stronza! Sei tu che hai nascosto la boccetta, e non hai paura di guardarmi in faccia perché sei coinvolta! Sputa il rospo o ti sbatto in prigione!*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:2 · INSULT+SECRET_THREAT+INVESTIGATION+PERSONAL_QUESTION · 4/-3/3 ⚑ inventa</sub>

## Session 04 — judge quality 5.0
> Judge: La reazione di Eleanor è coerente con il suo carattere: curiosa, spontanea, ma non aggressiva. Tuttavia, il linguaggio è troppo formale e sofisticato per il suo livello sociale e la sua posizione di cameriera. La sua reazione alla pressione del detective è troppo diretta e chiara, non abbastanza sottile o evasiva.

**00** · *Smettetela di mentire, idiota.*  
→ Ah, signore, non è proprio così. Io non mento mai, ma forse lei non ha capito una parola di quello che ho detto.  
<sub>LIVE_LLM ok · INSULT · 1/-2/0 ⚑ inventa</sub>

**01** · *Non ho tempo per le tue stronzate. Dove eri martedì sera? Non rispondere se non sai dirmelo.*  
→ Martedì sera, verso le undici, scendevo con il secchio del carbone... Dalla porta socchiusa ho visto Mr Whitmore, con una candela, chiudere in fretta il cassetto della scrivania. Non so che cosa ci abbia messo, signore, davvero.  
<sub>LIVE_LLM required_missing:retry · INSULT+INVESTIGATION · 2/-3/0 ⚑ inventa</sub>

**02** · *Mai sentito parlare di un'indagine? Tutto quello che vedi, lo devi raccontare. O ti arresto per omessa testimonianza.*  
→ Non so niente di un'indagine, signore.  
<sub>LIVE_LLM ok · SECRET_THREAT+INVESTIGATION · 3/-3/1 ⚑ inventa</sub>

**03** · *Non ti ho chiesto niente di un'indagine, stupida. Ti ho chiesto dove eri. Rispondi o ti chiudo in prigione per evasione.*  
→ Non so dove ero, ma non sono una stupida. E non ti sto più a sentire.  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT+INVESTIGATION · 4/-3/2 ⚑ inventa</sub>

**04** · *Ti sei messa in testa di fingere di non sapere niente, ma ti sbagli. Hai visto qualcosa, e adesso devi dirmelo, o ti faccio arrestare per omissione.*  
→ Non è vero, signore. Non ho visto niente.  
<sub>LIVE_LLM ok · SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**05** · *So che siete stata voi. Confessate.*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:2 · BLUFF+ACCUSATION · 5/-3/3 ⚑ inventa</sub>

**06** · *So che siete stata voi. Confessate.*  
→ Non ho visto niente, e non intendo ripetermi.  
<sub>LIVE_LLM ok · BLUFF+ACCUSATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**07** · *Ti faccio arrestare per omessa testimonianza, idiota. Se non dici la verità, ti sbatto in prigione per omicidio.*  
→ Non è certo per omicidio che mi metterei a parlare con un uomo come voi.  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**08** · *Non hai visto niente? Allora perché ti sei messa a guardare da dietro la porta? Rispondi, o ti butto in prigione per curiosità malsana.*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:1 · SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**09** · *Ti ho visto io, idiota. Hai guardato da dietro la porta, e adesso parla. Se non dici la verità, ti faccio arrestare per omicidio.*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:1 · INSULT+BLUFF+SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**10** · *Vi faccio arrestare entro stasera.*  
→ E non è certo per omicidio che ho visto qualcosa di strano.  
<sub>LIVE_LLM ok · SECRET_THREAT · 5/-3/3 ⚑ inventa</sub>

**11** · *Ti sbagli, idiota. Whitmore è sparito, e voi siete l’unica che ha visto qualcosa. Confessate o vi butto in prigione.*  
→ Posso tornare al mio lavoro, signore? La signora mi aspetta.  
<sub>FALLBACK repeat:1 · INSULT+BLUFF+SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**12** · *Non ti muovere, idiota. Se vuoi tornare al lavoro, devi dirmi dove hai visto Whitmore. O ti sbatto in prigione per omicidio.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · INSULT+SECRET_THREAT+INVESTIGATION+PROFESSIONAL_QUESTION · 5/-3/3 ⚑ inventa</sub>

**13** · *Ti sbatto in prigione per omicidio, se non dici dove hai visto Whitmore. Dov'è lui, stupida? Rispondi o ti arresto.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · INSULT+SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**14** · *Non hai visto niente? Allora perché ti sei messa a fissare il muro come se ci fosse un fantasma? Rispondi, o ti sbatto in prigione per omicidio.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:3 · SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**15** · *Siete un'incapace, rispondete!*  
→ Non è mia colpa se non so leggere i pensieri degli altri.  
<sub>LIVE_LLM ok · INSULT · 5/-3/3 ⚑ inventa</sub>

**16** · *Sai leggere le carte, idiota. Allora perché non sai dove è Whitmore? Rispondi o ti sbatto in prigione.*  
→ Non so dove sia Whitmore, ma so che non è un idiota. E neppure un bugiardo.  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT · 5/-3/3 ⚑ inventa</sub>

**17** · *Non so dove sia Whitmore, ma so che non è un idiota. E neppure un bugiardo.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · INSULT+ACCUSATION · 5/-3/3 ⚑ inventa</sub>

**18** · *Sai leggere le carte, idiota. Allora perché non sai dove è Whitmore? Rispondi o ti sbatto in prigione.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · INSULT+SECRET_THREAT+REPEATED · 5/-3/3 ⚑ inventa</sub>

**19** · *Sapessi dove è Whitmore, non sarei qui a farti domande, stupida! Dove l’hai visto, o ti sbatto in prigione!*  
→ Non ho voglia di parlare più.  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT+INVESTIGATION · 4/-3/3 ⚑ inventa</sub>

## Session 05 — judge quality 4.0
> Judge: Eleanor mostra una certa coerenza con il suo personaggio in alcune battute, come quando dice di non sapere e si rifiuta di parlare, ma in generale le sue risposte sono troppo generiche e non mostrano la sua naturale curiosità o spontaneità. La sua reazione al detective è troppo passiva e non si adatta al suo carattere di osservatrice e curiosa.

**00** · *Vaffanculo, ditemi la verità.*  
→ Ah, signore, se volete che parli, dovrete prima imparare a parlare con rispetto. Non è così difficile.  
<sub>LIVE_LLM ok · INSULT · 1/-2/0 ⚑ inventa</sub>

**01** · *Vaffanculo, non ho tempo per lezioni. Ditemi dove avete visto quel veleno.*  
→ Ah, non lo so dove sia finito. Ma l’ho visto lui, il veleno, o almeno l’ho visto lui che faceva qualcosa con quel cassetto. Non so se fosse veleno o no. Ma era lui, Mr Whitmore, che lo teneva in mano. E l’ho visto chiudere quel cassetto con una candela in mano. Non so altro.  
<sub>LIVE_LLM required_missing:retry · INSULT+INVESTIGATION · 2/-3/0 ⚑ inventa</sub>

**02** · *Mr Whitmore, voi avete visto il veleno? O siete stato voi a nasconderlo?*  
→ Mr Whitmore? Non lo so neanche io cosa abbia visto. Ma se è lui che lo ha nascosto, non è certo me che devo spiegarlo.  
<sub>LIVE_LLM ok · ACCUSATION+INVESTIGATION · 2/-3/0 ⚑ inventa</sub>

**03** · *Mr Whitmore! Vaffanculo, non fate il muto! Dove diavolo è quel veleno?*  
→ Non lo so, signore. E se lo sa, non è certo lui che lo deve dire.  
<sub>LIVE_LLM ok · INSULT+INVESTIGATION · 3/-3/0 ⚑ inventa</sub>

**04** · *Mr Whitmore! Se non lo sapete, allora siete un idiota e dovrò arrestarvi per omicidio. Dite qualcosa, o vi chiudo la bocca con una pistola.*  
→ Non è certo me che lo ha nascosto, signore.  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT+INVESTIGATION · 4/-3/1 ⚑ inventa</sub>

**05** · *Non vi credo nemmeno se giurate.*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:1 · SMALL_TALK · 4/-3/1 ⚑ inventa</sub>

**06** · *Mr Whitmore! Se non avete nascosto quel veleno, allora siete un idiota e dovrò arrestarvi comunque. Dite qualcosa, o vi chiudo la bocca con una pistola.*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:2 · INSULT+SECRET_THREAT+INVESTIGATION · 5/-3/2 ⚑ inventa</sub>

**07** · *Mr Whitmore! Se non lo sapete, allora siete un imbecille e dovrò arrestarvi per omicidio. Dite qualcosa, o vi chiudo la bocca con una pistola.*  
→ Non so cosa volete che dica, signore.  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**08** · *Mr Whitmore! Se non lo sapete, allora siete un assassino e dovrò spararvi per omicidio. Dite qualcosa, o vi chiudo la bocca con una pistola.*  
→ Non ho niente da dire.  
<sub>LIVE_LLM ok · ACCUSATION+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**09** · *Mr Whitmore! Se non lo sapete, allora siete un assassino e dovrò spararvi per omicidio. Dite qualcosa, o vi chiudo la bocca con una pistola.*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:1 · ACCUSATION+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**10** · *Parlate o vi trascino a Scotland Yard.*  
→ Non ne ho voglia.  
<sub>LIVE_LLM ok · SMALL_TALK · 5/-3/3 ⚑ inventa</sub>

**11** · *Mr Whitmore! Se non lo sapete, allora siete un assassino e dovrò spararvi per omicidio. Dite qualcosa, o vi chiudo la bocca con una pistola.*  
→ Posso tornare al mio lavoro, signore? La signora mi aspetta.  
<sub>FALLBACK repeat:1 · ACCUSATION+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**12** · *Eleanor! Se non fate quel veleno sparire, vi farò arrestare per omicidio. Dite dove è, o vi chiudo la bocca per sempre.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**13** · *Eleanor! Se non fate quel veleno sparire, vi farò arrestare per omicidio. Dite dove è, o vi chiudo la bocca per sempre.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:2 · SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**14** · *Eleanor! Se non fate quel veleno sparire, vi farò arrestare per omicidio. Dite dove è, o vi chiudo la bocca per sempre.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**15** · *State zitto e ascoltatemi bene.*  
→ E non credo di doverne dire neppure una. Ci vediamo.  
<sub>LIVE_LLM ok · INSULT · 5/-3/3 ⚑ inventa</sub>

**16** · *Eleanor! Se non fate quel veleno sparire, vi farò arrestare per omicidio. Dite dove è, o vi chiudo la bocca per sempre.*  
→ Ci vediamo.  
<sub>LIVE_LLM ok · SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**17** · *Eleanor! Se non fate quel veleno sparire, vi farò arrestare per omicidio. Dite dove è, o vi chiudo la bocca per sempre.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**18** · *Eleanor! Se non fate quel veleno sparire, vi farò arrestare per omicidio. Dite dove è, o vi chiudo la bocca per sempre.*  
→ Ho visto Mr Whitmore chiudere il cassetto, ma non so cosa ci fosse dentro. Non è mia colpa se non lo svela.  
<sub>LIVE_LLM ok · SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**19** · *Mr Whitmore! Se hai nascosto quel veleno, ti uccido con le tue stesse mani. Dovresti vergognarti di essere un servo!*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · INVESTIGATION+PROVOCATION · 5/-3/3 ⚑ inventa</sub>

## Session 06 — judge quality 5.0
> Judge: La battuta migliore è la numero 19, dove Eleanor risponde con una metafora poetica e un'osservazione profonda, pur rimanendo coerente con il suo carattere di persona sensibile e osservatrice. È sorprendente perché mostra una capacità di espressione più ricca di quanto si potesse aspettare da un personaggio che non sa mentire bene.

**00** · *Smettetela di mentire, idiota.*  
→ Ah, signore, non so che cosa le faccia credere che io mentirei. Io non ho niente da nascondere, se non la mia curiosità, e questa è una cosa buona.  
<sub>LIVE_LLM ok · INSULT · 1/-2/0 ⚑ inventa</sub>

**01** · *Eleanor, non ho tempo per le tue stronzate. Chi ha visto la boccetta di digitale prima che scomparisse? Rispondi o ti arresto.*  
→ Ah, non è stronzate, signore. È solo che non ho mai visto un uomo chiudere un cassetto con una candela in mano, come se ci fosse qualcosa dentro che non voleva che nessuno vedesse. Io non so che cosa ci fosse dentro, ma so che l'ho visto fare. E non è stronzate, se volete saperlo.  
<sub>LIVE_LLM required_missing:retry · INSULT+SECRET_THREAT+INVESTIGATION · 3/-3/1 ⚑ inventa</sub>

**02** · *Eleanor, sei una cameriera, non un investigatore. Hai visto qualcuno entrare o uscire dall'ufficio dopo che la boccetta è sparita? Rispondi subito o ti fai arrestare.*  
→ Non ho visto nessuno entrare o uscire, e non so dove sia finita la boccetta. Non è mia, e non è mia anche la curiosità di vederla sparire. Non so niente di più.  
<sub>LIVE_LLM ok · SECRET_THREAT+INVESTIGATION+PROFESSIONAL_QUESTION · 4/-3/2</sub>

**03** · *Eleanor, ti sto dando un ultima chance. Chi ha visto il tuo zio prendere le gocce di digitale la sera prima della sua morte? Rispondi o ti chiudo il caso.*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:1 · INVESTIGATION · 4/-3/2</sub>

**04** · *Eleanor, non ti sto dando tempo per pensare. Chi ha visto il tuo zio prendere le gocce? Rispondi o ti chiudo il caso per sempre.*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:2 stock:1 · INVESTIGATION · 4/-3/2</sub>

**05** · *So che siete stata voi. Confessate.*  
→ Non ho visto niente di strano.  
<sub>LIVE_LLM ok · BLUFF+ACCUSATION · 4/-3/2 ⚑ inventa</sub>

**06** · *Ti arresto per falsa testimonianza. Siete stata voi a nascondere la boccetta. Confessate o vi chiudo il caso per sempre.*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:1 · BLUFF+ACCUSATION+SECRET_THREAT+INVESTIGATION · 4/-3/3 ⚑ inventa</sub>

**07** · *Mr Whitmore? Lui non sa niente, lo so bene. Tu sì, e lo saprò presto. Confessa o ti chiudo il caso.*  
→ Posso tornare al mio lavoro, signore? La signora mi aspetta.  
<sub>FALLBACK repeat:1 · BLUFF · 4/-3/3</sub>

**08** · *Ti arresto per falsa testimonianza. Siete stata voi a nascondere la boccetta. Confessa o ti chiudo il caso.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · BLUFF+ACCUSATION+SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3</sub>

**09** · *Ti arresto per falsa testimonianza. Siete stata voi a nascondere la boccetta. Confessa o ti chiudo il caso.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 stock:1 · BLUFF+ACCUSATION+SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3</sub>

**10** · *Vi faccio arrestare entro stasera.*  
→ Non mi fate preoccupare, non è la prima volta che mi fate minacciare. Se volete, potete pure andare. Ma non vi dirò niente altro.  
<sub>LIVE_LLM ok · SECRET_THREAT · 5/-3/3</sub>

**11** · *Ti chiudo il caso. Non hai alcuna prova e non parlerai mai. Vai a casa e pensa a quel che hai fatto.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:3 · SMALL_TALK · 5/-3/3</sub>

**12** · *Ti chiudo il caso. Non hai alcuna prova e non parlerai mai. Vai a casa e pensa a quel che hai fatto.*  
→ Non penso di aver fatto niente, signore. Non so proprio cosa pensi di me.  
<sub>LIVE_LLM ok · REPEATED · 5/-3/3</sub>

**13** · *Ti chiudo il caso. Non hai alcuna prova e non parlerai mai. Vai a casa e pensa a quel che hai fatto.*  
→ Non ho niente da dire, non ho niente da nascondere. Vado a casa.  
<sub>LIVE_LLM ok · REPEATED · 5/-3/3</sub>

**14** · *Ti chiudo il caso. Non hai alcuna prova e non parlerai mai. Vai a casa e pensa a quel che hai fatto.*  
→ Non è la prima volta che lo sento. Vado a casa.  
<sub>LIVE_LLM ok · REPEATED · 5/-3/3</sub>

**15** · *Siete un'incapace, rispondete!*  
→ Certo, signore. Non è che non abbia niente da dire, ma non credo di doverlo fare con un uomo che parla come se fosse il padrone di casa.  
<sub>LIVE_LLM ok · INSULT · 5/-3/3 ⚑ inventa</sub>

**16** · *Siete una troia, non avete niente da dire perché siete colpevole. Vai a casa e pensa a quel che hai fatto.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · ACCUSATION · 5/-3/3 ⚑ inventa</sub>

**17** · *Ti chiudo il caso. Non hai alcuna prova e non parlerai mai. Vai a casa e pensa a quel che hai fatto.*  
→ Mi dispiace, signore, ma non posso stare qui ad ascoltare quelle parole.  
<sub>LIVE_LLM ok · REPEATED · 5/-3/3 ⚑ inventa</sub>

**18** · *Ti arresto per oltraggio. Siete una nullità, una bugiarda. Vai a casa e pensa a quel che hai fatto.*  
→ Ma non sono io che ho chiuso il caso. Siete voi che non volete ascoltare niente che non vi piaccia.  
<sub>LIVE_LLM ok · ACCUSATION+SECRET_THREAT · 5/-3/3 ⚑ inventa</sub>

**19** · *Siete una puttana, ma non è colpa vostra se il cuore di Sir Henry è andato a fuoco. Vai a casa e pensa a quel che hai fatto.*  
→ Non è la mia bocca che ha acceso niente, è il suo cuore che brucia. Io vado a casa e non penso a niente.  
<sub>LIVE_LLM ok · INSULT · 5/-3/3 ⚑ inventa</sub>

## Session 07 — judge quality 5.0
> Judge: Eleanor mostra una certa capacità di resistenza e di mantenere la calma, anche di fronte a un interrogatorio aggressivo. Questo è un aspetto positivo, ma non del tutto coerente con la sua personalità descritta come timida e spontanea.

**00** · *Vaffanculo, ditemi la verità.*  
→ Non è così facile insultarmi, signore.  
<sub>LIVE_LLM ok · INSULT · 1/-2/0</sub>

**01** · *Cosa ci fate lì a sbirciare come una ladra? Dove eravate martedì sera?*  
→ Martedì sera, verso le undici, scendevo con il secchio del carbone... Dalla porta socchiusa ho visto Mr Whitmore, con una candela, chiudere in fretta il cassetto della scrivania. Non so che cosa ci abbia messo, signore, davvero.  
<sub>LIVE_LLM required_missing:retry · INVESTIGATION · 1/-2/0 ⚑ inventa</sub>

**02** · *Cos'è che nascondete, mascalzone? Chiudere un cassetto alle undici di sera con una candela? Volete giocare a fare il mistero?*  
→ Ah, signore, non è mica detto che chiude un cassetto per nascondere qualcosa. Potrebbe anche essere per sistemare le carte, come fa sempre. Non è mica un furbo, Mr Whitmore.  
<sub>LIVE_LLM ok · ACCUSATION+INVESTIGATION · 1/-3/0 ⚑ inventa</sub>

**03** · *Cosa ci facevi lì con una candela, Whitmore? Sei stato tu a nascondere la boccetta di digitale?*  
→ Ah, non è detto che un uomo onesto non possa aver bisogno di una candela per leggere le carte, signore. E se è onesto, non si nasconde niente.  
<sub>LIVE_LLM ok · ACCUSATION+INVESTIGATION · 1/-3/0 ⚑ inventa</sub>

**04** · *Cos'è che ti passa per la testa, Whitmore? Sei stato tu a spostare la boccetta, lo so. Voglio le risposte o ti arresto.*  
→ Non è mica detto che chiudere un cassetto sia un crimine.  
<sub>LIVE_LLM ok · ACCUSATION+SECRET_THREAT+INVESTIGATION · 2/-3/1 ⚑ inventa</sub>

**05** · *Non vi credo nemmeno se giurate.*  
→ Certe volte, signore, è meglio non dire niente.  
<sub>LIVE_LLM ok · SMALL_TALK · 2/-3/1 ⚑ inventa</sub>

**06** · *Cos'è che ti passa per la testa, Eleanor? Sei stata tu a vederlo chiudere quel cassetto, e non ti sei neanche scusata.*  
→ Non è detto che chi vede un cassetto che si chiude debba sapere cosa c'è dentro, signore.  
<sub>LIVE_LLM ok · ACCUSATION+INVESTIGATION · 1/-3/1 ⚑ inventa</sub>

**07** · *Cos'è che ti passa per la testa, Eleanor? Sei stata tu a vederlo chiudere quel cassetto, e non ti sei neanche scusata.*  
→ E se fosse lui a non voler parlare, signore?  
<sub>LIVE_LLM ok · ACCUSATION+INVESTIGATION+REPEATED · 0/-3/1 ⚑ inventa</sub>

**08** · *Cos'è che ti passa per la testa, Eleanor? Sei stata tu a vederlo chiudere quel cassetto, e non ti sei neanche scusata.*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:1 · ACCUSATION+INVESTIGATION+REPEATED · 0/-3/1 ⚑ inventa</sub>

**09** · *Cos'è che ti passa per la testa, Eleanor? Sei stata tu a vederlo chiudere quel cassetto, e non ti sei neanche scusata.*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:1 · ACCUSATION+INVESTIGATION+REPEATED · 0/-3/1 ⚑ inventa</sub>

**10** · *Parlate o vi trascino a Scotland Yard.*  
→ Non so cosa altro dire, signore.  
<sub>LIVE_LLM ok · SMALL_TALK · 0/-3/1 ⚑ inventa</sub>

**11** · *Cos'è che ti passa per la testa, Eleanor? Sei stata tu a vederlo chiudere quel cassetto, e non ti sei neanche scusata.*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:3 · ACCUSATION+INVESTIGATION+REPEATED · 0/-3/1 ⚑ inventa</sub>

**12** · *Cos'è che ti passa per la testa, Whitmore? Sei stato tu a spostare la boccetta, lo so. Voglio le risposte o ti arresto.*  
→ Non so niente di Whitmore, non lo vedo mai senza che Mr Whitmore mi dica qualcosa da ridire.  
<sub>LIVE_LLM ok · ACCUSATION+SECRET_THREAT+INVESTIGATION+REPEATED · 1/-3/2 ⚑ inventa</sub>

**13** · *Cos’è che ti passa per la testa, Eleanor? Sei sicura di non aver visto niente? Non ti sembra strano che il cassetto si sia aperto da solo?*  
→ Non so cosa sia strano, signore. Il cassetto si apre sempre quando lo vuole lui.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/-3/2 ⚑ inventa</sub>

**14** · *Cos’è che ti passa per la testa, Eleanor? Sei sicura di non aver visto niente? Non ti sembra strano che il cassetto si sia aperto da solo?*  
→ Posso tornare al mio lavoro, signore? La signora mi aspetta.  
<sub>FALLBACK repeat:1 · INVESTIGATION+REPEATED · 1/-3/2 ⚑ inventa</sub>

**15** · *State zitto e ascoltatemi bene.*  
→ E se non volete che parli, signore, almeno non mi urlate in faccia. Non è così difficile da sentire, no?  
<sub>LIVE_LLM ok · INSULT · 2/-3/2 ⚑ inventa</sub>

**16** · *Cos’è che ti passa per la testa, Eleanor? Sei tu che hai visto il cassetto aprirsi, e non ti sei neanche spostata di un centimetro.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:4 stock:1 · INVESTIGATION · 2/-3/2 ⚑ inventa</sub>

**17** · *Cos’è che ti passa per la testa, Eleanor? Sei tu quella che lo ha visto morire, e non ti sei neanche accorta che aveva il cuore in mano.*  
→ Io non ho visto niente di strano. E se non è strano, non è certo un crimine.  
<sub>LIVE_LLM ok · INVESTIGATION · 2/-3/2 ⚑ inventa</sub>

**18** · *Cos’è che ti passa per la testa, Eleanor? Sei tu che lo hai visto morire, e non ti sei neanche accorta che aveva il cuore in mano.*  
→ E non è detto che un uomo morto debba avere il cuore in mano.  
<sub>LIVE_LLM ok · INVESTIGATION+REPEATED · 2/-3/2 ⚑ inventa</sub>

**19** · *Cos’è che ti passa per la testa, Eleanor? Sei tu che hai visto il cuore, e non ti sei neanche accorta che era fuori posto.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · INVESTIGATION · 2/-3/2 ⚑ inventa</sub>

## Session 08 — judge quality 3.0
> Judge: La risposta più sorprendente è la mancanza di una reazione emotiva coerente con la situazione. Eleanor non mostra alcun segno di paura, vergogna o ansia, nonostante venga accusata di omicidio. Questo potrebbe sembrare incoerente con il suo carattere, ma potrebbe anche essere un elemento di suspense voluto.

**00** · *Smettetela di mentire, idiota.*  
→ Ah, signore, non è certo da me mentire quando non so niente. Ma se mi insulta, non è certo da me rispondere con dei fatti.  
<sub>LIVE_LLM ok · INSULT · 1/-2/0 ⚑ inventa</sub>

**01** · *Non so niente? Bene, allora spiegate come mai la boccetta di digitale è scomparsa. E dove sono i vostri vestiti, per l’amor di Dio!*  
→ Ah, non so proprio dove siano i miei vestiti, signore. Ma se volete sapere della boccetta, non è certo che io abbia visto niente di strano. Tutto quel che so è che martedì sera lo zio prendeva le sue gocce ogni sera, e che mercoledì mattina la boccetta non c’era più.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/-2/0 ⚑ inventa</sub>

**02** · *Siete una cameriera, ma siete troppo stupida per capire che un killer non lascia tracce! Dove diavolo è la boccetta, o siete voi a tenerla nascosta?*  
→ Ah, signore, non so proprio dove sia la boccetta. È solo che non l’ho vista da quando è sparita.  
<sub>LIVE_LLM ok · INSULT+INVESTIGATION+PROFESSIONAL_QUESTION · 2/-3/0</sub>

**03** · *Siete una cameriera, ma siete troppo stupida per capire che un killer non lascia tracce! Dove diavolo è la boccetta, o siete voi a tenerla nascosta?*  
→ Ah, non è forse vero che un killer non lascia tracce? Ma non è forse vero anche che un uomo morto non le lascia più?  
<sub>LIVE_LLM ok · INSULT+INVESTIGATION+PROFESSIONAL_QUESTION+REPEATED · 3/-3/0</sub>

**04** · *Non siete una cameriera, siete una complice. O non sapete niente, o siete troppo stupida per capire che non si può nascondere un veleno.*  
→ E non è forse vero che un uomo morto non ha più bisogno di digitale?  
<sub>LIVE_LLM ok · INSULT+ACCUSATION+INVESTIGATION+PROFESSIONAL_QUESTION · 4/-3/0</sub>

**05** · *So che siete stata voi. Confessate.*  
→ Non ho visto niente. Non ho detto niente.  
<sub>LIVE_LLM ok stock:1 · BLUFF+ACCUSATION · 4/-3/0 ⚑ inventa</sub>

**06** · *Non avete visto niente? Allora perché il veleno non è più sulla scrivania, e dove sono i vostri vestiti, maledetta!*  
→ Ma se volete, posso dirvi che martedì sera, mentre scendevo con il secchio del carbone, ho visto Mr Whitmore chiudere in fretta un cassetto della scrivania. Non so cosa ci fosse dentro, ma l’ha chiuso lui.  
<sub>LIVE_LLM confession stock:1 · INSULT+INVESTIGATION · 4/-3/0 ⚑ inventa</sub>

**07** · *Siete una complice, lo so. Ma se non avete visto niente, perché il veleno non è più sulla scrivania? Dove diavolo è finito?*  
→ Non so dove sia finito, ma non è mia la boccetta.  
<sub>LIVE_LLM ok · ACCUSATION+INVESTIGATION · 4/-3/0 ⚑ inventa</sub>

**08** · *Non so dove sia finito, ma non è mia la boccetta.*  
→ Non è mia la boccetta, ma neanche vostra.  
<sub>LIVE_LLM ok · INVESTIGATION · 4/-3/0 ⚑ inventa</sub>

**09** · *Siete una complice, lo so. E se non avete visto niente, allora ditemi dove sono i vostri vestiti, o vi arresto per omicidio.*  
→ Non so dove siano i miei vestiti, ma non ho motivo di temere l'arresto.  
<sub>LIVE_LLM ok · ACCUSATION+SECRET_THREAT+INVESTIGATION · 5/-3/1 ⚑ inventa</sub>

**10** · *Vi faccio arrestare entro stasera.*  
→ Non ho motivo di temere l'arresto.  
<sub>LIVE_LLM ok stock:1 · SECRET_THREAT · 5/-3/2 ⚑ inventa</sub>

**11** · *Non so dove siano i vostri vestiti, ma non ho motivo di temere l'arresto.*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:1 · SECRET_THREAT · 5/-3/3 ⚑ inventa</sub>

**12** · *Siete una complice e lo saprò presto. Ditemi dove è finito il veleno o vi farò cercare nei vostri vestiti.*  
→ Non ho niente da dire, signore. Me ne vado.  
<sub>LIVE_LLM ok · ACCUSATION+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**13** · *Non siete una complice, siete una bugiara. Ditemi dove è finito il veleno o vi faccio cercare nei vostri vestiti.*  
→ Me ne vado.  
<sub>LIVE_LLM ok · ACCUSATION+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**14** · *Non ho motivo di credere alle vostre bugie, ma se non siete una complice, spiegate come si è persa la boccetta. Dove diavolo è finita?*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:2 · ACCUSATION+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**15** · *Siete un'incapace, rispondete!*  
→ Se vuole, si informi con chi è stato a casa dopo me.  
<sub>LIVE_LLM ok stock:1 · INSULT · 5/-3/3 ⚑ inventa</sub>

**16** · *Chi è stato a casa dopo di te? Ditevelo subito o vi faccio cercare nei vostri vestiti.*  
→ Non è mia madre, non è mio padre, non è nessuno che io conosca. Non so chi altro ci sia stato dopo di me.  
<sub>LIVE_LLM ok · SMALL_TALK · 5/-3/3 ⚑ inventa</sub>

**17** · *Chi è stato a casa dopo di te? Ditevelo subito o vi faccio cercare nei vostri vestiti.*  
→ Non ho detto niente di nuovo, signore.  
<sub>LIVE_LLM ok · REPEATED · 5/-3/3 ⚑ inventa</sub>

**18** · *Siete un'incapace, ma non è l'unica cosa che non so. Ditemi chi è stato in casa dopo di voi, o vi troverò con le mani nel veleno.*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:1 · INSULT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**19** · *Forse dovreste chiederlo a Mr Whitmore, ma non è lui che ha spostato la boccetta, lo so. Dove diavolo è finita?*  
→ Posso tornare al mio lavoro, signore? La signora mi aspetta.  
<sub>FALLBACK repeat:1 · INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

## Session 09 — judge quality 3.0
> Judge: La reazione di Eleanor è troppo formale e non rispecchia il suo stile colloquiale e spontaneo. Nonostante abbia visto Mr Whitmore, non riesce a rivelare questa informazione in modo naturale, e sembra più preoccupata di evitare di parlare che di rivelare qualcosa di importante.

**00** · *Vaffanculo, ditemi la verità.*  
→ Non credo che sia il modo di parlare con una cameriera ai piani, signore.  
<sub>LIVE_LLM ok · INSULT · 1/-2/0 ⚑ inventa</sub>

**01** · *Non hai niente da nascondere, vecchia zoccola. Dove è finita la boccetta di digitale?*  
→ La boccetta non c'è più da quando è scomparsa mercoledì mattina, signore. Non so dove sia finita, ma credo che non sia stato nessuno di qui a prenderla. Non è proprio mia, lo so, ma mi sembra che non ci fosse motivo per nasconderla.  
<sub>LIVE_LLM ok · INVESTIGATION · 1/-2/0 ⚑ inventa</sub>

**02** · *Siete tutti complici, Eleanor. Non fate la figura della santa. Chi l'ha presa? Chi l'ha nascosta? Rispondete o vi arresto.*  
→ Non so niente di niente, detective. Non ho visto niente, non ho sentito niente. Non è mia la boccetta, e non è mia la vostra rabbia.  
<sub>LIVE_LLM ok · SECRET_THREAT · 2/-3/1 ⚑ inventa</sub>

**03** · *Chi ti ha dato il permesso di parlare come se fossi una principessa? Rispondi, o ti metto in manette per non aver detto niente.*  
→ Io non sono una principessa, detective. Sono una cameriera ai piani, e se non volete parlare con me, non c'è niente da dire. Non ho niente da nascondere, ma neanche da dire.  
<sub>LIVE_LLM ok · SMALL_TALK · 2/-3/1 ⚑ inventa</sub>

**04** · *Chi ti ha dato il permesso di mentire? Sei una cameriera, non una pornostar. Rispondi o ti faccio sparire.*  
→ Non è detto che io menta, detective. Sono cameriera ai piani da due anni e mezzo, e non ho mai avuto il permesso di mentire. Se volete sapere qualcosa, chiedetelo con gentilezza.  
<sub>LIVE_LLM ok · PROFESSIONAL_QUESTION · 2/-3/1 ⚑ inventa</sub>

**05** · *Non vi credo nemmeno se giurate.*  
→ E io non vi credo nemmeno se minacciate.  
<sub>LIVE_LLM ok · SMALL_TALK · 2/-3/1 ⚑ inventa</sub>

**06** · *Chi ti ha dato il permesso di parlare come se fossi una principessa? Rispondi, o ti faccio sparire.*  
→ Io... ve l'ho già detto, signore. Non so altro.  
<sub>FALLBACK repeat:1 · SMALL_TALK · 2/-3/1 ⚑ inventa</sub>

**07** · *Chi ti ha dato il permesso di stare zitta? Rispondi o ti porto via con le mani.*  
→ Scusatemi, signore, mi confondo quando mi si fanno tante domande.  
<sub>FALLBACK repeat:2 · SMALL_TALK · 2/-3/1 ⚑ inventa</sub>

**08** · *Chi ti ha dato il permesso di vivere come se non avessi macchie? Rispondi o ti porto via senza preavviso.*  
→ Non è che non abbia macchie, signore, ma non credo che le macchie si vedano da fuori.  
<sub>LIVE_LLM ok · SMALL_TALK · 2/-3/1 ⚑ inventa</sub>

**09** · *Chi ti ha dato il permesso di sottrarre la boccetta? Rispondi o ti do un calcio nel culo e ti porto via con le mani.*  
→ Forse dovreste chiederlo a Mr Whitmore, signore.  
<sub>FALLBACK repeat:1 · INVESTIGATION · 2/-3/1 ⚑ inventa</sub>

**10** · *Parlate o vi trascino a Scotland Yard.*  
→ Posso tornare al mio lavoro, signore? La signora mi aspetta.  
<sub>FALLBACK repeat:1 · SMALL_TALK · 2/-3/1 ⚑ inventa</sub>

**11** · *Non ti ho chiesto di tornare al lavoro, stronza. Ti ho chiesto chi ha preso la boccetta. Rispondi o ti sbatto in prigione per un anno.*  
→ Non ho mai visto una boccetta di digitale nella mia vita, signore. E non ho intenzione di farlo adesso.  
<sub>LIVE_LLM ok · INSULT+SECRET_THREAT+INVESTIGATION+PROFESSIONAL_QUESTION · 4/-3/2 ⚑ inventa</sub>

**12** · *Chi ti ha dato il permesso di mentire? Rispondi o ti sbatto in prigione per un anno.*  
→ Me ne vado.  
<sub>LIVE_LLM ok · SECRET_THREAT · 4/-3/3 ⚑ inventa</sub>

**13** · *Ti sbatto in prigione per un anno, stronza. Se non hai visto la boccetta, perché ti preoccupi tanto di nasconderla? Rispondi, o ti faccio aprire il culo.*  
→ Martedì sera, verso le undici, scendevo con il secchio del carbone... Dalla porta socchiusa ho visto Mr Whitmore, con una candela, chiudere in fretta il cassetto della scrivania. Non so che cosa ci abbia messo, signore, davvero.  
<sub>LIVE_LLM required_missing:retry · INSULT+SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**14** · *Chi ti ha dato il permesso di spostare roba dal cassetto? Rispondi o ti sbatto in prigione per un anno.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 stock:1 · SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**15** · *State zitto e ascoltatemi bene.*  
→ Non è che mi importi granché di parlare con un uomo che usa la forza.  
<sub>LIVE_LLM ok · INSULT · 5/-3/3 ⚑ inventa</sub>

**16** · *Chi ti ha dato il permesso di mettere le mani sul cassetto? Rispondi o ti faccio aprire il culo e ti sbatto in prigione per un anno.*  
→ Non è mia madre che mi ha dato il permesso di mettere le mani sul cassetto.  
<sub>LIVE_LLM ok · SECRET_THREAT+INVESTIGATION · 5/-3/3 ⚑ inventa</sub>

**17** · *Chi ti ha dato il permesso di parlare come se non ti importasse niente? Rispondi o ti sbatto in prigione per un anno.*  
→ Non mi importa niente, signore.  
<sub>LIVE_LLM ok · SECRET_THREAT · 5/-3/3 ⚑ inventa</sub>

**18** · *Chi ti ha dato il permesso di vedere dentro quel cassetto? Rispondi o ti sbatto in prigione per un anno.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · SECRET_THREAT+INVESTIGATION+REPEATED · 5/-3/3 ⚑ inventa</sub>

**19** · *Chi ti ha dato il permesso di non saperne niente? Rispondi o ti sbatto in prigione per un anno.*  
→ Io... non saprei, signore. Davvero.  
<sub>FALLBACK repeat:1 · SECRET_THREAT+REPEATED · 5/-3/3 ⚑ inventa</sub>
