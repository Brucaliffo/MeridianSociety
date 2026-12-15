# Phase VII: walkable-area map of the production office for the player capsule (radius R, 176 cm tall).
# Flood fill on a 10 cm grid from MS_Entry using Pawn-profile capsule sweeps (simple collision, what CharacterMovement uses).
# A second pass with complex (visual) traces finds cells the capsule reaches but where it would intersect rendered geometry.
import json
R=ARGS.get('radius',30.);HH=88.;Z=HH+14.;G=10;tag=ARGS.get('tag','before')
w=world();K=u.SystemLibrary
assert w.get_path_name().split('.')[0] in (PROD,FOLDER+'/L_Verify_Prod'),w.get_path_name()
def sweep(a,b,complex=False):
  h=K.capsule_trace_single_by_profile(w,V(a[0],a[1],Z),V(b[0],b[1],Z),R,HH,'Pawn',complex,[],u.DrawDebugTrace.NONE,True)
  if not h:return None
  t=h.to_tuple();return t[9].get_actor_label() if t[9] else '?'
def floor(x,y):
  h=K.line_trace_single(w,V(x,y,60),V(x,y,-30),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
  return h.to_tuple()[4].z if h else None
s=find('MS_Entry').get_actor_location();start=(round(s.x/G)*G,round(s.y/G)*G)
seen={start};todo=[start];edges={}
while todo:
  c=todo.pop()
  for d in ((G,0),(-G,0),(0,G),(0,-G)):
    n=(c[0]+d[0],c[1]+d[1])
    if n in seen or abs(n[0])>700 or abs(n[1])>700:continue
    if sweep(c,n) is None and floor(*n) is not None:seen.add(n);todo.append(n)
clip={}
for c in seen:
  hit=sweep(c,(c[0]+0.5,c[1]),True)
  if hit:clip.setdefault(hit,[]).append(c)
# Camera near-plane check: complex (visual) geometry within 12 cm of the eye (170 cm) anywhere the player can stand.
EYE=170.
def eye(c):
  h=K.sphere_trace_single(w,V(c[0],c[1],EYE),V(c[0]+0.5,c[1],EYE),12.,u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],u.DrawDebugTrace.NONE,True)
  return h.to_tuple()[9].get_actor_label() if h else None
eyeclip={}
for c in seen:
  h=eye(c)
  if h:eyeclip.setdefault(h,[]).append(c)
# Body intrusion deeper than 8 cm into rendered geometry (complex capsule of radius R-8).
deep={}
for c in seen:
  h=K.capsule_trace_single_by_profile(w,V(c[0],c[1],Z),V(c[0]+0.5,c[1],Z),R-8,HH,'Pawn',True,[],u.DrawDebugTrace.NONE,True)
  if h:deep.setdefault(h.to_tuple()[9].get_actor_label(),[]).append(c)
rects=[]
for q in actors():
  if not isinstance(q,u.StaticMeshActor) or q.is_hidden_ed() or not q.static_mesh_component.static_mesh:continue
  o,e=q.get_actor_bounds(False)
  if abs(o.x)<330 and abs(o.y)<280 and 2<o.z-e.z<140 and e.z>4 and e.x<150 and e.y<150:rects.append([q.get_actor_label(),round(o.x-e.x),round(o.y-e.y),round(o.x+e.x),round(o.y+e.y),round(o.z+e.z)])
xs=[c[0] for c in seen];ys=[c[1] for c in seen]
res=dict(radius=R,grid=G,start=start,cells=len(seen),area_m2=round(len(seen)*G*G/1e4,2),bounds=[min(xs),max(xs),min(ys),max(ys)],
  clip={k:len(v) for k,v in sorted(clip.items(),key=lambda kv:-len(kv[1]))},eye_clip={k:len(v) for k,v in eyeclip.items()},deep={k:len(v) for k,v in deep.items()},deep_cells=deep,rects=rects,clip_cells={k:v for k,v in clip.items()},cells_list=sorted(seen))
(ROOT/f'Documentation/Office/VIIB/navmap-{tag}.json').write_text(json.dumps(res))
{k:res[k] for k in ('cells','area_m2','bounds','start','clip','eye_clip','deep')}
