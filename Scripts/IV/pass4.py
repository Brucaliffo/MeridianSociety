t=mat('M_Runoff',True)
put(t,translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
p=uvnode(t)
ti=node(t,'Time')
code="""float2 d=0;float wet=0;
for(int j=0;j<3;j++){
float2 g=UV*float2(38,18)*(1+j*1.72);
float col=floor(g.x);
float a=frac(sin(col*151.35+47.0*j)*311.17);
float speed=(.04+.27*a*a)*(1.-.33*j);
g.y-=Clock*speed+13*a+.027*sin(Clock*3.1+col);
float2 cell=floor(g);
float r=frac(sin(dot(cell,float2(74.2,36.57)))*778.3);
float2 z=frac(g)-float2(.26+.48*r,.59+.14*sin(r*51));
z.x+=.018*sin(g.y*19.+col)+.023*sin(g.y*6.2);
z.y*=3.65;
z.x+=.014*sin(Clock*.63+g.y);float size=.042+.087*frac(31*r);
float b=(1.-smoothstep(.2,1.,length(z)/size))*step(.34,r);
float tail=(1.-smoothstep(.001,.027,abs(z.x)))*smoothstep(-2.,-.05,z.y)*step(z.y,0.)*step(.62,r);
d+=b*z/size+float2(.13*tail,0);
wet+=b+.24*tail;}
return float3(d,wet);"""
e=expr(t,code,dict(UV=p,Clock=ti))
bind(expr(t,'return float3(D.xy*.46,1.);',dict(D=e)),'NORMAL')
bind(expr(t,'return saturate(.064+D.z*.69+.17*smoothstep(.31,.49,abs(V.x-.5)+.013*sin(V.y*64.)+.021*sin(V.x*72.))+.11*smoothstep(.67,.89,V.y));',dict(D=e,V=p),1,200),'OPACITY')
single(t,'ROUGHNESS',.14)
single(t,'SPECULAR',.37)
put(t,refraction_method=u.RefractionMode.RM_INDEX_OF_REFRACTION)
bind(expr(t,'return 1.+min(D.z,.65)*.009;',dict(D=e),1,370),'REFRACTION')
bind(expr(t,'return float3(.75,.85,1.)*max(0.,-.18+D.y)*12.+.018;',dict(D=e)),'EMISSIVE_COLOR')
finish(t)
log('rain compiled')
for q in actors:
 if q.get_actor_label()=='MS_Surface' and bounds(q)[0][1]<-274:comp(q).set_material(0,t)
t=mat('M_Squall',True)
v=uvnode(t)
ti=node(t,'Time')
r=expr(t,"""float k=0;
for(int j=0;j<3;j++){
float2 g=UV*float2(245,7.8);
g.x+=g.y*(1.9+.3*sin(Clock*.71))+.85*sin(Clock*.61+4*j)+9*j;
float f=frac(sin(floor(g.x)*37.13+j)*96.36);
g.y-=Clock*(3.25+f*3.1)+f*14;
float2 z=frac(g);
k+= (1.-smoothstep(.0,.17,abs(z.x-.5)))*(1.-smoothstep(.01,.17,abs(z.y-.5)))*step(.41,f);}
return k*.165;""",dict(UV=v,Clock=ti),1)
bind(r,'OPACITY')
bind(node(t,'Constant3Vector',constant=u.LinearColor(1.38,1.72,2.1,1)),'EMISSIVE_COLOR')
finish(t)
for q in actors:
 if q.get_actor_label()=='EXT_Shower':comp(q).set_material(0,t)
 if q.get_actor_label()=='EXT_Mist':
  fc=q.get_component_by_class(u.ExponentialHeightFogComponent)
  put(fc,fog_density=.43,enable_volumetric_fog=True,volumetric_fog_distance=3900.,volumetric_fog_extinction_scale=.37)
drapes=[]
for i in range(5):
 t=mat('M_Interior'+str(i))
 v=uvnode(t)
 c=expr(t,"""float a=abs(U.x-.5);
 float fall=.62+.29*cos(U.x*109.)+.085*sin(213.*U.x);
 float edge=smoothstep(.24+.14*sin(U.y*3.+1.),.43,a);
 float shade=1.-smoothstep(LEVEL,LEVEL+.017,U.y);
 return lerp(float3(.018,.021,.029),float3(.27,.204,.123)*fall,max(edge,shade));""".replace('LEVEL',str(.06+.114*i)),dict(U=v))
 bind(c,'BASE_COLOR')
 bind(expr(t,'return X*'+str([.09,1.8,.26,.17,4.6][i])+';',dict(X=c)),'EMISSIVE_COLOR')
 single(t,'ROUGHNESS',.31)
 drapes.append(finish(t))
if not any(q.get_actor_label()=='EXT_Blind' for q in actors):
 for q in actors:
  n=q.get_actor_label()
  if not n.startswith('EXT_') or not isinstance(q,u.StaticMeshActor):continue
  (x,y,z),h=bounds(q)
  if abs(x)>1650:continue
  if n=='EXT_Mesh_Window_Frame_01':
   i=random.choice([0,2,2,3,3,4,1])
   if random.random()>.2:
    b=plane(x,y+13,z,119,197,drapes[i],0,90)
    b.set_actor_label('EXT_Blind')
    comp(b).set_cast_shadow(False)
   if random.random()<.54:
    for side in (-1,1):
     b=mesh('/Engine/BasicShapes/Cube',x+side*72,y+3,z-104,0,(10,29,216),load('M_Portland'))
     b.set_actor_label('EXT_Jamb')
     comp(b).set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
  if n=='EXT_Cylinder' and z>500:
   k=random.uniform(.7,1.65)
   q.set_actor_scale3d(q.get_actor_scale3d()*V(1,1,k))
   q.set_actor_location(q.get_actor_location()+V(0,0,(k-1)*h[2]),False,True)
  if n=='EXT_Cube' and h[0]>270 and 45<h[2]<80:
   for j in range(5):
    b=mesh('/Engine/BasicShapes/Cube',x,y+h[1]+4,j*18+z-h[2],0,(2*h[0],9,4),load('M_WetSlate'))
    b.set_actor_label('EXT_Slate')
    comp(b).set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
assert l.save_current_level()
