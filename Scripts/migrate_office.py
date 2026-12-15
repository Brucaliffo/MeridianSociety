"""Copy only staged map dependencies. Refuse collisions, unapproved roots and gameplay content."""
from pathlib import Path
import json,sys,shutil,hashlib
project=Path(__file__).resolve().parents[1]
stage=Path(sys.argv[1]).resolve()
doc=project/'Documentation/Fab'
registry=json.loads((stage/'Review/registry.json').read_text())
links=json.loads((stage/'Review/closure.json').read_text())
catalog=json.loads((doc/'inventory.json').read_text(encoding='utf8'))
sources={'SICKA_mansion':'a9141c51','Victorian_House':'b2760e03','VintageRoom':'881f6a80','OfficeScene':'c8ef3191','Mediterranean':'896520e3','Textiles':'9459d4f5'}
rows=[]
for folder,key in sources.items():
    listing=next(x for x in catalog['assets'] if x['listingId'].startswith(key))
    assert listing['owned']
    rows.append(dict(folder=folder,**{k:listing[k] for k in ('listingId','name','seller','fabUrl','licenses','distributionMethod')},packages=sum(p.startswith('/Game/'+folder+'/') for p in links)))
queue=[]
data=[]
for p,dependencies in sorted(links.items()):
    assert p.startswith('/Game/') and '..' not in p and ':' not in p
    name=p.split('/')[2]
    t=registry.get(p)
    if name=='Meridian':
        assert p in ['/Game/Meridian/Maps/L_DetectiveOffice','/Game/Meridian/Art/M_Rain','/Game/Meridian/Art/M_Soot','/Game/Meridian/Art/T_Rain']
        t='World' if '/Maps/' in p else 'Texture2D' if '/T_' in p else 'Material'
    else:
        assert name in sources and t in ('StaticMesh','Material','MaterialFunction','Texture2D','ParticleSystem','MaterialInstanceConstant'),p
    rel=Path('Content')/p[6:]
    f=stage/rel.with_suffix('.umap' if t=='World' else '.uasset')
    assert f.is_file(),f
    for src in [f]+[f.with_suffix(e) for e in ('.ubulk','.uexp','.uptnl') if f.with_suffix(e).is_file()]:
        dst=project/src.relative_to(stage)
        assert dst.resolve().is_relative_to(project/'Content')
        h=hashlib.sha256(src.read_bytes()).hexdigest()
        if dst.exists():assert hashlib.sha256(dst.read_bytes()).hexdigest()==h,dst
        else:queue.append((src,dst))
        data.append(dict(package=p,kind=t,file=dst.relative_to(project).as_posix(),sha256AtMigration=h,dependencies=dependencies,bytes=src.stat().st_size))
for src,dst in queue:
    dst.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(src,dst)
    assert src.stat().st_size==dst.stat().st_size
(doc/'selected-assets.json').write_text(json.dumps(data,indent=2))
(doc/'source-licences.json').write_text(json.dumps(dict(date='2026-12-15',basis='Owned in authenticated Fab My Library. Labels are listing metadata, not proof of the particular grant. Retain acquisition records. No new terms accepted. Do not redistribute source assets.',sources=rows),indent=2))
print(len(data),sum(x['bytes'] for x in data),[(r['folder'],r['packages']) for r in rows])
