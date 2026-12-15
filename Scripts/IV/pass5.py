for q in actors:
 n=q.get_actor_label()
 if n=='EXT_Mist':
  put(q.get_component_by_class(u.ExponentialHeightFogComponent),volumetric_fog_extinction_scale=.093,volumetric_fog_start_distance=95.)
 if n=='MS_Fire':q.set_actor_scale3d(V(.61,.58,.55))
 if n=='MS_Cinder':
  q.set_actor_scale3d(q.get_actor_scale3d()*V(1.05,.81,.76))
  q.set_actor_rotation(R(pitch=random.randrange(-16,17),yaw=random.randrange(160)),False)
 if n in ('MS_HearthGlow','MS_Embers'):
  c=q.get_component_by_class(u.LightComponent)
  c.set_intensity(3.1 if n=='MS_HearthGlow' else 6.7)
  c.set_volumetric_scattering_intensity(.16)
  c.set_light_color(u.LinearColor(1,.51,.28,1))
 if n=='EXT_Cube' and isinstance(q,u.StaticMeshActor):
  b,h=bounds(q)
  if h[0]>270 and 45<h[2]<80 and not any(x.get_actor_label()=='EXT_Attic' for x in actors):
   for j in [-1,1]:
    for k,yy,zz,ww,dd,hh,material in [(0,13,-23,76,45,68,'M_WetSlate'),(0,40,-18,53,13,54,'M_Recess'),(0,49,-18,4,4,54,'M_Sash'),(0,49,9,55,4,4,'M_Sash'),(0,25,42,87,68,8,'M_WetSlate')]:
     att=mesh('/Engine/BasicShapes/Cube',b[0]+j*142,b[1]+h[1]+yy,b[2]+zz,0,(ww,dd,hh),load(material))
     att.set_actor_label('EXT_Attic')
     comp(att).set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
t=mat('M_Whisper',True)
v=uvnode(t)
ti=node(t,'Time')
density=expr(t,"""float h=1.-U.y;
float x=U.x-.46-.072*sin(6.*h-T*.8)-.052*sin(11.*h-T*1.65);
float w=.14+.26*h;
float a=exp(-x*x/(w*w))*smoothstep(.0,.35,h)*(1.-smoothstep(.71,.99,h));
return .096*a*(.44+.25*sin(23.*h-T*2.+7.*x)+.18*sin(38.*h-3.1*T+18.*x));""",dict(U=v,T=ti),1)
bind(density,'OPACITY')
bind(node(t,'Constant3Vector',constant=u.LinearColor(.28,.225,.203,1)),'EMISSIVE_COLOR')
finish(t)
ash=solid('M_Ash',(.078,.067,.059),.95)
if not any(q.get_actor_label()=='MS_SmokeVeil' for q in actors):
 q=plane(240,119,53,65,84,t,90,90)
 q.set_actor_label('MS_SmokeVeil')
 comp(q).set_cast_shadow(False)
 for i in range(34):
  q=mesh('/Engine/BasicShapes/Sphere',random.uniform(231,265),random.uniform(95,143),2.6,random.randrange(180),(random.uniform(.9,4),random.uniform(.6,2.4),random.uniform(.22,1.3)),ash)
  q.set_actor_label('MS_Ash')
  comp(q).set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
  comp(q).set_cast_shadow(False)
t=mat('M_EmberBed')
intensity=expr(t,"""float h=sin(P.x*1.731+P.y*.6);
float heat=.36+.23*sin(T*(1.71+h)+P.x*.42)+.22*sin(P.y*.8+T*3.47);
return float3(5.,1.61,.44)*max(.028,heat);""",dict(P=node(t,'WorldPosition'),T=node(t,'Time')))
bind(intensity,'EMISSIVE_COLOR')
single(t,'ROUGHNESS',.94)
finish(t)
for q in actors:
 if q.get_actor_label()=='MS_Cinder':comp(q).set_material(0,t)
assert l.save_current_level()
