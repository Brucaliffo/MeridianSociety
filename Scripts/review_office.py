import unreal as u,json,time
out=root/'Documentation/Office'
out.mkdir(parents=True,exist_ok=True)
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
world=ed.get_editor_world()
assert world.get_path_name().startswith('/Game/Meridian/Maps/L_DetectiveOffice.')
cfg=json.loads((root/'Saved/Office.json').read_text(encoding='utf-8-sig'))
V,R=u.Vector,u.Rotator
allactors=actors.get_all_level_actors()
cam=next(q for q in allactors if q.get_actor_label()=='MS_View')
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)

def frame():
    if not cfg['views']:
        u.log('Office review complete')
        return
    name,x,y,z,p,yaw,focal=cfg['views'].pop(0)
    cam.set_actor_location_and_rotation(V(x,y,z),R(pitch=p,yaw=yaw),False,True)
    cam.get_cine_camera_component().current_focal_length=focal
    ed.set_level_viewport_camera_info(cam.get_actor_location(),cam.get_actor_rotation())
    if cfg.get('save')==name:assert levels.save_current_level()
    def shoot():
        u.log('Office frame '+name)
        u.AutomationLibrary.take_high_res_screenshot(1920,1080,(out/(name+'.png')).as_posix(),cam,delay=3.0)
        jobs.update(at=time.monotonic()+7,action=frame)
    jobs.update(at=time.monotonic()+3,action=shoot)
frame()
