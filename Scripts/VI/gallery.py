"""Build Documentation/Office/VI/index.html from configs.json and stats.json: python Scripts/VI/gallery.py"""
import json,html
D='Documentation/Office/VI/'
cfg=json.load(open('Scripts/VI/configs.json',encoding='utf-8'));st=json.load(open(D+'stats.json'))
shots=list(cfg['shots']);C={k:v for k,v in cfg['configs'].items() if 'base' not in v};F=cfg['fixed']
SHOT={'Wide':'Wide office view','Desk':'Detective\u2019s desk and chair','Window':'View towards the window'}
ASSESS={
 'A':("Grey, cold and honest: the room is lit only by the sky through two windows, so the light falls off quickly towards the bookcase and the fire is the one warm accent. It reads as a real London interior on a wet afternoon and has the quietest, loneliest mood of the four.",
      "It is also the least cinematic: the light is even, the white wallpaper and the patterned rug take the eye in the wide shot, and the rain only shows as faint streaks. To hold the street in the windows, the glass carries an ND 0.9 gel, as it would on a film set."),
 'B':("The strongest image: cold blue light through the windows against the amber desk lamp, wall bracket and fire, and nothing filling in between. The wet glass and slate pick up the last of the sky. This configuration comes closest to the Penny Dreadful references.",
      "The blue of the sky is still slightly saturated. From inside the room the wet street hardly reads, so the \u201creflections on wet surfaces\u201d are limited to the panes and the window sills. The interior is close to the deep-night version; the window is what tells them apart."),
 'C':("Chiaroscuro: the desk lamp throws a hard-edged pool onto the papers, the fire rakes the floor and the chesterfield, and the rest of the room drops into shadow that you can still read. One lit window across the street is the only sign of anyone else awake. The best fit for psychological unease and isolation.",
      "The chandelier\u2019s milk-glass globes catch the lamp light and draw the eye to the top of the frame. The raindrops on the panes catch the street light and can read as stars. Both are details to settle if this direction is chosen."),
 'D':("Muted and still: the fog swallows the street, so only chimney silhouettes remain behind the glass, and the fire is down to last night\u2019s embers. The palette is the most restrained of the four, with a soft grey highlight roll-off: melancholy rather than threat.",
      "Inside, the room looks much like the rainy afternoon: the fog is visible only through the windows, because the sky light is kept out of the volumetric fog (it would light the room air without shadows). The windows need an ND 1.5 gel to keep the fog grey rather than white."),
}
def row(k,v):return f'<tr><th>{k}</th><td>{v}</td></tr>'
def params(c):
  P=C[c];s=P['sky'];f=P['fog'];p=P['practicals'];g=P['grade']
  ex=' · '.join(f"{n} EV<sub>100</sub> {st[f'{c}-{n}']['ev100']} (ISO {st[f'{c}-{n}']['iso']:,}, f/{cfg['shots'][n]['fstop']:g})" for n in shots)
  lit=[]
  if p['desk']:lit.append(f"desk lamp {p['desk']} cd, {F['desk']['k']} K, 2 cm source, shade casts shadow")
  if p['sconce']:lit.append(f"wall bracket {p['sconce']} cd, {F['sconce']['k']} K")
  if p['pendant']:lit.append(f"chandelier {p['pendant']} cd, {F['pendant']['k']} K")
  lit.append('fire: flames 3.1 cd + embers 6.7 cd (~1900 K)' if p['fire']=='full' else 'fire: embers only, 3 cd')
  if P['street_lamps']:lit.append(f"street gas lamps {P['street_lamps']} cd, {F['street']['k']} K")
  rain={'full':'rain on the panes and falling in the street','glass':'rain run-off on the panes only','none':'none'}[P['rain']]
  return '<table class="p">'+''.join([
    row('Time',html.escape(P['time'])),
    row('Exposure',f"shutter 1/{cfg['shutter']} s (180\u00b0 at 24 fps); "+ex),
    row('White balance',f"{P['wb']} K"),
    row('Sky',f"horizon {s['horizon']:g} cd/m\u00b2, zenith {s['horizon']*s['zenith_ratio']:g} cd/m\u00b2, {s['k']} K; real-time sky light, intensity 1, no fill"),
    row('Window gel',f"ND {P['nd']} ({2**(P['nd']/0.3):.0f}\u00d7)" if P['nd'] else 'none'),
    row('Practicals',' · '.join(lit)),
    row('Atmosphere',f"exterior height fog density {f['density']}, falloff {f['falloff']}, from {f['start']/100:g} m, in-scattering {f['inscatter_ratio']:g}\u00d7 horizon; room haze: volumetric extinction {f['vol_extinction']} within {f['vol_distance']/100:g} m"),
    row('Weather',rain),
    row('Grade',f"saturation {g['sat']} (shadows {g['sat_shadows']}), contrast {g['contrast']}, toe {g['toe']}, bloom {g['bloom']}, vignette {g['vignette']}, grain {g['grain']}, local exposure highlights {g['le_high']} / shadows {g['le_shadow']}"),
    row('Frame statistics',' · '.join(f"{n}: median {st[f'{c}-{n}']['median']:g}, black {st[f'{c}-{n}']['black']:g}%, clipped {st[f'{c}-{n}']['clip']:g}%" for n in shots)),
  ])+'</table>'
