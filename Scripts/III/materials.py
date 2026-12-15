def put(o,**kw):
 for k,v in kw.items():o.set_editor_property(k,v)
 return o
def mat(n,trans=False):
 p=folder+'/'+n
 t=load(p) if assets.does_asset_exist(p) else u.AssetToolsHelpers.get_asset_tools().create_asset(n,folder,u.Material,u.MaterialFactoryNew())
 m.delete_all_material_expressions(t)
 if trans:put(t,blend_mode=u.BlendMode.BLEND_TRANSLUCENT,two_sided=True)
 return t
def node(t,cls,x=-700,y=0,**kw):return put(m.create_material_expression(t,getattr(u,'MaterialExpression'+cls),x,y),**kw)
def wire(x,y,i,output=''):
 assert m.connect_material_expressions(x,output,y,i),i
def bind(x,k,output=''):
 assert m.connect_material_property(x,output,getattr(u.MaterialProperty,'MP_'+k)),k
def expr(t,code,inputs,num=3,y=0):
 pins=[put(u.CustomInput(),input_name=k) for k in inputs]
 e=node(t,'Custom',-360,y,code=code,inputs=pins,output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(num)))
 for k,v in inputs.items():wire(v,e,k)
 return e
def finish(t):
 m.recompile_material(t)
 assets.save_loaded_asset(t,False)
 return t
def single(t,key,val,y=0):bind(node(t,'Constant',-200,y,r=val),key)
def solid(n,rgb,rough=.7,emit=0):
 t=mat(n)
 bind(node(t,'Constant3Vector',constant=u.LinearColor(*rgb,1)),'BASE_COLOR')
 single(t,'ROUGHNESS',rough,220)
 if emit:bind(node(t,'Constant3Vector',constant=u.LinearColor(*[x*emit for x in rgb],1)),'EMISSIVE_COLOR')
 return finish(t)
def tex(t,n,uv=None,normal=False,y=0):
 x=node(t,'TextureSample',-820,y,texture=load(n))
 x.auto_set_sample_type() if hasattr(x,'auto_set_sample_type') else None
 if normal:put(x,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
 elif not load(n).get_editor_property('srgb') and 'TC_MASKS' not in str(load(n).get_editor_property('compression_settings')):put(x,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
 elif not load(n).get_editor_property('srgb'):put(x,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
 if uv:wire(uv,x,'UVs')
 return x
def uvnode(t,tile=1):return node(t,'TextureCoordinate',-1120,0,u_tiling=tile,v_tiling=tile)

