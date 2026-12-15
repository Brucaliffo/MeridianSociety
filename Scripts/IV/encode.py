"""PYTHONPATH=Saved/RenderTools python Scripts/IV/encode.py  (from the project root)
Encodes the final FFilm frames to an H.264 UHD file and checks the decode."""
from pathlib import Path
import subprocess,json,imageio_ffmpeg as ff
from PIL import Image
folder=Path('Saved/Reel/FFilm')
out=Path('Documentation/Office/IV')
frames=sorted(folder.glob('*.png'))
assert len(frames)==672 and all(int(f.stem)==i for i,f in enumerate(frames))
assert {Image.open(f).size for f in frames[::48]}=={(3840,2160)}
dest=out/'Meridian-IV-UHD.mp4'
subprocess.run([ff.get_ffmpeg_exe(),'-loglevel','error','-y','-framerate','24','-i',str(folder/'%05d.png'),'-c:v','libx264','-preset','slow','-crf','14','-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(dest)],check=True)
reader=ff.read_frames(str(dest),pix_fmt='rgb24',output_params=['-vf','scale=320:180'])
meta=next(reader);n=sum(1 for _ in reader)
assert n==672,n
(out/'video.json').write_text(json.dumps(dict(file=dest.name,bytes=dest.stat().st_size,frames=n,fps=24,size=[3840,2160],duration=meta['duration'],codec=meta.get('codec')),indent=1))
print(meta['size'],meta['duration'],n,dest.stat().st_size)
