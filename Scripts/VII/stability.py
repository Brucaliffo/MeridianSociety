"""Temporal stability of the recording: per-frame luma change (0-255) between consecutive frames, separately for
moments when the camera is still (tour dwell: only flames, noise, TSR shimmer or shadow flicker can change the image)
and when it moves. PYTHONPATH=Saved/RenderTools python Scripts/VII/stability.py"""
import subprocess,json,numpy as np,imageio_ffmpeg
F=imageio_ffmpeg.get_ffmpeg_exe();W,H=480,270
raw=subprocess.run([F,'-loglevel','error','-i','Saved/Reel/VII/exploration_1080p60.mp4','-vf',f'scale={W}:{H}','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
v=np.frombuffer(raw,np.uint8).reshape(-1,H,W).astype(np.float32)
d=np.abs(np.diff(v,axis=0))
mean=d.mean(axis=(1,2))
# a still camera: global change tiny; measure the noise away from the fire (exclude the brightest 3% of pixels, i.e. flames)
still=mean<0.6
masks=v[1:]<np.percentile(v[1:],97,axis=(1,2),keepdims=True)
noise=np.array([d[i][masks[i]].mean() for i in range(len(d))])
pix=np.array([(d[i][masks[i]]>6).mean()*100 for i in range(len(d))])
res=dict(frames=int(len(v)),still_frames=int(still.sum()),moving_frames=int((~still).sum()),
  still_change_mean=round(float(noise[still].mean()),3),still_change_p99=round(float(np.percentile(noise[still],99)),3),
  still_pixels_changing_over_6_pct=round(float(pix[still].mean()),3),
  moving_change_median=round(float(np.median(mean[~still])),2),
  largest_single_frame_jump=round(float(mean.max()),2))
json.dump(res,open('Documentation/Office/VII/stability.json','w'),indent=1);print(res)
