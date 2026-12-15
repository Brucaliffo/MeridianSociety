"""Identify exterior actors under given pixels of an inspection shot: python pick.py <shot dir> <name> x,y [x,y ...]
Casts the player camera's ray (80 degree horizontal FOV) through each pixel neighbourhood against the exported
exterior and interior triangles and reports what is hit first."""
import sys,csv,math,numpy as np,collections
sys.path.insert(0,'Scripts/VIIB');import tri as T
acts=T.load('Saved/VIIB/after_ext/')+T.load('Saved/VIIB/after/')
d,name=sys.argv[1],sys.argv[2]
pose=[r for r in csv.DictReader(open(f'{d}/poses.csv')) if r['name']==name][0]
eye=np.array([float(pose['x']),float(pose['y']),float(pose['eye_z'])]);yaw=math.radians(float(pose['yaw']));pit=math.radians(float(pose['pitch']))
W,H=1920,1080;tf=math.tan(math.radians(40))
fw=np.array([math.cos(pit)*math.cos(yaw),math.cos(pit)*math.sin(yaw),math.sin(pit)])
rt=np.array([-math.sin(yaw),math.cos(yaw),0.])
up=np.cross(rt,fw)*-1 if np.cross(rt,fw)[2]<0 else np.cross(rt,fw)
up=np.cross(fw,rt);up=-up if up[2]<0 else up
TR,OWN,_,GL=T.soup(acts,skip=('VI_SkyDome','MS_Surface','EXT_Shower','EXT_Mist'))
TR=TR[~GL];OWN=OWN[~GL]
for arg in sys.argv[3:]:
  px,py=map(float,arg.split(','));c=collections.Counter()
  for dx in range(-3,4,1):
    for dy in range(-3,4,1):
      x=(px+dx-W/2)/(W/2)*tf;y=-(py+dy-H/2)/(W/2)*tf
      r=fw+x*rt+y*up;r/=np.linalg.norm(r)
      t,f=T.ray(eye,r,TR);t=np.where(f<0,t,np.inf);k=int(np.argmin(t))
      if np.isfinite(t[k]):a=acts[OWN[k]];c[(a['label'],a['name'])]+=1
      else:c[('sky',None)]+=1
  print(arg,c.most_common(4))
