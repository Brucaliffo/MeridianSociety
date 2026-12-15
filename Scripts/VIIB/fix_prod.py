# Phase VII-B: environmental corrections to the production office (backup: /Game/Meridian/Backup/L_DetectiveOffice_PhaseVII).
# ARGS: moves (Saved/VIIB/moves.json content), roofs (actor names to remove), dry (bool)
import json
if not world().get_path_name().startswith(PROD+'.'):assert LES.load_level(PROD)
A={q.get_name():q for q in actors()}
log=[]
def mv(q,d,why):
  l=q.get_actor_location();q.modify();q.set_actor_location(V(l.x+d[0],l.y+d[1],l.z+d[2]),False,True)
  log.append([q.get_actor_label(),q.get_name(),[round(x,3) for x in d],why])
def lab(label):return [q for q in actors() if q.get_actor_label()==label]
# 1. walls 0.3 cm into the room so the faces overlap at the four corners; alternate 0 / 0.5 / 1 mm drops so the
#    skirting tops and dado undersides of neighbouring modules are no longer coplanar (z-fighting)
ring=[('StaticMeshActor_302',(0,-.3)),('StaticMeshActor_303',(0,-.3)),('StaticMeshActor_301',(-.3,0)),('StaticMeshActor_300',(-.3,0)),
      ('StaticMeshActor_307',(0,.3)),('StaticMeshActor_306',(0,.3)),('StaticMeshActor_305',(0,.3)),('StaticMeshActor_304',(0,.3)),
      ('StaticMeshActor_308',(.3,0)),('StaticMeshActor_309',(.3,0)),('StaticMeshActor_310',(.3,0))]
drops=[0,-.05,0,-.05,0,-.05,0,-.05,0,-.05,-.1]
for (n,(dx,dy)),dz in zip(ring,drops):
  q=A[n];assert 'Wall_Module' in q.static_mesh_component.static_mesh.get_name(),n
  mv(q,(dx,dy,dz),'wall module into the room for corner overlap; z step against coplanar trims')
# things fitted in those walls travel with them
mv(A['StaticMeshActor_311'],(.3,0,-.05),'door leaf follows its wall module')
for q in lab('MS_Mesh_Curtain_05')+lab('MS_Mesh_Curtain_06')+lab('MS_Surface')+lab('VI_WindowSoft'):mv(q,(0,.3,0),'follows the window wall')
# 2. objects: contact corrections computed on the rendered triangles (settle.py)
for n,m in ARGS['moves'].items():mv(A[n],m['d'],'; '.join(m['why']))
# lights that belong to moved fittings keep their place relative to them
follow={'MS_Sconce':'MS_Mesh_Wall_Lamp_01','MS_Desk':'MS_Mesh_Table_Lamp','MS_Pendant':'MS_Mesh_Chandelier'}
for light,owner in follow.items():
  o=[n for n,m in ARGS['moves'].items() if m['label']==owner][0]
  for q in lab(light):mv(q,ARGS['moves'][o]['d'],'light follows '+owner)
# 3. exterior: the flat Victorian roof slabs read as loose beams above the mansards from every window position
for n in ARGS.get('roofs',[]):
  q=A[n];log.append([q.get_actor_label(),n,None,'removed: roof slab seen edge-on as a floating beam']);EAS.destroy_actor(q)
# 4. opaque backing outside the room shell, and seam backers behind the in-plane module joints
def material(name,rgb,rough):
  p=MATF+'/'+name
  if EAL.does_asset_exist(p):return u.load_asset(p)
  m=u.AssetToolsHelpers.get_asset_tools().create_asset(name,MATF,u.Material,u.MaterialFactoryNew())
  c=MEL.create_material_expression(m,u.MaterialExpressionConstant3Vector,-300,0);c.set_editor_property('constant',u.LinearColor(*rgb,1))
  MEL.connect_material_property(c,'',u.MaterialProperty.MP_BASE_COLOR)
  r=MEL.create_material_expression(m,u.MaterialExpressionConstant,-300,200);r.set_editor_property('r',rough)
  MEL.connect_material_property(r,'',u.MaterialProperty.MP_ROUGHNESS)
  MEL.recompile_material(m);EAL.save_loaded_asset(m,False);return m
dark=material('M_VIIB_Backing',(.02,.018,.016),.95)
paper=material('M_VIIB_SeamPaper',(.55,.51,.47),.75)
wood=material('M_VIIB_SeamWood',(.10,.05,.035),.6)
cube=u.load_asset('/Engine/BasicShapes/Cube')
for q in actors():
  if q.get_actor_label().startswith(('VIIB_Backing','VIIB_Seam')):EAS.destroy_actor(q)
def box(label,lo,hi,m):
  c=[(a+b)/2 for a,b in zip(lo,hi)];s=[(b-a)/100 for a,b in zip(lo,hi)]
  q=EAS.spawn_actor_from_object(cube,V(*c));q.set_actor_label(label);q.set_actor_scale3d(V(*s))
  k=q.static_mesh_component;k.set_material(0,m);k.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
  k.set_editor_property('cast_shadow',True);k.set_editor_property('can_character_step_up_on',u.CanBeCharacterBase.ECB_NO)
  log.append([label,q.get_name(),[round(x,1) for x in lo+hi],'added'])
  return q
B=ARGS['backing']
for i,(lo,hi) in enumerate(B['backing']):box(f'VIIB_Backing_{i:02d}',lo,hi,dark)
for i,(lo,hi,kind) in enumerate(B['seams']):box(f'VIIB_Seam_{i:02d}',lo,hi,paper if kind=='paper' else wood)
if not ARGS.get('dry'):LES.save_current_level()
(ROOT/'Documentation/Office/VIIB/applied.json').write_text(json.dumps(log,indent=1))
len(log)
