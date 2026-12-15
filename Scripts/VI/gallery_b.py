"""Build Documentation/Office/VI/B-variants.html (Phase VI-B): python Scripts/VI/gallery_b.py"""
import json
D='Documentation/Office/VI/'
cfg=json.load(open('Scripts/VI/configs.json',encoding='utf-8'));st=json.load(open(D+'stats.json'))
C=cfg['configs'];F=cfg['fixed'];shots=list(cfg['shots'])
def merged(c):
  P=C[c]
  if 'base' not in P:return P
  def deep(a,b):
    r=dict(a)
    for k,v in b.items():r[k]=deep(r[k],v) if isinstance(v,dict) and isinstance(r.get(k),dict) else v
    return r
  return deep(merged(P['base']),{k:v for k,v in P.items() if k!='base'})
V=['B','B1','B2','B3'];M={c:merged(c) for c in V}
SHOT={'Wide':'Wide office view','Desk':'Desk and chair','Window':'Towards the window'}
NAME={'B':'B · Blue hour (Phase VI original)','B1':'B1 · Natural cinematic realism','B2':'B2 · Melancholic Edwardian','B3':'B3 · Subtle psychological horror'}
ASSESS={
 'B1':("The Phase VI blue hour, corrected rather than restyled. The sky is 40% less saturated, so the windows read as cold dusk rather than electric blue. The lamp's 6 cm source softens the hard shadows of the camera, pipe and books. The papers under the shade no longer burn out: 0.17% clipped pixels in the desk shot, against 0.59% before. The fire is now a broad 2100 K source instead of the production pink tint, and a faint haze lit only by the practicals separates the desk from the bookcase. The closest to a real 1905 interior photographed on film, and the safest gameplay baseline: every surface stays readable.",
       "The fire still dominates the right half of the desk shot and warms the mantel more than a single grate fire would. The room is close to B, which is the point, but it is less distinctive than B2 or B3."),
 'B2':("Quieter and older: the sky is 60% desaturated and dimmer (the last of the light), and the practicals are lower. The blacks are lifted towards a faint warm brown and the contrast is reduced, with a softer highlight shoulder and heavier grain. Together these give the flat, candle-and-paper tonality of Barry Lyndon interiors. The haze is slightly denser. Melancholic rather than threatening, and no black pixels in any frame, so every object stays legible.",
       "The lifted blacks flatten the depth slightly, so the wide shot separates its planes less than B1. Pushed further, the haze and grain would start to read as a filter rather than air."),
 'B3':("Same hour, same room, but something is wrong: the wall bracket is unlit and the fire has been left to die to embers. The desk lamp becomes the only real source, with the cold window behind. The shadows deepen (black 4–10%) without crushing, and the haze makes the lamp's cone faintly visible. The horror is in what is missing rather than in coloured light, in the spirit of Alan Wake 2's interiors. Configuration C remains the reference for full horror sequences.",
       "This is the least readable for gameplay: the bookcase and the left of the room sink into shadow, and objects there would need a player light or interaction highlight. Desk shot black is 9.7%, the upper limit of what I would accept."),
}
def fig(c,n):return f'<figure><a href="{c}-{n}.png" class="lb"><img src="thumbs/{c}-{n}.jpg" alt="{NAME[c]}, {SHOT[n]}" loading="lazy"></a></figure>'
grid='<div class="g">'+'<div></div>'+''.join(f'<div class="h">{SHOT[n]} · {cfg["shots"][n]["focal"]} mm</div>' for n in shots)
for c in V:grid+=f'<div class="r"><b>{c}</b><span>{NAME[c].split(" · ",1)[1]}</span></div>'+''.join(fig(c,n) for n in shots)
grid+='</div>'
def fire(P):
  fl=P.get('fire_light')
  if not fl:return 'production fire light (pink tint), flames + embers 6.7 cd'
  s=f"embers {fl['embers']['cd']} cd {fl['embers']['k']} K, radius {fl['embers']['radius']} cm"
  return (f"flame {fl['flame']['cd']} cd {fl['flame']['k']} K, radius {fl['flame']['radius']} cm · " if P['practicals']['fire']=='full' else 'flames out · ')+s
