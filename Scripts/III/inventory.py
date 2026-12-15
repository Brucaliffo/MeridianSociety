from pathlib import Path
import json,hashlib,zipfile,collections
doc=Path('Documentation/Office/III')
read=lambda n:json.loads((doc/(n+'.json')).read_text(encoding='utf-8-sig'))
old=zipfile.ZipFile(doc/'Approved02.zip')
assert old.testzip() is None
prev={row['package']:row for row in json.loads(old.read('office-inventory.json'))}
baseline=old.read('Meridian/Maps/L_DetectiveOffice.umap')
assert hashlib.sha256(baseline).hexdigest()==prev['/Game/Meridian/Maps/L_DetectiveOffice']['sha256']
assets=read('classes')
migration=read('migration')
readlinks=read('closure')
rows=[]
for p,k in assets.items():
 if k is None:continue
 f=Path('Content')/(p[6:]+('.umap' if k=='World' else '.uasset'))
 sha=hashlib.sha256(f.read_bytes()).hexdigest()
 if not p.startswith('/Game/Meridian/'):
  assert sha==migration.get(p,prev.get(p,{}).get('sha256')),p
 rows.append(dict(package=p,kind=k,file=f.as_posix(),sha256=sha,bytes=f.stat().st_size,dependencies=readlinks[p]))
counts=collections.Counter(r['package'].split('/')[2] for r in rows)
print(counts,len(rows),sum(r['bytes'] for r in rows))
lic=json.loads(old.read('source-licences.json').decode('utf-8-sig'))
for x in lic['sources']:
 x['packages']=counts[x['folder']]
 if x['folder']=='Victorian_House':x['status']='Production including selected exterior architecture and lamp from local licensed staging copy'
lic['revision']='03 / active level and cinematic dependencies'
for name,data in [('source-licences',lic),('office-inventory',rows)]:
 Path('Documentation/Fab/'+name+'.json').write_text(json.dumps(data,indent=2))
for n in ['walk','dialogue','dimensions','floor','seats','door','stops']:
 data=read(n)
 olddata=json.loads((doc.parent/'Textiles'/(n+'.json')).read_text())
 print(n,data==olddata)
 if data!=olddata:print([(a,b) for a,b in zip(data,olddata) if a!=b][:2])

