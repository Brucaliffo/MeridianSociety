"""Print a dialogue test transcript: python show.py <result.json>"""
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open(sys.argv[1], encoding='utf-8'))
for t in d['turns']:
    print(f"[{t['to'][:2]}] {t['say']}\n   -> {t['answer']}\n      ({t['source']} {t['validation']} | {t['intent']} | irr {t['annoyance']} fid {t['trust']} | {t['first_sentence_ms']:.0f}/{t['total_ms']:.0f} ms | req {t['requests']} | {t['mode']} | claims: {t['claims']})")
print(d.get('stats'))
for c in d.get('checks', []):
    if not c.get('pass'): print('FAIL', c)
