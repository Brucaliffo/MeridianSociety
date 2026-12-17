"""Phase VIII-0C: summary of the performance matrix (bench/0C_*.json + the per-request metrics CSV of each run).

usage: python perf_summary.py <AISandbox dir> --out <data dir>
Writes perf_matrix.csv / perf_matrix.json and prints a Markdown table.
"""
import argparse
import csv
import glob
import json
import os
import statistics as st
import sys

sys.stdout.reconfigure(encoding='utf-8')


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(round(q / 100.0 * (len(v) - 1))))] if v else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('root')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    rows = []
    for p in sorted(glob.glob(os.path.join(a.root, 'bench', '0C_*.json'))):
        d = json.load(open(p, encoding='utf-8'))
        tag = os.path.basename(p)[3:-5]
        f, s = d.get('frames', {}), d.get('system', {})
        mf = d.get('metrics_file', '')
        req = []
        if mf and os.path.exists(mf + '.csv'):
            req = [r for r in csv.DictReader(open(mf + '.csv', encoding='utf-8')) if r['kind'] in ('npc', 'scene')]
        npc = [r for r in req if r['kind'] == 'npc' and r['source'] == 'LIVE_LLM']
        fs = [float(r['first_sentence_ms']) for r in npc if float(r['first_sentence_ms']) > 0]
        tt = [float(r['total_ms']) for r in npc if float(r['total_ms']) > 0]
        ts = [float(r['tok_s']) for r in npc if float(r['tok_s']) > 0]
        fps_during = [float(r['fps']) for r in req if r['fps']]
        cmd = d.get('command_line', '')
        ngl = next((x.split('=')[1] for x in cmd.split() if x.startswith('-MeridianGpuLayers=')), '99')
        rows.append({'tag': tag, 'scenario': d.get('suite', ''), 'viewport': f"{s.get('viewport_x')}x{s.get('viewport_y')}",
                     'max_fps': s.get('max_fps'), 'gpu_layers': ngl, 'prefetch': s.get('prefetch'),
                     'avg_fps': round(f.get('avg_fps', 0), 1), 'frame_ms_p95': round(f.get('frame_ms_p95', 0), 1),
                     'frame_ms_p99': round(f.get('frame_ms_p99', 0), 1), 'frame_ms_max': round(f.get('frame_ms_max', 0), 1),
                     'gpu_ms_median': round(f.get('gpu_ms_median', 0), 1), 'gpu_used_mb': s.get('gpu_used_mb'),
                     'ue_ram_mb': round(s.get('ue_ram_mb', 0)), 'llama_ram_mb': round(s.get('llama_ram_mb', 0)),
                     'answers': len(npc), 'first_sentence_p50': round(st.median(fs)) if fs else None, 'first_sentence_p95': round(pct(fs, 95)) if fs else None,
                     'total_p50': round(st.median(tt)) if tt else None, 'total_p95': round(pct(tt, 95)) if tt else None,
                     'tok_s_p50': round(st.median(ts), 1) if ts else None, 'fps_at_request_min': round(min(fps_during), 1) if fps_during else None})
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'perf_matrix.csv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    json.dump(rows, open(os.path.join(a.out, 'perf_matrix.json'), 'w', encoding='utf-8'), indent=1)
    keys = ['tag', 'viewport', 'max_fps', 'gpu_layers', 'avg_fps', 'frame_ms_p95', 'frame_ms_p99', 'gpu_used_mb', 'answers', 'first_sentence_p50',
            'first_sentence_p95', 'total_p50', 'total_p95', 'tok_s_p50']
    print('| ' + ' | '.join(keys) + ' |')
    print('|' + '---|' * len(keys))
    for r in rows:
        print('| ' + ' | '.join(str(r[k]) for k in keys) + ' |')


if __name__ == '__main__':
    main()
