# Move re-imported scans back to the paths the slice level was saved with, save, and remove redirectors.
B='/Game/Fab/Megascans/3D/'
M={'16df9a4e-b104-499a-8a24-46ec444a0c3f_ybmjabe':'Historic_Mansion_Furniture_Desk_Wood_Old_03_ybmjabe',
   '44ee63f5-a190-4ed9-9349-e89933180c3e_xgthcag':'Historic_Mansion_Furniture_Chair_Mixed_Old_03_xgthcag',
   '0a9f4e37-3785-4a69-9ef3-64f92f5b010b_xgpjahh':'Historic_Mansion_Furniture_Chair_Mixed_Old_07_xgpjahh',
   'a0e0a605-e901-4cd0-a6bc-274783360765_xivsead':'Historic_Mansion_Furniture_Cushion_Leather_Old_01_xivsead'}
out={}
for a,b in M.items():
  if EAL.does_directory_exist(B+a):out[b]=EAL.rename_directory(B+a,B+b)
EAL.save_directory('/Game/Fab/Megascans',only_if_is_dirty=False,recursive=True)
reg=u.AssetRegistryHelpers.get_asset_registry()
redir=[d for d in reg.get_assets_by_path('/Game/Fab/Megascans',True) if str(d.asset_class_path.asset_name)=='ObjectRedirector']
out['redirectors']=len(redir)
out['meshes']=[k for k,v in SCANS.items() if EAL.does_asset_exist(v)]
out
