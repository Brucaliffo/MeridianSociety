from pathlib import Path
import json,re,html,collections
doc=Path('Documentation/Office/IV')
def grade(n):
 rules=[
 ('SM_LedgerLeaf|SM_CaseSheet','Curved, edged paper','Original ink and fibre study','1905 fiction','Hero. Check pen clearance and print focus.'),
 ('Register|Memorandum','Sheet with shaped edges','Fibres and low specular response','Period graphic','Detail'),
 ('SM_Desk_','Carved profile','Walnut pores and edge wear','Plausible','Hero. Grooves still need hand work.'),
 ('Armchair|Brooklyn','Tufted form','Leather grain and highlights','Plausible','Detail. Armrests need stronger compression folds.'),
 ('Pillow|SeatPad|Lumbar|Curtain','Draped form','Approved fabric preserved','Plausible','Detail. No individual nap or loose threads.'),
 ('Notebook','Shallow bound cover','Low-resolution stock pages below new insert','Stock prose unsuitable','Cover only. New register leaf supplies readable surface.'),
 ('Manuscript|Newspaper|PaperFolder','Thin folded sheets','Soft print at close range','Text unverified','Replace in macro shots.'),
 ('Magnifying|Pipe_','Small silhouette','Mixed atlas and unused default slots','Date uncertain','Supporting prop. Inspect slot assignments before macro.'),
 ('Camera|Gramophone|Inkwell|Table_Lamp','Distinct silhouette','Mixed polished parts','Exact model date unverified','Supporting detail. Check 1905 design before hero use.'),
 ('Candlestick|Lamp|Clock|Chandelier','Ornamental detail','Brass, patina or glass','Date uncertain','Detail. Limit bright highlights.'),
 ('Window_Frame|EXT_Jamb|EXT_Attic|Chimney|Roof_|EXT_Downpipe|EXT_Collar|EXT_Slate|EXT_Cube|EXT_Cylinder','Facade modules','Repetitive courses and paint','Loose period fit','Through glass only. Replace with surveyed facade kit.'),
 ('BookPile|Mesh_Book|SM_Bookshelf','Compressed volumes','Spine atlas repeats','Titles unverified','Background. Separate high-detail bindings needed.'),
 ('Fireplace|Mesh_Coals|Mesh_Logs','Carved surround or low-poly fuel','Baked relief and glow','Plausible','Detail. Scan split wood for extreme close-ups.'),
 ('Vintage_Wall|Vintage_Floor|Vintage_Door|Celing','Modular shell','Mapped wood, paper or plaster','Plausible','Room scale. Repetition and flat relief visible.'),
 ('Picture|Painting','Flat image in a frame','Glazing is renderer dependent','Image provenance from pack, date uncertain','Supporting. Replace low-res prints before macro.'),
 ('EXT_|MS_Surface','Scenic layer','Weather, haze or furnishing','Scenic','View through windows only.'),
 ('Blotter|PersianCarpet','Planar textile','Felt or dyed pile','Plausible','Supporting. Silhouette needs edge stitching.'),
 ('MS_Ash|MS_Cinder|MS_SmokeVeil','Small FX proxy','Animated or ash response','Neutral','Effect only. No macro.'),
 ('FloorSupport','Collision proxy','Hidden','N/A','Never photographed.')]
 for r,*v in rules:
  if re.search(r,n,re.I):return v
 return ['Prop silhouette','Mapped detail, limited edge wear','Unverified','Supporting. Review individually if reframed.']
def catalog(tag):
 a=json.loads((doc/(tag+'.json')).read_text())
 grouped=collections.Counter((n,p,tuple(mm)) for n,p,mm,b in a['actors'])
 rows=[]
 for (n,p,mm),count in sorted(grouped.items()):
  ts={k:v for m in mm for k,v in a['materials'].get(m,{}).items()}
  shapes=sorted(set(tuple(s) for s in ts.values()))
  tri,lods=a['meshes'][p]
  rows.append(dict(actor=n,asset=p.split('.')[-1],count=count,triangles=tri,lods=lods,resolutions=', '.join('%dx%d'%s for s in shapes) or 'No maps reported',**dict(zip(['geometry','surface','period','camera'],grade(n+' '+p.split('.')[-1]))),materials=mm,textures=ts))
 (doc/(tag+'-rated.json')).write_text(json.dumps(rows,indent=1))
 return rows
body=''
for tag in ['current','audit']:
 rows=catalog(tag)
 fields=list(rows[0])[:-2]
 body+=f'<h2>{tag} / {sum(r["count"] for r in rows)} placements</h2><table><tr>'+''.join('<th>'+k+'</th>' for k in fields)+'</tr>'
 for r in rows:
  body+='<tr>'+''.join('<td>'+html.escape(str(r[k]))+'</td>' for k in fields)+'</tr>'
 body+='</table>'
(doc/'audit.html').write_text("""<!doctype html><meta charset=utf-8><title>Asset contact register</title><style>body{background:#121817;color:#eee;font:14px system-ui;margin:32px}th{text-align:left;position:sticky;top:0;background:#30332c;color:#eccd94}td,th{padding:9px;border-bottom:1px solid #474c46}td{min-width:80px}input{padding:10px;width:40%}</style><h1>Office / asset register</h1><p>Current first, then the approved input. All static mesh placements are grouped by actor label, mesh and applied materials. Includes hidden support and exterior elements. Geometry and texture metadata were read in Unreal. Judgements are category-level visual triage informed by rendered shots, not authenticated dating. Resolution lists all exposed maps, including masks and default textures. No maps reported can mean a shader or inherited parameters.</p><input placeholder="Filter by name, material assessment or period" oninput="for(let r of document.querySelectorAll('tr:has(td)'))r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase())">"""+body,encoding='utf-8')

