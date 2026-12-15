# list light actors and attached components near the objects that will move
rows=[]
for q in actors():
  for c in q.get_components_by_class(u.LightComponent):
    l=c.get_world_location();par=q.get_attach_parent_actor()
    rows.append((q.get_actor_label(),c.get_name(),round(l.x,1),round(l.y,1),round(l.z,1),bool(c.is_visible()),round(c.intensity,2),par.get_actor_label() if par else None))
  for c in q.get_components_by_class(u.NiagaraComponent) if hasattr(u,'NiagaraComponent') else []:
    l=c.get_world_location();rows.append((q.get_actor_label(),'niagara',round(l.x,1),round(l.y,1),round(l.z,1),True,0,None))
rows
