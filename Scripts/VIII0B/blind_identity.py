"""Phase VIII-0B, test H: can the two characters be told apart with the names removed?

A judge model (the local Qwen3 8B through llama-server, temperature 0) reads each answer of the H_identity runs
(and, for comparison, the answers of the real VIII-0 session) without the speaker's name and the question's
addressee, and says who is speaking: A (a 58-year-old butler) or B (a 22-year-old housemaid). Only one generic line
per character is given, not the sheets, so the judge relies on voice, not on facts copied from the prompt.

usage: python blind_identity.py [--port 8091]
Starts its own llama-server on the given port and stops it at the end.
"""
import argparse
import glob
import json
import re
import os
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SERVER = os.path.join(ROOT, 'LocalAI', 'llama', 'llama-server.exe')
MODEL = os.path.join(ROOT, 'LocalAI', 'models', 'Qwen3-8B-Q4_K_M.gguf')

SYSTEM = ("Sei un lettore attento. Ti viene data una battuta di dialogo, tratta da un giallo ambientato a Londra nel 1905, "
          "senza il nome di chi parla. I personaggi possibili sono due: A, un uomo di 58 anni; B, una ragazza di 22 anni. "
          "Rispondi solo con la lettera A o B.")


def post(port, body):
    req = urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions', data=json.dumps(body).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))


def judge(port, text):
    body = {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"Battuta: «{text}»\nChi parla?"}],
            "temperature": 0, "max_tokens": 3, "cache_prompt": True}
    out = post(port, body)['choices'][0]['message']['content'].strip().upper()
    return 'A' if out.startswith('A') else ('B' if out.startswith('B') else '?')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8091)
    a = ap.parse_args()
    model = MODEL if os.path.exists(MODEL) else next(iter(glob.glob(os.path.join(ROOT, 'LocalAI', 'models', '*8B*.gguf'))), MODEL)
    srv = subprocess.Popen([SERVER, '-m', model, '--port', str(a.port), '-ngl', '99', '-c', '4096', '--reasoning', 'off', '--no-webui'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(120):
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{a.port}/health', timeout=2)
                break
            except Exception:
                time.sleep(1)
        sets = {}
        for p in sorted(glob.glob(os.path.join(ROOT, 'Saved', 'AISandbox', 'tests', 'H_identity_qwen3-8b_*.json'))):
            d = json.load(open(p, encoding='utf-8'))
            exp = re.match(r'H_identity_qwen3-8b_(\w+)_\d+\.json', os.path.basename(p)).group(1)
            sets.setdefault(f'VIII-0B {exp}', []).extend((t['to'], t['answer']) for t in d['turns'])
        old = []
        for line in open(os.path.join(ROOT, 'Documentation', 'Office', 'VIII0B', 'session_original', 'events.jsonl'), encoding='utf-8'):
            e = json.loads(line)
            if e.get('type') in ('dialogue_a', 'testimony'):
                old.append((e['actor'], e['text']))
        sets['VIII-0 session (played)'] = old
        result = {}
        lines = ['| answers | judged right | accuracy | Arthur right | Eleanor right |', '|---|---|---|---|---|']
        for name, items in sets.items():
            right = {'arthur': [0, 0], 'eleanor': [0, 0]}
            rows = []
            for who, text in items:
                g = judge(a.port, text)
                ok = (g == 'A') == (who == 'arthur') and g != '?'
                right[who][0] += ok
                right[who][1] += 1
                rows.append({'speaker': who, 'text': text, 'judged': g, 'right': ok})
            tot = sum(v[0] for v in right.values()), sum(v[1] for v in right.values())
            result[name] = {'right': tot[0], 'total': tot[1], 'rows': rows}
            lines.append(f"| {name}: {tot[1]} | {tot[0]} | {100.0 * tot[0] / max(1, tot[1]):.0f} % | {right['arthur'][0]}/{right['arthur'][1]} | {right['eleanor'][0]}/{right['eleanor'][1]} |")
            print(lines[-1])
        out = os.path.join(ROOT, 'Documentation', 'Office', 'VIII0B')
        json.dump(result, open(os.path.join(out, 'data', 'blind_identity.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(os.path.join(out, 'BlindIdentity.md'), 'w', encoding='utf-8').write(
            '# Phase VIII-0B — Blind identification (test H)\n\n'
            'A judge (Qwen3 8B, temperature 0, a separate llama-server) reads each answer without the speaker\'s name and says whether it was spoken '
            'by «a man of 58» (A) or «a girl of 22» (B). No other information is given. Generated by `Scripts/VIII0B/blind_identity.py`.\n\n'
            'Caveat: the judge is the same model family that wrote the lines, and «signore»/gender agreement in Italian can give the answer away; '
            'this is a proxy, not a human test.\n\n' + '\n'.join(lines) + '\n')
    finally:
        srv.terminate()


if __name__ == '__main__':
    main()
