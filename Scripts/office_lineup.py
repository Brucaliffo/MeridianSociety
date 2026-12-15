import math
path='/Game/Review/Lineup'
if not u.EditorAssetLibrary.does_asset_exist(path):
    assert l.new_level(path)
elif ed.get_editor_world().get_path_name().split('.')[0]!=path:
    assert l.load_level(path)
for obj in a.get_all_level_actors():
    if obj.get_actor_label().startswith('Rack_'):a.destroy_actor(obj)
def spawn(cls,pos,yaw=0,pitch=0):
    q=a.spawn_actor_from_class(cls,V(*pos),R(yaw=yaw,pitch=pitch))
    q.set_actor_label('Rack_'+cls.__name__)
    return q
def shape(asset,pos,size,yaw,material=None):
    q=spawn(u.StaticMeshActor,pos,yaw)
    m=u.load_asset(asset)
    c=q.static_mesh_component
    c.set_static_mesh(m)
    if material:c.set_material(0,u.load_asset(material))
    elif asset.endswith('/Cube'):c.set_material(0,u.load_asset('/Engine/BasicShapes/BasicShapeMaterial'))
    b=m.get_bounding_box()
    v=(b.min+b.max)*.5
    v.z=b.min.z
    if isinstance(size,list):q.set_actor_scale3d(V(*size))
    else:
        d=b.max-b.min
        k=size/max(d.x,d.y,d.z)
        q.set_actor_scale3d(V(k,k,k))
    q.set_actor_location(V(*pos)*2-u.MathLibrary.transform_location(q.get_actor_transform(),v),False,True)
    return q
for x,y,z,p,yaw,tint,inten in [(-300,-320,550,-40,40,(1,.86,.71),780),(-130,410,300,-25,-63,(.68,.82,1),480),(185,-90,550,-68,160,(1,.86,.7),490)]:
    q=spawn(u.RectLight,(x,y,z),yaw,p)
    c=q.get_component_by_class(u.LightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_intensity(inten)
    c.set_light_color(u.LinearColor(*tint,1))
    c.set_editor_property('source_width',480)
    c.set_editor_property('source_height',350)
    c.set_editor_property('attenuation_radius',1800)
cube='/Engine/BasicShapes/Cube'
shape(cube,(0,0,-12),[18,12,.12],0)
shape(cube,(195,0,0),[.1,14,9],0)
shape(cube,(0,0,0),[1.36,12,1.9],0)
for i,(p,yaw) in enumerate(cfg['items']):
    typ=cfg.get('materials')
    q=shape('/Engine/BasicShapes/Sphere' if typ else p,(-160 if i<4 else 34, (i%4-1.5)*184,0 if i<4 else 190),136,yaw,p if typ else None)
cam=spawn(u.CineCameraActor,(-1060,0,315),0,-9)
cine=cam.get_cine_camera_component()
cine.current_focal_length=25
focus=cine.get_editor_property('focus_settings')
focus.set_editor_property('focus_method',u.CameraFocusMethod.DISABLE)
cine.set_editor_property('focus_settings',focus)
ed.set_level_viewport_camera_info(cam.get_actor_location(),cam.get_actor_rotation())
l.save_current_level()
def capture():
    u.AutomationLibrary.take_high_res_screenshot(1920,1080,(out/(cfg['name']+'.png')).as_posix(),cam,delay=3.0)
later(capture,7)
