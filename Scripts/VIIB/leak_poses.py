"""Player-eye poses for the see-through audit: a sweep (8 yaws x 3 pitches) from 9 reachable positions plus every
inspection shot pose. Prints JSON for leak_render.py."""
import json,math,subprocess,sys
cells=json.load(open('Documentation/Office/VII/navmap.json'))['cells_list']
def snap(x,y):return min(cells,key=lambda c:(c[0]-x)**2+(c[1]-y)**2)
P=[]
for i,(x,y) in enumerate([(-260,-200),(-260,195),(185,195),(185,-200),(-40,-200),(-40,100),(185,0),(-260,0),(60,-205)]):
  x,y=snap(x,y)
  for yaw in range(0,360,45):
    for pitch in (-35,0,35):P.append([f'sw{i}_{yaw}_{pitch}',x,y,170.,float(yaw),float(pitch)])
for line in open('Saved/VIIB/shots.txt'):
  t=line.split()
  if len(t)>=5 and not t[0].startswith('#'):P.append(['sh_'+t[0],float(t[1]),float(t[2]),170.,float(t[3]),float(t[4])])
print(json.dumps(dict(poses=P,tag=sys.argv[1] if len(sys.argv)>1 else 'leak_before')))
