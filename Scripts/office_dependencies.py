# Build dependency closure without copying source maps or configurations
opts=u.AssetRegistryDependencyOptions()
for key in ('include_soft_package_references','include_hard_package_references'):
    opts.set_editor_property(key,True)
todo=cfg['packages'][:]
found={}
while todo:
    p=todo.pop()
    if not p.startswith('/Game/') or p in found:continue
    links=[str(q) for q in reg.get_dependencies(p,opts) or [] if str(q).startswith('/Game/')]
    found[p]=links
    todo.extend(links)
dump('closure',found)
