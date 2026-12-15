code=(root/'Scripts/validate_office.py').read_text()
exec(code[code.index('K=u.SystemLibrary'):code.index('result={}')])
exec(code[code.index('dims={}'):])
cfg=dict(packages=['/Game/Meridian/Maps/L_DetectiveOffice','/Game/Meridian/Review03/LS_Meridian_Rain'])
exec((root/'Scripts/office_dependencies.py').read_text())
kinds={}
for p in found:
 d=reg.get_assets_by_package_name(p)
 kinds[p]=str(d[0].asset_class_path.asset_name) if d else None
dump('classes',kinds)
dump('check',dict(count=len(actors),missing=[q.get_actor_label() for q in actors if isinstance(q,u.StaticMeshActor) and not comp(q).static_mesh],unknown=[k for k,v in kinds.items() if not v],applied={k:[t.get_name() for t in comp(find(k)).get_materials()] for k in ['SeatPad','Blotter','Curtain_05','Armchair','Carpet','Brooklyn','MS_Surface','Fireplace_02']},outside=sum(q.get_actor_label().startswith('EXT_') for q in actors)))
K.execute_console_command(w,'MAP CHECK')
log('check complete')

