# Phase VI helpers, prepended after Scripts/V/lib.py by Scripts/VI/py.py.
DOC=ROOT/'Documentation/Office/VI'
FOLDER='/Game/Meridian/LightStudy'
MATF=FOLDER+'/Materials'
PROD='/Game/Meridian/Maps/L_DetectiveOffice'
OUT='Saved/Reel/VI'
CFG=json.load(open(str(ROOT/'Scripts/VI/configs.json'),encoding='utf-8'))
def level(c):return FOLDER+'/L_Light_'+c
def in_study():
  p=world().get_path_name();assert p.startswith(FOLDER+'/'),'not a study level: '+p
def fresh_study(c):
  """Open L_Light_<c>, creating it as a copy of the production map the first time (the production map is never saved).
  World assets cannot be deleted and re-created in one editor session, so the study script is idempotent instead:
  it removes its own VI_ actors and sets every property it touches on each run."""
  dst=level(c)
  if not EAL.does_asset_exist(dst):
    assert EAL.duplicate_asset(PROD,dst),'could not duplicate '+dst
    EAL.save_asset(dst,False)
  if not world().get_path_name().startswith(dst+'.'):assert LES.load_level(dst)
  in_study()
  for q in actors():
    l=q.get_actor_label()
    if l.startswith(('VI_SkyDome','VI_SkyLight','VI_GasLamp','VI_NDGel','VI_DeskLamp','VI_WindowSoft')):EAS.destroy_actor(q)
def light(label):
  q=find(label);return q.get_component_by_class(u.LightComponent)
def set_light(label,on=True,cd=None,k=None,rgb=None,radius=None,vol=None,spec=None,shadow_res=None):
  for q in [a for a in actors() if a.get_actor_label()==label]:
    c=q.get_component_by_class(u.LightComponent)
    c.set_visibility(bool(on));q.set_actor_hidden_in_game(not on)
    if cd is not None:c.set_intensity(float(cd))
    if k is not None:c.set_use_temperature(True);c.set_temperature(float(k))
    if rgb is not None:c.set_use_temperature(False);c.set_light_color(u.LinearColor(*[x/255 for x in rgb],1),True)
    if radius is not None:c.set_editor_property('source_radius',float(radius))
    if vol is not None:c.set_editor_property('volumetric_scattering_intensity',float(vol))
    if spec is not None:c.set_editor_property('specular_scale',float(spec))
def show(prefix,on):
  for q in actors():
    if q.get_actor_label().startswith(prefix):q.set_actor_hidden_in_game(not on);q.set_is_temporarily_hidden_in_editor(not on)
