"""Headless inspection of the assembled MetaHuman (read-only)."""
import unreal, json
out = {}
bp = unreal.load_asset('/Game/MetaHumans/Arthur/BP_Arthur')
gen = unreal.load_object(None, '/Game/MetaHumans/Arthur/BP_Arthur.BP_Arthur_C')
cdo = unreal.get_default_object(gen)
out['parent'] = str(gen.get_super_class().get_name()) if hasattr(gen,'get_super_class') else ''
comps = []
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
handles = sub.k2_gather_subobject_data_for_blueprint(bp)
for h in handles:
    d = sub.k2_find_subobject_data_from_handle(h)
    o = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(d)
    if o is None: continue
    e = {'name': o.get_name(), 'class': o.get_class().get_name()}
    if isinstance(o, unreal.SkeletalMeshComponent):
        m = o.get_editor_property('skeletal_mesh_asset') if hasattr(o,'skeletal_mesh_asset') else o.get_editor_property('skeletal_mesh')
        e['mesh'] = m.get_path_name() if m else None
        e['anim_mode'] = str(o.get_editor_property('animation_mode'))
        ac = o.get_editor_property('anim_class')
        e['anim_class'] = ac.get_path_name() if ac else None
        try: e['propagate_curves'] = o.get_editor_property('propagate_curves_to_followers')
        except Exception as ex: pass
        try:
            lp = o.get_editor_property('leader_pose_component')
            e['leader'] = lp.get_name() if lp else None
        except Exception: pass
        if m:
            pp = m.get_editor_property('post_process_anim_blueprint')
            e['post_process'] = pp.get_path_name() if pp else None
            sk = m.get_editor_property('skeleton')
            e['skeleton'] = sk.get_path_name() if sk else None
            e['lods'] = m.get_lod_num() if hasattr(m,'get_lod_num') else None
    if 'Groom' in o.get_class().get_name():
        try:
            g = o.get_editor_property('groom_asset'); e['groom'] = g.get_path_name() if g else None
        except Exception: pass
    comps.append(e)
out['components'] = comps
# construction / event graph function names
try:
    out['graphs'] = [g.get_name() for g in unreal.BlueprintEditorLibrary.get_function_graphs(bp)] if hasattr(unreal.BlueprintEditorLibrary,'get_function_graphs') else []
except Exception as ex: out['graphs_err'] = str(ex)
ar = unreal.AssetRegistryHelpers.get_asset_registry()
def lst(path):
    return sorted(str(a.package_name)+' :: '+str(a.asset_class_path.asset_name) for a in ar.get_assets_by_path(path, recursive=True))
out['common_face'] = lst('/Game/MetaHumans/Common/Face')
out['common_anim'] = lst('/Game/MetaHumans/Common/Animation')
out['common_common'] = lst('/Game/MetaHumans/Common/Common')
for p in ['/Game/MetaHumans/Common/Face/ABP_Face','/Game/MetaHumans/Common/Face/ABP_Face_PostProcess','/Game/MetaHumans/Common/Body/ABP_Body_PostProcess']:
    a = unreal.load_asset(p)
    if a:
        try:
            pc = a.get_editor_property('parent_class'); out[p] = pc.get_path_name() if pc else None
        except Exception as ex: out[p] = 'err '+str(ex)
open(unreal.Paths.project_saved_dir()+'/arthur_inspect.json','w').write(json.dumps(out,indent=1))
print('INSPECT_DONE')
