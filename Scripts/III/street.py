import unreal as u,json,pathlib
ar=u.AssetRegistryHelpers.get_asset_registry()
ar.search_all_assets(True)
o=u.AssetRegistryDependencyOptions()
for k in ('include_soft_package_references','include_hard_package_references'):o.set_editor_property(k,True)
def visit(p,d):
 if p in d or not p.startswith('/Game/'):return
 d[p]=[str(q) for q in ar.get_dependencies(p,o) if str(q).startswith('/Game/')]
 for q in d[p]:visit(q,d)
r={}
for a in ar.get_assets_by_path('/Game/Victorian_House',True):
 p=str(a.package_name)
 if p.endswith(('Mesh_Window_01','Mesh_Window_Frame_01','Mesh_Chimney_01','Mesh_Chimney_Cup','Mesh_Street_light_01','Mesh_Fence_01','Mesh_Molding_Exterior_01','Mesh_Roof_01','Inst_Brick_01','Inst_Brick_02','Inst_Tile_Stone','Mesh_Window_Decor_01')):
  g={}
  visit(p,g)
  r[p]=g
pathlib.Path(u.Paths.project_saved_dir(),'street.json').write_text(json.dumps(r))

