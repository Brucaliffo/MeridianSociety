# Street lamps: their base stood 17 cm above the pavement (base -397, pavement top -414). Lower them onto it.
import json
A={q.get_name():q for q in actors()}
log=json.loads((ROOT/'Documentation/Office/VIIB/applied.json').read_text())
for n in ('StaticMeshActor_1283','StaticMeshActor_1284','StaticMeshActor_1285','StaticMeshActor_1286'):
  q=A[n];l=q.get_actor_location();q.modify();q.set_actor_location(V(l.x,l.y,l.z-17.0),False,True)
  log.append([q.get_actor_label(),n,[0,0,-17.0],'street lamp base lowered onto the pavement (was 17 cm above it)'])
LES.save_current_level()
(ROOT/'Documentation/Office/VIIB/applied.json').write_text(json.dumps(log,indent=1))
len(log)