def fig(c,n,big=False):
  return f'<figure><a href="{c}-{n}.png" class="lb"><img src="thumbs/{c}-{n}.jpg" alt="{C[c]["name"]}, {SHOT[n]}" loading="lazy"></a><figcaption>{"" if big else C[c]["name"]+" · "}{SHOT[n]} · {cfg["shots"][n]["focal"]} mm</figcaption></figure>'
grid='<div class="grid4">'+''.join(f'<div class="h">{c} · {C[c]["name"]}</div>' for c in C)+''.join(fig(c,n) for n in shots for c in C)+'</div>'
secs=''.join(f'''<section id="{c}"><h2><span>{c}</span> {C[c]["name"]}</h2>
<div class="three">{''.join(fig(c,n,True) for n in shots)}</div>
<div class="cols"><div><h3>Assessment</h3><p>{ASSESS[c][0]}</p><p class="weak">{ASSESS[c][1]}</p></div><div><h3>Lighting parameters</h3>{params(c)}</div></div></section>''' for c in C)
cams=''.join(f"<tr><th>{SHOT[n]}</th><td>{s['focal']} mm, f/{s['fstop']:g}, focus {s['focus']/100:g} m, camera at ({', '.join(map(str,s['loc']))}) looking at ({', '.join(map(str,s['target']))}) cm</td></tr>" for n,s in cfg['shots'].items())
page=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Meridian Society \u2022 Lighting Studies VI</title><style>
:root{{--bg:#111012;--fg:#e9e4da;--mut:#9c958a;--line:#2a2826;--acc:#c79a5b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 Georgia,'Times New Roman',serif}}
header,main{{max-width:1500px;margin:auto;padding:0 28px}}header{{padding-top:40px}}
.kick{{font:12px/1 system-ui,sans-serif;letter-spacing:.18em;color:var(--mut);text-transform:uppercase}}
h1{{font-weight:400;font-size:40px;margin:.3em 0 .2em}}h2{{font-weight:400;font-size:28px;border-top:1px solid var(--line);padding-top:28px;margin-top:56px}}
h2 span{{color:var(--acc);margin-right:.3em}}h3{{font:600 12px system-ui,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--mut)}}
p{{max-width:75ch}}.lead{{color:#cfc8bb;font-size:17px}}nav a{{color:var(--fg);margin-right:18px;font:14px system-ui,sans-serif}}a{{color:var(--acc)}}
figure{{margin:0}}img{{width:100%;display:block;border-radius:2px;background:#000}}figcaption{{font:12px system-ui,sans-serif;color:var(--mut);padding:6px 0 0}}
.grid4{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px 10px}}.grid4 .h{{font:600 13px system-ui,sans-serif;color:var(--acc)}}
.three{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}.cols{{display:grid;grid-template-columns:1fr 1.3fr;gap:36px;margin-top:10px}}
.weak{{color:var(--mut)}}table{{border-collapse:collapse;width:100%;font:13px/1.45 system-ui,sans-serif}}th{{text-align:left;color:var(--mut);font-weight:500;vertical-align:top;padding:5px 14px 5px 0;width:9.5em}}td{{padding:5px 0;border-bottom:1px solid var(--line)}}
ul{{max-width:90ch}}li{{margin:.3em 0}}code{{font-size:13px;color:#d8c9ad}}
#lb{{position:fixed;inset:0;background:rgba(0,0,0,.94);display:none;align-items:center;justify-content:center;z-index:9;cursor:zoom-out}}#lb img{{max-width:96vw;max-height:94vh;width:auto}}
@media(max-width:900px){{.grid4{{grid-template-columns:repeat(2,1fr)}}.three,.cols{{grid-template-columns:1fr}}}}
</style></head><body><header><div class="kick">The Meridian Society · Phase VI · Cinematic lighting &amp; atmosphere</div>
<h1>Four lighting studies</h1>
<p class="lead">The approved Phase IV office, with its original desk, chair, curtains and cushions, lit four ways for London in November 1905. Each study is a separate copy of the production level, <code>/Game/Meridian/LightStudy/L_Light_A</code>–<code>D</code>. The production map was not modified. All frames are 1920 × 1080, rendered with the production hardware-ray-traced Lumen settings. They use no maximum Lumen, no Path Tracer, no Substrate and no displacement.</p>
<nav><a href="#compare">Comparison</a>{''.join(f'<a href="#{c}">{c} · {C[c]["name"]}</a>' for c in C)}<a href="#common">Common to all</a><a href="B-variants.html">Phase VI-B: blue-hour refinements \u2192</a></nav></header>
<main><h2 id="compare">Side by side</h2><p>Every column uses the same three cameras, with identical positions, focal lengths and apertures. Exposure, white balance and grade change with the configuration, and some shots carry a per-shot exposure offset, as a camera operator would set (listed under each study). Click any frame to open the full 1920 × 1080 PNG.</p>{grid}
{secs}
<section id="common"><h2>Common to all four studies</h2>
<ul>
<li><b>Removed non-physical light.</b> The fill lights <code>MS_Bounce</code>, <code>MS_ClubBounce</code> and <code>MS_Portrait</code> are off, as are the fake window source <code>MS_Dusk</code> and the three exterior fills <code>EXT_Fill</code>. The emissive sky card behind the street (<code>EXT_Cube</code> with <code>M_Pearl</code>) is hidden: at night it glowed blue.</li>
<li><b>Physical sky.</b> An unlit dome calibrated in cd/m² (horizon-to-zenith gradient, colour from a black-body temperature) is captured in real time by a movable sky light. All daylight and skylight in the room comes from it, through the windows, via Lumen. The sky light is excluded from the volumetric fog, which would otherwise light the room air without shadows.</li>
<li><b>Practicals.</b> Intensities in candela and period colour temperatures: a carbon-filament desk lamp at 2400 K, a gas wall bracket at 2350 K and gas-mantle street lamps at 2900 K. The green shade now casts shadows again (Phase IV had disabled this), so the lamp lights the desk and not the ceiling. The emissive glass of the chandelier and wall bracket is switched off when those fittings are unlit.</li>
<li><b>Camera.</b> Full-frame 36 × 20.25 mm sensor, 1/48 s shutter, manual focus and manual physical exposure. The post-process starts from the production camera <code>MS_View</code>, which sets the Lumen quality, so the renderer settings are the production ones. Bloom is a low-intensity Gaussian. There is no lens flare and no chromatic aberration.</li>
<li><b>High ISO.</b> The physical light levels are low (a 16 cd lamp, an overcast November sky), so the exposure values imply ISO 12,700–99,300 at f/4–5.6. A real crew would open to T1.4–2 and raise the practicals; the image is the same.</li>
</ul>
<table class="p">{cams}</table>
<p>Reproduce one study, with the lab editor open, with <code>sh Scripts/VI/run.sh A</code>. That rebuilds the lighting in <code>L_Light_A</code> from <code>configs.json</code> and renders the three frames. <code>Scripts/VI/collect.py</code> and <code>Scripts/VI/gallery.py</code> rebuild this page.</p>
</section></main>
<div id="lb"><img alt=""></div>
<script>const lb=document.getElementById('lb'),li=lb.querySelector('img');
document.querySelectorAll('a.lb').forEach(a=>a.addEventListener('click',e=>{{e.preventDefault();li.src=a.getAttribute('href');li.alt=a.querySelector('img').alt;lb.style.display='flex'}}));
lb.addEventListener('click',()=>{{lb.style.display='none';li.src=''}});document.addEventListener('keydown',e=>{{if(e.key==='Escape')lb.click()}});</script>
</body></html>'''
open(D+'index.html','w',encoding='utf-8').write(page);print('ok',len(page))
