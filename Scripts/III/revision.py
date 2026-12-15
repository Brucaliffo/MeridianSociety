for q in actors:
 if q.get_actor_label()=='EXT_Mist':
  put(q.get_component_by_class(u.ExponentialHeightFogComponent),fog_density=.26,start_distance=298.,fog_inscattering_luminance=u.LinearColor(1.05,1.3,1.66,1))
 if q.get_actor_label()=='EXT_Fill':q.get_component_by_class(u.LightComponent).set_intensity(1940.)
 if q.get_actor_label()=='MS_Fire':q.set_actor_scale3d(V(.63,.62,.62))
 if q.get_actor_label()=='MS_ClubBounce':q.get_component_by_class(u.LightComponent).set_intensity(12.)
 if q.get_actor_label()=='MS_Surface' and bounds(q)[0][1]<-270:
  comp(q).set_translucent_sort_priority(5)
solid('M_Sash',(.115,.101,.084),.59)
def wallmat(n,texname,norm):
 t=mat(n)
 v=node(t,'WorldPosition')
 uv=expr(t,'return float2(P.x+P.y,-P.z)/170.;',dict(P=v),2)
 bind(tex(t,texname,uv),'BASE_COLOR')
 bind(tex(t,norm,uv,True,300),'NORMAL')
 single(t,'ROUGHNESS',.59)
 return finish(t)
brick=wallmat('M_StockBrick','T_Brick_D_02','T_Brick_N_02')
assert l.save_current_level()
t=mat('M_StockBrick')
p=node(t,'WorldPosition')
uv=expr(t,'return float2(P.x+P.y,-P.z)/158.;',dict(P=p),2)
texel=tex(t,'T_Brick_D_01',uv)
brickcode="""float2 unit=float2(P.x+P.y,P.z)/float2(22.7,7.6);
unit.x+=.5*fmod(floor(unit.y),2.);
float2 d=abs(frac(unit)-.5)*float2(22.7,7.6);
float edge=max(d.x-10.86,d.y-3.35);
float r=frac(sin(dot(floor(unit),float2(32.321,52.78)))*132.33);
float v=dot(B,float3(.5,.3,.2));
float3 hue=lerp(float3(.21,.086,.041),float3(.118,.078,.049),r);
hue*=.53+.31*r+.97*v;
float joints=smoothstep(-.35,.27,edge+v*.45);
return lerp(hue,float3(.218,.194,.172),joints)*(.79+.14*sin(P.x*.013)+.09*sin(P.z*.012));"""
bind(expr(t,brickcode,dict(P=p,B=texel)),'BASE_COLOR')
bind(expr(t,'return normalize(float3(N.xy*.21,1));',dict(N=tex(t,'T_Brick_N_01',uv,True,300))),'NORMAL')
single(t,'ROUGHNESS',.62)
finish(t)
t=mat('M_HearthPulse')
put(t,material_domain=u.MaterialDomain.MD_LIGHT_FUNCTION)
bind(expr(t,'return .88+.047*sin(T*12.)+.042*sin(T*20.8)+.026*sin(33.1*T+.9*sin(T*4.));',dict(T=node(t,'Time')),1),'EMISSIVE_COLOR')
finish(t)
for n in ('HearthGlow','Embers'):
 c=find(n).get_component_by_class(u.LightComponent)
 c.modify()
 c.set_light_function_material(t)
 put(c,use_inverse_squared_falloff=True,attenuation_radius=262. if n=='Embers' else 212.)
 c.set_intensity(8. if n=='Embers' else 5.2)
 c.set_light_color(u.LinearColor(1,.49,.23,1))
q=find('Armchair')
comp(q).set_material(0,load('MI_Meridian_Chester'))
q=find('MS_Fire')
q.set_actor_scale3d(V(.66,.66,.64))
for q in actors:
 if q.get_actor_label()=='EXT_Mist':put(q.get_component_by_class(u.ExponentialHeightFogComponent),fog_density=.38,start_distance=338.)
 if q.get_actor_label()=='MS_ClubBounce':q.get_component_by_class(u.LightComponent).set_intensity(9.5)
 if q.get_actor_label()=='MS_SM_BookPile8':
  q.set_actor_location(q.get_actor_location()+V(random.uniform(-3.,2.),0,0),False,True)
 if q.get_actor_label()=='EXT_Mesh_Window_Frame_01':
  c=comp(q)
  if random.random()<.30:c.set_material(0,load('M_Recess'))
if not any(q.get_actor_label()=='EXT_Downpipe' for q in actors):
 for i in range(-4,5):
  x=i*625+58
  y=-1470-(i%3)*78
  for z in range(-370,510,136):
   q=mesh('/Engine/BasicShapes/Cylinder',x-284,y+26,z,0,(14,14,137),load('M_WetSlate'))
   q.set_actor_label('EXT_Downpipe')
   comp(q).set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
  for z in [-360,-65,228,459]:
   q=mesh('/Engine/BasicShapes/Cylinder',x-284,y+26,z,0,(19,19,7),load('M_WetSlate'))
   q.set_actor_label('EXT_Collar')
   comp(q).set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
