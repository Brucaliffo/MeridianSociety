"""Host-side: python Scripts/IV/inventory.py from the project root after the close step.
Hashes every package in the IV dependency closure, checks vendor packages against the
approved III inventory and rewrites Documentation/Fab office-inventory and source-licences."""
from pathlib import Path
import json,hashlib,zipfile,collections,datetime
doc=Path('Documentation/Office/IV')
read=lambda n:json.loads((doc/(n+'.json')).read_text(encoding='utf-8-sig'))
old=zipfile.ZipFile(doc/'ApprovedIII.zip')
assert old.testzip() is None
prev={r['package']:r for r in json.loads(old.read('office-inventory.json'))}
kinds=read('classes');links=read('closure')
rows=[];changed=[];added=[]
for p,k in kinds.items():
 if k is None:continue
 f=Path('Content')/(p[6:]+('.umap' if k=='World' else '.uasset'))
 sha=hashlib.sha256(f.read_bytes()).hexdigest()
 before=prev.get(p)
 if not before:added.append(p)
 elif before['sha256']!=sha:changed.append(p)
 rows.append(dict(package=p,kind=k,file=f.as_posix(),sha256=sha,bytes=f.stat().st_size,status='added in IV' if not before else ('modified in IV' if before['sha256']!=sha else 'unchanged'),dependencies=links[p]))
vendor_changed=[p for p in changed if not p.startswith('/Game/Meridian/')]
assert not vendor_changed,vendor_changed
counts=collections.Counter(r['package'].split('/')[2] for r in rows)
lic=json.loads(old.read('source-licences.json').decode('utf-8-sig'))
for x in lic['sources']:x['packages']=counts[x['folder']]
known={x['folder'] for x in lic['sources']}
lic['unlisted']=sorted(set(counts)-known-{'Meridian'})
lic['projectOwned']=counts['Meridian']
lic['revision']='04 / active level, LS_Plates and LS_Meridian_Rain dependencies'
lic['date']=str(datetime.date.today())
lic['phaseIV']='No new Fab acquisitions, purchases, licence acceptances or Megascans downloads. Vendor packages are byte-identical to the approved III inventory; all changes are project-owned under /Game/Meridian.'
for name,data in [('source-licences',lic),('office-inventory',rows)]:
 Path('Documentation/Fab/'+name+'.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
summary=dict(packages=len(rows),bytes=sum(r['bytes'] for r in rows),byFolder=dict(counts),added=added,modified=changed,unlisted=lic['unlisted'],unresolved=[p for p,k in kinds.items() if k is None])
(doc/'inventory-summary.json').write_text(json.dumps(summary,indent=1))
print(json.dumps({k:(v if not isinstance(v,list) or len(v)<12 else len(v)) for k,v in summary.items()},indent=1))
