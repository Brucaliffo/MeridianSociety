# Phase VI: build L_Light_<cfg> from the production map, apply one lighting configuration, save it, render the three shots.
c=ARGS['cfg'];F=CFG['fixed']
def merged(c):
  # A variant names a base configuration and overrides some keys (nested dicts are merged).
  P=CFG['configs'][c]
  if 'base' not in P:return P
  def deep(a,b):
    r=dict(a)
    for k,v in b.items():r[k]=deep(r[k],v) if isinstance(v,dict) and isinstance(r.get(k),dict) else v
    return r
  return deep(merged(P['base']),{k:v for k,v in P.items() if k!='base'})
P=merged(c)
fresh_study(c)
# 1. Remove the non-physical fills and the fake window source; the sky below replaces them.
for l in F['removed']:set_light(l,False)
for q in actors():  # the production sky card (emissive M_Pearl backdrop) is replaced by the calibrated dome
  if q.get_actor_label().startswith('EXT_Cube') and q.static_mesh_component.get_material(0).get_name()=='M_Pearl':
    q.set_actor_hidden_in_game(True);q.set_is_temporarily_hidden_in_editor(True)
# 2. Physical sky: calibrated dome (cd/m2) captured in real time by a movable sky light.
s=P['sky'];tint=kelvin_rgb(s['k']);n=max(tint);tint=[x/n for x in tint]
if s.get('desat'):grey=sum(tint)/3;tint=[x+(grey-x)*s['desat'] for x in tint];n=max(tint);tint=[x/n for x in tint]
sky=mi('MI_VI_Sky_'+c,sky_material(),{'Luminance':s['horizon'],'Curve':s['curve']},{'Horizon':tint,'Zenith':[x*s['zenith_ratio'] for x in tint]})
dome=EAS.spawn_actor_from_class(u.StaticMeshActor,V(0,0,0));dome.set_actor_label('VI_SkyDome')
smc=dome.static_mesh_component;smc.set_static_mesh(u.load_asset('/Engine/BasicShapes/Sphere'));dome.set_actor_scale3d(V(3000,3000,3000))
smc.set_material(0,sky);smc.set_editor_property('cast_shadow',False);smc.set_editor_property('affect_distance_field_lighting',False)
sl=EAS.spawn_actor_from_class(u.SkyLight,V(0,-400,600));sl.set_actor_label('VI_SkyLight')
k=sl.light_component;k.set_mobility(u.ComponentMobility.MOVABLE)
k.set_editor_property('real_time_capture',True);k.set_editor_property('intensity',1.)
k.set_editor_property('volumetric_scattering_intensity',0.)  # unshadowed in volumetric fog: would light the room air
k.set_editor_property('lower_hemisphere_is_black',True)
# 3. Height fog: exterior air only (starts beyond the room), volumetric haze limited to the room.
f=P['fog'];fog=find('EXT_Mist').component
fog.set_editor_property('fog_density',f['density']);fog.set_editor_property('fog_height_falloff',f['falloff'])
fog.set_editor_property('start_distance',float(f['start']))
L=s['horizon']*f['inscatter_ratio'];fog.set_editor_property('fog_inscattering_luminance',u.LinearColor(*[x*L for x in tint],1))
fog.set_editor_property('volumetric_fog_extinction_scale',f['vol_extinction']);fog.set_editor_property('volumetric_fog_distance',float(f['vol_distance']))
# 4. Rain on the panes and in the street.
show('EXT_Shower',P['rain']=='full');show('MS_Surface',P['rain'] in ('full','glass'))
# 4b. Neutral-density gel on the window glass for the daylight studies (film-set practice; the room light is unchanged).
if P['nd']:
  gel=mi('MI_VI_ND_'+c,nd_material(),{'Transmission':10**-P['nd']})
  for q in [a for a in actors() if a.get_actor_label()=='MS_Surface']:
    o,e=q.get_actor_bounds(False)
    g=EAS.spawn_actor_from_class(u.StaticMeshActor,V(o.x,-284,o.z));g.set_actor_label('VI_NDGel')
    g.static_mesh_component.set_static_mesh(u.load_asset('/Engine/BasicShapes/Plane'))
    g.set_actor_rotation(R(roll=90,pitch=0,yaw=0),False);g.set_actor_scale3d(V(2*e.x/100,2*e.z/100,1))
    g.static_mesh_component.set_material(0,gel);g.static_mesh_component.set_editor_property('cast_shadow',False)
# 4c. Film-set window soft light (variants): a large diffuse source filling each window opening, facing into the room,
# standing in for the sky light a real window would let in beyond what the calibrated dome gives through Lumen.
ws=P.get('window_soft')
if ws:
  wt=kelvin_rgb(ws['k']);g=sum(wt)/3;wt=[x+(g-x)*ws.get('desat',0) for x in wt];n=max(wt);wt=[x/n for x in wt]
  for q in [a for a in actors() if a.get_actor_label()=='MS_Surface']:
    o,e=q.get_actor_bounds(False)
    rl=EAS.spawn_actor_from_class(u.RectLight,V(o.x,ws['y'],o.z));rl.set_actor_label('VI_WindowSoft')
    rl.set_actor_rotation(R(roll=0,pitch=0,yaw=90),False)
    lc=rl.rect_light_component;lc.set_intensity_units(u.LightUnits.CANDELAS);lc.set_intensity(float(ws['cd']))
    lc.set_light_color(u.LinearColor(*wt,1));lc.set_use_temperature(False)
    lc.set_editor_property('source_width',2*e.x*ws.get('scale',1.));lc.set_editor_property('source_height',2*e.z*ws.get('scale',1.))
    lc.set_editor_property('barn_door_angle',88.);lc.set_attenuation_radius(1200.)
    lc.set_editor_property('volumetric_scattering_intensity',float(ws.get('vol',0.)))