rows=[('Exposure',lambda P,c:' / '.join(f"EV {st[f'{c}-{n}']['ev100']}" for n in shots)),
 ('White balance',lambda P,c:f"{P['wb']} K"),
 ('Sky',lambda P,c:f"{P['sky']['horizon']:g} cd/m², {P['sky']['k']} K, desaturated {int(P['sky'].get('desat',0)*100)}%"),
 ('Desk lamp',lambda P,c:f"{P['practicals']['desk']} cd, 2400 K, source radius {P.get('desk_lamp',{}).get('radius',F['desk']['radius'])} cm"),
 ('Wall bracket',lambda P,c:f"{P['practicals']['sconce']} cd" if P['practicals']['sconce'] else 'unlit'),
 ('Fire',lambda P,c:fire(P)),
 ('Room haze',lambda P,c:f"extinction {P['fog']['vol_extinction']}, practicals scatter {P.get('practical_vol',1)}" if 'practical_vol' in P else f"extinction {P['fog']['vol_extinction']} (sky light only, no practical scattering)"),
 ('Chandelier globes',lambda P,c:'milk glass, albedo 0.55, roughness 0.38' if P.get('unlit_globes') else 'vendor white gloss'),
 ('Grade',lambda P,c:f"sat {P['grade']['sat']} (shadows {P['grade'].get('sat_shadows',1)}, highlights {P['grade'].get('sat_highlights',1)}), contrast {P['grade']['contrast']}, toe {P['grade']['toe']}, shoulder {P['grade'].get('shoulder',0.26)}, black lift {P['grade'].get('offset',0.0015) if not isinstance(P['grade'].get('offset'),list) else P['grade']['offset'][0]}"),
 ('Bloom · vignette · grain',lambda P,c:f"{P['grade']['bloom']} · {P['grade']['vignette']} · {P['grade'].get('grain',0)}"),
 ('Local exposure',lambda P,c:f"highlights {P['grade']['le_high']} / shadows {P['grade']['le_shadow']}"),
 ('Frames: black / clipped',lambda P,c:' · '.join(f"{st[f'{c}-{n}']['black']:g}% / {st[f'{c}-{n}']['clip']:g}%" for n in shots)),
]
table='<table><tr><th></th>'+''.join(f'<th>{c}</th>' for c in V)+'</tr>'+''.join(f'<tr><td class="k">{k}</td>'+''.join(f'<td>{f(M[c],c)}</td>' for c in V)+'</tr>' for k,f in rows)+'</table>'
secs=''.join(f'<section><h2><span>{c}</span> {NAME[c].split(" · ",1)[1]}</h2><p><i>{M[c]["time"]}</i></p><p>{ASSESS[c][0]}</p><p class="w">{ASSESS[c][1]}</p></section>' for c in V[1:])
page=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The Meridian Society • Phase VI-B</title><style>
body{{margin:0;background:#111012;color:#e9e4da;font:15px/1.55 Georgia,serif}}main{{max-width:1600px;margin:auto;padding:36px 28px}}
.k0{{font:12px system-ui;letter-spacing:.18em;text-transform:uppercase;color:#9c958a}}h1{{font-weight:400;font-size:38px;margin:.3em 0}}
h2{{font-weight:400;font-size:26px;border-top:1px solid #2a2826;padding-top:24px;margin-top:44px}}h2 span{{color:#c79a5b;margin-right:.3em}}p{{max-width:85ch}}.w{{color:#9c958a}}
.g{{display:grid;grid-template-columns:150px repeat(3,1fr);gap:8px}}.h{{font:600 12px system-ui;color:#c79a5b}}.r{{display:flex;flex-direction:column;justify-content:center;font:13px system-ui}}.r b{{color:#c79a5b;font-size:20px}}.r span{{color:#9c958a}}
img{{width:100%;display:block}}figure{{margin:0}}table{{border-collapse:collapse;width:100%;font:12.5px/1.45 system-ui;margin-top:12px}}th{{text-align:left;color:#c79a5b;padding:6px 10px 6px 0}}td{{padding:6px 12px 6px 0;border-top:1px solid #2a2826;vertical-align:top}}.k{{color:#9c958a;width:12em}}
code{{color:#d8c9ad}}li{{margin:.3em 0;max-width:95ch}}#lb{{position:fixed;inset:0;background:rgba(0,0,0,.94);display:none;align-items:center;justify-content:center;cursor:zoom-out}}#lb img{{max-width:96vw;max-height:94vh;width:auto}}
</style></head><body><main><div class="k0">The Meridian Society · Phase VI-B · Cinematic lighting refinement</div><h1>Blue hour: three refinements</h1>
<p>Configuration B, the starting point chosen from <a href="index.html" style="color:#c79a5b">Phase VI</a>, refined three ways. Each variant has its own level (<code>/Game/Meridian/LightStudy/L_Light_B1</code>–<code>B3</code>), and all four Phase VI studies are kept unchanged. The same three cameras, positions and focal lengths are used throughout, rendered at 1920 × 1080 with the production Lumen settings. The production map, the global renderer settings and the furniture are untouched, and nothing was bought. Click a frame for the full PNG. Final variation: <a href="B4-vs-B1.html" style="color:#c79a5b">B4 against B1</a>.</p>
{grid}
<h2>Parameters side by side</h2>{table}
{secs}
<section><h2>What changed from B, in all three</h2><ul>
<li><b>Blue exterior.</b> The sky colour is pulled towards neutral grey (40–60%) at the same Kelvin, so the windows stay cold without the saturated electric blue. Highlight saturation is also held down in the grade.</li>
<li><b>Softer shadows from the desk objects.</b> The desk lamp's source radius goes from 2 cm to 5–8 cm, the size of a frosted carbon bulb inside a shade. The penumbrae of the camera, pipe and books open up while the shade's cut-off stays crisp.</li>
<li><b>Less bright papers.</b> The lamp goes down from 16 cd to 9–11 cd, with a gentler highlight shoulder. In every variant the clipped pixels in the desk shot fall from 0.59% to at most 0.17%.</li>
<li><b>A warmer, more physical fire.</b> The production fire lights used a pink tint. They are replaced by black-body temperatures (flames ~2000 K, embers ~1850 K) and source radii of 18–26 cm, so the glow wraps around the grate and falls off naturally across the floor and chesterfield.</li>
<li><b>Subtle room haze.</b> Only the practicals scatter into the volumetric fog, so the air between foreground and background picks up a little warm light. The sky light stays out of the fog, because it would light the air without shadows. This gives depth separation without a uniform veil.</li>
<li><b>Unlit chandelier globes.</b> In the study levels only, the vendor's glossy white plastic is overridden with a darker, rougher milk-glass value (albedo 0.55, roughness 0.38). The globes stop reading as lit bulbs and keep only a soft sheen.</li>
<li><b>Photographic grade.</b> Overall saturation is 0.75–0.85, with shadows and highlights reduced separately. There is no hue split, so no orange-and-teal: the warm/cold contrast comes from the light sources only.</li>
</ul><p class="w">Still disclosed from Phase VI: the exposures imply very high ISO values (50,000–140,000), because the light levels are physical. A crew would open to T1.4 and increase the practicals, and the image would be the same.</p></section>
<section><h2>Recommendation</h2><p>B1 as the production baseline for normal play, because it is the most believable and readable. B3's practical set-up (wall bracket off, fire dying) can be used as a story state of the same room. Keep B2's grade as a candidate for flashback or end-of-day scenes. Awaiting your artistic approval before any further work.</p></section>
</main><div id="lb"><img alt=""></div><script>const lb=document.getElementById('lb'),li=lb.querySelector('img');document.querySelectorAll('a.lb').forEach(a=>a.onclick=e=>{{e.preventDefault();li.src=a.getAttribute('href');lb.style.display='flex'}});lb.onclick=()=>{{lb.style.display='none';li.src=''}};</script></body></html>'''
open(D+'B-variants.html','w',encoding='utf-8').write(page);print('ok')
