"""Summarise standalone CSV captures: python Scripts/V/bench_report.py"""
import csv,json,statistics
csv.field_size_limit(1<<30)
from pathlib import Path
d=Path('Documentation/Office/V/Benchmark')
out={}
for f in sorted(d.glob('*.csv')):
 rows=list(csv.reader(open(f,newline='',encoding='utf-8',errors='ignore')))
 head=rows[0];data=[r for r in rows[1:] if r!=head and r and r[0] not in ('EVENTS','[HasHeaderRowAtEnd]')]  # rows can be shorter than the final header
 col={k:i for i,k in enumerate(head)}
 def series(k):return [float(r[col[k]]) for r in data if len(r)>col[k] and r[col[k]] not in ('',)]
 warm=300
 res={'frames':len(data),'warmupDiscarded':warm}
 for k in ['FrameTime','GameThreadTime','RenderThreadTime','GPUTime','RHIThreadTime']:
  if k in col:
   v=sorted(series(k)[warm:])
   res[k]=dict(mean=round(statistics.mean(v),2),median=round(v[len(v)//2],2),p95=round(v[int(.95*len(v))],2),p99=round(v[int(.99*len(v))],2),max=round(v[-1],2))
 ft=res['FrameTime']
 res['fps']=dict(mean=round(1000/ft['mean'],1),p95frame=round(1000/ft['p95'],1))
 gpu=[k for k in head if k.startswith('GPU/')]
 res['gpuPasses']=sorted(((k,round(statistics.mean(series(k)[warm:]),3)) for k in gpu),key=lambda x:-x[1])[:12]
 out[f.stem]=res
(d/'summary.json').write_text(json.dumps(out,indent=1))
for k,v in out.items():print(k,v['frames'],v['fps'],{x:v[x]['median'] for x in ['FrameTime','GameThreadTime','RenderThreadTime','GPUTime'] if x in v});print(v['gpuPasses'][:8])
