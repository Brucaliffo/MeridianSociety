# Render a selection of the legacy review cameras from a copy of the saved production map (1080p, production Lumen).
DST=FOLDER+'/L_Verify_Review'
if not EAL.does_asset_exist(DST):assert EAL.duplicate_asset(PROD,DST)
EAL.save_asset(DST,False)
assert LES.load_level(DST);in_study()
labels=ARGS.get('cams',['MS_View','MS_Reel0','MS_Reel3','MS_Reel7','MS_Plate0','MS_Plate7'])
seq=sequence('LS_Verify_Review',labels);LES.save_current_level()
run_batch([(seq.get_path_name(),'Review_VII',dict(width=1920,temporal=8,out='Saved/Reel/VII'))],'review_VII')
labels
