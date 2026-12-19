import numpy as np
V=[]
for l in open('Saved/Blender/arthur_body.obj'):
    if l.startswith('v '): V.append(list(map(float,l.split()[1:4])))
V=np.array(V); print('OBJBB',V.min(0).round(3),V.max(0).round(3))
for z in (0.3,0.5,0.7):
    s=V[(np.abs(V[:,2]-z)<0.008)&(V[:,0]>0)&(V[:,0]<0.25)]; print('OBJ',z,'x',s[:,0].min().round(3),s[:,0].max().round(3),'y',s[:,1].min().round(3),s[:,1].max().round(3))
