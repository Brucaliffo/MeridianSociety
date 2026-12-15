# Phase V step 4: photogrammetry swap (desk, desk chair) in the slice only.
import sys
in_slice()
args=globals().get('ARGS',{})
retire('MS_SM_Desk_01a');retire('MS_Mesh_Armchair_02')
# production desk spans x -1.5..89.5, y -150.5..30.5, top z 80.8; the scan is 170.85 x 87.2 x 77.7 with its long side on X
kz=78.0/77.7  # match the production writing height (top 80.8) so every prop keeps its place
place('VS_Desk',SCANS['desk'],(44,-60,2.8+0.64*kz),args.get('desk_yaw',-90),(1.0,1.0,kz))
lvl=level_top(find('VS_Desk'),range(5,80,12),range(-140,25,15),80.9)
place('VS_Chair',SCANS[args.get('chair','side')],tuple(args.get('chair_loc',(122,-58,0.3))),args.get('chair_yaw',90),(1,1,1))
assert LES.save_current_level()
submit(u.load_asset(FOLDER+'/LS_SliceProd'),args.get('tag','Swap'),width=1280,temporal=1,warm=16)
lvl
