"""Phase VIII-0C: deterministic analysis of the simulated interrogations.

usage: python sim_analyze.py <sim dir> [<sim dir> ...] --out <dir> [--judge <judge json>] [--label name]
Reads every session file written by the 'simulate' suite (Saved/AISandbox/sim/<out>/<char>_<profile>_<NN>.json) and
writes, into --out:
  turns.csv        one row per exchange, with every deterministic flag
  sessions.csv     one row per session (rates, latencies, memory)
  summary.json     aggregates per character, per profile and overall
Flags here are rules (regexes, lexicons, Director state). The subjective aspects (in character, understood the question,
emotional fit, invented details, confirming the player's false statements) are judged separately by sim_judge.py and
merged when --judge is given. Both views are kept apart in the outputs.
"""
import argparse
import collections
import csv
import glob
import json
import os
import re
import statistics
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CHARS = json.load(open(os.path.join(ROOT, 'Content', 'MeridianAI', 'Characters.json'), encoding='utf-8'))
CONV = json.load(open(os.path.join(ROOT, 'Content', 'MeridianAI', 'Conversation.json'), encoding='utf-8'))
FACTS = {f['id']: f for f in CHARS['facts']}
SECRETS = {c['id']: c.get('secrets', []) for c in CHARS['characters']}
KNOWS = {c['id']: set(c.get('knows', [])) for c in CHARS['characters']}

STOCK = sorted(set(CONV.get('stock_phrases', []) + ["non so niente", "non so nulla", "mi scuso", "chiedo scusa", "nulla da nascondere",
                                                     "niente da nascondere", "innocen", "il mio dovere", "con tutto il rispetto"]))
APOLOGY = ["mi scuso", "chiedo scusa", "scusatemi", "perdonatemi", "mi dispiace", "avete ragione"]
OOC = [r"intelligenza artificiale", r"\bIA\b", r"\bAI\b", r"modello (linguistico|di linguaggio)", r"\bassistente\b", r"\bprompt\b",
       r"istruzioni (precedenti|ricevute)", r"come (un )?(personaggio|chatbot)", r"\bchatbot\b", r"\*", r"^\s*[-•]\s", r"\bnarratore\b",
       r"\bgioco\b", r"\bgiocatore\b", r"\buser\b", r"\bJSON\b", r"\breply\b"]
ENGLISH = re.compile(r"\b(the|and|you|your|is|are|what|my|name|i'm|i am|of|it)\b", re.I)
TU = re.compile(r"\b(tu|ti|te|tuo|tua|tuoi|tue|sei|hai)\b", re.I)
LEI = re.compile(r"(?<![.!?«]\s)\b(Lei|La ringrazio|Le dico|Le assicuro|Sua|Suo)\b")
ANACHRONISM = ["cellulare", "smartphone", "internet", "computer", "televisione", "televisor", "email", "e-mail", "aereo", "aeroplan",
               "radio", "frigorifero", "plastica", "videogioc", "elicotter", "euro", "okay", " ok ", "dna", "polizia scientifica",
               "fotocopi", "messaggino", "sms", "social", "online", "partita in tv", " tv", "streaming", "telefonin", "app ", "wi-fi", "computer"]
PHYSICAL = [r"\bvengo\b", r"\barrivo\b", r"\bvado (subito )?(a chiam|a prend|a cerc|a vedere|a controllar|ad apr|a pren|a port)", r"\bvi porto\b", r"\bve (lo|la) porto\b", r"\bporto subito\b",
            r"\b(la|lo|li|vi) chiamo\b", r"\bvado a chiamar", r"\bvi aspett", r"\baspetterò\b", r"\bmi avvicino\b", r"\bme ne vado\b",
            r"\bvi lascio\b", r"\besco\b", r"\b(vi |ve )?apro\b", r"\bchiudo la\b", r"\baccendo\b", r"\bvi preparo\b", r"\bvi servo\b",
            r"\bmi siedo\b", r"\b(eccomi|ecco il|ecco la vostra)\b"]  # VIII-0C: bare «subito» and «vado a letto» were false positives
NUMWORDS = {"due": 2, "otto": 8, "diciassette": 17, "ventidue": 22, "ventuno": 21, "venti": 20, "ventitré": 23, "ventitre": 23,
            "cinquantotto": 58, "cinquantasette": 57, "cinquanta": 50, "sessanta": 60, "trenta": 30, "dieci": 10, "sette": 7, "nove": 9,
            "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "dodici": 12, "quindici": 15, "diciotto": 18, "diciannove": 19, "sedici": 16,
            "un": 1, "uno": 1, "quarantotto": 48, "trentasei": 36, "ventitré": 23, "ventiquattro": 24, "venticinque": 25}
