from pathlib import Path
import sys,subprocess,json,imageio_ffmpeg as ff
import numpy as np
from PIL import Image
tag=sys.argv[1]
folder=Path('Saved/Reel')/tag
out=Path('Documentation/Office/III')
frames=sorted(folder.glob('*.png'))
size=(3840,2160) if tag=='UHD' else (1920,1080)
assert len(frames)==672 and all(int(f.stem)==i and Image.open(f).size==size for i,f in enumerate(frames))
dest=out/('Meridian-'+tag+'.mp4')
exe=ff.get_ffmpeg_exe()
subprocess.run([exe,'-loglevel','error','-y','-framerate','24','-i',str(folder/'%05d.png'),'-c:v','libx264','-preset','veryfast','-crf','16','-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(dest)],check=True)
video=ff.read_frames(str(dest),pix_fmt='rgb24',output_params=['-vf','scale=320:180'])
meta=next(video)
cuts=[0,96,192,264,336,420,480,600]
stats=[]
for i,buf in enumerate(video):
 a=np.frombuffer(buf,np.uint8).reshape((180,320,3)).astype(float)
 stats.append([i,round(a.mean(),3),round(abs(a-prev).mean(),4) if i not in cuts else None])
 prev=a
 if i in (27,124,236,295,390,448,556,641):Image.fromarray(a.astype('uint8')).save(folder/('decoded'+str(i)+'.jpg'))
assert len(stats)==672
(out/(tag+'-analysis.json')).write_text(json.dumps(dict(metadata=meta,frames=stats),indent=1))
print(meta, len(stats),max((v,i) for i,y,v in stats if v!=None))
