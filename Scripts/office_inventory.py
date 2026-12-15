"""Reconcile the migration list against UE's final map dependency enumeration."""
from pathlib import Path
import hashlib,json,collections
base=Path(__file__).resolve().parents[1]
doc=base/'Documentation'
if (base/'Content/Meridian/Review03/LS_Meridian_Rain.uasset').exists():
    raise SystemExit('Revision 03 is installed. Use Scripts/III/inventory.py for the current level and sequence.')
graph=json.loads((doc/'Office/loaded.json').read_text())['closure']
old=json.loads((doc/'Fab/selected-assets.json').read_text())
migrated={x['package']:x for x in old}
for name in ['migration','pads-migration']:
    for package,digest in json.loads((doc/'Office/Textiles'/f'{name}.json').read_text()).items():
        migrated.setdefault(package,dict(sha256AtMigration=digest))
assert all(p.startswith('/Game/Meridian/') or p in graph for p in migrated)
rows=[]
kinds=json.loads((doc/'Office/Textiles/classes.json').read_text())
for p,children in graph.items():
    f=base/'Content'/(p[6:]+('.umap' if '/Maps/' in p else '.uasset'))
    oldrow=migrated.get(p,{})
    hashvalue=hashlib.sha256(f.read_bytes()).hexdigest()
    if not p.startswith('/Game/Meridian/'):assert oldrow['sha256AtMigration']==hashvalue,p
    rows.append(dict(package=p,kind=oldrow.get('kind') or kinds[p],file=f.relative_to(base).as_posix(),sha256=hashvalue,bytes=f.stat().st_size,dependencies=children))
(doc/'Fab/office-inventory.json').write_text(json.dumps(rows,indent=2))
print(len(rows),sum(x['bytes'] for x in rows),collections.Counter(x['kind'] for x in rows))
