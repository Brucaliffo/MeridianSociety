def apply(label,t,slot=0):
 q=find(label)
 c=comp(q)
 c.modify()
 c.set_material(slot,t)
def finishsurface(n,d,nm,orm,shade,rough,power,metal='O.b'):
 t=mat(n)
 v=uvnode(t)
 b=tex(t,d,v)
 norm=tex(t,nm,v,True,350)
 o=tex(t,orm,v,False,680)
 pos=node(t,'WorldPosition')
 uv=expr(t,'return float2(P.x+P.z*.7,P.y+P.z*.4)/26.;',dict(P=pos),2)
 grain=tex(t,'T_Grunge',uv)
 micro=tex(t,'T_Fabric_FeltFine_N',uv,True,780)
 params=dict(B=b,P=pos,O=o,G=grain,U=v)
 bind(expr(t,'float L=dot(B,float3(.3,.57,.13));'+shade,params),'BASE_COLOR')
 bind(expr(t,'return saturate('+rough+');',params,1,360),'ROUGHNESS')
 bind(expr(t,'return '+metal+';',params,1,480),'METALLIC')
 bind(expr(t,'return normalize(float3(N.xy+F.xy*'+str(power)+',N.z));',dict(N=norm,F=micro)),'NORMAL')
 bind(o,'AMBIENT_OCCLUSION','R')
 return finish(t)
for n,tx in [('M_Register','T_Registry'),('M_Laid','T_Memorandum')]:
 t=mat(n)
 put(t,two_sided=True)
 bind(expr(t,'return pow(max(B,.001),1.48)*.51;',dict(B=tex(t,tx))),'BASE_COLOR')
 bind(expr(t,'return normalize(float3(F.xy*.19,1.));',dict(F=tex(t,'T_Fabric_FeltFine_N',uvnode(t,1.8),True,300))),'NORMAL')
 single(t,'ROUGHNESS',.86)
 single(t,'SPECULAR',.09)
 finish(t)
apply('Desk_01',finishsurface('M_QuarterSawn','T_MAT_DESK01a_4096_B','T_MAT_DESK01a_4096_N','T_MAT_DESK01a_4096_ORM',"""
float wear=smoothstep(40.,45.,abs(P.x-44.))*smoothstep(74.,80.8,P.z);
float dust=smoothstep(79.,81.,P.z)*smoothstep(43.,80.,abs(P.y+60.));
return B*float3(.88,.87,.79)+float3(.046,.025,.009)*wear*G.r+float3(.016,.014,.011)*dust*G.r;""",'O.g*.65+.26+.085*G.r-.075*smoothstep(41.,45.,abs(P.x-44.))',.16))
apply('Brooklyn',finishsurface('M_Oxblood','T_SofaCollection_BaseColor','T_SofaCollection_Normal','T_SofaCollection_ORM','float a=exp(-abs(P.y-165.)/20.)*smoothstep(36.,49.,P.z);return B*.91+float3(.021,.009,.005)*a*G.r;','max(.37,O.g*.77+.15)+.098*G.r-.028*sin(P.x*.55)',.36))
apply('Candlestick_01',finishsurface('M_BrassWear','T_Candlestick_D_01','T_Candlestick_N_01','T_Candlestick_ARM_01','float a=smoothstep(.43,.88,G.r)*saturate(1.-O.r+.21);return lerp(B*.83,float3(.028,.062,.047),a);','O.g*.54+.24+.14*G.r',.08))
t=mat('M_Emerald')
p=node(t,'WorldPosition')
g=tex(t,'T_Grunge',uvnode(t,2))
bind(expr(t,'return float3(.003,.051,.016)*(.82+.31*G.r);',dict(G=g)),'BASE_COLOR')
bind(expr(t,'return .211+.072*G.r;',dict(G=g),1),'ROUGHNESS')
bind(expr(t,'return float3(.009,.051,.012)*exp(-abs(P.z-114.)/5.);',dict(P=p)),'EMISSIVE_COLOR')
apply('Mesh_Table_Lamp',finish(t),1)
for q in actors:
 n=q.get_actor_label()
 if isinstance(q,u.CineCameraActor) and n.startswith('MS_'):
  cc=q.get_cine_camera_component()
  pp=cc.get_editor_property('post_process_settings')
  put(pp,camera_iso=10500.,film_shoulder=.37)
  if n in ['MS_Plate10','MS_Plate7','MS_Reel7']:
   cc.current_aperture=7.1
   put(pp,camera_iso=31500.)
  cc.set_editor_property('post_process_settings',pp)
 if n in ('MS_Desk','MS_Pendant','MS_ClubBounce','MS_Dusk'):
  c=q.get_component_by_class(u.LightComponent)
  c.set_intensity({'MS_Desk':16.,'MS_Pendant':40.,'MS_ClubBounce':6.2,'MS_Dusk':203.}[n])
  if n=='MS_Dusk':put(c,specular_scale=.56)
assert l.save_current_level()
