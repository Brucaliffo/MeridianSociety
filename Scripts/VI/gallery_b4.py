"""Build Documentation/Office/VI/B4-vs-B1.html: python Scripts/VI/gallery_b4.py"""
import json,io
D='Documentation/Office/VI/'
cfg=json.load(io.open('Scripts/VI/configs.json',encoding='utf-8'));st=json.load(open(D+'stats.json'))
C=cfg['configs'];shots=list(cfg['shots'])
def merged(c):
  P=C[c]
  if 'base' not in P:return P
  def deep(a,b):
    r=dict(a)
    for k,v in b.items():r[k]=deep(r[k],v) if isinstance(v,dict) and isinstance(r.get(k),dict) else v
    return r
  return deep(merged(P['base']),{k:v for k,v in P.items() if k!='base'})
B1,B4=merged('B1'),merged('B4')
SHOT={'Wide':'Wide office view','Desk':'Desk and chair','Window':'Towards the window'}
pairs=''.join(f'''<h3>{SHOT[n]} · {cfg["shots"][n]["focal"]} mm</h3><div class="pair">
<figure><a class="lb" href="B1-{n}.png"><img src="thumbs/B1-{n}.jpg" alt="B1 {SHOT[n]}"></a><figcaption>B1 · median {st[f"B1-{n}"]["median"]:g}, black {st[f"B1-{n}"]["black"]:g}%, clipped {st[f"B1-{n}"]["clip"]:g}%</figcaption></figure>
<figure><a class="lb" href="B4-{n}.png"><img src="thumbs/B4-{n}.jpg" alt="B4 {SHOT[n]}"></a><figcaption>B4 · median {st[f"B4-{n}"]["median"]:g}, black {st[f"B4-{n}"]["black"]:g}%, clipped {st[f"B4-{n}"]["clip"]:g}%</figcaption></figure></div>''' for n in shots)
fl1,fl4=B1['fire_light'],B4['fire_light'];ws=B4['window_soft']
rows=[
 ('Fire, flames',f"{fl1['flame']['cd']} cd · {fl1['flame']['k']} K · radius {fl1['flame']['radius']} cm",f"{fl4['flame']['cd']} cd · {fl4['flame']['k']} K · radius {fl4['flame']['radius']} cm (−47%)"),
 ('Fire, embers',f"{fl1['embers']['cd']} cd · {fl1['embers']['k']} K",f"{fl4['embers']['cd']} cd · {fl4['embers']['k']} K (−47%)"),
 ('Sky luminance (horizon)',f"{B1['sky']['horizon']} cd/m²",f"{B4['sky']['horizon']} cd/m² (+44%)"),
 ('Window soft light','none',f"one soft source per window opening, the size of the glass, {ws['cd']} cd, {ws['k']} K pulled {int(ws['desat']*100)}% to grey, barn doors 88°"),
 ('Desk lamp',f"{B1['practicals']['desk']} cd · source radius {B1['desk_lamp']['radius']} cm",f"{B4['practicals']['desk']} cd · source radius {B4['desk_lamp']['radius']} cm"),
 ('Room haze',f"extinction {B1['fog']['vol_extinction']} · practicals scatter {B1['practical_vol']}",f"extinction {B4['fog']['vol_extinction']} · practicals scatter {B4['practical_vol']} · window light scatters {ws['vol']}"),
 ('Grade',f"contrast {B1['grade']['contrast']} · toe {B1['grade']['toe']} · local exposure {B1['grade']['le_high']} / {B1['grade']['le_shadow']}",f"contrast {B4['grade']['contrast']} · toe {B4['grade']['toe']} · local exposure {B4['grade']['le_high']} / {B4['grade']['le_shadow']}"),
 ('Unchanged','',f"exposure (EV {B1['ev100']}), white balance {B1['wb']} K, cameras, saturation {B1['grade']['sat']}, bloom {B1['grade']['bloom']}, vignette {B1['grade']['vignette']}, grain {B1['grade']['grain']}"),
]
table='<table><tr><th></th><th>B1</th><th>B4</th></tr>'+''.join(f'<tr><td class="k">{a}</td><td>{b}</td><td>{c}</td></tr>' for a,b,c in rows)+'</table>'
page=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The Meridian Society • B4 vs B1</title><style>
body{{margin:0;background:#111012;color:#e9e4da;font:15px/1.55 Georgia,serif}}main{{max-width:1500px;margin:auto;padding:36px 28px}}
.k0{{font:12px system-ui;letter-spacing:.18em;text-transform:uppercase;color:#9c958a}}h1{{font-weight:400;font-size:38px;margin:.3em 0}}h2{{font-weight:400;font-size:26px;border-top:1px solid #2a2826;padding-top:24px;margin-top:44px}}
h3{{font:600 12px system-ui;letter-spacing:.12em;text-transform:uppercase;color:#c79a5b;margin:28px 0 8px}}p,li{{max-width:90ch}}.w{{color:#9c958a}}a{{color:#c79a5b}}code{{color:#d8c9ad}}
.pair{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}figure{{margin:0}}img{{width:100%;display:block}}figcaption{{font:12px system-ui;color:#9c958a;padding-top:5px}}
table{{border-collapse:collapse;width:100%;font:13px/1.45 system-ui}}th{{text-align:left;color:#c79a5b;padding:6px 12px 6px 0}}td{{padding:6px 14px 6px 0;border-top:1px solid #2a2826;vertical-align:top}}.k{{color:#9c958a;width:13em}}
#lb{{position:fixed;inset:0;background:rgba(0,0,0,.94);display:none;align-items:center;justify-content:center;cursor:zoom-out}}#lb img{{max-width:96vw;max-height:94vh;width:auto}}
</style></head><body><main><div class="k0">The Meridian Society · Phase VI-B · Final experimental variation</div><h1>B4 against B1</h1>
<p>B4 starts from the approved B1 baseline and changes only the fire, the window light, the indirect fill and the desk contrast. It has its own level, <code>/Game/Meridian/LightStudy/L_Light_B4</code>. B1 and every other variant are kept. The cameras, exposure and white balance are the same as B1, rendered at 1920 × 1080 with production Lumen. The production map and global renderer settings are untouched. B1 is on the left, B4 on the right; click a frame for the full PNG. <a href="B-variants.html">All blue-hour variants</a> · <a href="index.html">Phase VI studies</a></p>
{pairs}
<h2>What changed</h2>{table}
<h2>How it was lit</h2><ul>
<li><b>Fire down by about 47%, from red to amber.</b> In B1 the fire was set at 1850–2100 K, which Lumen renders as a red-orange glow on the marble and the right-hand wall. B4 puts the flames at 2550 K and the embers at 2350 K, closer to what a camera balanced at 4100 K records from a wood fire. It also makes the source wider (28 cm), so the glow falls off gently instead of pooling. The grate is still the warmest thing in the room, but it no longer paints it.</li>
<li><b>Windows as the key.</b> On a film set the dusk outside a window is never strong enough, so the gaffer puts a large diffused source just outside each pane. B4 does the same: a soft light the size of the glass, a desaturated cool grey, with barn doors so it only falls into the room. The sky behind is also brighter (2.6 cd/m²), so the window still reads as the source of that light. This is a deliberate departure from strict physical intensities, as the brief allowed.</li>
<li><b>Readable furniture through bounce.</b> The window light lands on the floor, the rug and the desk and is carried round the room by Lumen's indirect lighting. The bookcase, gramophone, chesterfield and chair now separate from the panelling without any fill light inside the room.</li>
<li><b>Softer desk contrast.</b> The lamp is down to 9 cd with an 8 cm source, and the cool window light lifts the desk's surroundings. Papers and the camera sit in a gentle pool rather than a hard island. The highlight local exposure goes from 0.6 to 0.5.</li>
<li><b>Depth without visible fog.</b> The haze extinction is lower (0.10), but the window light now scatters into it a little. That gives the faint cooler air in front of the windows and a soft falloff into the back of the room, without a veil you can see.</li>
<li><b>Shadows kept deep.</b> There is no ambient light and no fill inside the room. The corners, the space under the desk and the far end of the chesterfield stay dark. Black pixels fall from 1.6% to 0.3% in the wide shot, with no crushing and no clipping.</li>
</ul>
<h2>Assessment</h2>
<p>B4 is the most photographic of the variants. It reads as a real room at dusk lit by its windows, with the lamp and fire as warm accents rather than the dominant sources. For a first-person detective game it is also the easiest to explore: every piece of furniture and every object on the desk can be read in all three shots, while the room keeps its shadowed corners and its blue-hour mood.</p>
<p class="w">Trade-offs. The image is less dramatic than B1, because the fire no longer drives the right half of the frame, and B4 is closer to "evening" than "dusk turning to night". The window soft light is a film-set convention rather than physics: it is about twice what the calibrated sky alone puts through the glass. In the wide shot the wallpaper takes a slight cool-lilac cast from the window light against its pink ground.</p>
<p>Awaiting your approval. No further iterations, videos or 4K renders until then.</p>
</main><div id="lb"><img alt=""></div><script>const lb=document.getElementById('lb'),li=lb.querySelector('img');document.querySelectorAll('a.lb').forEach(a=>a.onclick=e=>{{e.preventDefault();li.src=a.getAttribute('href');lb.style.display='flex'}});lb.onclick=()=>{{lb.style.display='none';li.src=''}};</script></body></html>'''
io.open(D+'B4-vs-B1.html','w',encoding='utf-8').write(page);print('ok')
