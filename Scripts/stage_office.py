"""Build the art-only level from a reviewed, project-relative package list."""
import unreal as u, math, random, json,time
from pathlib import Path
V,R=u.Vector,u.Rotator
random.seed(1905)
a=u.get_editor_subsystem(u.EditorActorSubsystem)
l=u.get_editor_subsystem(u.LevelEditorSubsystem)
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
reg=u.AssetRegistryHelpers.get_asset_registry()
assets=u.EditorAssetLibrary
mel=u.MaterialEditingLibrary
level='/Game/Meridian/Maps/L_DetectiveOffice'
folder='/Game/Meridian/Art'
index={}
for d in reg.get_assets_by_path('/Game',True):
    p=str(d.package_name)
    index[p.split('/')[-1]]=p
    index[p.split('/')[2]+':'+p.split('/')[-1]]=p
def load(n):
    if n.startswith('/'):return u.load_asset(n)
    return u.load_asset(index[n])
def spawn(cls,n,xyz,pitch=0,yaw=0,roll=0):
    actor=a.spawn_actor_from_class(cls,V(*xyz),R(pitch=pitch,yaw=yaw,roll=roll))
    actor.set_actor_label('MS_'+n.split('/')[-1])
    return actor
def xyz(v):return (v.x,v.y,v.z)
def mesh(n,x,y,z,yaw=0,s=1,mat=None,pitch=0,roll=0):
    # Anchor at bottom centre even for imported corner pivots
    m=load(n)
    b=m.get_bounding_box()
    size=b.max-b.min
    sc=V(s,s,s) if isinstance(s,(float,int)) else V(*(v/d for v,d in zip(s,xyz(size))))
    q=spawn(u.StaticMeshActor,n,(x,y,z),pitch,yaw,roll)
    c=q.static_mesh_component
    c.set_static_mesh(m)
    q.set_actor_scale3d(sc)
    v=(b.min+b.max)*.5
    v.z=b.min.z
    offset=u.MathLibrary.transform_location(q.get_actor_transform(),v)-q.get_actor_location()
    q.set_actor_location(V(x,y,z)-offset,False,True)
    if mat:
        for i,k in enumerate(mat if isinstance(mat,list) else [mat]):
            if k:c.set_material(i,load(k) if isinstance(k,str) else k)
    return q
