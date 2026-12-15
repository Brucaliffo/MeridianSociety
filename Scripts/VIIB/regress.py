# Phase VII: repeat the Phase IV navigation regression checks (routes, door, seats, stops, dialogue marks, dimensions)
# on the current production map and compare with Documentation/Office/IV.
import json
w=world();K=u.SystemLibrary;OUTD=ROOT/'Documentation/Office/VIIB/regress';OUTD.mkdir(parents=True,exist_ok=True)
assert w.get_path_name().startswith(PROD+'.')
acts=list(actors())
def fnd(n):return next(q for q in acts if n in q.get_actor_label())
def vec(v):return [round(x,2) for x in (v.x,v.y,v.z)]
def ray(x,y,z=165,complex=True,end=None,ignore=[]):
  hit=K.line_trace_single(w,V(x,y,z),V(*(end or (x,y,-20))),u.TraceTypeQuery.TRACE_TYPE_QUERY1,complex,ignore,u.DrawDebugTrace.NONE,False)
  if hit:
    t=hit.to_tuple();return [t[9].get_actor_label() if t[9] else '-',vec(t[4])]
door=fnd('Vintage_Door01')
def sweep(start,end,opened=False,radius=30):
  h=K.capsule_trace_single_by_profile(w,V(*start,97),V(*end,97),radius,92,'Pawn',False,[door] if opened else [],u.DrawDebugTrace.NONE,False)
  if h:t=h.to_tuple();return [t[9].get_actor_label(),vec(t[5])]
points=[(-365,0),(-245,0),(-100,0),(-38,74),(126,74),(126,-56),(126,-188),(0,-188)]
R={}
R['walk']=[[list(a),list(b),sweep(a,b,i==0),sweep(a,b,i==0,34)] for i,(a,b) in enumerate(zip(points,points[1:]))]
R['door']=dict(closed=sweep(*points[:2]),width=[ray(-270,y,110,True,(-350,y,110),[door]) for y in range(-60,61,2)],height=[ray(-270,0,z,True,(-350,0,z),[door]) for z in range(0,301,2)])
R['seats']=[[x,y,ray(x,y),ray(x,y,165,False)] for x,y in [(201,-56),(182,-56),(-43,165),(-40,149),(160,-128),(0,90),(-175,0),(44,-60)]]
fl=[]
for a,b in zip(points[1:],points[2:]):
  for i in range(21):x,y=[k+(j-k)*i/20 for k,j in zip(a,b)];fl.append([x,y,ray(x,y,8,False)])
R['floor']=fl
R['stops']=[sweep(x,y) for x,y in [((126,-56),(44,-56)),((126,-56),(210,-56)),((-40,74),(-40,180)),((0,-188),(196,-188)),((130,65),(265,65))]]
dims={}
for n in ('Brooklyn','Armchair','SeatPad','Lumbar','Vintage_Door01'):
  q=fnd(n);b=q.static_mesh_component.static_mesh.get_bounding_box();dims[n]=vec((b.max-b.min)*q.get_actor_scale3d())
R['dimensions']=dims
R['dialogue']=[[x,y,sweep((x,y),(x+1,y),False,34),ray(x,y,8,False)] for x,y in [(126,-56),(-79,-56),(-38,74),(0,-188),(126,74),(-100,0)]]
res={}
for k,v in R.items():
  (OUTD/(k+'.json')).write_text(json.dumps(v,indent=1))
  old=json.loads((ROOT/f'Documentation/Office/IV/{k}.json').read_text())
  res[k]='identical' if json.loads(json.dumps(v))==old else 'DIFFERENT'
res
