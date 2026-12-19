import bpy, numpy as np
sk=bpy.data.objects['Arthur skin']; co=np.array([sk.matrix_world@v.co for v in sk.data.vertices])
H,_=np.histogram(co[:,2],bins=np.arange(-0.05,1.45,0.05)); print('ZHIST',list(H))
t=co[(np.abs(co[:,0])<0.15)]; H2,_=np.histogram(t[:,2],bins=np.arange(-0.05,1.45,0.05)); print('ZHIST_center',list(H2))
vg=sk.vertex_groups; idx={g.index:g.name for g in vg}
cnt={}
for v in sk.data.vertices:
    if v.groups:
        g=max(v.groups,key=lambda g:g.weight); n=idx[g.group].split('_')[0]; cnt[n]=cnt.get(n,0)+1
print('DOM',sorted(cnt.items(),key=lambda x:-x[1])[:25])
