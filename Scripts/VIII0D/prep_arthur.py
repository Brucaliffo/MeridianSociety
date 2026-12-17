"""VIII-0D asset preparation (editor commandlet, run once):
 - copies the MetaHuman template body idle/walk loops into /Game/Meridian/Characters/Arthur/Anim
 - marks the plugin body/face skeletons compatible with the assembled ones (same bone names)
 - exports reference curve data from Epic's template facial poses, for calibrating the expression library
 - exports the body skeleton bone list."""
import unreal, json
out = {}
src = '/MetaHumanCharacter/Optional/Animation/'
dst = '/Game/Meridian/Characters/Arthur/Anim/'
eal = unreal.EditorAssetLibrary
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/MetaHumanCharacter/Optional/Animation','/MetaHumanCharacter/Female','/MetaHumanCharacter/Face','/Game/MetaHumans'], True)
copies = {'UEFNAnimPreset/Locomotion/AS_MH_Neutral_Stand_Idle_Loop':'AS_Arthur_StandIdle',
          'UEFNAnimPreset/Locomotion/AS_MH_Neutral_Walk_Loop_F':'AS_Arthur_WalkFwd',
          'TemplateAnimations/Technical_Loops/Idle/mhc_mh001_fmn_b_idle':'AS_Arthur_BodyIdleLong'}
for s, d in copies.items():
    if not eal.does_asset_exist(dst+d):
        r = eal.duplicate_asset(src+s, dst+d)
        out['copy_'+d] = bool(r)
    else: out['copy_'+d] = 'exists'
body = unreal.load_asset('/Game/MetaHumans/Common/Female/Medium/NormalWeight/Body/metahuman_base_skel')
face = unreal.load_asset('/Game/MetaHumans/Common/Face/Face_Archetype_Skeleton')
pbody = unreal.load_asset('/MetaHumanCharacter/Female/Medium/NormalWeight/Body/metahuman_base_skel')
pface = unreal.load_asset('/MetaHumanCharacter/Face/Face_Archetype_Skeleton')
for tgt, srcsk, key in [(body, pbody, 'body'), (face, pface, 'face')]:
    try:
        tgt.add_compatible_skeleton(srcsk); out['compat_'+key] = 'add_compatible_skeleton'
    except Exception as ex:
        try:
            cur = list(tgt.get_editor_property('compatible_skeletons')); cur.append(srcsk)
            tgt.set_editor_property('compatible_skeletons', cur); out['compat_'+key] = 'property'
        except Exception as ex2: out['compat_'+key] = 'FAILED %s / %s' % (ex, ex2)
    eal.save_loaded_asset(tgt)
for d in copies.values(): eal.save_asset(dst+d)
# reference facial curves
ref = {}
ar = unreal.AssetRegistryHelpers.get_asset_registry()
for a in ar.get_assets_by_path(src+'TemplateAnimations', recursive=True):
    p = str(a.package_name)
    if '_f_' not in p.split('/')[-1] and 'Facial_Poses' not in p and 'face' not in p.split('/')[-1]: continue
    seq = unreal.load_asset(p)
    if not isinstance(seq, unreal.AnimSequence): continue
    names = unreal.AnimationLibrary.get_animation_curve_names(seq, unreal.RawCurveTrackTypes.RCT_FLOAT)
    L = seq.get_play_length(); n = 24
    stats = {}
    for nm in names:
        try:
            times, vals = unreal.AnimationLibrary.get_float_keys(seq, nm)
        except Exception:
            continue
        if not vals: continue
        mx = max(vals); mean = sum(vals)/len(vals)
        if mx > 0.02: stats[str(nm)] = [round(mean,3), round(mx,3)]
    ref[p.split('/')[-2]+'/'+p.split('/')[-1]] = {'length': L, 'curves': stats}
out['ref_count'] = len(ref)
json.dump(ref, open(unreal.Paths.project_saved_dir()+'/face_reference_curves.json','w'), indent=1)
bones = []
try:
    m = unreal.load_asset('/Game/MetaHumans/Arthur/Body/SKM_MHC_Arthur_BodyMesh')
    ssub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem) if hasattr(unreal,'SkeletalMeshEditorSubsystem') else None
    for i in range(400):
        nm = m.get_bone_name(i) if hasattr(m,'get_bone_name') else None
        if nm is None or str(nm) == 'None': break
        bones.append(str(nm))
except Exception as ex: out['bones_err'] = str(ex)
out['bones'] = bones
json.dump(out, open(unreal.Paths.project_saved_dir()+'/prep_arthur.json','w'), indent=1)
print('PREP_DONE')
