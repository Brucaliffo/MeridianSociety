import bpy, numpy as np
sk=bpy.data.objects['Arthur skin']; co=np.array([sk.matrix_world@v.co for v in sk.data.vertices])
print('SKINBB',co.min(0).round(3),co.max(0).round(3), sk.matrix_world.translation, [m.type for m in sk.modifiers])
for z in (0.1,0.3,0.5,0.7,0.8,0.95,1.05,1.15,1.25,1.35,1.45):
    s=co[(np.abs(co[:,2]-z)<0.008)]
    L=s[s[:,0]>0.0]
    print('SKIN z',z,'n',len(s),'x',s[:,0].min().round(3) if len(s) else '',s[:,0].max().round(3) if len(s) else '','y',s[:,1].min().round(3) if len(s) else '',s[:,1].max().round(3) if len(s) else '','| L x',L[:,0].min().round(3) if len(L) else '',L[:,0].max().round(3) if len(L) else '')
