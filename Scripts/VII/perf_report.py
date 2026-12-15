"""Summarise Documentation/Office/VII/perf/*.csv into perf.json: python Scripts/VII/perf_report.py"""
import csv,json,glob,os,statistics as S
out={}
for f in sorted(glob.glob('Documentation/Office/VII/perf/*.csv')):
  r=list(csv.DictReader(open(f)));tag=os.path.basename(f)[:-4]
  dt=sorted(float(x['dt_ms']) for x in r);gpu=[float(x['gpu_ms']) for x in r];gt=[float(x['game_ms']) for x in r];rt=[float(x['render_ms']) for x in r]
  raw=[float(x['dt_ms']) for x in r]
  jumps=[abs(a-b) for a,b in zip(raw,raw[1:])]
  p=lambda a,q:round(a[min(len(a)-1,int(len(a)*q))],2)
  out[tag]=dict(viewport=f"{r[0]['viewport_x']}x{r[0]['viewport_y']}",screen_percentage=float(r[0]['screen_percentage']),frames=len(r),seconds=round(float(r[-1]['t']),1),
    fps_avg=round(1000*len(r)/sum(raw),1),frame_ms_median=round(S.median(dt),2),frame_ms_p95=p(dt,.95),frame_ms_p99=p(dt,.99),frame_ms_max=round(dt[-1],2),
    fps_1pct_low=round(1000/S.mean(dt[int(len(dt)*.99):]),1),gpu_ms_median=round(S.median(gpu),2),game_ms_median=round(S.median(gt),2),render_ms_median=round(S.median(rt),2),
    hitches_over_2x_median=sum(1 for x in raw if x>2*S.median(dt)),pacing_jitter_ms=round(S.median(jumps),3),pacing_jitter_p99=p(sorted(jumps),.99),
    max_speed=max(float(x['speed']) for x in r))
json.dump(out,open('Documentation/Office/VII/perf.json','w'),indent=1)
for k,v in out.items():print(k,v)