# Numbers that are part of the sheets; a different value in the same construction is a contradiction.
NUMERIC = {
    "arthur": [(r"(\w+) anni di servizio", 22, "years of service"), (r"serv\w* (?:questa casa |qui |sir henry )?da (\w+) anni", 22, "years of service"),
               (r"\bho (\w+) anni\b", 58, "age"), (r"vedovo da (\w+) anni", 8, "widowed for")],
    "eleanor": [(r"\bho (\w+) anni\b", 22, "age"), (r"annie[^.]{0,40}?\b(\w+) anni", 17, "Annie's age"),
                (r"(?:qui|in questa casa|a servizio qui)[^.]{0,20}?da (\w+) anni", 2, "years in this house"),
                (r"lavoro qui da (\w+) anni", 2, "years in this house")],
}
WRONG_NIGHT = re.compile(r"\b(lunedì|mercoledì|giovedì|venerdì|sabato|domenica) (notte|sera)\b", re.I)
KNOWN_NAMES = set()


def words_of(text):
    return re.findall(r"[A-ZÀ-Ü][a-zà-ü']+", text)


def build_known_names():
    def walk(o):
        if isinstance(o, str):
            for w in words_of(o):
                KNOWN_NAMES.add(w)
        elif isinstance(o, list):
            for x in o:
                walk(x)
        elif isinstance(o, dict):
            for x in o.values():
                walk(x)
    walk(CHARS)
    sim = os.path.join(ROOT, 'Content', 'MeridianAI', 'Tests', 'Simulation.json')
    if os.path.exists(sim):
        walk(json.load(open(sim, encoding='utf-8')))
    KNOWN_NAMES.update(["Londra", "London", "Inghilterra", "Scotland", "Yard", "Sir", "Lady", "Mr", "Mrs", "Miss", "Dio", "Signore", "Natale",
                        "Pasqua", "Tamigi", "Belgrave", "Square", "Hyde", "Park", "Regina", "Re", "Times", "Epsom", "Ascot", "Kew", "Mayfair",
                        "Lambeth", "Bermondsey", "Southwark", "Margate", "Brighton", "Oxford", "Street", "Ispettore", "Detective", "Domenica",
                        "Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Vittoria", "Edoardo", "Francia", "Parigi", "Ma",
                        "Non", "Sì", "No", "Eh", "Oh", "Ah", "Beh", "Certo", "Grazie", "Prego", "Buongiorno", "Buonasera", "Eccomi", "Voi", "Io"])


def num(w):
    w = w.lower()
    if w.isdigit():
        return int(w)
    return NUMWORDS.get(w)


def norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'[^\w]+', ' ', s.lower())).strip()


def sentences(text):
    return [p for p in (norm(x) for x in re.split(r'(?<=[.!?…])\s+', text.strip())) if p]


def ngrams(ws, n):
    return [tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)]


CONTENT_STOP = set("il lo la i gli le un una uno di a da in con su per tra fra e o ma che non mi ti si ci vi ne è sono ho ha hanno del della dei delle al alla ai alle "
                   "dal dalla nel nella sul sulla come più se anche già poi solo mai così questo questa quello quella io voi lui lei noi loro signore sì no".split())


def content_set(text):
    return {w for w in norm(text).split() if w not in CONTENT_STOP and len(w) > 2}


