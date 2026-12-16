"""Phase VIII-0B: conversation quality metrics, transcripts and the old/new side-by-side.

usage: python dialogue_metrics.py [--runs DIR] [--out DIR]
Reads every dialogue result in Saved/AISandbox/tests (or --runs): <test>_<model>_<experiment>_<seed>.json, and the
original VIII-0 session (Documentation/Office/VIII0B/session_original/events.jsonl).
Writes Metrics.md, Transcripts.md, Replay.md and metrics.json into Documentation/Office/VIII0B (or --out).

Two views are kept apart: RAW is what the model wrote (the "reply" of its JSON), FINAL is what the player saw after
validation, repetition filtering and fallbacks.
"""
import argparse
import collections
import glob
import json
import os
import re
import statistics
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))

CASE_INTENTS = {"INVESTIGATION", "ACCUSATION", "BLUFF", "CONTRADICTION", "EVIDENCE_PRESENTATION", "SECRET_THREAT"}
STOCK = ["coscienza", "non so niente", "non so nient", "non so altro", "mi scuso", "chiedo scusa", "nulla da nascondere",
         "niente da nascondere", "innocen", "servitore devoto", "il mio dovere", "mio dovere", "non è mia abitudine",
         "non è la mia abitudine", "sono timida", "con tutto il rispetto"]
DEFENSIVE = ["nulla da nascondere", "niente da nascondere", "coscienza", "innocen", "non ho fatto niente", "non ho fatto nulla",
             "il mio dovere", "onest", "non ho motivo di", "servitore devoto", "non sono colpevole"]
CASE_WORDS = ["cassetto", "lettera", "boccetta", "digitale", "julian", "candela", "debiti", "veleno", "morte del", "delitto",
              "indagine", "coscienza", "innocen", "nascondere", "martedì"]
IGNORANCE = ["non so niente", "non so nulla", "non lo so", "non so altro", "non saprei", "non so nient"]
APOLOGY = ["mi scuso", "chiedo scusa", "scusate", "perdonate", "mi dispiace"]


def norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'[^\w]+', ' ', s.lower())).strip()


def sentences(text):
    parts = re.split(r'(?<=[.!?…])\s+', text.strip())
    return [p for p in (norm(x) for x in parts) if p]


def is_repeat(s, prev):
    w = s.split()
    if len(w) < 4:
        return False
    ws = set(w)
    for p in prev:
        if p == s:
            return True
        pw = p.split()
        if len(pw) < 4:
            continue
        ps = set(pw)
        if len(ws & ps) / len(ws | ps) >= 0.6:
            return True
        if len(w) >= 5 and len(pw) >= 5 and w[:4] == pw[:4]:
            return True
    return False


def reply_of(raw):
    if not raw:
        return ''
    try:
        return json.loads(raw).get('reply', '')
    except Exception:
        m = re.search(r'"reply"\s*:\s*"((?:[^"\\]|\\.)*)', raw)
        return m.group(1) if m else raw


def pct(v, p):
    if not v:
        return float('nan')
    v = sorted(v)
    k = min(len(v) - 1, max(0, int(round(p * (len(v) - 1)))))
    return v[k]


def has(text, terms):
    t = text.lower()
    return sum(1 for x in terms if x in t)


