t=mat('M_Runoff',True)
put(t,translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
p=uvnode(t)
ti=node(t,'Time')
code="""float2 d=0;float wet=0;
for(int j=0;j<3;j++){
float2 g=UV*float2(32,15)*(1+j*1.72);
float col=floor(g.x);
float a=frac(sin(col*151.35+47.0*j)*311.17);
float speed=(.04+.27*a*a)*(1.-.33*j);
g.y-=Clock*speed+13*a+.027*sin(Clock*3.1+col);
float2 cell=floor(g);
float r=frac(sin(dot(cell,float2(74.2,36.57)))*778.3);
float2 z=frac(g)-float2(.26+.48*r,.59+.14*sin(r*51));
z.x+=.018*sin(g.y*19.+col)+.023*sin(g.y*6.2);
z.y*=3.65;
float size=.056+.099*frac(31*r);
float b=(1.-smoothstep(.2,1.,length(z)/size))*step(.34,r);
float tail=(1.-smoothstep(.001,.027,abs(z.x)))*smoothstep(-2.,-.05,z.y)*step(z.y,0.)*step(.62,r);
d+=b*z/size+float2(.13*tail,0);
wet+=b+.24*tail;}
return float3(d,wet);"""
e=expr(t,code,dict(UV=p,Clock=ti))
bind(expr(t,'return float3(D.xy*.46,1.);',dict(D=e)),'NORMAL')
bind(expr(t,'return saturate(.07+D.z*.74);',dict(D=e),1,200),'OPACITY')
single(t,'ROUGHNESS',.14)
single(t,'SPECULAR',.37)
put(t,refraction_method=u.RefractionMode.RM_INDEX_OF_REFRACTION)
bind(expr(t,'return 1.+min(D.z,.65)*.012;',dict(D=e),1,370),'REFRACTION')
bind(expr(t,'return float3(.75,.85,1.)*max(0.,-.18+D.y)*12.+.018;',dict(D=e)),'EMISSIVE_COLOR')
finish(t)
log('rain compiled')
for q in actors:
 if q.get_actor_label()=='MS_Terrace' or q.get_actor_label().startswith('EXT_'):a.destroy_actor(q)
 elif q.get_actor_label()=='MS_Surface' and bounds(q)[0][1]<-275:comp(q).set_material(0,load('M_Runoff'))
def ext(obj,x,y,z,size,ma=None,yaw=0,roll=0):
 q=mesh(obj,x,y,z,yaw,size,roll=roll)
 q.set_actor_label('EXT_'+obj.split('/')[-1])
 c=comp(q)
 c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
 if ma:c.set_material(0,ma)
 return q
def block(x,y,z,dx,dy,dz,ma):return ext('/Engine/BasicShapes/Cube',x,y,z,(dx,dy,dz),ma)
def wallmat(n,texname,norm):
 t=mat(n)
 v=node(t,'WorldPosition')
 uv=expr(t,'return float2(P.x+P.y,-P.z)/310.;',dict(P=v),2)
 bind(tex(t,texname,uv),'BASE_COLOR')
 bind(tex(t,norm,uv,True,300),'NORMAL')
 single(t,'ROUGHNESS',.59)
 return finish(t)
brick=wallmat('M_StockBrick','T_Brick_D_01','T_Brick_N_01')
stone=solid('M_Portland',(.28,.26,.22))
lead=solid('M_WetSlate',(.048,.06,.071),.29)
paint=solid('M_Sash',(.29,.26,.21),.55)
dark=solid('M_Recess',(.014,.019,.026),.27)
lit=solid('M_Occupied',(.55,.31,.14),.46,2.1)
road=solid('M_WetRoad',(.044,.051,.056),.18)
sky=solid('M_Pearl',(.46,.61,.8),1,7)
block(0,-5100,-2800,32000,20,8400,sky)
block(0,-1000,-439,7500,1600,25,road)
for y in [-1310,-392]:block(0,y,-414,7500,225,17,load('Inst_Tile_Stone'))
for i in range(-4,5):
 x=i*625+58
 y=-1470-(i%3)*78
 top=513+random.choice([0,24,76,-14])
 block(x,y-223,-412,622,446,top+412,brick)
 block(x,y-206,top,632,480,26,lead)
 block(x,y-232,top+25,572,426,102,lead)
 ext('Mesh_Roof_01',x,y-205,top+119,(573,421,41))
 for side in (-1,1):
  xx=x+side*252
  ext('Mesh_Chimney_01',xx,y-166,top+46,.86)
  ext('Mesh_Chimney_Cup',xx,y-166,top+186,.64)
  for dx in [-22,13]:ext('/Engine/BasicShapes/Cylinder',xx+dx,y-166,top+212,(21,21,56),brick)
 for z in [top-23,top-312,top-619]:
  block(x,y+5,z,626,28,12,stone)
  for j in [-1,0,1]:
   xx=x+j*190
   h=z-247
   block(xx,y+2,h-5,144,14,214,dark)
   frame=ext('Mesh_Window_Frame_01',xx,y+14,h,(25,145,204),yaw=90)
   comp(frame).set_material(0,lit if random.random()<.14 else dark)
   for dx in [-62,0,62]:block(xx+dx,y+29,h,4,7,202,paint)
   for dh in [0,51,101,151,201]:block(xx,y+29,h+dh,130,7,5 if dh!=101 else 9,paint)
   block(xx,y+17,h-10,161,43,12,stone)
   block(xx,y+13,h+204,155,28,15,stone)
for x in [-1110,-280,365,1020]:
 ext('Mesh_Street_light_01',x,-445,-397,1.22)
for x in range(-1680,1750,280):ext('Mesh_Fence_01',x,-1198,-397,.69)
for i in range(3):
 q=lamp('DayFill'+str(i),((i-1)*1550,-820,690),4300,(.69,.82,1),2400,rot=(-30,-90),width=1450,height=920)
 q.get_owner().set_actor_label('EXT_Fill')
fog=spawn(u.ExponentialHeightFog,'Mist',(0,-780,90))
fog.set_actor_label('EXT_Mist')
fc=fog.get_component_by_class(u.ExponentialHeightFogComponent)
put(fc,fog_density=.11,fog_height_falloff=.12,start_distance=390.,fog_inscattering_luminance=u.LinearColor(.61,.74,.96,1))
log('street done')
t=mat('M_Drizzle',True)
v=uvnode(t)
ti=node(t,'Time')
noise=expr(t,"""float k=0;
for(int j=0;j<2;j++){
float2 g=UV*float2(217,4.7);
g.x+=.052*g.y+5*j;
float r=frac(sin(floor(g.x)*31.13+j)*141.36);
g.y-=Clock*(2.5+r*2.7)+r*19;
float2 f=frac(g);
k+=smoothstep(.15,.0,abs(f.x-.5))*smoothstep(.13,.0,abs(f.y-.5))*step(.48,r);}
return k*.21;""",dict(UV=v,Clock=ti),1)
bind(noise,'OPACITY')
bind(node(t,'Constant3Vector',constant=u.LinearColor(1.3,1.55,1.85,1)),'EMISSIVE_COLOR')
finish(t)
for i in range(3):
 q=plane(0,-360-287*i,200,2150,1540,t,0,90)
 q.set_actor_label('EXT_Shower')
 comp(q).set_cast_shadow(False)
for q in actors:
 if q.get_actor_label() in ['MS_HearthGlow','MS_Embers']:
  c=q.get_component_by_class(u.LightComponent)
  c.set_light_color(u.LinearColor(1,.43,.19,1))
  c.set_intensity(6)
  put(c,use_inverse_squared_falloff=True)
assert l.save_current_level()

