import bpy, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import tlib
from refit_lib import world_co
a=tlib.arm(); M=a.matrix_world
for n in ['upperarm_l','lowerarm_l','hand_l','clavicle_l']: print('J',n,np.round(np.array(M@a.data.bones[n].head_local),3))
for name in ['V6 | Redingote','Arthur skin','Arthur under outfit','Arthur body (full)']:
    C=world_co(bpy.data.objects[name])
    for z in (1.40,1.35,1.30,1.20,1.10):
        s=C[(np.abs(C[:,2]-z)<0.008)]
        if len(s): print('W',name[:14],z,'xmax',s[:,0].max().round(3),'xmin',s[:,0].min().round(3))