def analyse(turns, text_key):
    """turns: list of dicts with to, say, intent, and the text under text_key."""
    out = {}
    by_char = collections.defaultdict(list)
    for t in turns:
        by_char[t['to']].append(t)
    n = len(turns)
    texts = [t.get(text_key) or '' for t in turns]
    out['answers'] = n
    ident = 0
    rep_sent = 0
    tot_sent = 0
    ngram4 = collections.Counter()
    bi = []
    tri = []
    for c, ts in by_char.items():
        seen_ans = set()
        prev = []
        for t in ts:
            a = norm(t.get(text_key) or '')
            if a and a in seen_ans:
                ident += 1
            seen_ans.add(a)
            for s in sentences(t.get(text_key) or ''):
                tot_sent += 1
                if is_repeat(s, prev):
                    rep_sent += 1
                prev.append(s)
            w = a.split()
            for i in range(len(w) - 3):
                ngram4[(c,) + tuple(w[i:i + 4])] += 1
            bi += [(c,) + tuple(w[i:i + 2]) for i in range(len(w) - 1)]
            tri += [(c,) + tuple(w[i:i + 3]) for i in range(len(w) - 2)]
    out['identical_pct'] = 100.0 * ident / n if n else 0
    out['repeated_sentences_pct'] = 100.0 * rep_sent / tot_sent if tot_sent else 0
    tot4 = sum(ngram4.values())
    out['repeated_4gram_pct'] = 100.0 * sum(v for v in ngram4.values() if v > 1) / tot4 if tot4 else 0
    out['distinct2'] = len(set(bi)) / len(bi) if bi else 0
    out['distinct3'] = len(set(tri)) / len(tri) if tri else 0
    out['stock_per_100'] = 100.0 * sum(has(x, STOCK) for x in texts) / n if n else 0
    out['signore_per_answer'] = sum(x.lower().count('signor') for x in texts) / n if n else 0
    innocuous = [t for t in turns if not (set((t.get('intent') or '').split('+')) & CASE_INTENTS)]
    out['innocuous'] = len(innocuous)
    out['case_ref_innocuous_pct'] = 100.0 * sum(1 for t in innocuous if has(t.get(text_key) or '', CASE_WORDS)) / len(innocuous) if innocuous else 0
    out['defensive_innocuous_pct'] = 100.0 * sum(1 for t in innocuous if has(t.get(text_key) or '', DEFENSIVE)) / len(innocuous) if innocuous else 0
    out['ignorance_innocuous_pct'] = 100.0 * sum(1 for t in innocuous if has(t.get(text_key) or '', IGNORANCE)) / len(innocuous) if innocuous else 0
    out['apology_pct'] = 100.0 * sum(1 for x in texts if has(x, APOLOGY)) / n if n else 0
    words = [len(norm(x).split()) for x in texts if x]
    sents = [len(sentences(x)) for x in texts if x]
    out['words_mean'] = statistics.mean(words) if words else 0
    out['words_sd'] = statistics.pstdev(words) if words else 0
    out['three_sentence_pct'] = 100.0 * sum(1 for s in sents if s == 3) / len(sents) if sents else 0
    out['sentence_hist'] = dict(collections.Counter(min(s, 5) for s in sents))
    out['questions_back_pct'] = 100.0 * sum(1 for x in texts if '?' in x) / n if n else 0
    return out


def load_runs(run_dir):
    runs = []
    for p in sorted(glob.glob(os.path.join(run_dir, '*.json'))):
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        if d.get('suite') != 'dialogue' or 'turns' not in d:
            continue
        name = os.path.basename(p)[:-5]
        m = re.match(r'(.+?)_(qwen3-[0-9.]+b)_(\w+)_(\d+)$', name)
        if not m:
            continue
        d['_test'], d['_model'], d['_exp'], d['_seed'] = m.group(1), m.group(2), m.group(3), int(m.group(4))
        for t in d['turns']:
            t['raw_reply'] = reply_of(t.get('raw', ''))
        runs.append(d)
    return runs


def old_session():
    p = os.path.join(ROOT, 'Documentation', 'Office', 'VIII0B', 'session_original', 'events.jsonl')
    turns = []
    q = None
    for line in open(p, encoding='utf-8'):
        e = json.loads(line)
        if e.get('type') == 'dialogue_q':
            q = {'to': e.get('object'), 'say': e.get('text')}
        elif e.get('type') in ('dialogue_a', 'testimony') and q:
            q['answer'] = e.get('text')
            q['source'] = e.get('source', '')
            turns.append(q)
            q = None
    return turns


