from pathlib import Path
from PIL import Image
import numpy as np, json,shutil
doc=Path('Documentation/Office/III')
for tag,pairs in {'I':{'Masonry':5,'ClubA':80,'FlameA':52},'II':{'Sash':33,'ClubB':85,'ChairIssue':120},'III':{'Lumen':0,'RoomThree':13,'RainA':211,'RainB':239},'IV':{'FilmA':133,'FilmB':158},'Path':{'Tracer':0},'HD':{'Office':12,'Street':233,'Curtain':128,'Velvet':301,'Hearth':375,'Embers':454,'Desk':561,'Blotter':646}}.items():
 for name,i in pairs.items():shutil.copyfile(Path(f'Saved/Reel/{tag}/{i:05d}.png'),doc/(name+'.png'))
def motion(tag,x,y):
 a,b=[np.asarray(Image.open(f'Saved/Reel/{tag}/{i:05d}.png').convert('RGB')).astype('int16') for i in [x,y]]
 diff=abs(a-b).mean(axis=-1)
 Image.fromarray((diff*5).clip(0,255).astype('uint8')).save(doc/(tag+'-variation.png'))
 return [float(diff.mean()),float((diff>12).mean())]
print(motion('IV',133,158))
stats=json.loads((doc/'HD-analysis.json').read_text())['frames']
print(min(s[1] for s in stats),np.percentile([s[2] for s in stats if s[2]!=None],[5,50,95,100]))

