"""Can the player ever see the added backing or seam backers directly? Conservative test on rendered triangles:
(1) seam backers: rays from 16 reachable eye positions to a dense grid on each backer's room-facing face, against all
    opaque/masked triangles within 60 cm of the target (fewer occluders can only over-report);
(2) window sightlines: rays from eyes near both windows through a 1 cm grid over each glass opening, against the window
    modules and all VIIB boxes (glass treated as transparent). Any first hit on a VIIB box is a failure."""
import sys,json,numpy as np
sys.path.insert(0,'Scripts/VIIB');import tri as T
acts=T.load('Saved/VIIB/after/')
vis=[a for a in acts if not a['hidden'] and a['label'] not in ('MS_Surface','MS_SmokeVeil','VI_SkyDome')]
TR=[];OW=[]
for a in vis:
  for s in a['secs']:
    if s['blend'] in ('BLEND_OPAQUE','BLEND_MASKED'):TR.append(s['tri']);OW+= [a['label']]*len(s['tri'])
TR=np.concatenate(TR);OW=np.array(OW);C=TR.mean(1);TMIN=TR.min(1);TMAX=TR.max(1)
def first(e,p,extra=5.0):
  """first opaque hit on the segment eye->p (+extra cm), using every triangle whose box meets the segment's box"""
  d=p-e;L=np.linalg.norm(d);d=d/L;q=p+d*extra;lo=np.minimum(e,q)-0.01;hi=np.maximum(e,q)+0.01
  m=np.all((TMAX>=lo)&(TMIN<=hi),axis=1);t,f=T.ray(e,d,TR[m]);k=int(np.argmin(t)) if len(t) else -1
  return (OW[m][k],t[k]-L) if k>=0 and np.isfinite(t[k]) else (None,None)
cells=json.load(open('Documentation/Office/VIIB/navmap-after.json'))['cells_list']
eyes=[np.array((c[0],c[1],170.)) for c in cells[::max(1,len(cells)//16)]]
res={'seam_rays':0,'seam_visible':{},'window_rays':0,'window_visible':{}}
for a in [a for a in vis if a['label'].startswith('VIIB_Seam') and not __import__('os').environ.get('WINDOW_ONLY')]:
  lo,hi=a['verts'].min(0),a['verts'].max(0);ax=int(np.argmin(hi-lo))           # thin axis = wall normal
  face=lo[ax] if abs(lo[ax])<abs(hi[ax]) else hi[ax]                             # room-facing side
  near=np.all(np.abs(C-(lo+hi)/2)<60+(hi-lo)/2,axis=1);tr=TR[near];ow=OW[near]
  other=[d for d in range(3) if d!=ax]
  for u_ in np.linspace(lo[other[0]]+0.1,hi[other[0]]-0.1,7):
    for v_ in np.linspace(lo[other[1]]+0.5,hi[other[1]]-0.5,12):
      p=np.zeros(3);p[ax]=face;p[other[0]]=u_;p[other[1]]=v_
      for e in eyes:
        w,_=first(e,p);res['seam_rays']+=1
        if w and w.startswith('VIIB'):res['seam_visible'][w]=res['seam_visible'].get(w,0)+1
win=np.array([('Window01' in a['mesh']) or a['label'].startswith('VIIB') for a in vis])
sel=np.isin(OW,[a['label'] for a in vis if 'Window01' in a['mesh'] or a['label'].startswith('VIIB')])
tr=TR[sel];ow=OW[sel]
weyes=[np.array((c[0],c[1],170.)) for c in cells if c[1]<-150][::6]
for e in weyes:
  for x in list(np.arange(-110,-39,3.0))+list(np.arange(40,111,3.0)):
    for z in np.arange(138,270,3.0):
      p=np.array((x,-260.3,z));d=(p-e)/np.linalg.norm(p-e);w,_=first(e,e+d*400.0,0.0);res['window_rays']+=1
      if w and w.startswith('VIIB'):res['window_visible'][w]=res['window_visible'].get(w,0)+1;res.setdefault('window_examples',[]).append([w,[round(v,1) for v in e],[round(float(x),1),round(float(z),1)]]) if len(res.get('window_examples',[]))<40 else None
res['eyes']=len(eyes);res['window_eyes']=len(weyes)
print({k:v for k,v in res.items() if k!='window_examples'});print(res.get('window_examples',[])[:15]);json.dump(res,open('Documentation/Office/VIIB/backing_visibility'+('_window' if __import__('os').environ.get('WINDOW_ONLY') else '')+'.json','w'),indent=1,default=str)
