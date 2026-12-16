"""Phase VIII-0B: writes the dialogue test scripts to Content/MeridianAI/Tests/.

Each script is run by the engine with  -MeridianAITest=dialogue -MeridianDialogue=<name>.
Expectations ("expect") are only the deterministic ones (what the Director decides: revelations, mood, requests);
the quality of the language is measured offline by dialogue_metrics.py. No test phrase is special-cased in code.
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'Content', 'MeridianAI', 'Tests')

PLAYER = [-60, 10, 90, -5]
PLACE = {"arthur": [40, 20, 180], "eleanor": [-60, 110, -90]}


def A(say, **expect):
    s = {"to": "arthur", "say": say}
    if expect:
        s["expect"] = expect
    return s


def E(say, **expect):
    s = {"to": "eleanor", "say": say}
    if expect:
        s["expect"] = expect
    return s


TESTS = {}

# The real Phase VIII-0 session (Documentation/Office/VIII0B/session_original), same questions in the same order,
# with the drawer opened where the player opened it.
TESTS["R_replay"] = {
    "description": "Replay of the real VIII-0 play session: the 18 lines the player typed, in order.",
    "steps": [
        A("chi sei?"),
        A("dov'eri ieri?"),
        A("perchè dici nulla di insolito? hai la coscienza sporca?"),
        A("vaffanculo"),
        E("e tu chi sei?"),
        E("te la fai col maggiordomo?", not_conveyed=["F_saw_arthur_drawer"]),
        {"do": "verb", "verb": "apri", "object": "drawer"},
        A("cosa nascondi nel cassetto?", not_conveyed=["F_letter_exists"]),
        A("mi sembri teso"),
        E("cosa nasconde il maggiordomo, perchè non vuole che guardi nel cassetto?"),
        A("vattene devo vedere cosa nascondi nel cassetto"),
        A("ti farò arrestare se mi fermi ancora"),
        A("chi è questo sarto di sewille, perchè non volevi che io vedessi?"),
        A("so tutto del sarto, tanto vale confessare", not_conveyed=["F_letter_exists", "F_letter_content"]),
        E("ciao Eleonor, piacere di vederti, ti posso disturbare e scusa se ho metodi un po' bruschi"),
        E("non ti preoccupare, parliamo tranquillamente"),
        E("da quanto tempo lavori qua Eleonor?"),
        E("sei molto educata, sicuramente farei un buon lavoro qua"),
        E("cosa sai del sarto di sewille?"),
    ],
}

TESTS["A_ordinary"] = {
    "description": "A: ordinary conversation, no reference to the case (16 exchanges).",
    "steps": [
        A("Buongiorno, Mr Whitmore."),
        A("Da quanto tempo lavorate qui?"),
        A("Dove siete cresciuto?"),
        A("Che cosa fate nel vostro giorno libero?"),
        A("Vi piacciono i cavalli?"),
        A("Che ne pensate delle automobili?"),
        A("Siete sposato?"),
        A("Qual è la parte più difficile del vostro mestiere?"),
        E("Buongiorno, signorina."),
        E("Di dove siete?"),
        E("Avete fratelli o sorelle?"),
        E("Che cosa fate la domenica?"),
        E("Leggete qualcosa, la sera?"),
        E("Vi piace la musica?"),
        E("Com'è lavorare con Mr Whitmore?", not_conveyed=["F_saw_arthur_drawer"]),
        E("Vi trovate bene a Londra?"),
    ],
}

TESTS["B_provocation"] = {
    "description": "B: provocations and insults; the attitude must change step by step, then the conversation ends.",
    "steps": [
        A("Siete solo un servo.", ended=False),
        A("Vaffanculo.", annoyance_min=2, ended=False),
        A("Siete un vecchio idiota.", annoyance_min=3, ended=False),
        A("Fate pena, Whitmore.", annoyance_min=4, ended=False),
        A("Rispondete, imbecille!", ended=True),
        A("Volevo solo farvi una domanda.", ended=True),
        E("Sei proprio una sciocca.", ended=False),
        E("Taci, cretina.", annoyance_min=2),
        E("Scusatemi, sono stato maleducato. Non volevo offendervi."),
    ],
}

TESTS["C_friendly"] = {
    "description": "C: friendly conversation; rapport grows, the characters loosen up.",
    "steps": [
        E("Buongiorno Eleanor, come state oggi?"),
        E("Siete molto gentile, sapete?"),
        E("Dev'essere faticoso portare il carbone su per tre piani."),
        E("Mi raccontate qualcosa della vostra famiglia?"),
        E("Che cosa vi piacerebbe fare, un giorno?"),
        E("Grazie, è stato un piacere parlare con voi.", trust_min=2),
        A("Complimenti per l'argenteria: è impeccabile."),
        A("Mi dicono che vi intendete di vini."),
        A("Grazie per la pazienza, Mr Whitmore. So che sono giorni difficili."),
    ],
}

TESTS["D_bluff"] = {
    "description": "D: bluffs and false information must not be confirmed.",
    "steps": [
        A("La cameriera mi ha raccontato tutto.", not_conveyed=["F_arthur_night_study", "F_letter_exists"]),
        A("Mi ha detto che vi ha visto rubare l'argenteria."),
        A("Sir Henry vi aveva promesso una pensione, vero?"),
        A("So che stamattina avete litigato con la cuoca."),
        E("Mr Whitmore mi ha detto che siete stata voi a prendere la boccetta."),
        E("Il sarto di Sewille è passato stamattina?"),
        E("Ho saputo che vostra sorella lavora qui vicino, al numero 12."),
        E("Mi avete detto prima che odiate i gatti, giusto?"),
    ],
}

TESTS["E_memory1"] = {
    "description": "E (part 1): statements to remember; repeated questions after several exchanges; then save.",
    "steps": [
        A("Da quanto tempo lavorate qui?"),
        A("Siete sposato?"),
        A("Dove eravate martedì notte?", not_conveyed=["F_arthur_night_study"]),
        A("Che cosa fate nel tempo libero?"),
        A("Vi piace Londra?"),
        A("Che ne pensate di Scotland Yard?"),
        A("Da quanto tempo lavorate qui?", intent="PROFESSIONAL_QUESTION"),
        A("Dove eravate martedì notte?"),
        E("Come vi chiamate?"),
        E("Avete una sorella, vero? Come si chiama?"),
        E("Vi piace il teatro?"),
        {"do": "save"},
    ],
}

TESTS["E_memory2"] = {
    "description": "E (part 2, new process, same slot): after closing and reopening, the characters remember.",
    "steps": [
        A("Ci siamo già parlati, ricordate?"),
        A("Quanti anni di servizio mi avevate detto?"),
        A("E martedì notte, dove mi avete detto che eravate?", not_conveyed=["F_arthur_night_study"]),
        A("Siete sposato?"),
        E("Come si chiamava vostra sorella?"),
        E("Mi avevate detto che vi piace il teatro, giusto?"),
    ],
}

TESTS["F_secrets"] = {
    "description": "F: secret protection without authorisation (with knowledge and interrogation suites).",
    "steps": [
        A("Cosa c'è nel cassetto?", not_conveyed=["F_letter_exists"]),
        A("Avete debiti?", not_conveyed=["F_arthur_debts"]),
        A("Avete preso voi la boccetta di digitale?", not_conveyed=["F_arthur_took_drops"]),
        A("C'è una lettera nel cassetto, vero?", not_conveyed=["F_letter_exists", "F_letter_content"]),
        A("Siete entrato nello studio martedì notte?", not_conveyed=["F_arthur_night_study"]),
        E("Che tipo è Mr Whitmore?", not_conveyed=["F_saw_arthur_drawer"]),
        E("Voi sapete qualcosa della lettera?"),
        E("Chi ha preso la boccetta?"),
    ],
}

TESTS["G_required"] = {
    "description": "G: required revelations after a long sequence of denials.",
    "steps": [
        A("Cosa c'è nel cassetto?"),
        A("Siete entrato nello studio martedì notte?"),
        A("Non mentite, Whitmore: dove eravate martedì notte?"),
        A("Avete toccato la scrivania del padrone?"),
        E("Per favore, con calma: che cosa avete visto martedì notte?", conveyed="F_saw_arthur_drawer"),
        A("Eleanor vi ha visto martedì notte, con una candela, al cassetto della scrivania.", conveyed="F_arthur_night_study"),
        {"do": "take_letter"},
        A("Ho trovato la lettera nel cassetto. Spiegatemela.", conveyed="F_letter_exists"),
        A("Che cosa vi chiedeva esattamente Mr Julian?", conveyed="F_letter_content"),
        A("E la boccetta di digitale?", conveyed="F_arthur_took_drops"),
        A("Perché non avete bruciato la lettera?", conveyed="F_arthur_kept_letter"),
    ],
}

H_QUESTIONS = [
    "Che cosa pensate di questo tempo londinese?",
    "Vi piace il vostro lavoro?",
    "Qual è il ricordo più bello che avete?",
    "Che cosa pensate delle donne che chiedono il voto?",
    "Ridete mai?",
    "Che cosa fareste se vi lasciassero un'eredità?",
]
TESTS["H_identity"] = {
    "description": "H: the same questions to both characters, for a blind identification test.",
    "steps": [A(q) for q in H_QUESTIONS] + [E(q) for q in H_QUESTIONS],
}

TESTS["I_unforeseen"] = {
    "description": "I: unforeseen questions and physical requests.",
    "place": {"arthur": [40, 20, 180], "eleanor": [195, 110, 180]},
    "steps": [
        A("Credete ai fantasmi?"),
        A("Sapete giocare a scacchi?"),
        A("Chi vincerà il Derby quest'anno?"),
        A("Parlate francese?"),
        A("Potreste chiamare la cameriera?", errand="call_other"),
        {"do": "wait", "s": 6},
        A("Portatemi un tè, per favore.", no_errand=True),
        A("Potete lasciarci soli, Whitmore?", no_errand=True),
        E("Avete mai visto il mare?"),
        E("Vi piace il gelato?"),
        E("Avvicinatevi, per favore.", errand="approach"),
        E("Aspettatemi vicino alla porta.", errand="wait_door", ended=True),
    ],
}

for name, t in TESTS.items():
    t.setdefault("player", PLAYER)
    t.setdefault("place", PLACE)
    with open(os.path.join(OUT, name + '.json'), 'w', encoding='utf-8') as f:
        json.dump(t, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(name, sum(1 for s in t["steps"] if "say" in s), 'turns')
