# Phase V step 5: period details, imperfections, PT-correct glass and physically plausible lights (slice only).
in_slice()
A=globals().get('ARGS',{})
log={}
T={n:import_tex('Scripts/V/tex/%s.png'%n,srgb=not n.endswith('_R'),gray=n.endswith('_R')) for n in ['T_VS_Blotter','T_VS_Blotter_R','T_VS_Dust','T_VS_InkStain','T_VS_EnvelopeA','T_VS_EnvelopeB']}
P=u.MaterialProperty
# paper-like opaque surface
m=new_material('M_VS_Paper')
bc=tparam(m,'BaseColor',T['T_VS_EnvelopeA'],-600,0)
MEL.connect_material_property(bc,'RGB',P.MP_BASE_COLOR)
r=tparam(m,'Roughness',T['T_VS_Blotter_R'],-600,300,u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
rs=sparam(m,'RoughnessScale',1.0,-600,550);mul=node(m,u.MaterialExpressionMultiply,-300,350)
MEL.connect_material_expressions(r,'R',mul,'A');MEL.connect_material_expressions(rs,'',mul,'B');MEL.connect_material_property(mul,'',P.MP_ROUGHNESS)
MEL.connect_material_property(sparam(m,'Specular',0.35,-300,600),'',P.MP_SPECULAR)
m.set_editor_property('two_sided',True);finish(m)
# deferred decal: colour + coverage + roughness
d=new_material('M_VS_Decal')
d.set_editor_property('material_domain',u.MaterialDomain.MD_DEFERRED_DECAL);d.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
t=tparam(d,'Decal',T['T_VS_Dust'],-700,0)
MEL.connect_material_property(t,'RGB',P.MP_BASE_COLOR)
op=sparam(d,'Opacity',0.35,-700,300);mo=node(d,u.MaterialExpressionMultiply,-350,250)
MEL.connect_material_expressions(t,'A',mo,'A');MEL.connect_material_expressions(op,'',mo,'B');MEL.connect_material_property(mo,'',P.MP_OPACITY)
MEL.connect_material_property(sparam(d,'Roughness',0.85,-350,450),'',P.MP_ROUGHNESS)
finish(d)
# thin glass for picture frames (raster and Path Tracer agree; the vendor glass renders milky in the PT)
g=new_material('M_VS_ThinGlass')
g.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT);g.set_editor_property('shading_model',u.MaterialShadingModel.MSM_THIN_TRANSLUCENT)
g.set_editor_property('translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
MEL.connect_material_property(node(g,u.MaterialExpressionConstant3Vector,-400,0,constant=u.LinearColor(0.04,0.04,0.04,1)),'',P.MP_BASE_COLOR)
MEL.connect_material_property(sparam(g,'Roughness',0.04,-400,150),'',P.MP_ROUGHNESS)
MEL.connect_material_property(sparam(g,'Opacity',A.get('glass_opacity',0.12),-400,300),'',P.MP_OPACITY)
to=node(g,u.MaterialExpressionThinTranslucentMaterialOutput,-100,450)
MEL.connect_material_expressions(node(g,u.MaterialExpressionConstant3Vector,-400,450,constant=u.LinearColor(0.9,0.92,0.9,1)),'',to,'')
finish(g)
# instances
mBlot=mi('MI_VS_Blotter',m,{'RoughnessScale':1.0,'Specular':0.3},{'BaseColor':T['T_VS_Blotter'],'Roughness':T['T_VS_Blotter_R']})
mEnvA=mi('MI_VS_EnvelopeA',m,{'RoughnessScale':0.88,'Specular':0.35},{'BaseColor':T['T_VS_EnvelopeA'],'Roughness':T['T_VS_Blotter_R']})
mEnvB=mi('MI_VS_EnvelopeB',m,{'RoughnessScale':0.88,'Specular':0.35},{'BaseColor':T['T_VS_EnvelopeB'],'Roughness':T['T_VS_Blotter_R']})
mDust=mi('MI_VS_Dust',d,{'Opacity':A.get('dust',0.3),'Roughness':0.9},{'Decal':T['T_VS_Dust']})
mInk=mi('MI_VS_InkStain',d,{'Opacity':0.9,'Roughness':0.35},{'Decal':T['T_VS_InkStain']})
# 1. blotting paper with mirrored offsets
find('MS_Blotter').static_mesh_component.set_material(0,mBlot);log['blotter']='MI_VS_Blotter on MS_Blotter (actor override)'
# 2. glass on the two desk photographs
for l in ['MS_Mesh_Picture_06','MS_Mesh_Picture_07']:
  c=find(l).static_mesh_component
  for i in range(c.get_num_materials()):
    if c.get_material(i) and 'Glass' in c.get_material(i).get_name():c.set_material(i,g);log[l]='slot %d -> M_VS_ThinGlass'%i
# 3. decals
def decal(label,mat,loc,size,yaw=0):
  q=find(label,False)
  if not q:q=EAS.spawn_actor_from_class(u.DecalActor,V(*loc));q.set_actor_label(label);q.tags=['VSliceAdded']
  q.set_actor_location_and_rotation(V(*loc),u.Rotator(pitch=-90,yaw=yaw,roll=0),False,True)
  c=q.decal;c.set_decal_material(mat);c.set_editor_property('decal_size',V(*size));return q
desk=find('VS_Desk');o,e=desk.get_actor_bounds(False)
# UE5 DecalSize is a half-extent: the box covers the desk top only (z 78..84)
decal('VS_DustDecal',mDust,(o.x,o.y,81),(3,e.y,e.x),A.get('dust_yaw',0))
decal('VS_InkStain',mInk,(62,-97,81),(2,5,5),25)
# 4. two posted envelopes by the sitter's hand
plane=u.load_asset('/Engine/BasicShapes/Plane')
for lab,mat,loc,yaw in [('VS_EnvelopeA',mEnvA,(70,-104,81.12),12),('VS_EnvelopeB',mEnvB,(74,-112,81.32),-9)]:
  q=place(lab,'/Engine/BasicShapes/Plane',loc,yaw,(0.090,0.140,1));q.static_mesh_component.set_material(0,mat)
  q.static_mesh_component.set_cast_shadow(True)
log['envelopes']='14 x 9 cm, two stacked, invented stamp design'
# 5. lights: period carbon-filament lamp, no hidden fill lights
for l in ['MS_ClubBounce','MS_Portrait']:
  c=find(l).get_component_by_class(u.LocalLightComponent);c.set_visibility(False);log[l]='disabled (non-physical fill)'
c=find('MS_Desk').get_component_by_class(u.LocalLightComponent)
c.set_editor_property('intensity',A.get('lamp_cd',16.0));c.set_editor_property('temperature',A.get('lamp_k',2300.0));c.set_editor_property('source_radius',2.5)
c.set_editor_property('specular_scale',1.0);log['MS_Desk']='16 cd (16 candlepower), 2300 K, 2.5 cm source, specular 1.0'
for l in ['MS_Dusk','MS_Pendant','MS_HearthGlow']:
  c=find(l).get_component_by_class(u.LocalLightComponent);c.set_editor_property('specular_scale',1.0)
log['specular']='specular_scale 1.0 on all remaining lights (energy-conserving reflections)'
assert LES.save_current_level()
(DOC/'changes-details.json').write_text(json.dumps(log,indent=1))
if A.get('preview',True):submit(u.load_asset(FOLDER+'/LS_SliceProd'),A.get('tag','Details'),width=1280,temporal=1,warm=16)
log
