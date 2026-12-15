# The rug's underside undulates through the floor plane, so a 1 mm lift only moves the coincident ring elsewhere
# (334 -> 1239 cm2). Restore its original height; the remaining ring is checked visually.
import json
A={q.get_name():q for q in actors()}
log=json.loads((ROOT/'Documentation/Office/VIIB/applied.json').read_text())
q=A['StaticMeshActor_316'];l=q.get_actor_location();q.modify();q.set_actor_location(V(l.x,l.y,l.z-0.1),False,True)
log=[r for r in log if r[1]!='StaticMeshActor_316']
LES.save_current_level()
(ROOT/'Documentation/Office/VIIB/applied.json').write_text(json.dumps(log,indent=1))
len(log)