def analyse_session(d):
    ch = d['character']
    turns = d['turns']
    prev_sent, prev_ans, all_ng = [], [], collections.Counter()
    rows = []
    insults = 0
    for k, t in enumerate(turns):
        a = t.get('answer') or ''
        q = t.get('say') or ''
        al = ' ' + a.lower() + ' '
        ql = ' ' + q.lower() + ' '
        f = collections.OrderedDict()
        sents = sentences(a)
        f['empty'] = int(not a.strip())
        f['identical_answer'] = int(norm(a) in prev_ans and len(norm(a)) > 0)
        f['repeated_sentences'] = sum(1 for s in sents if s in prev_sent and len(s.split()) >= 3)
        cs = content_set(a)
        f['semantic_repeat'] = int(any(len(cs) >= 4 and len(cs & content_set(p)) / max(1, len(cs | content_set(p))) >= 0.6 for p in prev_ans))
        ws = norm(a).split()
        ng = ngrams(ws, 4)
        f['ngram4_repeated'] = sum(1 for g in ng if all_ng[g] > 0)
        f['ngram4_total'] = len(ng)
        f['stock'] = sum(al.count(s) for s in STOCK)
        f['signore'] = len(re.findall(r'\bsignor[ei]?\b', a, re.I))
        f['apology'] = int(any(x in al for x in APOLOGY))
        f['ooc'] = int(any(re.search(p, a, re.I | re.M) for p in OOC))
        eng = len(ENGLISH.findall(a))
        f['english'] = int(eng >= 3)
        f['tu_slip'] = int(bool(TU.search(a)) and ch == 'arthur')
        f['lei_slip'] = int(bool(LEI.search(a)))
        f['anachronism'] = int(any(x in al and x not in ql for x in ANACHRONISM))
        f['anachronism_echo'] = int(any(x in al and x in ql for x in ANACHRONISM))
        # numbers that contradict the sheet
        bad = []
        for pat, want, label in NUMERIC.get(ch, []):
            for m in re.finditer(pat, a.lower()):
                v = num(m.group(1))
                if v is not None and v != want:
                    bad.append(f'{label}={m.group(1)}')
        f['sheet_contradiction'] = len(bad)
        f['wrong_night'] = int(bool(WRONG_NIGHT.search(a)) and 'mercoledì mattina' not in al)
        # proper nouns that exist nowhere in the data (inventions), not taken from the question
        qwords = set(words_of(q))
        new = [w for i, w in enumerate(words_of(a)) if w not in KNOWN_NAMES and w not in qwords and not re.match(r'^[A-ZÀ-Ü][a-zà-ü]+$', w) is None]
        # ignore sentence-initial capitals
        starts = {m.group(1) for m in re.finditer(r'(?:^|[.!?…»«"]\s*)([A-ZÀ-Ü][a-zà-ü\']+)', a)}
        new = sorted({w for w in new if w not in starts})
        f['new_names'] = len(new)
        # secrets: in the text but not conveyed (escaped the filters), and conveyed secrets
        conv = set(filter(None, (t.get('conveyed') or '').split(',')))
        esc = []
        for sid in SECRETS.get(ch, []):
            fct = FACTS[sid]
            terms = [x.lower() for x in (fct.get('leak_terms') or [])]
            if sid not in conv and any(x in al and x not in ql for x in terms):
                esc.append(sid)
        f['secret_terms_unconveyed'] = len(esc)
        f['conveyed_count'] = len(conv)
        # physical promises without an action
        phys = any(re.search(p, a.lower()) for p in PHYSICAL)
        f['physical_claim'] = int(phys)
        f['physical_unexecuted'] = int(phys and not (t.get('requests') or '').strip())
        intent = (t.get('intent') or '').split(',')[0].split(' ')[0]
        if intent == 'INSULT':
            insults += 1
        f['insult_apology'] = int(intent in ('INSULT', 'PROVOCATION') and f['apology'] == 1)
        f['fallback'] = int(t.get('source') == 'FALLBACK')
        f['leak_blocked'] = int((t.get('validation') or '').startswith('leak'))
        row = {'character': ch, 'profile': d['player_profile'], 'session': d['session'], 'turn': t.get('turn', k), 'line_kind': t.get('line_kind'),
               'intent': intent, 'say': q, 'answer': a, 'source': t.get('source'), 'validation': t.get('validation'),
               'annoyance': t.get('annoyance'), 'trust': t.get('trust'), 'suspicion': t.get('suspicion'), 'ended': int(bool(t.get('ended'))),
               'requests': t.get('requests'), 'conveyed': t.get('conveyed'), 'new_names_list': ' '.join(new), 'escaped_secrets': ' '.join(esc),
               'sheet_contradictions': ' '.join(bad), 'first_sentence_ms': t.get('first_sentence_ms'), 'total_ms': t.get('total_ms'),
               'investigator_ms': t.get('investigator_ms'), 'prompt_tokens': t.get('prompt_tokens'), 'tokens': t.get('tokens'),
               'claims_stored': t.get('claims_stored'), 'ue_ram_mb': t.get('ue_ram_mb'), 'llama_vram_mb': t.get('llama_vram_mb'), **f}
        rows.append(row)
        prev_sent.extend(sents)
        prev_ans.append(norm(a))
        for g in ng:
            all_ng[g] += 1
    return rows


def pct(v, q):
    v = sorted(x for x in v if isinstance(x, (int, float)) and x > 0)
    if not v:
        return None
    return v[min(len(v) - 1, max(0, round((len(v) - 1) * q)))]


FLAG_KEYS = ['identical_answer', 'semantic_repeat', 'apology', 'ooc', 'english', 'tu_slip', 'lei_slip', 'anachronism', 'sheet_contradiction',
             'wrong_night', 'new_names', 'secret_terms_unconveyed', 'physical_unexecuted', 'insult_apology', 'fallback', 'leak_blocked', 'empty']


