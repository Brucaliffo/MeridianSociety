import unreal, json
out={}
base='/MetaHumanCharacter/Optional/Animation/'
for p in ['UEFNAnimPreset/Locomotion/AS_MH_Neutral_Stand_Idle_Loop','UEFNAnimPreset/Locomotion/AS_MH_Neutral_Walk_Loop_F',
          'TemplateAnimations/Technical_Loops/Idle/mhc_mh001_fmn_b_idle','TemplateAnimations/Technical_Loops/Idle/mhc_mh001_fmn_f_idle',
          'TemplateAnimations/Expression_Loops/AngerA/mhc_mh002_fmn_f_facialloop_angry_f_s001']:
    a=unreal.load_asset(base+p)
    if not a: out[p]='missing'; continue
    sk=a.get_editor_property('skeleton')
    e={'skeleton':sk.get_path_name() if sk else None,'len':a.get_play_length() if hasattr(a,'get_play_length') else None}
    try:
        names=unreal.AnimationLibrary.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT)
        e['ncurves']=len(names); e['curves_sample']=[str(n) for n in names[:12]]
    except Exception as ex: e['curves_err']=str(ex)
    out[p]=e
skel=unreal.load_asset('/Game/MetaHumans/Common/Female/Medium/NormalWeight/Body/metahuman_base_skel')
out['project_skel']=skel.get_path_name() if skel else None
try: out['compat']=[s.get_path_name() for s in skel.get_editor_property('compatible_skeletons')]
except Exception as ex: out['compat_err']=str(ex)
open(unreal.Paths.project_saved_dir()+'/anim_inspect.json','w').write(json.dumps(out,indent=1))
print('INSPECT_DONE')
