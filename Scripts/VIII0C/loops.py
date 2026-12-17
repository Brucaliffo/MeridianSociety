"""Phase VIII-0C improvement loops: write the candidate conversation file for a loop from the current Conversation.json.

usage: python loops.py <loop number>          -> Content/MeridianAI/Conversation_loop<N>.json   (candidate, A/B with -MeridianConvFile=)
       python loops.py <loop number> --accept  -> applies the same patch to Conversation.json        (only after the A/B)
No benchmark or holdout phrase is added: the lexicon additions are general Italian words for insults and threats, and the
guidance is behavioural. Loop 1 (repetition) is code + the "repetition" block; see AIConfig experiments.loop1_repetition.
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CONV = os.path.join(ROOT, 'Content', 'MeridianAI', 'Conversation.json')


def loop1(d):
    d['repetition']['content_mode'] = 1
    d['repetition']['retry'] = 1


def loop2(d):
    # Eleanor (and Arthur) on case questions they cannot answer: not a bare «non so», no insinuations.
    g = d['guidance']
    g['INVESTIGATION'] = ("Domanda sul caso: rispondi in base a ciò che sai davvero e a ciò che hai già dichiarato. Se non lo sai, non limitarti a "
                          "«non so» e non ripeterlo da una risposta all'altra: dillo con parole tue e aggiungi qualcosa che sai davvero per il tuo lavoro "
                          "o le abitudini della casa, oppure chiedi al detective perché gli interessa. Non accusare e non insinuare sospetti su nessuno: "
                          "non fare nomi per indovinare chi è stato.")
    g['BLUFF'] = g.get('BLUFF', '') + " Non indicare altre persone come colpevoli per difenderti."
    for k in ('INVESTIGATION', 'BLUFF', 'ACCUSATION'):
        ctx = d['context'].setdefault(k, [])
        for s in ('habits', 'concerns'):
            if s not in ctx:
                ctx.append(s)


def loop3(d):
    # Classification precision: general insults and threats the lexicon missed; a state-only revelation needs a clear touch.
    t = d['terms']
    # Only general vocabulary seen in the generated lines; nothing taken from the reproducible battery or the holdout.
    add = {
        'INSULT': ['ladro', 'ladra', 'mascalzon', 'farabutt', 'canaglia', 'traditor', 'furfant', 'delinquent', 'imbroglion'],
        'SECRET_THREAT': ['manette', 'in cella', 'impiccher'],
    }
    for k, words in add.items():
        cur = t.setdefault(k, [])
        for w in words:
            if w not in cur:
                cur.append(w)
    d['required']['min_score_without_evidence'] = 2


LOOPS = {1: loop1, 2: loop2, 3: loop3}


def main():
    n = int(sys.argv[1])
    accept = '--accept' in sys.argv
    d = json.load(open(CONV, encoding='utf-8'))
    LOOPS[n](d)
    out = CONV if accept else os.path.join(ROOT, 'Content', 'MeridianAI', f'Conversation_loop{n}.json')
    json.dump(d, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('wrote', out)


if __name__ == '__main__':
    main()
