# Phase VII-B: (re)build the opaque backing and seam backers from Saved/VIIB/backing.json (Scripts/VIIB/backing.py).
# Replaces any earlier VIIB_ actors. No collision: they are outside the walkable room and only stop light.
import json
B=json.loads((ROOT/'Saved/VIIB/backing.json').read_text())
log=[r for r in json.loads((ROOT/'Documentation/Office/VIIB/applied.json').read_text()) if not r[0].startswith(('VIIB_Backing','VIIB_Seam'))]
for q in actors():
  if q.get_actor_label().startswith(('VIIB_Backing','VIIB_Seam')):EAS.destroy_actor(q)
dark,paper,wood=[u.load_asset(MATF+'/'+n) for n in ('M_VIIB_Backing','M_VIIB_SeamPaper','M_VIIB_SeamWood')]
cube=u.load_asset('/Engine/BasicShapes/Cube')
def box(label,lo,hi,m):
  c=[(a+b)/2 for a,b in zip(lo,hi)];s=[(b-a)/100 for a,b in zip(lo,hi)]
  q=EAS.spawn_actor_from_object(cube,V(*c));q.set_actor_label(label);q.set_actor_scale3d(V(*s));q.set_folder_path('VIIB_Backing')
  k=q.static_mesh_component;k.set_material(0,m);k.set_collision_profile_name('NoCollision');k.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
  k.set_editor_property('can_character_step_up_on',u.CanBeCharacterBase.ECB_NO);k.set_editor_property('generate_overlap_events',False)
  log.append([label,q.get_name(),[round(x,1) for x in lo+hi],'added (opaque backing)' if m==dark else 'added (seam backer, wall colour)'])
for i,(lo,hi) in enumerate(B['backing']):box(f'VIIB_Backing_{i:02d}',lo,hi,dark)
for i,(lo,hi,kind) in enumerate(B['seams']):box(f'VIIB_Seam_{i:02d}',lo,hi,paper if kind=='paper' else wood)
LES.save_current_level()
(ROOT/'Documentation/Office/VIIB/applied.json').write_text(json.dumps(log,indent=1))
q=[a for a in actors() if a.get_actor_label()=='VIIB_Backing_02'][0].static_mesh_component
[len(log),str(q.get_collision_enabled()),str(q.get_collision_profile_name())]