def sky_material():
  """Unlit sky dome: luminance-calibrated gradient from horizon to zenith (cd/m2), flagged as sky so the sky light captures it."""
  path=MATF+'/M_VI_Sky'
  if EAL.does_asset_exist(path):return u.load_asset(path)
  m=u.AssetToolsHelpers.get_asset_tools().create_asset('M_VI_Sky',MATF,u.Material,u.MaterialFactoryNew())
  m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT);m.set_editor_property('two_sided',True)
  m.set_editor_property('is_sky',True)
  N=lambda cls,x,y:MEL.create_material_expression(m,cls,x,y)
  cam=N(u.MaterialExpressionCameraVectorWS,-900,0)
  mask=N(u.MaterialExpressionComponentMask,-750,0);mask.set_editor_property('r',False);mask.set_editor_property('g',False);mask.set_editor_property('b',True)
  MEL.connect_material_expressions(cam,'',mask,'')
  neg=N(u.MaterialExpressionMultiply,-600,0);neg.set_editor_property('const_b',-1.)
  MEL.connect_material_expressions(mask,'',neg,'A')
  sat=N(u.MaterialExpressionSaturate,-480,0);MEL.connect_material_expressions(neg,'',sat,'')
  ex=N(u.MaterialExpressionScalarParameter,-480,120);ex.set_editor_property('parameter_name','Curve');ex.set_editor_property('default_value',.5)
  pw=N(u.MaterialExpressionPower,-340,0);MEL.connect_material_expressions(sat,'',pw,'Base');MEL.connect_material_expressions(ex,'',pw,'Exponent')
  h=N(u.MaterialExpressionVectorParameter,-340,-200);h.set_editor_property('parameter_name','Horizon');h.set_editor_property('default_value',u.LinearColor(1,1,1,1))
  z=N(u.MaterialExpressionVectorParameter,-340,-380);z.set_editor_property('parameter_name','Zenith');z.set_editor_property('default_value',u.LinearColor(1,1,1,1))
  lp=N(u.MaterialExpressionLinearInterpolate,-160,-200)
  MEL.connect_material_expressions(h,'',lp,'A');MEL.connect_material_expressions(z,'',lp,'B');MEL.connect_material_expressions(pw,'',lp,'Alpha')
  lum=N(u.MaterialExpressionScalarParameter,-160,0);lum.set_editor_property('parameter_name','Luminance');lum.set_editor_property('default_value',1.)
  mul=N(u.MaterialExpressionMultiply,0,-100);MEL.connect_material_expressions(lp,'',mul,'A');MEL.connect_material_expressions(lum,'',mul,'B')
  MEL.connect_material_property(mul,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
  MEL.recompile_material(m);EAL.save_loaded_asset(m,False)
  return m
def lamp_glass():
  path=MATF+'/MI_VI_StreetGlass'
  if not EAL.does_asset_exist(path):
    mi=u.AssetToolsHelpers.get_asset_tools().create_asset('MI_VI_StreetGlass',MATF,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi,u.load_asset('/Game/Victorian_House/Materials/Instance/Tiling/Inst_Plastic_Glossy_03'))
    EAL.save_loaded_asset(mi,False)
  return u.load_asset(path)
def mi(name,parent,scalars={},vectors={}):
  path=MATF+'/'+name
  m=u.load_asset(path) if EAL.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,MATF,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
  MEL.set_material_instance_parent(m,parent)
  for k,v in scalars.items():MEL.set_material_instance_scalar_parameter_value(m,k,float(v))
  for k,v in vectors.items():MEL.set_material_instance_vector_parameter_value(m,k,u.LinearColor(*v,1) if len(v)==3 else u.LinearColor(*v))
  MEL.update_material_instance(m);EAL.save_loaded_asset(m,False)
  return m
def kelvin_rgb(k):
  """Planckian locus approximation (Tanner Helland), linear-ish sRGB 0..1; used for the sky tint."""
  t=k/100.
  r=1. if t<=66 else min(1,max(0,329.698727446*((t-60)**-0.1332047592)/255))
  g=min(1,max(0,(99.4708025861*math.log(t)-161.1195681661)/255)) if t<=66 else min(1,max(0,288.1221695283*((t-60)**-0.0755148492)/255))
  b=1. if t>=66 else (0. if t<=19 else min(1,max(0,(138.5177312231*math.log(t-10)-305.0447927307)/255)))
  return [(x**2.2) for x in (r,g,b)]
def cam6(label,loc,target,focal,fstop,focus,look):
  """Identical framing in every study level; exposure, white balance and grade come from the configuration."""
  q=find(label,False)
  if not q:
    q=EAS.spawn_actor_from_class(u.CineCameraActor,V(*loc));q.set_actor_label(label)
  q.get_cine_camera_component().post_process_settings=find('MS_View').get_cine_camera_component().post_process_settings  # production Lumen settings
  q.set_actor_location_and_rotation(V(*loc),u.MathLibrary.find_look_at_rotation(V(*loc),V(*target)),False,True)
  c=q.get_cine_camera_component()
  fb=c.filmback;fb.sensor_width=36.;fb.sensor_height=20.25;c.filmback=fb
  c.current_focal_length=float(focal);c.current_aperture=float(fstop)
  fs=c.focus_settings;fs.focus_method=u.CameraFocusMethod.MANUAL;fs.manual_focus_distance=float(focus);c.focus_settings=fs
  pp=c.post_process_settings
  def o(k,v):pp.set_editor_property('override_'+k,True);pp.set_editor_property(k,v)
  o('auto_exposure_method',u.AutoExposureMethod.AEM_MANUAL);o('auto_exposure_apply_physical_camera_exposure',True)
  o('camera_iso',float(look['iso']));o('camera_shutter_speed',float(look['shutter']));o('auto_exposure_bias',0.)
  o('depth_of_field_fstop',float(fstop))
  o('white_temp',float(look['wb']));o('white_tint',float(look.get('tint',0)))
  g=look['grade']
  o('color_saturation',u.Vector4(*[g['sat']]*3+[1]));o('color_contrast',u.Vector4(*[g['contrast']]*3+[1]))
  o('color_gamma',u.Vector4(*g.get('gamma',[1,1,1])+[1]));o('color_gain',u.Vector4(*g.get('gain',[1,1,1])+[1]))
  o('color_offset',u.Vector4(*g.get('offset',[0,0,0])+[0]))
  o('color_saturation_shadows',u.Vector4(*[g.get('sat_shadows',1)]*3+[1]))
  o('color_saturation_highlights',u.Vector4(*[g.get('sat_highlights',1)]*3+[1]))
  o('film_toe',float(g.get('toe',.55)));o('film_shoulder',float(g.get('shoulder',.26)));o('film_slope',float(g.get('slope',.88)))
  o('film_black_clip',0.);o('film_white_clip',float(g.get('white_clip',.04)))
  o('bloom_method',u.BloomMethod.BM_SOG);o('bloom_intensity',float(g.get('bloom',.1)));o('bloom_threshold',-1.)
  o('vignette_intensity',float(g.get('vignette',.3)))
  o('film_grain_intensity',float(g.get('grain',.12)));o('film_grain_intensity_shadows',float(g.get('grain',.12)))
  o('local_exposure_highlight_contrast_scale',float(g.get('le_high',.8)));o('local_exposure_shadow_contrast_scale',float(g.get('le_shadow',.95)))
  o('local_exposure_detail_strength',1.)
  o('scene_fringe_intensity',0.);o('lens_flare_intensity',0.)
  c.post_process_settings=pp
  return q
def nd_material():
  """Neutral-density window gel (modulate): darkens only the view through the glass, as gels do on a film set."""
  path=MATF+'/M_VI_NDGel'
  if EAL.does_asset_exist(path):return u.load_asset(path)
  m=u.AssetToolsHelpers.get_asset_tools().create_asset('M_VI_NDGel',MATF,u.Material,u.MaterialFactoryNew())
  m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT);m.set_editor_property('blend_mode',u.BlendMode.BLEND_MODULATE)
  m.set_editor_property('two_sided',True)
  t=MEL.create_material_expression(m,u.MaterialExpressionScalarParameter,-300,0);t.set_editor_property('parameter_name','Transmission');t.set_editor_property('default_value',.125)
  MEL.connect_material_property(t,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
  MEL.recompile_material(m);EAL.save_loaded_asset(m,False)
  return m