def lamp(n,pos,power,color,rad=380,source=6,rot=None,width=100,height=180):
    q=spawn(u.RectLight if rot else u.PointLight,n,pos,*(rot or (0,0)))
    c=q.get_component_by_class(u.LightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_light_color(u.LinearColor(*color,1))
    c.set_intensity(power)
    c.set_editor_property('attenuation_radius',rad)
    if rot:
        c.set_editor_property('source_width',width)
        c.set_editor_property('source_height',height)
    else:c.set_editor_property('source_radius',source)
    return c
def surface(name,color=None,glow=0,tex=None):
    path=folder+'/'+name
    if assets.does_asset_exist(path):return u.load_asset(path)
    m=u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    if tex:
        t=u.AssetImportTask()
        for k,v in dict(filename=str(root/'Scripts/Art'/(tex+'.png')),destination_path=folder,automated=True,save=True,replace_existing=False).items():t.set_editor_property(k,v)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
        node=mel.create_material_expression(m,u.MaterialExpressionTextureSample,-560,0)
        node.set_editor_property('texture',u.load_asset(folder+'/'+tex))
    else:
        node=mel.create_material_expression(m,u.MaterialExpressionConstant3Vector,-560,0)
        node.set_editor_property('constant',u.LinearColor(*color,1))
    mel.connect_material_property(node,'',u.MaterialProperty.MP_BASE_COLOR)
    if glow:
        mult=mel.create_material_expression(m,u.MaterialExpressionMultiply,-250,150)
        mult.set_editor_property('const_b',glow)
        mel.connect_material_expressions(node,'',mult,'A')
        mel.connect_material_property(mult,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    assets.save_loaded_asset(m)
    return m
def plane(x,y,z,w,h,mat,yaw=0,roll=0):
    q=spawn(u.StaticMeshActor,'Surface',(x,y,z),0,yaw,roll)
    c=q.static_mesh_component
    c.set_static_mesh(load('/Engine/BasicShapes/Plane'))
    c.set_material(0,mat)
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    q.set_actor_scale3d(V(w/100,h/100,1))
    return q
def build():
    if assets.does_asset_exist(level):
        if ed.get_editor_world().get_path_name().split('.')[0]!=level:assert l.load_level(level)
    else:assert l.new_level(level)
    for act in a.get_all_level_actors():
        if act.get_actor_label().startswith('MS_'):a.destroy_actor(act)
    for x in (-150,150):
        for y in (-125,125):
            mesh('SM_Vintage_Floor_Module_3x3',x,y,-10,s=(300,250,10))
            mesh('SM_Vintage_Celing_Module_3x3',x,y,323,s=(300,250,27))
    prefix='SM_Vintage_Wall_Module_'
    for y in (-125,125):
        mesh(prefix+'3x3',311.99,y,0,180,(37.78,250,340))
    for x in (-150,150):
        mesh(prefix+'3x3',x,261.99,0,-90,(37.78,300,340))
    for x in (-225,-75,75,225):
        window=abs(x)==75
        mesh(prefix+('Window01_1_5x3' if window else '1_5x3'),x,-262,0,90,(39.15 if window else 37.78,150,340))
    for y in (-166.67,0,166.67):
        mesh(prefix+('Door01_1_5x3' if y==0 else '1_5x3'),-312,y,0,0,(37.78,166.67,340))
    mesh('SM_Vintage_Door01',-305,0,0,0,(23,102,258))
    sky=surface('M_Rain',tex='T_Rain',glow=23)
    for x in (-75,75):
        pane=plane(x,-288,174,157,332,sky,0,90)
        pane.static_mesh_component.set_cast_shadow(False)
    mesh('Mesh_Curtain_05',-131,-233,12,90,(19,66,300))
    mesh('Mesh_Curtain_06',131,-233,12,90,(19,66,300))
    mesh('SM_PersianCarpet_Big',-5,0,.2,90,(308,431,2.4),'MI_PersianCarpets_V2')
    mesh('SM_Bookshelf_Double',268,-104,0,90,.76)
    for bay in (-161,-47):
        for j,z in enumerate((102,159,214,268,322)):
            if (j+(bay==-47))%2==0:
                for i in range(17):
                    k=random.choice([1,2,3,5,6,8,9,10])
                    mesh('Mesh_Book',256+random.uniform(-1,1),bay-42+i*5.2,z*.76,0 if j!=4 else 180,(21,5.08,random.uniform(23,34)),'Inst_Book_%02d'%k)
                continue
            num=random.choice([1,2,4,5,10,3,6])
            mesh('SM_BookPile'+str(num),262,bay-7,z*.76,90,(random.choice([62,70,76]),27,random.choice([27,33,35])))
            if j!=3:mesh('SM_BookPile8',261,bay+39,z*.76,90,(14,27,29))
    mesh('Mesh_Fireplace_03',267,119,0,90,(185,55,333))
    mesh('Mesh_Fireplace_02',274,119,0,90,(127,102,138))
    mesh('Mesh_Coals',282,119,3,80,.72)
    mesh('Mesh_FireplaceItems_01',238,203,0,-30,.94)
    mesh('Mesh_FireplaceItems_02',234,34,0,42,.92)
    mesh('Mesh_Logs',269,119,5,90,.93)
    fire=a.spawn_actor_from_object(load('P_Fire'),V(266,119,6),R(pitch=90))
    fire.set_actor_label('MS_Fire')
    fire.set_actor_scale3d(V(.74,.74,.74))
    mesh('SM_GrandpaClock',-208,-214,0,0,.72)
    mesh('SM_PaintingLong',149,241,125,180,1.0)
    mesh('SM_PaintingMedium',-14,241,145,180,.82)
    mesh('SM_PaintingSquare',-112,241,120,180,.86)
    mesh('SM_BrooklynSofa_Small',-49,163,3,-154,.64)
    mesh('SM_Side_Table_01',-153,181,0,20,.9)
    mesh('Mesh_Flower_04',-153,181,75.4,22,.86)
    mesh('Mesh_Chandelier',-14,0,245,30,.75)
    mesh('SM_Desk_01a',44,-60,2.8,-90,(181,91,78))
    mesh('Mesh_Armchair_02',137,-35,3,94,1.07)
    mesh('Mesh_Table_Lamp',41,5,80.8,24,.92)
    mesh('Mesh_Notebook',52,-54,81,95,.9)
    mesh('Mesh_Inkwell',54,-85,81,32,1)
    mesh('Mesh_Pen',68,-61,82,83)
    mesh('Mesh_Manuscript_05',23,-17,81,110)
    mesh('Mesh_PaperFolder',21,-109,81,75)
    mesh('SM_BookPile16',51,-126,81,82,.61)
    mesh('SM_Camera',19,-82,81,115,1.25)
    mesh('SM_Pipe_01a',17,-63,81,23)
    mesh('Mesh_Manuscript_02',42,-85,81,103,.88)
    mesh('SM_Side_Table_01',187,-191,0,-5,1.03)
    mesh('SM_Gramophone',187,-191,86.2,110,(55,53,64))
    mesh('Mesh_Manuscript_01',-8,-103,3.2,45)
    mesh('Mesh_Manuscript_03',-14,-83,3.4,78)
    mesh('SM_Suitcase',190,-127,3,12,.83)
    mesh('SM_PaintingMedium',238,119,170,90,.79)
    mesh('Mesh_Clock',225,119,141,90,.8)
    mesh('Mesh_Candlestick_01',226,56,141,0,.8)
    mesh('Mesh_Candlestick_01',226,182,141,0,.8)
    mesh('SM_MagnifyingGlass_01a',49,-42,84,38,1.08,roll=90)
    mesh('Mesh_Newspaper',28,-102,89.2,102,.72)
    mesh('Mesh_Manuscript_04',15,14,81,77,.76)
    mesh('Mesh_Picture_07',76,-18,81,110,.9)
    mesh('SM_BookPile',62,16,81,95,.47)
    brick=surface('M_Soot',(.014,.009,.006))
    mesh('/Engine/BasicShapes/Cube',289,119,0,0,(3,113,125),brick)
    lamp('HearthGlow',(229,119,50),3,(1,.215,.048),118,15)
    lamp('Portrait',(168,100,262),4,(1,.55,.24),225,rot=(-32,13),width=65,height=33)
    mesh('Mesh_Picture_06',28,-40,81,98,.86)
    mesh('SM_BookPile18',192,8,0,35,.95)
    mesh('Mesh_Newspapers',192,8,20.9,3,.8)
    mesh('Mesh_Wall_Lamp_01',72,221,173,180)
    lamp('Sconce',(72,201,198),12,(1,.45,.17),220,7)
    lamp('Bounce',(-225,15,168),33,(.61,.71,1),610,rot=(-14,0),width=260,height=218)
    mesh('SM_TravelCase_Basic',-207,210,0,14,.62)
    warm=(1,.48,.21)
    lamp('Desk',(41,5,109),13,warm,300,9)
    lamp('Embers',(261,119,25),3,(1,.19,.035),210,12)
    lamp('Pendant',(-14,0,232),22,warm,500,28)
    lamp('Dusk',(0,-218,202),112,(.35,.61,1),700,rot=(-21,90),width=210,height=160)
    spawn(u.PlayerStart,'Entry',(-212,-40,100),0,0)
    ed.set_level_viewport_camera_info(V(-261,80,143),R(pitch=-6,yaw=-12))
def take():
    cam=spawn(u.CineCameraActor,'View',cfg['pos'][:3],*cfg['pos'][3:5])
    comp=cam.get_cine_camera_component()
    comp.current_focal_length=cfg['pos'][5]
    focus=comp.get_editor_property('focus_settings')
    focus.set_editor_property('focus_method',u.CameraFocusMethod.DISABLE)
    comp.set_editor_property('focus_settings',focus)
    settings=comp.get_editor_property('post_process_settings')
    for key,val in dict(auto_exposure_min_brightness=3.0,auto_exposure_max_brightness=3.0,auto_exposure_bias=0.0,vignette_intensity=.38,bloom_intensity=.19).items():
        settings.set_editor_property('override_'+key,True)
        settings.set_editor_property(key,val)
    comp.set_editor_property('post_process_settings',settings)
    ed.set_level_viewport_camera_info(cam.get_actor_location(),cam.get_actor_rotation())
    assert l.save_current_level()
    def render():
        u.log('Review camera '+cfg['name'])
        u.AutomationLibrary.take_high_res_screenshot(1920,1080,(out/(cfg['name']+'.png')).as_posix(),cam,delay=4.0)
    jobs.update(at=time.monotonic()+7,action=render)
if cfg.get('build',True):build()
take()
