"""Phase V gallery: python Scripts/V/gallery.py -> Documentation/Office/V/index.html (+ proposals.json)"""
import json, pathlib, html
D=pathlib.Path('Documentation/Office/V')
J=lambda p:json.loads((D/p).read_text(encoding='utf-8')) if (D/p).exists() else None
cams,cmp,bench,sub=J('cameras.json'),J('compare.json'),J('Benchmark/summary.json'),J('substrate.json')
fab=json.loads(pathlib.Path('Saved/fab_details.json').read_text(encoding='utf-8'))
notes=json.loads(pathlib.Path('Scripts/V/proposals.json').read_text(encoding='utf-8'))
E=html.escape
CAP={'Wide':'Wide, 24 mm · f/4 · 1/30 s · ISO 6400','Desk':'Writing surface, 50 mm · f/4','Brass':'Lamp base, 85 mm · f/4','Chair':'Chair, 35 mm · f/4','Window':'Window, 35 mm · f/5.6',
     'Grain':'Macro 100 mm · f/8 · 1/8 s: desk edge and upholstery nails (scan)','Leather':'Macro 100 mm · f/8: chair back leather (scan)','Blotting':'Macro 100 mm · f/8: inkwell, ink stain and blotting paper','Post':'Macro 100 mm · f/8: posted envelopes'}
css="""body{background:#121615;color:#e3ddcf;font:17px/1.6 system-ui;max-width:1320px;margin:auto;padding:4vw}h1,h2{font:normal clamp(38px,6vw,84px) Georgia;letter-spacing:-.03em;margin:24px 0}h2{font-size:clamp(26px,3vw,42px);margin-top:60px}a,small,figcaption,.ba span{color:#d8b984}small{letter-spacing:.2em}a{margin-right:1em}img{width:100%;display:block}figure{margin:0}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(445px,100%),1fr));gap:18px}figcaption{margin-top:8px}p{max-width:82ch}table{border-collapse:collapse;margin:16px 0;font-size:15px}td,th{padding:6px 12px;border-bottom:1px solid #3a403c;text-align:left;vertical-align:top}th{color:#d8b984;font-weight:normal}.ba{position:relative;margin:0 0 34px}.ba .b{position:absolute;inset:0;clip-path:inset(0 calc(100% - var(--x)) 0 0)}.ba input{width:100%;margin:6px 0}.thumb{width:150px}.tag{display:inline-block;padding:0 8px;border:1px solid #d8b984;border-radius:9px;font-size:13px;color:#d8b984}"""
o=[f'<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>The Meridian Society • Vertical Slice V</title><style>{css}</style>',
'<small>THE MERIDIAN SOCIETY &nbsp; / &nbsp; PHASE V &nbsp; / &nbsp; PHOTOREALISTIC VERTICAL SLICE</small><h1>The detective\u2019s desk</h1>',
'<p>Experimental level <code>/Game/Meridian/VSlice/L_DeskStudy</code>, a copy of the approved production level, which was not modified. Desk, chair, nearby objects and window; four render configurations through identical cameras; 3840 × 2160.</p>',
'<a href="Report.md">Report</a><a href="compare.json">Metrics</a><a href="proposals.json">Asset proposals (JSON)</a><a href="cameras.json">Cameras</a><a href="../IV/index.html">Art Review IV</a>']
o.append('<h2>01 / Before and after</h2><p>Same camera, same frame, Path Tracer at 1024 samples (the reference). Left of the handle is the production state, right is the vertical slice. Drag to compare.</p>')
for s in cams['order']:
  o.append(f'<div class=ba><img src="Before/{s}-PT1024-after.jpg" alt="{s} after"><div class=b style="--x:50%"><img src="Before/{s}-PT1024-before.jpg" alt="{s} before"></div><input type=range value=50 aria-label="{s} before/after" oninput="this.previousElementSibling.style.setProperty(\'--x\',this.value+\'%\')"><span>{E(CAP[s])} · before / after · <a href="Stills/{s}.png">4K PNG</a></span></div>')