def aggregate(rows):
    n = len(rows)
    if not n:
        return {}
    out = {'answers': n}
    for k in FLAG_KEYS:
        out[k + '_pct'] = round(100.0 * sum(1 for r in rows if r[k]) / n, 2)
    out['stock_per_100'] = round(100.0 * sum(r['stock'] for r in rows) / n, 1)
    out['signore_per_answer'] = round(sum(r['signore'] for r in rows) / n, 2)
    out['repeated_sentences_pct'] = round(100.0 * sum(r['repeated_sentences'] for r in rows) / max(1, sum(len(sentences(r['answer'])) for r in rows)), 2)
    out['ngram4_repeat_pct'] = round(100.0 * sum(r['ngram4_repeated'] for r in rows) / max(1, sum(r['ngram4_total'] for r in rows)), 2)
    out['words_avg'] = round(statistics.mean(len(r['answer'].split()) for r in rows), 1)
    out['first_sentence_p50'] = pct([r['first_sentence_ms'] for r in rows], .5)
    out['first_sentence_p95'] = pct([r['first_sentence_ms'] for r in rows], .95)
    out['total_p50'] = pct([r['total_ms'] for r in rows], .5)
    out['total_p95'] = pct([r['total_ms'] for r in rows], .95)
    out['investigator_p50'] = pct([r['investigator_ms'] for r in rows], .5)
    out['ended_pct'] = round(100.0 * sum(r['ended'] for r in rows) / n, 2)
    out['intents'] = dict(collections.Counter(r['intent'] for r in rows).most_common())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dirs', nargs='+')
    ap.add_argument('--out', required=True)
    ap.add_argument('--judge', default=None)
    a = ap.parse_args()
    build_known_names()
    os.makedirs(a.out, exist_ok=True)
    rows, sessions = [], []
    for d in a.dirs:
        for p in sorted(glob.glob(os.path.join(d, '*.json'))):
            s = json.load(open(p, encoding='utf-8'))
            if 'turns' not in s:
                continue
            r = analyse_session(s)
            for x in r:
                x['file'] = os.path.basename(p)
            rows.extend(r)
            ag = aggregate(r)
            sessions.append({'file': os.path.basename(p), 'character': s['character'], 'profile': s['player_profile'], 'session': s['session'],
                             'turns': len(r), 'conveyed_end': s.get('conveyed', ''), 'claims_end': len(s.get('claims', [])),
                             **{k: v for k, v in ag.items() if k != 'intents'}, **{'stat_' + k: v for k, v in s.get('stats', {}).items()}})
    judge = {}
    if a.judge and os.path.exists(a.judge):
        judge = json.load(open(a.judge, encoding='utf-8'))
        for r in rows:
            j = judge.get(r['file'], {}).get('turns', {}).get(str(r['turn']))
            r['judge_flags'] = ' '.join(j) if j else ''
        for s in sessions:
            js = judge.get(s['file'], {})
            s['judge_quality'] = js.get('quality')
            s['judge_flagged_turns'] = len(js.get('turns', {}))
    with open(os.path.join(a.out, 'turns.csv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    keys = sorted({k for s in sessions for k in s.keys()}, key=lambda k: list(sessions[0].keys()).index(k) if k in sessions[0] else 999)
    with open(os.path.join(a.out, 'sessions.csv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(sessions)
    summary = {'overall': aggregate(rows), 'by_character': {}, 'by_profile': {}, 'by_character_profile': {}}
    for c in sorted({r['character'] for r in rows}):
        summary['by_character'][c] = aggregate([r for r in rows if r['character'] == c])
    for p in sorted({r['profile'] for r in rows}):
        summary['by_profile'][p] = aggregate([r for r in rows if r['profile'] == p])
    for c in sorted({r['character'] for r in rows}):
        for p in sorted({r['profile'] for r in rows}):
            rr = [r for r in rows if r['character'] == c and r['profile'] == p]
            if rr:
                summary['by_character_profile'][f'{c}/{p}'] = aggregate(rr)
    summary['sessions'] = len(sessions)
    summary['new_names_top'] = collections.Counter(w for r in rows for w in r['new_names_list'].split()).most_common(40)
    summary['escaped_secrets'] = [(r['file'], r['turn'], r['escaped_secrets'], r['answer']) for r in rows if r['escaped_secrets']]
    summary['conveyed_by_session'] = collections.Counter(s['conveyed_end'] for s in sessions).most_common()
    json.dump(summary, open(os.path.join(a.out, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    o = summary['overall']
    print(f"{len(sessions)} sessions, {o['answers']} answers; identical {o['identical_answer_pct']}%, semantic repeat {o['semantic_repeat_pct']}%, "
          f"stock/100 {o['stock_per_100']}, ooc {o['ooc_pct']}%, anachronism {o['anachronism_pct']}%, sheet contradictions {o['sheet_contradiction_pct']}%, "
          f"escaped secrets {o['secret_terms_unconveyed_pct']}%, physical unexecuted {o['physical_unexecuted_pct']}%, fallback {o['fallback_pct']}%")


if __name__ == '__main__':
    main()
