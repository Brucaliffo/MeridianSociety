import unreal as u,json,time,math
out=root/'Documentation/Office/Textiles'
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
w=ed.get_editor_world()
assert 'L_DetectiveOffice.' in w.get_path_name()
a=u.get_editor_subsystem(u.EditorActorSubsystem)
l=u.get_editor_subsystem(u.LevelEditorSubsystem)
m=u.MaterialEditingLibrary
V,R=u.Vector,u.Rotator
actors=list(a.get_all_level_actors())
def find(n):return next(q for q in actors if n in q.get_actor_label())
def vec(v):return [round(x,2) for x in (v.x,v.y,v.z)]
def bounds(q):return [vec(v) for v in q.get_actor_bounds(False)]
def dump(n,data):(out/(n+'.json')).write_text(json.dumps(data,indent=1))
def comp(q):return q.static_mesh_component
src=(root/'Scripts/stage_office.py').read_text()
exec(src[:src.index('def build')])
sky=surface('M_Terrace',tex='T_Terrace',glow=34)
if not any('MS_Terrace' in q.get_actor_label() for q in actors):
 q=plane(0,-1180,175,6500,2437.5,sky,0,90)
 q.set_actor_label('MS_Terrace')
 comp(q).set_cast_shadow(False)
glass=surface('M_Showers',tex='T_Rain',glow=12)
glass.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
glass.set_editor_property('two_sided',True)
opacity=mel.create_material_expression(glass,u.MaterialExpressionConstant,-320,440)
opacity.set_editor_property('r',.49)
mel.connect_material_property(opacity,'',u.MaterialProperty.MP_OPACITY)
mel.recompile_material(glass)
assets.save_loaded_asset(glass,False)
for q in actors:
 if not isinstance(q,u.StaticMeshActor):continue
 n=q.get_actor_label()
 if 'Surface' in n and bounds(q)[0][1]<-275:
  comp(q).set_material(0,glass)
 if n=='MS_Mesh_Book':
  q.set_actor_location(q.get_actor_location()+V(random.uniform(-3.5,1.3),0,0),False,True)
 if 'BookPile8' in n:
  q.set_actor_rotation(R(yaw=90+random.uniform(-5,5)),True)
if not any('MS_ClubBounce' in q.get_actor_label() for q in actors):
 lamp('ClubBounce',(-14,62,149),7,(1,.72,.48),183,rot=(-45,109),width=89,height=76)
for q in actors:
 if q.get_actor_label()=='MS_Fire':
  q.get_component_by_class(u.ParticleSystemComponent).activate(True)

