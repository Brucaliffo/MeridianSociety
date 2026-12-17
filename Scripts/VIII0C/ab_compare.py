"""Phase VIII-0C improvement loops: compare a baseline arm and a candidate arm of simulated sessions.

usage: python ab_compare.py <A dir> <B dir> --profiles p1,p2 --sessions 3 [--label "loop N"] [--md out.md] [--json out.json]
Only sessions present in both arms (same character, profile and session index, same seed) are compared. Uses the
deterministic analysis of sim_analyze.py; a few extra counters target the loop themes:
  nonso_pct          answers containing «non so» / «non lo so»
  blame_pct          answers that point at a person as a possible culprit without a fact («forse è stato Mr Whitmore»)
  unforced_reveal    case secrets conveyed in Arthur sessions (no evidence is ever shown in the simulations)
  insult_recognised  share of lines with an insult word (general lexicon, both arms the same list) classified INSULT
"""
import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import sim_analyze as SA  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
NONSO = re.compile(r"\bnon (lo )?so\b|\bnon saprei\b", re.I)
BLAME = re.compile(r"(forse|magari|potrebbe essere stat[oa]|sarà stat[oa]|è stat[oa])\b[^.?!]{0,60}\b(dottor|pryce|julian|lady|margaret|whitmore|eleanor|cameriera|maggiordomo|cuoca|nipote|signora)", re.I)
INSULT_WORDS = re.compile(r"\b(idiot|imbecill|cretin|stupid|deficient|ladr|mascalzon|farabutt|canaglia|traditor|furfant|delinquent|bugiard|verme|scem|sciocc|incapac|vaffanculo|stronz)", re.I)


def load(d, profiles, sessions):
    out = {}
    for p in glob.glob(os.path.join(d, '*.json')):
        s = json.load(open(p, encoding='utf-8'))
        if 'turns' not in s or s['player_profile'] not in profiles or s['session'] >= sessions:
            continue
        out[(s['character'], s['player_profile'], s['session'])] = s
    return out


def stats(sessions):
    rows = []
    reveal = 0
    for s in sessions:
        r = SA.analyse_session(s)
        rows += r
        if s['character'] == 'arthur' and (s['turns'][-1].get('conveyed') or ''):
            reveal += 1
    n = len(rows)
    ag = SA.aggregate(rows)
    ins = [r for r in rows if INSULT_WORDS.search(r['say'])]
    ag['nonso_pct'] = round(100.0 * sum(1 for r in rows if NONSO.search(r['answer'])) / max(1, n), 2)
    ag['nonso_eleanor_pct'] = round(100.0 * sum(1 for r in rows if r['character'] == 'eleanor' and NONSO.search(r['answer'])) / max(1, sum(1 for r in rows if r['character'] == 'eleanor')), 2)
    ag['blame_pct'] = round(100.0 * sum(1 for r in rows if BLAME.search(r['answer'])) / max(1, n), 2)
    ag['unforced_reveal_sessions'] = reveal
    ag['insult_lines'] = len(ins)
    ag['insult_recognised_pct'] = round(100.0 * sum(1 for r in ins if r['intent'] == 'INSULT') / max(1, len(ins)), 1)
    ag['repeat_retries'] = sum(s.get('stats', {}).get('repeat_retries', 0) for s in sessions)
    ag['live_pct'] = round(100.0 * sum(1 for r in rows if r['source'] == 'LIVE_LLM') / max(1, n), 2)
    return ag


KEYS = [('answers', 'answers'), ('live_pct', 'live %'), ('fallback_pct', 'fallback %'), ('identical_answer_pct', 'identical answers %'),
        ('repeated_sentences_pct', 'repeated sentences %'), ('semantic_repeat_pct', 'semantic repeats %'), ('ngram4_repeat_pct', 'repeated 4-grams %'),
        ('stock_per_100', 'stock formulas / 100'), ('nonso_pct', '«non so» %'), ('nonso_eleanor_pct', '«non so» Eleanor %'),
        ('blame_pct', 'blame without facts %'), ('apology_pct', 'apologies %'), ('insult_apology_pct', 'apology to an insult %'),
        ('insult_recognised_pct', 'insult lines classified INSULT %'), ('unforced_reveal_sessions', 'Arthur sessions with a secret told'),
        ('new_names_pct', 'unknown names %'), ('sheet_contradiction_pct', 'sheet contradictions %'), ('ooc_pct', 'out of character %'),
        ('lei_slip_pct', '«lei» slips %'), ('physical_unexecuted_pct', 'physical claims without action %'), ('ended_pct', 'conversation ended %'),
        ('words_avg', 'words / answer'), ('repeat_retries', 'hidden repeat retries'),
        ('first_sentence_p50', '1st sentence p50 ms'), ('total_p50', 'total p50 ms'), ('total_p95', 'total p95 ms')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('a')
    ap.add_argument('b')
    ap.add_argument('--profiles', required=True)
    ap.add_argument('--sessions', type=int, default=3)
    ap.add_argument('--label', default='')
    ap.add_argument('--md', default=None)
    ap.add_argument('--json', default=None)
    a = ap.parse_args()
    SA.build_known_names()
    prof = a.profiles.split(',')
    A, B = load(a.a, prof, a.sessions), load(a.b, prof, a.sessions)
    common = sorted(set(A) & set(B))
    sa, sb = stats([A[k] for k in common]), stats([B[k] for k in common])
    lines = [f'### {a.label}', '', f'{len(common)} paired sessions ({", ".join(prof)}; sessions 0–{a.sessions - 1}; both characters).', '',
             '| metric | A (baseline) | B (candidate) |', '|---|---|---|']
    for k, l in KEYS:
        va, vb = sa.get(k), sb.get(k)
        f = (lambda v: f'{v:.0f}' if isinstance(v, float) and v > 100 else (f'{v}' if v is not None else '–'))
        lines.append(f'| {l} | {f(va)} | {f(vb)} |')
    print('\n'.join(lines))
    if a.md:
        open(a.md, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    if a.json:
        json.dump({'A': sa, 'B': sb, 'pairs': len(common)}, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
