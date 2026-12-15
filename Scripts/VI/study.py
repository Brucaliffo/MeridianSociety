# Phase VI: build L_Light_<cfg> from the production map, apply one lighting configuration, save it, render the three shots.
c=ARGS['cfg'];F=CFG['fixed']
def merged(c):
  # A variant names a base configuration and overrides some keys (nested dicts are merged).
  P=CFG['configs'][c]
  if 'base' not in P:return P
  def deep(a,b):
    r=dict(a)
    for k,v in b.items():r[k]=deep(r[k],v) if isinstance(v,dict) and isinstance(r.get(k),dict) else v
    return r
  return deep(merged(P['base']),{k:v for k,v in P.items() if k!='base'})
P=merged(c)
fresh_study(c)
exec(open(str(ROOT/'Scripts/VI/apply_light.py'),encoding='utf-8').read())
# 7. Cameras: identical framing, configuration-specific exposure, white balance and grade.
look=dict(wb=P['wb'],tint=P['tint'],grade=P['grade'],shutter=CFG['shutter'])
labels=[]
for name,sh in CFG['shots'].items():
  iso=100*sh['fstop']**2*CFG['shutter']/2**(P['ev100']+P['shot_ev'].get(name,0))
  cam6('VI_'+name,sh['loc'],sh['target'],sh['focal'],sh['fstop'],sh['focus'],dict(look,iso=iso));labels.append('VI_'+name)
seq=sequence('LS_Light_'+c,labels)
in_study();LES.save_current_level()
if ARGS.get('render',True):run_batch([(seq.get_path_name(),c,dict(width=1920,temporal=8,out=OUT))],'study_'+c)
[world().get_path_name(),c,P['name']]
