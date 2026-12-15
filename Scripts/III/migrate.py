import json,shutil,hashlib,sys
from pathlib import Path
src=Path(sys.argv[1])/'Content'
doc=Path('Documentation/Office/III')
rows={}
for p,g in json.loads((doc/'street.json').read_text()).items():
 if 'Wool' in p:continue
 for k in g:
  if k=='/Game/ArchVis/Mesh/Test/Round_Table':continue
  assert k.startswith('/Game/Victorian_House/') and '..' not in k
  f=Path(k[6:]+'.uasset')
  t=Path('Content')/f
  t.parent.mkdir(exist_ok=True,parents=True)
  if not t.exists():shutil.copyfile(src/f,t)
  def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
  assert sha(t)==sha(src/f)
  rows[k]=sha(t)
(doc/'migration.json').write_text(json.dumps(rows,indent=2))
print(len(rows))


