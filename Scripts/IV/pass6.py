def instance(label,n,params):
 c=comp(find(label))
 p=folder+'/'+n
 if assets.does_asset_exist(p):mi=load(p)
 else:
  mi=u.AssetToolsHelpers.get_asset_tools().create_asset(n,folder,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
  m.set_material_instance_parent(mi,c.get_material(0))
 for k,v in params.items():assert m.set_material_instance_scalar_parameter_value(mi,k,v)
 m.update_material_instance(mi)
 assets.save_loaded_asset(mi,False)
 c.modify()
 c.set_material(0,mi)
instance('Mesh_Logs','MI_Char',{'PowerGlow':47.})
instance('Mesh_Coals','MI_Bank',{'PowerGlow':74.})
instance('Mesh_Table_Lamp','MI_Burnished',{'Specular':.38,'DetailPower':1.26})
instance('Mesh_Armchair','MI_DeskHide',{'Specular':.34,'DetailScale':2.25,'DetailPower':3.7})
for q in actors:
 n=q.get_actor_label()
 if n=='EXT_Mist':put(q.get_component_by_class(u.ExponentialHeightFogComponent),volumetric_fog_extinction_scale=.069)
 if n=='MS_Desk':q.get_component_by_class(u.LightComponent).set_intensity(14.5)
 if n=='MS_Dusk':q.get_component_by_class(u.LightComponent).set_intensity(195.)
 if n=='MS_ClubBounce':q.get_component_by_class(u.LightComponent).set_intensity(6.7)
 if n=='EXT_Blind' and random.random()<.36:comp(q).set_material(0,load('M_Recess'))
 if n=='EXT_Attic' and bounds(q)[1][0]>40:
  q.set_actor_rotation(R(roll=-8.),True)
 if n=='MS_Mesh_Book' and random.random()<.24:
  b,h=q.get_actor_bounds(False)
  amount=random.uniform(.81,1.04)
  q.set_actor_scale3d(q.get_actor_scale3d()*V(1,1,amount))
  b2,h2=q.get_actor_bounds(False)
  q.set_actor_location(q.get_actor_location()+V(random.uniform(-1.6,1.),0,(b.z-h.z)-(b2.z-h2.z)),False,True)
assert l.save_current_level()
