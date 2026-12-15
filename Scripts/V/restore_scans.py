"""Re-import the four approved free Megascans (raw variant) through the editor's Fab toolset and SAVE them.
Interchange imports stay in memory until saved; the first session's imports were lost when the editor closed.
python Scripts/V/restore_scans.py install | save"""
import sys,json
sys.path.insert(0,'Scripts/V');import mcp
mcp.session()
IDS=['16df9a4e-b104-499a-8a24-46ec444a0c3f','44ee63f5-a190-4ed9-9349-e89933180c3e','0a9f4e37-3785-4a69-9ef3-64f92f5b010b','a0e0a605-e901-4cd0-a6bc-274783360765']
def fab(tool,args):
  return json.loads(json.loads(mcp.call('call_tool',dict(toolset_name='FabToolset.FabToolset',tool_name=tool,arguments=args)))['returnValue'])
def py(code):
  r=json.loads(mcp.call('call_tool',dict(toolset_name='editor_toolset.toolsets.python_scripting.PythonScriptingTools',tool_name='execute_python',arguments=dict(script=dict(content=code,language='Python')))))
  return r.get('returnValue',r)
if sys.argv[1]=='install':
  for i in IDS:
    r=fab('InstallFabListing',dict(listingId=i,assetFormat='gltf'))
    if r.get('status')=='choose-file':
      lst=[v for v in r.values() if isinstance(v,list) and v and isinstance(v[0],dict) and 'fileName' in v[0]][0]
      f=[x for x in lst if x['fileName'].endswith('_ue_raw.zip')][0]
      r=fab('InstallFabListing',dict(listingId=i,assetFormat='gltf',fileId=f['fileId']))
    print(i,r.get('status'),r.get('file') or r.get('message','')[:80])
elif sys.argv[1]=='check':
  print(py("reg=unreal.AssetRegistryHelpers.get_asset_registry()\n[str(d.package_name) for d in reg.get_assets_by_path('/Game/Fab/Megascans/3D',True) if str(d.asset_class_path.asset_name)=='StaticMesh']"))
else:
  print(py("ok=unreal.EditorAssetLibrary.save_directory('/Game/Fab/Megascans',only_if_is_dirty=False,recursive=True)\nok"))
