"""Invoked on the editor thread by init_unreal.py in a -MeridianLab session."""
import unreal as u
import time

V, R = u.Vector, u.Rotator
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
assets = u.EditorAssetLibrary
mel = u.MaterialEditingLibrary
folder = '/Game/Validation'
path = folder + '/Room'
def spawn(cls, name, xyz, pitch=0, yaw=0):
    a = actors.spawn_actor_from_class(cls, V(*xyz), R(pitch=pitch, yaw=yaw))
    a.set_actor_label('Lab_' + name)
    return a

def paint(name, rgb, rough=.6, metal=0, glow=0):
    asset = folder + '/M_' + name
    if assets.does_asset_exist(asset):
        return assets.load_asset(asset)
    m = u.AssetToolsHelpers.get_asset_tools().create_asset('M_'+name, folder, u.Material, u.MaterialFactoryNew())
    for i, (prop, val) in enumerate([('BASE_COLOR',rgb),('ROUGHNESS',rough),('METALLIC',metal),('EMISSIVE_COLOR',tuple(c*glow for c in rgb))]):
        color = isinstance(val, tuple)
        exp = mel.create_material_expression(m, u.MaterialExpressionConstant3Vector if color else u.MaterialExpressionConstant, -380, i*180)
        exp.set_editor_property('constant' if color else 'r', u.LinearColor(*val,1) if color else float(val))
        mel.connect_material_property(exp, '', getattr(u.MaterialProperty,'MP_'+prop))
    mel.recompile_material(m)
    assets.save_loaded_asset(m)
    return m

def shape(name, xyz, size, mat, kind='Cube', yaw=0):
    a = spawn(u.StaticMeshActor,name,xyz,yaw=yaw)
    c = a.static_mesh_component
    c.set_static_mesh(u.load_asset('/Engine/BasicShapes/'+kind))
    a.set_actor_scale3d(V(*(v/100 for v in size)))
    c.set_material(0,mat)
    return a

def light(cls,name,xyz,intensity,color,pitch=0,yaw=0):
    a = spawn(cls,name,xyz,pitch,yaw)
    c = a.get_component_by_class(u.LightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_light_color(u.LinearColor(*color,1))
    c.set_intensity(intensity)
    return c

def build():
    if assets.does_asset_exist(path):
        if editor.get_editor_world().get_path_name().split('.')[0] != path:
            assert levels.load_level(path)
    else:
        assert levels.new_level(path)
    for a in actors.get_all_level_actors():
        if a.get_actor_label().startswith('Lab_'):
            actors.destroy_actor(a)
    stone = paint('Chalk',(.52,.46,.36))
    green = paint('Petrol',(.045,.105,.105))
    wood = paint('Walnut',(.18,.075,.033),.38)
    brass = paint('Brass',(.78,.44,.15),.24,.92)
    ivory = paint('Porcelain',(.78,.72,.56),.17)
    red = paint('Oxide',(.35,.052,.022),.85)
    sky = paint('Sky',(.49,.74,1),glow=8)
    shape('Floor',(0,0,-6),(820,640,12),wood)
    shape('Ceiling',(0,0,326),(820,640,12),stone)
    shape('Rear',(-405,0,160),(10,620,320),stone)
    shape('Far',(405,0,160),(10,620,320),green)
    shape('Right',(0,315,160),(800,10,320),stone)
    for x,z,w,h in [(-175,160,450,320),(315,160,170,320),(140,40,180,80),(140,298,180,44)]:
        shape('West',(x,-315,z),(w,10,h),stone)
    backdrop = shape('Exterior',(100,-355,180),(650,4,520),sky)
    backdrop.static_mesh_component.set_cast_shadow(False)
    light(u.DirectionalLight,'Sun',(0,-380,400),5,(1,.89,.73),-29,66)
    lamp = light(u.PointLight,'Warm',(215,153,155),1300,(1,.48,.19))
    lamp.set_editor_property('attenuation_radius',650)
    shape('Desk',(145,0,78),(105,242,8),wood)
    for x in (104,186):
        for y in (-107,107):
            shape('Leg',(x,y,37),(10,10,74),wood)
    shape('Orb',(125,-49,109),(54,54,54),brass,'Sphere')
    shape('Vessel',(159,11,115),(40,40,66),ivory,'Cylinder')
    shape('Block',(125,65,101),(38,38,38),red,yaw=17)
    if stage == 'after':
        lamp.set_intensity(14)
        lamp.set_editor_property('source_radius',18)
        fill = light(u.RectLight,'WindowFill',(140,-296,181),18,(.57,.79,1),-12,90)
        fill.set_editor_property('source_width',160)
        fill.set_editor_property('source_height',175)
        trim = paint('Trim',(.036,.024,.019),.42)
        linen = paint('Linen',(.55,.48,.34),.9)
        ink = paint('Ink',(.016,.038,.045),.85)
        for x in (50,140,230):
            shape('Mullion',(x,-307,178),(6,12,204),trim)
        for z in (80,178,276):
            shape('Rail',(140,-307,z),(192,12,6),trim)
        shape('Sill',(140,-300,77),(209,31,7),linen)
        for z,h in ((8,16),(89,5),(95,1)):
            m = brass if z==95 else trim
            shape('PanelRail',(397,0,z),(6,620,h),m)
            if z==8:
                shape('Skirting',(0,-307,z),(800,6,h),m)
        shape('Wainscot',(399,0,45),(2,620,90),ink)
        for y in range(-300,301,60):
            shape('Stile',(396,y,46),(5,5,85),trim)
        for y in (-206,-68,70,208):
            for z in (119,282):
                shape('Frame',(398,y,z),(4,115,3),trim)
            for dy in (-56,56):
                shape('Frame',(398,y+dy,200),(4,3,162),trim)
        for y in (-103,103):
            for x in (104,186):
                shape('Foot',(x,y+(4 if y>0 else -4),5),(10.4,10.4,10),brass)
        shape('Apron',(105,0,68),(9,214,13),trim)
        shape('Inlay',(100,0,70),(1,214,1),brass)
        boards = [paint('Oak'+str(i),(.105+i*.013,.055+i*.007,.03+i*.004),.53) for i in range(4)]
        for i in range(31):
            shape('Oak',(0,-300+i*20,.25),(800,19.65,.5),boards[(i*7+i//3)%4])
        for w,d,z,m in [(206,350,.65,ink),(197,341,.85,linen),(195,339,1.05,ink),(183,327,1.25,red)]:
            shape('Rug',(140,0,z),(w,d,.2),m)
    spawn(u.PlayerStart,'Start',(-235,28,100),yaw=-5)
    cam = spawn(u.CineCameraActor,'Camera',(-333,107,153),-6,-16)
    cine = cam.get_cine_camera_component()
    cine.current_focal_length = 24.0
    focus = cine.get_editor_property('focus_settings')
    focus.set_editor_property('focus_method',u.CameraFocusMethod.DISABLE)
    cine.set_editor_property('focus_settings',focus)
    editor.set_level_viewport_camera_info(cam.get_actor_location(),cam.get_actor_rotation())
    assert levels.save_current_level()
    return cam

cam = build() if stage != 'capture' else next(a for a in actors.get_all_level_actors() if a.get_actor_label()=='Lab_Camera')
def shoot():
    out = root / 'Validation' / (stage+'.png')
    out.parent.mkdir(exist_ok=True)
    u.log('Meridian capture '+str(out))
    u.AutomationLibrary.take_high_res_screenshot(1600,900,out.as_posix(),cam,delay=3.0)
jobs.update(at=time.monotonic()+10,action=shoot)
u.log('Meridian room prepared '+stage)