log('third done')
assert l.save_current_level()
def worn(n,diff,norm,packed,mask,colour,rough,scale=1,cloth=False):
 t=mat('M_'+n)
 v=uvnode(t,scale)
 pos=node(t,'WorldPosition')
 base=tex(t,diff,v)
 nn=tex(t,norm,v,True,350)
 pack=tex(t,packed,v,False,650)
 dirt=tex(t,'T_Grunge',expr(t,'return float2(P.x+.61*P.z,P.y-.82*P.z)/78.;',dict(P=pos),2))
 pat=expr(t,'float a=saturate('+mask+');return a*saturate(.12+G.r*1.1+.14*sin(P.x*5.1+P.z*9.)+.16*sin(P.y*.8+P.x*.65));',dict(P=pos,G=dirt,U=v),1)
 inputs=dict(B=base,A=pat,P=pos,C=node(t,'CameraVectorWS'),N=node(t,'VertexNormalWS'),U=v)
 if cloth:
  inputs.pop('N')
  colour=colour.replace('N','float3(0,0,1)')
 else:inputs.pop('N')
 bind(expr(t,'float L=dot(B,float3(.27,.62,.11));return '+colour+';',inputs),'BASE_COLOR')
 bind(expr(t,'return saturate('+rough+');',dict(O=pack,A=pat),1,380),'ROUGHNESS')
 bind(expr(t,'return O.b;',dict(O=pack),1,500),'METALLIC') if not cloth else None
 bind(nn,'NORMAL')
 bind(pack,'AMBIENT_OCCLUSION','R')
 return finish(t)
def replace(label,old,t):
 for q in actors:
  if not isinstance(q,u.StaticMeshActor) or label not in q.get_actor_label():continue
  c=comp(q)
  for i,r in enumerate(c.get_materials()):
   if r and r.get_name() in (old,t.get_name()):
    c.modify()
    c.set_material(i,t)
def dress(label,old,n,textures,mask,col,rgh,scale=1,cloth=False):
 replace(label,old,worn(n,*textures,mask,col,rgh,scale,cloth))
dress('SeatPad','MI_Meridian_Bottle','Bottle',['T_Fabric_Felt_BC','T_Fabric_Velvet_N','T_Fabric_Velvet_ORG'],'1.','float3(.006,.021,.014)*(.54+L*1.6+.25*A)+pow(1.-saturate(C.z),3.)*float3(.017,.031,.023)','O.g*.48+.38',1.45,True)

t=mat('M_InnerPane',True)
single(t,'OPACITY',.017)
single(t,'ROUGHNESS',.42)
single(t,'SPECULAR',.05)
finish(t)
replace('Wall_Module_Window','MI_Vintage_Wall_WindowGlass',t)
t=mat('M_Cinders')
e=expr(t,"""float heat=.35+.26*sin(T*3.1+P.x)+.14*sin(P.y*.8+T*4.5);
return float3(6.,1.45,.32)*heat;""",dict(P=node(t,'WorldPosition'),T=node(t,'Time')))
bind(e,'EMISSIVE_COLOR')
single(t,'ROUGHNESS',.83)
finish(t)
if not any(q.get_actor_label()=='MS_Cinder' for q in actors):
 for j in range(24):
  q=mesh('/Engine/BasicShapes/Sphere',random.uniform(241,265),random.uniform(97,141),random.uniform(2,6),random.randrange(180),(random.uniform(1,4),random.uniform(1,3),random.uniform(.9,2.4)),t)
  q.set_actor_label('MS_Cinder')
  comp(q).set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
  comp(q).set_cast_shadow(False)
for q in actors:
 if q.get_actor_label()=='EXT_Shower':comp(q).set_translucent_sort_priority(2)
 if q.get_actor_label()=='EXT_Mesh_Street_light_01':
  x,y,z=bounds(q)[0]
  q.set_actor_location(q.get_actor_location()+V(91,-191,0),False,True)
 if q.get_actor_label()=='MS_ClubBounce':q.get_component_by_class(u.LightComponent).set_intensity(8.5)
t=mat('M_Drizzle',True)
v=uvnode(t)
ti=node(t,'Time')
noise=expr(t,"""float k=0;
for(int j=0;j<2;j++){
float2 g=UV*float2(193,4.7);
g.x+=.052*g.y+5*j;
float r=frac(sin(floor(g.x)*31.13+j)*141.36);
g.y-=Clock*(2.5+r*2.7)+r*19;
float2 f=frac(g);
k+=smoothstep(.15,.0,abs(f.x-.5))*smoothstep(.13,.0,abs(f.y-.5))*step(.48,r);}
return k*.48;""",dict(UV=v,Clock=ti),1)
bind(noise,'OPACITY')
bind(node(t,'Constant3Vector',constant=u.LinearColor(2.1,2.45,2.88,1)),'EMISSIVE_COLOR')
finish(t)

assert l.save_current_level()
log('corrected')
