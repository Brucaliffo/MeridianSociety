def sheet(n,width,height,depth,ma,book):
 path=folder+'/'+n
 if assets.does_asset_exist(path):return load(path)
 nx,ny=80,38
 pts=[];uv=[];tri=[]
 for k in range(2):
  for j in range(ny+1):
   for i in range(nx+1):
    r,s=i/nx,j/ny
    x,y=r-.5,s-.5
    fold=abs(2*x)
    z=(.46*math.sin(math.pi*fold)**.74-.09*fold+.27*fold**10*s**6) if book else .22*abs(y+.12)+.39*s**8*r**8+.035*math.cos(45*s)
    pts.append(V(x*width+.026*math.sin(j*8.15)*fold**25,y*height+.025*math.cos(i*1.35)*(2*y)**20,z-k*depth))
    uv.append(u.Vector2D(r,s))
 def quad(i,j,k,h):tri.extend([u.IntVector(i,j,k),u.IntVector(i,k,h)])
 step=nx+1;off=step*(ny+1)
 for j in range(ny):
  for i in range(nx):
   b=j*step+i
   quad(b,b+1,b+step+1,b+step)
   quad(b+off,b+step+off,b+step+off+1,b+off+1)
   if i==0:quad(b,b+step,b+step+off,b+off)
   if i==nx-1:quad(b+1,b+1+off,b+1+off+step,b+1+step)
   if j==0:quad(b,b+off,b+off+1,b+1)
   if j==ny-1:quad(b+step,b+step+1,b+step+1+off,b+step+off)
 dm=u.DynamicMesh()
 buf=put(u.GeometryScriptSimpleMeshBuffers(),vertices=pts,uv0=uv,triangles=tri)
 dm.append_buffers_to_mesh(buf)
 opt=put(u.GeometryScriptCreateNewStaticMeshAssetOptions(),enable_recompute_normals=True,enable_recompute_tangents=True)
 sm,res=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm,path,opt)
 assert sm,res
 sm.set_material(0,ma)
 assets.save_loaded_asset(sm,False)
 return sm
if not assets.does_asset_exist(folder+'/T_Registry'):
 t=put(u.AssetImportTask(),filename=str(home/'T_Registry.png'),destination_path=folder,automated=True,save=True)
 u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
 index['T_Registry']=folder+'/T_Registry'
def paper(n,tx):
 t=mat(n)
 put(t,two_sided=True)
 bind(tex(t,tx),'BASE_COLOR')
 bind(expr(t,'return normalize(float3(F.xy*.14,1.));',dict(F=tex(t,'T_Fabric_FeltFine_N',uvnode(t,1.8),True,300))),'NORMAL')
 single(t,'ROUGHNESS',.78)
 return finish(t)
leaf=paper('M_Register','T_Registry')
memo=paper('M_Laid','T_Memorandum')
ledger=sheet('SM_LedgerLeaf',40.75,29.3,.085,leaf,True)
note=sheet('SM_CaseSheet',17,24,.065,memo,False)
q=find('MS_Memorandum')
c=comp(q)
c.set_static_mesh(note)
c.set_material(0,memo)
q.set_actor_scale3d(V(1,1,1))
c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
if not any(x.get_actor_label()=='MS_Register' for x in actors):
 q=spawn(u.StaticMeshActor,'Register',(52,-54,82.64),yaw=95)
 c=comp(q)
 c.set_static_mesh(ledger)
 c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
for q in actors:
 if q.get_actor_label() in ['MS_Plate7','MS_Plate10','MS_Reel7']:
  cc=q.get_cine_camera_component()
  fs=cc.focus_settings
  fs.manual_focus_distance={'MS_Plate7':117,'MS_Plate10':57,'MS_Reel7':104}[q.get_actor_label()]
  cc.focus_settings=fs
log('paper built')
assert l.save_current_level()
