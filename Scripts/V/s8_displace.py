# Phase V step 8 (editor started with r.Substrate=1 and r.Nanite.AllowTessellation=1 overrides):
# 'S' renders the slice as is (Substrate only); then Nanite displacement on the two scans and 'D' renders.
in_slice()
A=globals().get('ARGS',{})
rs=u.get_console_variable_float_value if hasattr(u,'get_console_variable_float_value') else None
info={'r.Substrate':u.SystemLibrary.get_console_variable_int_value('r.Substrate'),'r.Nanite.AllowTessellation':u.SystemLibrary.get_console_variable_int_value('r.Nanite.AllowTessellation'),'r.Nanite.Tessellation':u.SystemLibrary.get_console_variable_int_value('r.Nanite.Tessellation')}
def displace(mag):
  src='/Game/Fab/Materials/Standard/M_MS_Base';dst=MAT+'/M_VS_MSDisplaced'
  if not EAL.does_asset_exist(dst):EAL.duplicate_asset(src,dst)
  m=u.load_asset(dst);m.set_editor_property('enable_tessellation',True)
  ds=m.get_editor_property('displacement_scaling');ds.set_editor_property('magnitude',float(mag));ds.set_editor_property('center',0.5);m.set_editor_property('displacement_scaling',ds)
  MEL.recompile_material(m);EAL.save_loaded_asset(m,False)
  done=[]
  for lab in ('VS_Desk','VS_Chair'):
    c=find(lab).static_mesh_component
    for i in range(c.get_num_materials()):
      orig=c.static_mesh.get_material(i);name='MI_VS_Disp_'+orig.get_name();p=MAT+'/'+name
      if not EAL.does_asset_exist(p):EAL.duplicate_asset(orig.get_path_name().split('.')[0],p)
      mi_=u.load_asset(p);MEL.set_material_instance_parent(mi_,m);MEL.update_material_instance(mi_);EAL.save_loaded_asset(mi_,False)
      c.set_material(i,mi_);done.append(name)
  return done
P,M,MP,MM=FOLDER+'/LS_SliceProd',FOLDER+'/LS_SliceMax',FOLDER+'/LS_MacroProd',FOLDER+'/LS_MacroMax'
step=A.get('step','S')
if step=='revert':
  for lab in ('VS_Desk','VS_Chair'):
    c=find(lab).static_mesh_component
    for i in range(c.get_num_materials()):c.set_material(i,c.static_mesh.get_material(i))
  info['reverted']=True
elif step=='S':
  run_batch([(P,'S_Lumen',dict(temporal=8)),(M,'S_PT512',dict(spp=512)),(MP,'SX_Lumen',dict(temporal=8)),(MM,'SX_PT512',dict(spp=512))],'substrate')
  info['queued']='S'
else:
  info['displaced']=displace(A.get('mag',1.0))
  run_batch([(P,'D_Lumen',dict(temporal=8)),(M,'D_PT512',dict(spp=512)),(MP,'DX_Lumen',dict(temporal=8)),(MM,'DX_PT512',dict(spp=512))],'displace')
  info['queued']='D'
info