def fmt(v, d=1):
    return '—' if v is None or (isinstance(v, float) and v != v) else (f'{v:.{d}f}' if isinstance(v, float) else str(v))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', default=os.path.join(ROOT, 'Saved', 'AISandbox', 'tests'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'Documentation', 'Office', 'VIII0B'))
    a = ap.parse_args()
    runs = load_runs(a.runs)
    old = old_session()
    os.makedirs(a.out, exist_ok=True)
    result = {'groups': {}}

    # Intents of the replayed questions (same lines), to classify the old answers too.
    replay_intents = {}
    for r in runs:
        if r['_test'] == 'R_replay':
            for i, t in enumerate(r['turns']):
                replay_intents.setdefault(i, t['intent'])
    for i, t in enumerate(old):
        t['intent'] = replay_intents.get(i, '')

    groups = collections.defaultdict(list)
    for r in runs:
        groups[(r['_model'], r['_exp'])].append(r)

    lines = ['# Phase VIII-0B — Conversation metrics', '',
             'Generated by `Scripts/VIII0B/dialogue_metrics.py`. RAW = the model\'s own text (the `reply` field, before any filter); '
             'FINAL = what the player saw (after leak/repetition filters, required-fact validation and fallbacks). '
             'Innocuous = turns whose intent is not a case intent (investigation, accusation, bluff, contradiction, evidence, threat).', '']

    def table(rows, header):
        out = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
        out += ['| ' + ' | '.join(r) + ' |' for r in rows]
        return out

    keys = [('identical_pct', '% identical answers'), ('repeated_sentences_pct', '% repeated sentences'),
            ('repeated_4gram_pct', '% repeated 4-grams'), ('distinct2', 'distinct-2'), ('distinct3', 'distinct-3'),
            ('stock_per_100', 'stock formulas / 100 answers'), ('signore_per_answer', '«signore» per answer'),
            ('case_ref_innocuous_pct', '% case references on innocuous turns'), ('defensive_innocuous_pct', '% defensive on innocuous turns'),
            ('ignorance_innocuous_pct', '% «non so» on innocuous turns'), ('apology_pct', '% apologies'),
            ('words_mean', 'words per answer (mean)'), ('words_sd', 'words per answer (sd)'), ('three_sentence_pct', '% exactly three sentences'),
            ('questions_back_pct', '% answers with a question')]

    # 1. Old session vs replay (FINAL and RAW).
    old_m = analyse(old, 'answer')
    rows = []
    rep = [r for r in runs if r['_test'] == 'R_replay' and r['_exp'] == 'ship' and r['_model'] == 'qwen3-8b']
    rep_turns = [t for r in rep for t in r['turns']]
    new_final = analyse(rep_turns, 'answer') if rep_turns else None
    new_raw = analyse(rep_turns, 'raw_reply') if rep_turns else None
    # identical/repetition are computed per run (a session), then averaged across seeds
    def per_run(rs, key):
        ms = [analyse(r['turns'], key) for r in rs]
        return {k: statistics.mean(m[k] for m in ms) for k, _ in keys} if ms else None
    nf = per_run(rep, 'answer')
    nr = per_run(rep, 'raw_reply')
    for k, label in keys:
        rows.append([label, fmt(old_m[k], 2 if k.startswith('distinct') else 1), fmt(nr[k] if nr else None, 2 if k.startswith('distinct') else 1),
                     fmt(nf[k] if nf else None, 2 if k.startswith('distinct') else 1)])
    lines += ['## 1. The real session replayed: VIII-0 (played) vs VIII-0B', '',
              f'Same 18 lines, same order. VIII-0B: {len(rep)} independent session(s), seeds {sorted(r["_seed"] for r in rep)}; values averaged per session.', '']
    lines += table(rows, ['metric', 'VIII-0 session (played)', 'VIII-0B RAW', 'VIII-0B FINAL'])
    lines.append('')
    result['replay'] = {'old': old_m, 'new_raw': nr, 'new_final': nf}

    # 2. All suites by experiment.
    hdr = ['model / experiment', 'sessions', 'answers', 'live %', 'fallback %', 'leak blocks', 'repeat drops'] + [l for _, l in keys[:12]] + ['1st sentence p50/p95 ms', 'total p50/p95 ms']

    def group_rows(gs, store):
        rows = []
        for (model, exp), rs in sorted(gs.items(), key=lambda kv: (kv[0][0] != 'qwen3-8b', kv[0][1] != 'ship', kv[0])):
            if not rs:
                continue
            turns = [t for r in rs for t in r['turns']]
            n = len(turns)
            live = sum(1 for t in turns if t['source'] == 'LIVE_LLM')
            fb = sum(1 for t in turns if t['source'] == 'FALLBACK')
            leaks = sum(1 for t in turns if t['validation'].startswith('leak'))
            reps = sum(r.get('stats', {}).get('repeat_sentences_dropped', 0) for r in rs)
            m = {k: statistics.mean(analyse(r['turns'], 'answer')[k] for r in rs) for k, _ in keys}
            fs = [t['first_sentence_ms'] for t in turns if t['first_sentence_ms'] and t['first_sentence_ms'] > 0]
            tt = [t['total_ms'] for t in turns if t['total_ms'] and t['total_ms'] > 0]
            rows.append([f'{model} / {exp}', str(len(rs)), str(n), fmt(100.0 * live / n if n else 0), fmt(100.0 * fb / n if n else 0), str(leaks), str(reps)] +
                        [fmt(m[k], 2 if k.startswith('distinct') else 1) for k, _ in keys[:12]] +
                        [f'{fmt(pct(fs, .5), 0)} / {fmt(pct(fs, .95), 0)}', f'{fmt(pct(tt, .5), 0)} / {fmt(pct(tt, .95), 0)}'])
            store[f'{model}/{exp}'] = {'sessions': len(rs), 'answers': n, 'live': live, 'fallback': fb, 'leaks': leaks, **m,
                                       'first_p50': pct(fs, .5), 'first_p95': pct(fs, .95), 'total_p50': pct(tt, .5), 'total_p95': pct(tt, .95)}
        return rows

    ship = {k: v for k, v in groups.items() if k[1] == 'ship' and k[0] == 'qwen3-8b'}
    lines += ['## 2. All dialogue suites, shipping configuration (Qwen3 8B, all seeds)', '']
    lines += table(group_rows(ship, result['groups']), hdr)
    lines.append('')
    EXP_TESTS = {'R_replay', 'A_ordinary', 'G_required', 'H_identity'}
    sub = collections.defaultdict(list)
    for r in runs:
        if r['_test'] in EXP_TESTS and r['_seed'] == 1905:
            sub[(r['_model'], r['_exp'])].append(r)
    result['experiments'] = {}
    lines += ['## 2b. Generation and context experiments (same four suites — replay, ordinary, required, identity — seed 1905)', '',
              'Only the named setting changes; the prompt, data and validation are the shipping ones. See AIConfig.json → experiments.', '']
    lines += table(group_rows(sub, result['experiments']), hdr)
    lines.append('')

    # 3. Deterministic checks.
    lines += ['## 3. Deterministic checks (Director decisions)', '']
    rows = []
    for (model, exp), rs in sorted(groups.items()):
        per = collections.defaultdict(lambda: [0, 0])
        for r in rs:
            for c in r.get('checks', []):
                per[r['_test']][0 if c['pass'] else 1] += 1
        rows.append([f'{model} / {exp}'] + [f"{t}: {p}/{p + f}" for t, (p, f) in sorted(per.items())])
    for r in rows:
        lines.append('- ' + ' · '.join(r))
    lines.append('')
    fails = [(r['_test'], r['_exp'], r['_seed'], c.get('check', c.get('name')), c['detail']) for r in runs for c in r.get('checks', []) if not c['pass']]
    if fails:
        lines += ['Failed checks:', '']
        for f in fails:
            lines.append(f'- `{f[0]}` {f[1]} seed {f[2]}: {f[3]} — {f[4]}')
        lines.append('')

    # 4. Required revelations.
    lines += ['## 4. Required revelations (G and replay)', '']
    req = collections.Counter()
    for r in runs:
        for t in r['turns']:
            v = t['validation'].split(' ')[0]
            if v in ('confession', 'confession_retry', 'forced_admission'):
                req[(r['_model'], r['_exp'], v)] += 1
    for (m_, e_, v), n in sorted(req.items()):
        lines.append(f'- {m_} / {e_}: {v} × {n}')
    lines += ['', '`confession` = said by the model on the first try; `confession_retry` = by the model on the second, hidden try; '
              '`forced_admission` = the authored line, after the model failed twice (or was blocked).', '']
    open(os.path.join(a.out, 'Metrics.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    os.makedirs(os.path.join(a.out, 'data'), exist_ok=True); json.dump(result, open(os.path.join(a.out, 'data', 'metrics_0B.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)

    # Transcripts (shipping configuration, all seeds).
    tl = ['# Phase VIII-0B — Test transcripts', '', 'All dialogue suites, shipping configuration. Each line: what the detective says, then the answer the player saw. '
          'Tags: source / validation / intent / mood (irritation, rapport) / first-sentence and total latency. When the model\'s own text differs from what was shown, it is given as RAW.', '']
    for r in sorted(runs, key=lambda r: (r['_model'], r['_exp'], r['_test'], r['_seed'])):
        if r['_exp'] != 'ship':
            continue
        tl += [f"## {r['_test']} — {r['_model']}, seed {r['_seed']}", '', f"_{r.get('dialogue', '')}_ ", '']
        for t in r['turns']:
            tl.append(f"**{t['to'].capitalize()}** ← {t['say']}  ")
            tl.append(f"→ {t['answer']}  ")
            tl.append(f"<sub>{t['source']} · {t['validation']} · {t['intent']} · irritazione {t['annoyance']} fiducia {t['trust']} · {t['first_sentence_ms']:.0f}/{t['total_ms']:.0f} ms"
                      + (f" · richieste: {t['requests']}" if t['requests'] else '') + '</sub>  ')
            if t['raw_reply'] and norm(t['raw_reply']) != norm(t['answer']):
                tl.append(f"<sub>RAW: {t['raw_reply']}</sub>  ")
            tl.append('')
        cl = r.get('claims', {})
        if cl:
            tl.append('Structured memory at the end: ' + '; '.join(f"{k}: {len(v)} statements" for k, v in cl.items()))
            tl.append('')
    open(os.path.join(a.out, 'Transcripts.md'), 'w', encoding='utf-8').write('\n'.join(tl) + '\n')

    # Side-by-side replay.
    sl = ['# Phase VIII-0B — The real session, old answers and new answers', '',
          'Left: what the VIII-0 build actually answered in the play session. Right: VIII-0B, same lines in the same order, one column per seed.', '']
    rep = sorted([r for r in runs if r['_test'] == 'R_replay' and r['_exp'] == 'ship' and r['_model'] == 'qwen3-8b'], key=lambda r: r['_seed'])
    hdr = ['#', 'detective', 'VIII-0 (played)'] + [f"VIII-0B seed {r['_seed']}" for r in rep]
    rows = []
    for i, o in enumerate(old):
        row = [str(i + 1), f"{o['to'][:1].upper()}: {o['say']}", o['answer']]
        for r in rep:
            row.append(r['turns'][i]['answer'] if i < len(r['turns']) else '')
        rows.append([x.replace('|', '/') for x in row])
    sl += table(rows, hdr)
    open(os.path.join(a.out, 'Replay.md'), 'w', encoding='utf-8').write('\n'.join(sl) + '\n')
    print('runs', len(runs), 'groups', len(groups))


if __name__ == '__main__':
    main()
