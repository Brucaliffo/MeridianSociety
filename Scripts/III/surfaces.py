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
dress('SeatPad','MI_Meridian_Bottle','Bottle',['T_Fabric_Felt_BC','T_Fabric_Velvet_N','T_Fabric_Velvet_ORG'],'1.','float3(.024,.057,.044)*(.54+L*1.6+.25*A)+pow(1.-saturate(C.z),3.)*float3(.052,.073,.064)','O.g*.48+.38',1.45,True)
dress('Blotter','MI_Meridian_Baize','DeskFelt',['T_Fabric_Felt_BC','T_Fabric_FeltFine_N','T_Fabric_FeltFine_ORG'],'exp(-length((P.xy-float2(34,-43))/15.))+smoothstep(.31,.5,abs(U.x/1.55-.5))+.65*exp(-abs(length(P.xy-float2(57,-28))-3.55)*5.)','lerp(float3(.013,.029,.022)*(.68+1.4*L),float3(.047,.048,.03),.66*A)','O.g*.33+.55-.13*A',1.55,True)
dress('Carpet','MI_PersianCarpets_V2','Madder',['T_persianCarpetV2_BaseColor','T_persianCarpetV2_Normal','T_persianCarpetV2_ORM'],'exp(-abs(P.y-70.)/35.)','lerp(L.xxx,B,.46)*float3(.64,.77,.71)+A*.007','O.g*.41+.49',1,True)
dress('Brooklyn','MI_Meridian_Hide','Club',['T_SofaCollection_BaseColor','T_SofaCollection_Normal','T_SofaCollection_ORM'],'smoothstep(35.,45.,P.z)*exp(-abs(P.y-162.)/29.)','B*.9+A*float3(.027,.013,.005)','max(.42,O.g*.86+.13)-A*.06')
dress('Armchair','MI_Meridian_Chester','DeskChair',['T_Armchair_D_02','T_Armchair_N_02','T_Armchair_ARM_02'],'exp(-abs(P.z-67.)/8.)*smoothstep(20.,32.,abs(P.y+56.))','B+A*float3(.05,.022,.008)','max(.4,O.g*.8+.17)-A*.04')
dress('Desk_01','MI_Meridian_Walnut','Desk',['T_MAT_DESK01a_4096_B','T_MAT_DESK01a_4096_N','T_MAT_DESK01a_4096_ORM'],'smoothstep(39.,45.,abs(P.x-44.))*smoothstep(73.,80.,P.z)','B+A*float3(.065,.033,.014)','O.g*.73+.19-.09*A')
dress('Floor_Module','MI_Vintage_Floor01','Track',['T_Plank_Floor_2K_B','T_Plank_Floor_2K_N','T_Plank_Floor_2K_ORM'],'exp(-abs(P.y)/31.)*step(P.x,-40.)+exp(-abs(P.x-120.)/25.)','B*(1.-.24*A)+.012*A','O.g*.76+.22-.16*A')
dress('Door01','MI_Vintage_Door_Wooden_Parts','Latch',['T_Door_Parts_2K_B','T_Door_Parts_2K_N','T_Door_Parts_2K_ORM'],'exp(-abs(P.z-109.)/16.)*exp(-abs(abs(P.y)-40.)/12.)','B*.96+A*float3(.058,.034,.022)','O.g*.82+.13-.14*A')
dress('Candlestick','Inst_Candlestick_01','Brass',['T_Candlestick_D_01','T_Candlestick_N_01','T_Candlestick_ARM_01'],'exp(-abs(P.z-152.)/8.)','B*(1.-.32*A)+A*float3(.018,.035,.025)','O.g*.65+.2+.16*A')
dress('Fireplace_02','Inst_Fireplace_02','Hob',['T_Fireplace_D_02','T_Fireplace_N_02','T_Fireplace_ARM_02'],'exp(-abs(P.z-97.)/27.)*exp(-abs(P.y-119.)/46.)','B*(1.-.88*A)','O.g*.65+.22+.22*A')
dress('Wall_Module','MI_Vintage_WallPaper01','Paper',['T_WallPaper_2K_B','T_WallPaper_2K_N','T_WallPaper_2K_ORM'],'exp(-abs(P.z-103.)/27.)*(.46+.47*sin(.035*(P.x+P.y)))+.44*exp(-abs(abs(P.x)-141.)/21.)','B*(.87+.075*sin(.025*(P.x+P.y)+.015*P.z)-.39*A)','O.g*.58+.36')
log('wear done')