# 5. Practicals: real sources, period colour temperatures; constant intensity when lit.
p=P['practicals']
dl=dict(F['desk'],**P.get('desk_lamp',{}))
set_light('MS_Desk',p['desk']>0,cd=p['desk'] or None,k=dl['k'],radius=dl['radius'],spec=1.,vol=P.get('practical_vol'))
set_light('MS_Pendant',p['pendant']>0,cd=p['pendant'] or None,k=F['pendant']['k'],spec=1.)
sc=dict(F['sconce'],**P.get('sconce_lamp',{}))
set_light('MS_Sconce',p['sconce']>0,cd=p['sconce'] or None,k=sc['k'],radius=sc.get('radius'),spec=1.,vol=P.get('practical_vol'))
fire=p['fire']=='full'
set_light('MS_HearthGlow',fire);show('MS_Fire',fire);set_light('MS_Embers',True,cd=6.7 if fire else 3.0)
fl=P.get('fire_light')  # variants: a wood fire is ~1800-1900 K and a broad source, not the production pink tint
if fl:
  if fire:set_light('MS_HearthGlow',True,**fl['flame'])
  set_light('MS_Embers',True,**fl['embers'])
# 5a. The green shade must block the bulb upwards (Phase IV had disabled its shadow): light leaves only through the open bottom.
for q in [a for a in actors() if a.get_actor_label().startswith('MS_Mesh_Table_Lamp')]:
  q.static_mesh_component.set_editor_property('cast_shadow',bool(F.get('shade_shadow',True)))
# 5b. Unlit fittings must not glow: emissive glass of the chandelier and wall bracket follows its light.
def unlit(prefix,parent_path,param,on):
  for q in [a for a in actors() if a.get_actor_label().startswith(prefix)]:
    for cmp in q.get_components_by_class(u.StaticMeshComponent):
      for i in range(cmp.get_num_materials()):
        m=cmp.get_material(i)
        if m and m.get_path_name().split('.')[0] in (parent_path,MATF+'/MI_VI_Off_'+parent_path.split('/')[-1]):
          cmp.set_material(i,u.load_asset(parent_path) if on else mi('MI_VI_Off_'+parent_path.split('/')[-1],u.load_asset(parent_path),{param:0}))
unlit('MS_Mesh_Chandelier','/Game/Victorian_House/Materials/Instance/Tiling/Inst_Plastic_Glossy_02','PowerEmissive',p['pendant']>0)
gb=P.get('unlit_globes')  # variants: unlit milk-glass globes, darker and less glossy than the vendor's bright white plastic
if gb and not p['pendant']:
  gm=mi('MI_VI_UnlitGlobe_'+c,u.load_asset('/Game/Victorian_House/Materials/Instance/Tiling/Inst_Plastic_Glossy_02'),gb.get('scalars',{}),gb.get('vectors',{}))
  for q in [a for a in actors() if a.get_actor_label().startswith('MS_Mesh_Chandelier')]:
    cmp=q.static_mesh_component
    for i in range(cmp.get_num_materials()):
      if 'Glossy_02' in cmp.get_material(i).get_name():cmp.set_material(i,gm)
unlit('MS_Mesh_Wall_Lamp','/Game/Victorian_House/Materials/Instance/Tiling/Inst_Glass_02','Emissive Multi',p['sconce']>0)
# 6. Street gas lamps (Welsbach mantles) for the evening and night.
if P['street_lamps']:
  for q in [a for a in actors() if a.get_actor_label().startswith('EXT_Mesh_Street_light')]:
    pl=EAS.spawn_actor_from_class(u.PointLight,q.get_actor_location()+V(0,0,397+F['street']['z']));pl.set_actor_label('VI_GasLamp')
    lc=pl.point_light_component;lc.set_intensity_units(u.LightUnits.CANDELAS);lc.set_intensity(float(P['street_lamps']))
    lc.set_use_temperature(True);lc.set_temperature(float(F['street']['k']));lc.set_attenuation_radius(1500.);lc.set_editor_property('source_radius',6.)
# 7. Cameras: identical framing, configuration-specific exposure, white balance and grade.
look=dict(wb=P['wb'],tint=P['tint'],grade=P['grade'],shutter=CFG['shutter'])
labels=[]
for name,sh in CFG['shots'].items():
  iso=100*sh['fstop']**2*CFG['shutter']/2**(P['ev100']+P['shot_ev'].get(name,0))
  cam6('VI_'+name,sh['loc'],sh['target'],sh['focal'],sh['fstop'],sh['focus'],dict(look,iso=iso));labels.append('VI_'+name)
seq=sequence('LS_Light_'+c,labels)
in_study();LES.save_current_level()
if ARGS.get('render',True):run_batch([(seq.get_path_name(),c,dict(width=1920,temporal=8,out=OUT))],'study_'+c)
[world().get_path_name(),c,P['name']]
