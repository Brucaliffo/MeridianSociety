import bpy, numpy as np
V=np.fromfile('Saved/Garment/body_ref_verts.bin','<f4').reshape(-1,3)
sk=bpy.data.objects['Arthur skin']; M=np.array(sk.matrix_world); print('MW',M.round(4).tolist())
S=np.zeros(len(sk.data.vertices)*3); sk.data.vertices.foreach_get('co',S); S=S.reshape(-1,3); SW=S@M[:3,:3].T+M[:3,3]
n=len(S); U=V[:n]
for name,cand in [('a',U*np.array([0.01,-0.01,0.01])),('b',U*0.01),('c',U*np.array([-0.01,0.01,0.01])),('d',U[:,[1,0,2]]*np.array([0.01,0.01,0.01])),('e',U[:,[1,0,2]]*np.array([-0.01,0.01,0.01])),('f',U[:,[1,0,2]]*np.array([0.01,-0.01,0.01]))]:
    legs=(SW[:,2]>0.25)&(SW[:,2]<0.7)
    off=(SW[legs]-cand[legs]).mean(0); err=np.abs(SW[legs]-cand[legs]-off).max()
    print('TRY',name,'off',off.round(4),'err',round(float(err),5))
