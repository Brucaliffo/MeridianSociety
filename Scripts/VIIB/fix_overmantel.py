# The overmantel panel carries raised mouldings 0.9 cm proud of it (x 269.35) that cross the painting's footprint; the
# first pass measured the gap at the frame's back corners only and set the canvas against the panel, so the mouldings
# cut through the canvas. Hang the painting on the mouldings instead (0.1 cm clear of the most forward one).
import json
A={q.get_name():q for q in actors()}
log=json.loads((ROOT/'Documentation/Office/VIIB/applied.json').read_text())
q=A['StaticMeshActor_443'];l=q.get_actor_location();q.modify();q.set_actor_location(V(l.x-0.99,l.y,l.z),False,True)
log.append([q.get_actor_label(),'StaticMeshActor_443',[-0.99,0,0],'overmantel painting hung on the raised mouldings (they cut through the canvas)'])
LES.save_current_level()
(ROOT/'Documentation/Office/VIIB/applied.json').write_text(json.dumps(log,indent=1))
len(log)
