import bpy, bmesh, numpy as np
for n in ['V6 | Redingote','Trousers','Waistcoat','Waistcoat.001','Shirt','Shirt.001']:
    o=bpy.data.objects.get(n)
    if not o: print('missing',n); continue
    bm=bmesh.new(); bm.from_mesh(o.data)
    nb=sum(1 for e in bm.edges if e.is_boundary); nm=sum(1 for e in bm.edges if not e.is_manifold)
    co=np.array([o.matrix_world@v.co for v in o.data.vertices])
    print('TOPO',n,'v',len(bm.verts),'f',len(bm.faces),'boundary',nb,'nonmanifold',nm,'tris',sum(1 for f in bm.faces if len(f.verts)==3),'bbox',co.min(0).round(3),co.max(0).round(3))
o=bpy.data.objects['Trousers']; co=np.array([o.matrix_world@v.co for v in o.data.vertices])
for z in (0.1,0.3,0.5,0.7,0.85,1.0):
    s=co[np.abs(co[:,2]-z)<0.01]; L=s[s[:,0]>0]
    print('TR z',z,'leftleg xrange',L[:,0].min().round(3) if len(L) else None,L[:,0].max().round(3) if len(L) else None,'y',L[:,1].min().round(3) if len(L) else None,L[:,1].max().round(3) if len(L) else None)
o=bpy.data.objects['V6 | Redingote']; co=np.array([o.matrix_world@v.co for v in o.data.vertices])
for z in (0.6,0.8,0.95,1.05,1.15,1.25,1.35):
    s=co[np.abs(co[:,2]-z)<0.01]; print('COAT z',z,'x',s[:,0].min().round(3),s[:,0].max().round(3),'y',s[:,1].min().round(3),s[:,1].max().round(3))
sk=bpy.data.objects['Arthur skin']; co=np.array([sk.matrix_world@v.co for v in sk.data.vertices])
for z in (0.8,0.95,1.05,1.15,1.25,1.35):
    s=co[(np.abs(co[:,2]-z)<0.01)&(np.abs(co[:,0])<0.25)]; print('SKIN z',z,'x',s[:,0].min().round(3),s[:,0].max().round(3),'y',s[:,1].min().round(3),s[:,1].max().round(3))
# classify objects
mains=['V6 | Redingote','Trousers','Waistcoat','Waistcoat.001']
import collections
cnt=collections.Counter()
for ob in bpy.data.objects:
    if ob.type=='MESH': cnt[ob.data.materials[0].name if ob.data.materials and ob.data.materials[0] else 'none']+=1
print('MATS',dict(cnt))
print('HIDDEN',[o.name for o in bpy.data.objects if o.type=='MESH' and not o.visible_get()][:30])
