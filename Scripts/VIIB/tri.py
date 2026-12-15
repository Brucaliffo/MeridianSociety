"""Phase VII-B: shared loader and ray caster for the exported render triangles (Saved/VIIB/tris.*)."""
import json,numpy as np
D='Saved/VIIB/'
def load(path=D):
  meta=json.load(open(path+'tris.json'))
  V=np.fromfile(path+'verts.bin',np.float32).reshape(-1,3).astype(np.float64)
  T=np.fromfile(path+'tris.bin',np.int32).reshape(-1,3)
  acts=[]
  for a in meta['actors']:
    M=np.array(a['matrix'])          # UE row-vector convention: p_world = [p,1] @ M
    secs=[]
    for si,(v0,nv,t0,nt) in enumerate(meta['meshes'][a['mesh']]):
      lv=V[v0:v0+nv];w=lv@M[:3,:3]+M[3,:3]
      idx=T[t0:t0+nt]
      if np.linalg.det(M[:3,:3])<0:idx=idx[:,::-1]   # mirrored placement flips the winding
      tri=w[idx]
      mat=a['mats'][si] if si<len(a['mats']) else [None,False,'?']
      secs.append(dict(tri=tri,mat=mat[0],two=mat[1],blend=mat[2],verts=w))
    allv=np.concatenate([s['verts'] for s in secs]) if secs else np.zeros((0,3))
    a.update(secs=secs,verts=allv,lo=allv.min(0) if len(allv) else None,hi=allv.max(0) if len(allv) else None)
    acts.append(a)
  return acts
def soup(acts,skip=()):
  """All triangles with owner index, section info; returns arrays."""
  tris=[];own=[];two=[];glass=[]
  for i,a in enumerate(acts):
    if a['hidden'] or a['label'] in skip:continue
    for s in a['secs']:
      tris.append(s['tri']);n=len(s['tri'])
      own.append(np.full(n,i));two.append(np.full(n,s['two']));glass.append(np.full(n,s['blend'] not in ('BLEND_OPAQUE','BLEND_MASKED')))
  return np.concatenate(tris),np.concatenate(own),np.concatenate(two),np.concatenate(glass)
def ray(o,d,tri,eps=1e-9):
  """Moller-Trumbore, one ray against many triangles. Returns t (inf for miss) and the sign of dot(n,d) (<0 front face)."""
  v0,v1,v2=tri[:,0],tri[:,1],tri[:,2]
  e1=v1-v0;e2=v2-v0
  p=np.cross(d,e2);det=(e1*p).sum(1)
  ok=np.abs(det)>eps;inv=np.where(ok,1/np.where(ok,det,1),0)
  s=o-v0;uu=(s*p).sum(1)*inv
  q=np.cross(s,e1);vv=(q*d).sum(1)*inv
  t=(e2*q).sum(1)*inv
  hit=ok&(uu>=0)&(vv>=0)&(uu+vv<=1)&(t>1e-6)
  t=np.where(hit,t,np.inf)
  # UE is left-handed and its front faces wind clockwise, so cross(e1,e2) points out of the BACK of a triangle:
  # facing<0 means the ray meets the front (rendered) side.
  n=-np.cross(e1,e2);facing=(n*d).sum(1)
  return t,facing