o.append('<h2>02 / Macro details</h2><p>100 mm lens, f/8, Path Tracer at 512 samples. Final state only: these are surfaces that are new in the slice. Click for the 4K PNG.</p><section>')
for s in cams['macro_order']:o.append(f'<figure><a href="Macro/{s}.png"><img src="Compare/{s}-macro-renderers.jpg" alt="{s}"></a><figcaption>{E(CAP[s])} · production Lumen / maximum Lumen / PT512</figcaption></figure>')
o.append('</section><h2>03 / Four render configurations</h2><p>Production Lumen · maximum hardware ray-traced Lumen (hit lighting, final gather and reflection quality 4, full-resolution reflections, 16 temporal samples) · Path Tracer 512 · Path Tracer 1024. Each cell: mean absolute error (0–255), share of pixels more than 10 levels off, and luminance ratio, all against PT1024.</p>')
o.append('<table><tr><th>Shot</th><th>State</th><th>Production Lumen</th><th>Maximum Lumen</th><th>PT512</th></tr>')
for s,r in cmp['shots'].items():
  for st,lab in (('B','before'),('A','after')):
    o.append(f'<tr><td>{s}</td><td>{lab}</td>'+''.join(f'<td>{r[st][c]["mae"]:.2f} · {r[st][c]["over10"]:.1f}% · {r[st][c]["lumRatio"]:.3f}</td>' for c in ('Lumen','LumenMax','PT512'))+'</tr>')
o.append('</table><section>')
for s in cams['order']:o.append(f'<figure><a href="Compare/{s}-after-renderers.jpg"><img src="Compare/{s}-after-renderers.jpg" alt="{s} renderer"></a><figcaption>{s} · after · <a href="Compare/{s}-before-renderers.jpg">before</a></figcaption></figure>')
o.append('</section><h2>04 / 100% crops</h2><p>1:1 pixels from the 4K frames: before/after, Lumen/PT1024. The report\u2019s geometry · material · lighting · rendering diagnosis is based on these.</p><section>')
for c in json.loads((D/'crops.json').read_text()):o.append(f'<figure><a href="Crops/{c}.jpg"><img src="Crops/{c}.jpg" alt="{c}"></a><figcaption>{c}</figcaption></figure>')
o.append('</section>')
if sub:
  o.append('<h2>05 / Substrate and Nanite displacement</h2><p>'+E(sub['summary'])+'</p><section>')
  for f in sub['figures']:o.append(f'<figure><a href="{f["src"]}"><img src="{f["src"]}" alt=""></a><figcaption>{E(f["caption"])}</figcaption></figure>')
  o.append('</section>')
if bench:
  o.append('<h2>06 / Standalone performance</h2><p><code>-game</code> standalone, the same wide view in both maps, 1250 frames with the first 300 discarded, editor closed. RTX 4080 SUPER · i7-14700K.</p><table><tr><th>Map · tier · width</th><th>Mean fps</th><th>Median frame ms</th><th>p95 ms</th><th>Median GPU ms</th></tr>')
  for k,v in bench.items():o.append(f'<tr><td>{k}</td><td>{v["fps"]["mean"]}</td><td>{v["FrameTime"]["median"]}</td><td>{v["FrameTime"]["p95"]}</td><td>{v.get("GPUTime",{}).get("median","–")}</td></tr>')
  o.append('</table>')
o.append('<h2>07 / Asset replacement proposals</h2><p>Fab list prices per licence in euros, as returned by the editor\u2019s Fab toolset. <strong>Nothing was purchased.</strong> Only the four approved free Megascans scans were installed, and they are used only in the slice.</p><table><tr><th>Preview</th><th>Asset</th><th>Price</th><th>Proposed use</th></tr>')
for x in fab:
  n=notes.get(x['id'])
  if not n:continue
  pr='Free' if x['free'] or all(l[1] is None for l in x['licenses']) else ' · '.join(f'{l[0]} €{l[1]:.2f}' for l in x['licenses'] if l[1] is not None)
  st={'used':'<span class=tag>installed · used</span>','installed':'<span class=tag>installed · rejected</span>','idle':'<span class=tag>installed · not placed</span>'}.get(n.get('state'),'')
  img=f'<img class=thumb src="{x["thumb"]}" alt="" loading=lazy>' if x.get('thumb') else ''
  o.append(f'<tr><td>{img}</td><td><a href="{x["url"]}">{E(x["title"])}</a><br><small>{E(x["seller"])}</small> {st}</td><td>{pr}</td><td>{E(n["use"])}</td></tr>')
o.append('</table><p><small>Previews load from media.fab.com.</small></p>')
(D/'index.html').write_text('\n'.join(o),encoding='utf-8')
(D/'proposals.json').write_text(json.dumps([dict(id=x['id'],title=x['title'],seller=x['seller'],url=x['url'],thumbnail=x.get('thumb'),licences=x['licenses'],free=x['free'],formats=x['formats'],engines=x.get('engines'),**notes[x['id']]) for x in fab if x['id'] in notes],indent=1,ensure_ascii=False),encoding='utf-8')
print('ok',len(o))
