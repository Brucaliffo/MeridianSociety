import unreal as u,json,time,math
if (root/'Content/Meridian/Review03/LS_Meridian_Rain.uasset').exists():
    raise RuntimeError('Use the art3 request to check the revised materials and route.')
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
K=u.SystemLibrary
channel=u.TraceTypeQuery.TRACE_TYPE_QUERY1
def ray(x,y,z=165,complex=True,end=None,ignore=[]):
 hit=K.line_trace_single(w,V(x,y,z),V(*(end or (x,y,-20))),channel,complex,ignore,u.DrawDebugTrace.NONE,False)
 if hit:
  t=hit.to_tuple()
  return [t[9].get_actor_label() if t[9] else '-',vec(t[4])]
door=find('Vintage_Door01')
def sweep(start,end,opened=False,radius=30):
 h=K.capsule_trace_single_by_profile(w,V(*start,97),V(*end,97),radius,92,'Pawn',False,[door] if opened else [],u.DrawDebugTrace.NONE,False)
 if h:
  t=h.to_tuple()
  return [t[9].get_actor_label(),vec(t[5])]
points=[(-365,0),(-245,0),(-100,0),(-38,74),(126,74),(126,-56),(126,-188),(0,-188)]
rows=[]
for i,(x,y) in enumerate(zip(points,points[1:])):
 rows.append([x,y,sweep(x,y,i==0),sweep(x,y,i==0,34)])
dump('walk',rows)
dump('door',dict(closed=sweep(*points[:2]),width=[ray(-270,y,110,True,(-350,y,110),[door]) for y in range(-60,61,2)],height=[ray(-270,0,z,True,(-350,0,z),[door]) for z in range(0,301,2)]))
dump('seats',[[x,y,ray(x,y),ray(x,y,165,False)] for x,y in [(201,-56),(182,-56),(-43,165),(-40,149),(160,-128),(0,90),(-175,0),(44,-60)]])

floors=[]
for start,end in zip(points[1:],points[2:]):
 for i in range(21):
  x,y=[k+(j-k)*i/20 for k,j in zip(start,end)]
  floors.append([x,y,ray(x,y,8,False)])
dump('floor',floors)
dump('stops',[sweep(x,y) for x,y in [((126,-56),(44,-56)),((126,-56),(210,-56)),((-40,74),(-40,180)),((0,-188),(196,-188)),((130,65),(265,65))]])
result={}
for label in ['Curtain_05','Curtain_06','SeatPad','Lumbar','Blotter']:
 q=find(label)
 c=comp(q)
 mi=c.get_material(0)
 tile=m.get_material_instance_scalar_parameter_value(mi,'UVTile')
 desc=c.static_mesh.get_static_mesh_description(0)
 area=uv=0
 for i in range(desc.get_triangle_count()):
  tid=u.TriangleID(i)
  if not desc.is_triangle_valid(tid) or desc.get_triangle_polygon_group(tid).get_editor_property('id_value')!=0:continue
  ids=desc.get_triangle_vertex_instances(tid)
  x,y,z=[desc.get_vertex_position(desc.get_vertex_instance_vertex(v))*q.get_actor_scale3d() for v in ids]
  h,j,k=[desc.get_vertex_instance_uv(v,0) for v in ids]
  area+=(y-x).cross(z-x).length()*.5
  uv+=abs((j.x-h.x)*(k.y-h.y)-(j.y-h.y)*(k.x-h.x))*.5
 result[label]=dict(instance=mi.get_name(),bounds=bounds(q),area=area,uv=uv,cmPerRepeat=math.sqrt(area/uv)/tile,params={str(k):m.get_material_instance_scalar_parameter_value(mi,k) for k in ('UVTile','Normal_Multiply','RoughnessMultiply','BaseColor_Brightness')},maps={str(k):m.get_material_instance_texture_parameter_value(mi,k).blueprint_get_size_x() for k in ('Tex_Normal','Tex_RoughPack','Tex_BaseColor')})
dump('uv',result)

reg=u.AssetRegistryHelpers.get_asset_registry()
cfg=dict(packages=['/Game/Meridian/Maps/L_DetectiveOffice'])
exec((root/'Scripts/office_dependencies.py').read_text())
dump('classes',{p:str(reg.get_assets_by_package_name(p)[0].asset_class_path.asset_name) for p in found})
data=dict(actors=len(actors),missingMeshes=[q.get_actor_label() for q in actors if isinstance(q,u.StaticMeshActor) and not comp(q).static_mesh],closure=found)
dump('verified',data)
dump('marks',[[q.get_actor_label(),bounds(q)] for q in actors if isinstance(q,u.StaticMeshActor) and any(n in q.get_actor_label() for n in ('Armchair','Brooklyn','Door','SeatPad','Terrace','FloorSupport'))])
K.execute_console_command(w,'MAP CHECK')
dims={}
for n in ('Brooklyn','Armchair','SeatPad','Lumbar','Vintage_Door01'):
 q=find(n)
 b=comp(q).static_mesh.get_bounding_box()
 dims[n]=vec((b.max-b.min)*q.get_actor_scale3d())
dump('dimensions',dims)
dump('dialogue',[[x,y,sweep((x,y),(x+1,y),False,34),ray(x,y,8,False)] for x,y in [(126,-56),(-79,-56),(-38,74),(0,-188),(126,74),(-100,0)]])

