# Phase IV close-out, run inside the lab editor through run.py.
# 1. Reimport the corrected registry texture over the existing asset.
# 2. Dump the current placement audit (same layout as audit.json).
# 3. Repeat route, seating, dialogue and dimension checks and the dependency closure.
# 4. Queue the final renders into fresh output folders.
def setp(o,**k):
 for x,y in k.items():o.set_editor_property(x,y)
 return o
task=setp(u.AssetImportTask(),filename=str(home/'T_Registry.png'),destination_path=folder,destination_name='T_Registry',replace_existing=True,replace_existing_settings=False,automated=True,save=True)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
log(('reimport',[str(x) for x in task.get_editor_property('imported_object_paths')]))
sme=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
def textures(mp):
 mt=u.load_asset(mp)
 found={}
 if isinstance(mt,u.MaterialInstance):
  for n in m.get_texture_parameter_names(mt):
   t=m.get_material_instance_texture_parameter_value(mt,n)
   if t:found[t.get_name()]=[t.blueprint_get_size_x(),t.blueprint_get_size_y()]
  base=mt.get_base_material()
 else:base=mt
 if base and not found:
  for t in m.get_used_textures(base):
   if t:found[t.get_name()]=[t.blueprint_get_size_x(),t.blueprint_get_size_y()]
 return found
current=dict(meshes={},materials={},actors=[])
for q in actors:
 if not isinstance(q,u.StaticMeshActor):continue
 c=comp(q)
 sm=c.static_mesh
 if not sm:continue
 p=sm.get_path_name()
 if p not in current['meshes']:current['meshes'][p]=[sm.get_num_triangles(0),sme.get_lod_count(sm)]
 mats=[x.get_path_name() for x in c.get_materials() if x]
 for x in mats:
  if x not in current['materials']:current['materials'][x]=textures(x)
 current['actors'].append([q.get_actor_label(),p,mats,bounds(q)])
dump('current',current)
log(('current',len(current['actors']),len(current['meshes'])))
code=(root/'Scripts/validate_office.py').read_text()
exec(code[code.index('K=u.SystemLibrary'):code.index('result={}')])
exec(code[code.index('dims={}'):])
reg=u.AssetRegistryHelpers.get_asset_registry()
cfg=dict(packages=['/Game/Meridian/Maps/L_DetectiveOffice','/Game/Meridian/Review03/LS_Meridian_Rain','/Game/Meridian/Review04/LS_Plates'])
exec((root/'Scripts/office_dependencies.py').read_text())
kinds={}
for p in found:
 d=reg.get_assets_by_package_name(p)
 kinds[p]=str(d[0].asset_class_path.asset_name) if d else None
dump('classes',kinds)
dump('check',dict(count=len(actors),missing=[q.get_actor_label() for q in actors if isinstance(q,u.StaticMeshActor) and not comp(q).static_mesh],unknown=[k for k,v in kinds.items() if not v],applied={k:[t.get_name() for t in comp(find(k)).get_materials()] for k in ['SeatPad','Blotter','Curtain_05','Armchair','Carpet','Brooklyn','MS_Surface','Fireplace_02']},outside=sum(q.get_actor_label().startswith('EXT_') for q in actors)))
K.execute_console_command(w,'MAP CHECK')
log('close checks complete')
batch=[('FLumen',1920,1,0,4,'LS_Plates'),('FTracer256',1920,1,256,1,'LS_Plates'),('FTracer512',1920,1,512,1,'LS_Plates'),('FPrint',3840,0,0,4,'LS_Plates'),('FFilm',3840,0,0,4,'LS_Meridian_Rain')]
submit()
