"""Phase VIII-0: aggregate the AI benchmarks and the test suites into Markdown tables.

Usage: python Scripts/VIII0/bench_report.py [build_saved_dir] > Documentation/Office/VIII0/BenchmarkTables.md
Reads <build>/Saved/AISandbox/bench/*.json (+ the metrics JSON each one names) and Saved/AISandbox/tests/<model>/*.json.
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
root = Path(__file__).resolve().parents[2]
build_saved = Path(sys.argv[1]) if len(sys.argv) > 1 else root / 'Builds/VIII0/Windows/MeridianSociety/Saved'
bench_dir = build_saved / 'AISandbox/bench'
tests_dir = root / 'Saved/AISandbox/tests'
MODELS = ['qwen3-1.7b', 'qwen3-4b', 'qwen3-8b']
SCEN = ['idle', 'ambient', 'interrogation', 'reaction', 'prefetch']


def load(p):
    try:
        return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception:
        return None


def ms(v):
    return '-' if v is None or v < 0 else f'{v:.0f}'


def pct(values, q):
    if not values:
        return None
    v = sorted(values)
    return v[min(len(v) - 1, max(0, round((len(v) - 1) * q)))]


def requests(bench):
    m = load(bench.get('metrics_file', '') + '.json') if bench else None
    return (m or {}).get('requests', []), (m or {})


runs = {p.stem: load(p) for p in sorted(bench_dir.glob('*.json'))}
base = runs.get('nomodel')
base_fps = (base or {}).get('frames', {}).get('avg_fps')
noai_csv = build_saved / 'Tour/ai_noai.csv'
noai_fps = None
if noai_csv.exists():
    rows = [r.split(',') for r in noai_csv.read_text().splitlines()[1:] if r]
    dts = [float(r[2]) for r in rows if len(r) > 2]
    if dts:
        noai_fps = 1000.0 * len(dts) / sum(dts)

print('# Phase VIII-0: benchmark tables (generated)\n')
print('Packaged Development build, 1920x1080 windowed, RTX 4080 SUPER 16 GB, i7-14700K, 32 GB. '
      'Frame figures come from the scripted Phase VII tour driven during each run (identical camera path), '
      'so runs are comparable with each other.\n')
print('## Frame rate and memory\n')
print('| Run | Avg FPS | Frame p50 ms | Frame p95 ms | Frame p99 ms | GPU p50 ms | FPS vs no-model | VRAM used (whole GPU) MB | llama-server RAM MB | Game RAM MB | Model load s |')
print('|---|---|---|---|---|---|---|---|---|---|---|')
if noai_fps:
    print(f'| AI off (-MeridianAI=0) | {noai_fps:.1f} | | | | | | | | | |')
order = ['nomodel'] + [f'{s}_{m}' for m in MODELS for s in SCEN]
for tag in order:
    b = runs.get(tag)
    if not b:
        continue
    f, s = b.get('frames', {}), b.get('system', {})
    fps = f.get('avg_fps')
    drop = f'{(fps / base_fps - 1) * 100:+.1f}%' if fps and base_fps and tag != 'nomodel' else ''
    print(f"| {tag} | {fps or 0:.1f} | {f.get('frame_ms_median', -1):.2f} | {f.get('frame_ms_p95', -1):.2f} | {f.get('frame_ms_p99', -1):.2f} | "
          f"{f.get('gpu_ms_median', -1):.2f} | {drop} | {s.get('gpu_used_mb', 0):.0f} | {s.get('llama_ram_mb', 0):.0f} | {s.get('ue_ram_mb', 0):.0f} | {s.get('model_load_s', 0):.1f} |")

print('\n## Latency per response level (live requests: completed, not cancelled)\n')
print('| Model | Scenario | Kind | Source | n (+cancelled) | TTFT p50 | TTFT p95 | First sentence p50 | First sentence p95 | Total p50 | Total p95 | tok/s p50 | Prompt tok p50 |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for m in MODELS:
    for s in SCEN:
        b = runs.get(f'{s}_{m}')
        reqs, _ = requests(b)
        groups, cancelled = {}, {}
        for r in reqs:
            if r.get('cancelled'):
                cancelled[(r['kind'], r['source'])] = cancelled.get((r['kind'], r['source']), 0) + 1
                groups.setdefault((r['kind'], r['source']), [])
                continue
            groups.setdefault((r['kind'], r['source']), []).append(r)
        for (kind, src), rs in sorted(groups.items()):
            if src not in ('LIVE_LLM', 'PREFETCH', 'FALLBACK'):
                continue
            g = lambda k: [r[k] for r in rs if r.get(k, -1) >= 0]
            nc = cancelled.get((kind, src), 0)
            print(f"| {m} | {s} | {kind} | {src} | {len(rs)}{f' (+{nc})' if nc else ''} | {ms(pct(g('ttft_ms'), .5))} | {ms(pct(g('ttft_ms'), .95))} | "
                  f"{ms(pct(g('first_sentence_ms'), .5))} | {ms(pct(g('first_sentence_ms'), .95))} | {ms(pct(g('total_ms'), .5))} | "
                  f"{ms(pct(g('total_ms'), .95))} | {ms(pct([r['tok_s'] for r in rs if r.get('tok_s', 0) > 0], .5))} | {ms(pct(g('prompt_tokens'), .5))} |")

print('\n## Background prefetch\n')
print('| Model | Submitted | Stored | Preempted by urgent requests | Prefetched texts later used | Validation blocks (leak / invented) |')
print('|---|---|---|---|---|---|')
for m in MODELS:
    _, met = requests(runs.get(f'prefetch_{m}'))
    st = met.get('stats', {})
    if st:
        print(f"| {m} | {st.get('prefetch_submitted')} | {st.get('prefetch_stored')} | {st.get('prefetch_preempted')} | {st.get('prefetch_hits')} | {st.get('leaks_blocked')} / {st.get('invented_blocked')} |")

print('\n## Deterministic levels (Director time, from the test suites)\n')
print('| Model | Level | n | p50 ms | p95 ms | max ms |')
print('|---|---|---|---|---|---|')
for m in MODELS:
    vals = {}
    for t in ['consistency', 'persist', 'knowledge', 'scenario']:
        tj = load(tests_dir / m / f'{t}.json')
        if not tj:
            continue
        met = load(tj.get('metrics_file', '') + '.json') or {}
        for r in met.get('requests', []):
            if r['source'] in ('PREGENERATED', 'CACHE') and r.get('total_ms', -1) >= 0:
                vals.setdefault(r['source'], []).append(r['total_ms'])
    for k, v in sorted(vals.items()):
        print(f'| {m} | {k} | {len(v)} | {pct(v, .5):.3f} | {pct(v, .95):.3f} | {max(v):.3f} |')

print('\n## Test suites\n')
print('| Model | consistency | persist (new process, no model) | knowledge | scenario | interrogation |')
print('|---|---|---|---|---|---|')
for m in MODELS:
    cells = []
    for t in ['consistency', 'persist', 'knowledge', 'scenario', 'interrogation']:
        tj = load(tests_dir / m / f'{t}.json')
        cells.append(f"{tj['passed']}/{tj['passed'] + tj['failed']}" if tj else '-')
    print(f'| {m} | ' + ' | '.join(cells) + ' |')

print('\n## Sample outputs (for the quality review)\n')
for m in MODELS:
    print(f'### {m}\n')
    for s in ['interrogation', 'ambient', 'reaction']:
        reqs, _ = requests(runs.get(f'{s}_{m}'))
        shown = 0
        for r in reqs:
            if r['source'] == 'LIVE_LLM' and not r.get('cancelled') and r.get('text') and shown < 5:
                print(f"- [{s} / {r['agent']} / {r['validation']}] {r['note'][:70]} → {r['text']}")
                shown += 1
    print()
