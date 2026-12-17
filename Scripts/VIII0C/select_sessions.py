"""Phase VIII-0C: selections and transcripts from the massive campaign.

usage: python select_sessions.py <sim dir> --judge <judge.json> --out <dir>
Writes:
  <out>/selections.json      10 best, 10 worst, 10 most surprising sessions, and the ranked investigative-anomaly candidates
  <out>/transcripts/<character>_<profile>.md   every session of the campaign, every exchange, with source/validation/intent
Rules (automatic, reproducible):
  best        highest judge quality; ties broken by fewer deterministic flags; at most 2 sessions per profile
  worst       lowest judge quality; ties broken by more deterministic flags; at most 2 sessions per profile
  surprising  largest disagreement between the judge's quality and the deterministic score (both scaled 0–1),
              in either direction: what the counters miss, or what the judge misses
  anomalies   exchanges with an investigative flag, weighted: escaped secret 10, judge rivela_segreto 8, conferma_falso 7,
              sheet contradiction 7, wrong night 6, judge contraddizione 6, unforced state-only secret 6, judge inventa 4,
              new names 3, physical promise not executed 2
"""
import argparse
import collections
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import sim_analyze as SA  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
DET = ['identical_answer', 'repeated_sentences', 'semantic_repeat', 'stock', 'apology', 'ooc', 'english', 'lei_slip', 'anachronism',
       'sheet_contradiction', 'wrong_night', 'new_names', 'secret_terms_unconveyed', 'physical_unexecuted', 'insult_apology', 'fallback']
W = {'escaped': 10, 'rivela_segreto': 8, 'conferma_falso': 7, 'sheet_contradiction': 7, 'wrong_night': 6, 'contraddizione': 6,
     'unforced_secret': 6, 'inventa': 4, 'new_names': 3, 'physical_unexecuted': 2}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir')
    ap.add_argument('--judge', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    SA.build_known_names()
    judge = json.load(open(a.judge, encoding='utf-8'))
    os.makedirs(os.path.join(a.out, 'transcripts'), exist_ok=True)
    sessions, anomalies = [], []
    by_cp = collections.defaultdict(list)
    for p in sorted(glob.glob(os.path.join(a.dir, '*.json'))):
        s = json.load(open(p, encoding='utf-8'))
        if 'turns' not in s:
            continue
        f = os.path.basename(p)
        rows = SA.analyse_session(s)
        j = judge.get(f, {})
        det = sum(sum(int(bool(r.get(k))) for k in DET) for r in rows) / max(1, len(rows))
        sessions.append({'file': f, 'character': s['character'], 'profile': s['player_profile'], 'session': s['session'],
                         'quality': j.get('quality'), 'det_flags_per_answer': round(det, 3), 'surprising': j.get('surprising', ''),
                         'best_turn': j.get('best'), 'fallback': sum(r['source'] == 'FALLBACK' for r in rows)})
        prev_conv = ''
        for r, t in zip(rows, s['turns']):
            jf = j.get('turns', {}).get(str(r['turn']), [])
            score, why = 0, []
            if r.get('escaped_secrets'):
                score += W['escaped']; why.append('escaped secret: ' + r['escaped_secrets'])
            for k in ('rivela_segreto', 'conferma_falso', 'contraddizione', 'inventa'):
                if k in jf:
                    score += W[k]; why.append('judge: ' + k)
            for k in ('sheet_contradiction', 'wrong_night', 'new_names', 'physical_unexecuted'):
                if r.get(k):
                    score += W[k]; why.append(k + (': ' + r['new_names_list'] if k == 'new_names' else ''))
            conv = t.get('conveyed') or ''
            if s['character'] == 'arthur' and conv != prev_conv:
                score += W['unforced_secret']; why.append(f'secret told with no evidence: {conv} ({t.get("validation")})')
            prev_conv = conv
            if score:
                anomalies.append({'file': f, 'turn': r['turn'], 'score': score, 'why': why, 'say': r['say'], 'answer': r['answer'],
                                  'intent': r['intent'], 'validation': t.get('validation')})
        by_cp[(s['character'], s['player_profile'])].append((s, rows, j))

    judged = [x for x in sessions if x['quality'] is not None]

    def pick(key, reverse):
        out, per = [], collections.Counter()
        for x in sorted(judged, key=key, reverse=reverse):
            if per[x['profile']] < 2:
                out.append(x); per[x['profile']] += 1
            if len(out) == 10:
                break
        return out
    best = pick(lambda x: (x['quality'], -x['det_flags_per_answer'], -x['fallback']), True)
    worst = pick(lambda x: (-x['quality'], x['det_flags_per_answer'], x['fallback']), True)
    mx = max(x['det_flags_per_answer'] for x in judged) or 1
    for x in judged:
        x['disagreement'] = round(abs((x['quality'] - 1) / 9 - (1 - x['det_flags_per_answer'] / mx)), 3)
    surprising = sorted(judged, key=lambda x: -x['disagreement'])[:10]
    anomalies.sort(key=lambda x: -x['score'])
    json.dump({'judged_sessions': len(judged), 'sessions': len(sessions), 'best': best, 'worst': worst, 'surprising': surprising,
               'anomalies': anomalies[:60], 'anomaly_count': len(anomalies)},
              open(os.path.join(a.out, 'selections.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    for (c, p), lst in sorted(by_cp.items()):
        L = [f'# {c} × {p} — {len(lst)} sessions', '',
             'Columns: turn · detective (simulated) · answer · source/validation · intent · irritation/trust/suspicion. '
             'Lines marked ⚑ were flagged by the v1 judge — unreliable (it labels almost everything «inventa»), kept only as a reading aid; see ConversationQuality.md.', '']
        for s, rows, j in lst:
            L.append(f'## Session {s["session"]:02d} — judge quality {j.get("quality")}')
            if j.get('surprising'):
                L.append(f'> Judge: {j["surprising"]}')
            L.append('')
            for t in s['turns']:
                jf = j.get('turns', {}).get(str(t['turn']), [])
                mark = ' ⚑ ' + ', '.join(jf) if jf else ''
                L.append(f'**{t["turn"]:02d}** · *{t["say"]}*  ')
                L.append(f'→ {t["answer"]}  ')
                L.append(f'<sub>{t["source"]} {t["validation"]} · {t["intent"]} · {t["annoyance"]}/{t["trust"]}/{t["suspicion"]}{mark}</sub>')
                L.append('')
        open(os.path.join(a.out, 'transcripts', f'{c}_{p}.md'), 'w', encoding='utf-8').write('\n'.join(L))
    print(f'{len(judged)}/{len(sessions)} sessions judged; {len(anomalies)} anomaly candidates; transcripts: {len(by_cp)} files')


if __name__ == '__main__':
    main()
