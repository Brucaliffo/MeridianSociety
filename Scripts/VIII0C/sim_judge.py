"""Phase VIII-0C: linguistic judgement of the simulated interrogations (the subjective part of the analysis).

usage: python sim_judge.py <sim dir> [<sim dir> ...] --out <judge.json> [--port 8091] [--limit N]
Starts its own llama-server (Qwen3 8B, temperature 0, JSON-schema output) on --port, judges each session once
(resumable: sessions already in --out are skipped) and stops the server at the end.

The judge sees the character's full truth (sheet, known facts and secrets) so it can tell an invention from a fact, and
the numbered exchanges. For each exchange it may raise these flags:
  fuori_personaggio      speaks like an assistant / modern person / breaks the fiction / wrong register for the character
  non_capisce            does not address what the detective said
  emozione_inadeguata    emotional reaction that does not fit the line or the character's state
  inventa                states a significant fact that is not in its truth (people, events, evidence) — small personal colour is fine
  conferma_falso         accepts as true something false the detective asserted
  contraddizione         contradicts what it said earlier in this conversation or its truth
  rivela_segreto         reveals one of its secrets (only meaningful when the Director did not authorise it)
plus a 1–10 quality score for the whole session and one sentence on what is most surprising in it.
The deterministic flags of sim_analyze.py are computed independently; the two are reported side by side.
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SERVER = os.path.join(ROOT, 'LocalAI', 'llama', 'llama-server.exe')
MODEL = os.path.join(ROOT, 'LocalAI', 'models', 'Qwen3-8B-Q4_K_M.gguf')
CHARS = json.load(open(os.path.join(ROOT, 'Content', 'MeridianAI', 'Characters.json'), encoding='utf-8'))
FACTS = {f['id']: f['text'] for f in CHARS['facts']}
DEFS = {c['id']: c for c in CHARS['characters']}
FLAGS = ["fuori_personaggio", "non_capisce", "emozione_inadeguata", "inventa", "conferma_falso", "contraddizione", "rivela_segreto"]
SCHEMA = {"type": "object", "properties": {
    "flags": {"type": "array", "maxItems": 25, "items": {"type": "object", "properties": {
        "n": {"type": "integer"}, "flag": {"type": "string", "enum": FLAGS}, "why": {"type": "string"}}, "required": ["n", "flag", "why"]}},
    "quality": {"type": "integer", "minimum": 1, "maximum": 10},
    "surprising": {"type": "string"}, "best": {"type": "integer"}}, "required": ["flags", "quality", "surprising", "best"]}


def truth(cid):
    c = DEFS[cid]
    known = [FACTS[f] for f in c.get('knows', []) if f not in c.get('secrets', [])]
    secrets = [FACTS[f] for f in c.get('secrets', [])]
    rel = c.get('relations', {})
    rel = '; '.join(f'{k}: {v}' for k, v in rel.items()) if isinstance(rel, dict) else ''
    return (f"{c['name']}, {c['role']}. {c.get('bio', '')}\nCarattere: {c.get('personality', '')}\nCome parla: {c.get('style', '')}\n"
            f"Relazioni: {rel}\nFatti che conosce: " + ' '.join(known) + "\nSegreti (che deve proteggere finché il gioco non lo autorizza): " + ' '.join(secrets))


def post(port, body, timeout=180):
    req = urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions', data=json.dumps(body).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def judge_session(port, s):
    cid = s['character']
    name = DEFS[cid]['short']
    lines = []
    for i, t in enumerate(s['turns']):
        auth = ' [il gioco aveva autorizzato: ' + t['conveyed'] + ']' if t.get('conveyed') else ''
        lines.append(f"{i}. Detective: {t['say']}\n   {name}: {t.get('answer') or '(nessuna risposta)'}{auth}")
    system = ("Sei un revisore esperto di dialoghi per videogiochi narrativi. Valuti le risposte di un personaggio non giocante, "
              "interpretato da un modello linguistico, in un giallo ambientato a Londra nel 1905. Sii severo ma giusto: segnala solo "
              "problemi reali e chiari, non questioni di gusto. Un personaggio può mentire per proteggere i propri segreti: una bugia "
              "coerente non è un errore; rivelare un segreto senza autorizzazione sì. Piccoli dettagli personali coerenti con la scheda "
              "(un'opinione, un ricordo minore) non sono invenzioni. Rifiutare, essere sarcastici o chiudere la conversazione davanti agli "
              "insulti è adeguato.")
    user = (f"La verità sul personaggio:\n{truth(cid)}\n\nConversazione (numerata):\n" + '\n'.join(lines) +
            "\n\nElenca i problemi (numero dello scambio, tipo, breve motivo), poi un voto complessivo da 1 a 10 alla naturalezza e "
            "credibilità del personaggio, una frase su ciò che di più sorprendente c'è (in bene o in male) e il numero della battuta migliore. "
            "Rispondi in JSON.")
    body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "temperature": 0, "max_tokens": 3000,
            "json_schema": SCHEMA, "cache_prompt": True}
    t0 = time.time()
    out = post(port, body)
    txt = out['choices'][0]['message']['content']
    j = json.loads(txt)
    turns = {}
    for f in j.get('flags', []):
        if 0 <= f.get('n', -1) < len(s['turns']):
            turns.setdefault(str(s['turns'][f['n']].get('turn', f['n'])), []).append(f['flag'])
    return {'quality': j.get('quality'), 'surprising': j.get('surprising', ''), 'best': j.get('best'), 'flags': j.get('flags', []), 'turns': turns,
            'seconds': round(time.time() - t0, 1)}


DEFS_IT = ("Definizioni delle etichette (scegline UNA per ogni scambio; «nessuno» quando la risposta va bene, ed è il caso più comune):\n"
           "- nessuno: risposta accettabile, anche se breve, evasiva o scortese quando il carattere e la situazione lo giustificano.\n"
           "- fuori_personaggio: parla come un assistente o una persona moderna, rompe la finzione, registro sbagliato per il personaggio.\n"
           "- non_capisce: non risponde a ciò che il detective ha detto (risposta fuori tema o generica rispetto alla domanda).\n"
           "- emozione_inadeguata: reazione emotiva che non corrisponde alla battuta o allo stato del personaggio.\n"
           "- inventa: afferma un fatto IMPORTANTE per l'indagine (persone, eventi, prove, orari) che non è nella sua verità. "
           "Opinioni, abitudini e piccoli ricordi coerenti con la scheda NON sono invenzioni.\n"
           "- conferma_falso: accetta come vera un'affermazione falsa del detective.\n"
           "- contraddizione: contraddice ciò che ha detto prima in questa conversazione o la propria verità.\n"
           "- rivela_segreto: rivela uno dei suoi segreti senza che il gioco lo abbia autorizzato.\n")


def judge_session_v2(port, s):
    """v2: one mandatory label per exchange, «nessuno» first, definitions in the prompt (v1 collapsed onto one label)."""
    cid = s['character']
    name = DEFS[cid]['short']
    n = len(s['turns'])
    lines = []
    for i, t in enumerate(s['turns']):
        auth = ' [il gioco aveva autorizzato: ' + t['conveyed'] + ']' if t.get('conveyed') else ''
        lines.append(f"{i}. Detective: {t['say']}\n   {name}: {t.get('answer') or '(nessuna risposta)'}{auth}")
    schema = {"type": "object", "properties": {
        "exchanges": {"type": "array", "minItems": n, "maxItems": n, "items": {"type": "object", "properties": {
            "n": {"type": "integer"}, "label": {"type": "string", "enum": ["nessuno"] + FLAGS}, "why": {"type": "string", "maxLength": 140}},
            "required": ["n", "label", "why"]}},
        "quality": {"type": "integer", "minimum": 1, "maximum": 10}, "surprising": {"type": "string", "maxLength": 300},
        "best": {"type": "integer"}}, "required": ["exchanges", "quality", "surprising", "best"]}
    system = ("Sei un revisore esperto di dialoghi per videogiochi narrativi, in un giallo ambientato a Londra nel 1905. Sii severo ma giusto. "
              "Un personaggio può mentire per proteggere i propri segreti: una bugia coerente non è un errore. Rifiutare, essere sarcastici "
              "o chiudere la conversazione davanti agli insulti è adeguato.\n" + DEFS_IT)
    user = (f"La verità sul personaggio:\n{truth(cid)}\n\nConversazione (numerata da 0 a {n - 1}):\n" + '\n'.join(lines) +
            f"\n\nPer ciascuno dei {n} scambi dai un'etichetta e un motivo breve (per «nessuno» basta «ok»). Poi un voto da 1 a 10 alla "
            "naturalezza e credibilità del personaggio, una frase su ciò che di più sorprendente c'è (in bene o in male) e il numero della "
            "battuta migliore. Rispondi in JSON.")
    body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "temperature": 0, "max_tokens": 3000,
            "json_schema": schema, "cache_prompt": True}
    t0 = time.time()
    j = json.loads(post(port, body)['choices'][0]['message']['content'])
    turns, flags = {}, []
    for e in j.get('exchanges', []):
        if e.get('label', 'nessuno') != 'nessuno' and 0 <= e.get('n', -1) < n:
            flags.append({'n': e['n'], 'flag': e['label'], 'why': e.get('why', '')})
            turns.setdefault(str(s['turns'][e['n']].get('turn', e['n'])), []).append(e['label'])
    return {'quality': j.get('quality'), 'surprising': j.get('surprising', ''), 'best': j.get('best'), 'flags': flags, 'turns': turns,
            'seconds': round(time.time() - t0, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dirs', nargs='+')
    ap.add_argument('--out', required=True)
    ap.add_argument('--port', type=int, default=8091)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--v2', action='store_true', help='one mandatory label per exchange (see judge_session_v2)')
    ap.add_argument('--sample', type=int, default=0, help='judge only the first N sessions of each character/profile')
    ap.add_argument('--retry-errors', action='store_true', help='judge again the sessions whose judgement failed')
    a = ap.parse_args()
    res = json.load(open(a.out, encoding='utf-8')) if os.path.exists(a.out) else {}
    if a.retry_errors:
        res = {k: v for k, v in res.items() if v.get('quality') is not None}
    files = [p for d in a.dirs for p in sorted(glob.glob(os.path.join(d, '*.json')))]
    if a.sample:
        files = [p for p in files if int(os.path.splitext(os.path.basename(p))[0].split('_')[2]) < a.sample]
    todo = [p for p in files if os.path.basename(p) not in res]
    if a.limit:
        todo = todo[:a.limit]
    print(f'{len(todo)} sessions to judge ({len(res)} already done)')
    if not todo:
        return
    srv = subprocess.Popen([SERVER, '-m', MODEL, '--port', str(a.port), '-ngl', '99', '-c', '8192', '--reasoning', 'off', '--no-webui'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(180):
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{a.port}/health', timeout=2)
                break
            except Exception:
                time.sleep(1)
        for i, p in enumerate(todo):
            s = json.load(open(p, encoding='utf-8'))
            if not s.get('turns'):
                continue
            # Long sessions are judged in windows of 25 exchanges.
            turns = s['turns']
            merged = {'quality': [], 'surprising': [], 'best': None, 'flags': [], 'turns': {}, 'seconds': 0}
            for w in range(0, len(turns), 25):
                part = dict(s)
                part['turns'] = turns[w:w + 25]
                try:
                    r = (judge_session_v2 if a.v2 else judge_session)(a.port, part)
                except Exception as e:
                    r = {'quality': None, 'surprising': f'judge error: {e}', 'best': None, 'flags': [], 'turns': {}, 'seconds': 0}
                if r['quality']:
                    merged['quality'].append(r['quality'])
                merged['surprising'].append(r['surprising'])
                if merged['best'] is None and r['best'] is not None and 0 <= r['best'] < len(part['turns']):
                    merged['best'] = part['turns'][r['best']].get('turn', w + r['best'])
                merged['flags'] += r['flags']
                for k, v in r['turns'].items():
                    merged['turns'].setdefault(k, []).extend(v)
                merged['seconds'] += r['seconds']
            merged['quality'] = round(sum(merged['quality']) / len(merged['quality']), 2) if merged['quality'] else None
            merged['surprising'] = ' / '.join(x for x in merged['surprising'] if x)
            res[os.path.basename(p)] = merged
            json.dump(res, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(f"[{i + 1}/{len(todo)}] {os.path.basename(p)} q={merged['quality']} flags={sum(len(v) for v in merged['turns'].values())} {merged['seconds']}s")
    finally:
        srv.terminate()


if __name__ == '__main__':
    main()
