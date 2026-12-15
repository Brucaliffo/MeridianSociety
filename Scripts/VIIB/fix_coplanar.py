# Two coplanar pairs left after the main pass: the blotter's underside sheet lies in the desk-top plane after settling,
# and the rug's flat border lies in the floor plane (pre-existing). Lift each 1 mm (invisible) so neither can flicker.
import json
A={q.get_name():q for q in actors()}
log=json.loads((ROOT/'Documentation/Office/VIIB/applied.json').read_text())
for n,why in (('StaticMeshActor_3','blotter lifted 1 mm off the desk top (coplanar faces)'),('StaticMeshActor_435','camera follows the blotter'),
              ('StaticMeshActor_316','rug lifted 1 mm off the floor (its border was coplanar with the boards)')):
  q=A[n];l=q.get_actor_location();q.modify();q.set_actor_location(V(l.x,l.y,l.z+0.1),False,True)
  log.append([q.get_actor_label(),n,[0,0,0.1],why])
LES.save_current_level()
(ROOT/'Documentation/Office/VIIB/applied.json').write_text(json.dumps(log,indent=1))
len(log)
