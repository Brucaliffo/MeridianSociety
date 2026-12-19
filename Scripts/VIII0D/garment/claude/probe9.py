import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import tlib
a=tlib.arm()
cons=[(pb.name,c.type,getattr(c,'target',None) and c.target.name) for pb in a.pose.bones for c in pb.constraints]
print('CONS',len(cons),cons[:5])
print('ADATA',a.animation_data, a.animation_data and a.animation_data.action, a.animation_data and [t.name for t in a.animation_data.nla_tracks], a.animation_data and len(a.animation_data.drivers))
print('OBJCONS',[(c.type) for c in a.constraints], a.parent)
coat=bpy.data.objects['V6 | Redingote']; M=coat.matrix_world
C=np.array([M@f.center for f in coat.data.polygons])
c=np.array([-0.0027,0.1319])
phi=np.degrees(np.abs(np.arctan2(C[:,0]-c[0],-(C[:,1]-c[1]))))
for lo,hi in [(0,20),(20,40),(40,60),(60,80),(80,100)]:
    m=(phi>=lo)&(phi<hi); print('PHI',lo,hi,'faces',m.sum(),'z<0.95',(m&(C[:,2]<0.95)).sum(),'zmin',C[m,2].min().round(3) if m.any() else None)
