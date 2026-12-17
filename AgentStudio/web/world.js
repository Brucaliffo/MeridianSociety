let factId,locationId,sceneId,objId
function knowledgeCell(f,a){
 const m=(p.knowledge[f.id]??={}),key='state_'+a.id
 let value=a.secrets.includes(f.id)?'Segreto':a.knows.includes(f.id)?m[key]==='Testimone'?'Testimone':'Conosciuto':a.id==='$detective'?m[key]||'Ignoto':['Crede vero','Crede falso'].includes(m[key])?m[key]:'Ignoto'
 return select(['Ignoto','Conosciuto','Segreto','Testimone','Crede vero','Crede falso'],value,v=>{
 if(a.id!=='$detective'){
 a.knows=a.knows.filter(x=>x!==f.id);a.secrets=a.secrets.filter(x=>x!==f.id)
 if(['Segreto','Testimone','Conosciuto'].includes(v))a.knows.push(f.id)
 if(v==='Segreto')a.secrets.push(f.id)
 }
 m[key]=v;save();render()
 },a.name+' · '+f.id)
}
function matrix(actors){
 return table(['Fatto',...actors.map(a=>a.name)],p.facts.map(f=>[button(esc(f.id),()=>{factId=f.id;go(4)},factId===f.id?'active':'flat'),...actors.map(a=>knowledgeCell(f,a))]))
}
function knowledge(){
 const f=p.facts.find(x=>x.id===factId)||p.facts[0];factId=f.id
 const m=p.knowledge[f.id]??={}
 return title('Conoscenze','Seleziona un fatto per modificarlo. Segreto e Conosciuto aggiornano anche la scheda del gioco.')+
 button('+ Nuovo fatto',()=>{let x={id:'F_'+uid().slice(0,7),text:'Nuovo fatto'};jsonEditor('Nuovo fatto',x,v=>{checkId(v.id);if(!v.text?.trim()||p.facts.some(a=>a.id===v.id))throw Error('Fatto non valido');p.facts.push(v);factId=v.id})},'primary')+
 `<div class="split section"><div><h2>${esc(f.id)}</h2><br>${field(f,'text','Descrizione','area',{rows:5})}${field(m,'category','Categoria','text',{exp:true})}<label>Verità canonica · Studio${select(['Da stabilire','Vero','Falso'],m.truth,v=>{m.truth=v;save()})}</label>
 ${field(m,'conditions','Condizioni di rivelazione','area',{exp:true})}${field(m,'events','Eventi e prove','list',{exp:true})}${button('Modifica JSON',()=>jsonEditor('Fatto',f,v=>{if(v.id!==f.id||!v.text?.trim())throw Error('Fatto non valido');p.facts[p.facts.indexOf(f)]=v}))}</div>
 <div class="scroll">${matrix([...p.characters,{name:'Detective',id:'$detective',knows:[],secrets:[]}])}</div></div>`
}
const loc=()=>p.locations.find(x=>x.id===locationId)||p.locations[0]
const scene=()=>p.scenes.find(x=>x.id===sceneId)||p.scenes[0]
const options=arr=>arr.map(x=>[x.id,x.name])
function locations(){
 const a=loc(),w=a.world,o=w.objects.find(x=>x.id===objId)||w.objects[0]
 return title('Ambienti','Oggetti, percezioni e risposte pregenerate · il primo ambiente alimenta Objects.json')+
 `<div class="row">${select(options(p.locations),a.id,id=>{locationId=id;render()})}${button('+ Ambiente',()=>{locationId=uid();p.locations.push({id:locationId,name:'Nuovo ambiente',world:{...copy(w),objects:[],actions:[],props:[]}});save();render()})}
 ${button('+ Oggetto',()=>jsonEditor('Oggetto',{id:'obj_'+uid().slice(0,6),name:'Nuovo oggetto',verbs:[],facts:[],pregenerated:{}},v=>{checkId(v.id);if(!v.name||!Array.isArray(v.verbs)||w.objects.some(x=>x.id===v.id))throw Error('Oggetto non valido');w.objects.push(v);objId=v.id}))}</div>
 ${details('Scheda ambiente','<div class="grid">'+['name','description','story','materials','light','sounds','smells','conditions'].map((k,i)=>field(a,k,['Nome','Descrizione','Storia','Materiali','Illuminazione','Rumori','Odori','Cambio di contesto'][i],i?'area':'text')).join('')+'</div>')}
 ${details('Verbi e interazioni',field(w,'verbs','Verbi · JSON','json',{rows:6})+field(w,'actions','Interazioni · JSON','json',{rows:12}))}
 <div class="split section"><div>${o?select(options(w.objects),o.id,id=>{objId=id;render()},'Oggetto')+field(o,'name','Nome')+field(o,'prompt','Descrizione','area')+field(o,'verbs','Verbi','list')+field(o,'facts','Stati e condizioni','json',{rows:6})+field(o,'pregenerated','Risposte pregenerate','json',{rows:8}):'Aggiungi un oggetto'}</div>
 <div class="scroll"><h2>Copertura dei verbi</h2><p class="muted">✓ Risposta disponibile · ! Mancante · — Non previsto</p>${table(['Oggetto',...w.verbs.map(v=>v.label)],w.objects.map(x=>[button(esc(x.name),()=>{objId=x.id;render()},x===o?'active':'flat'),...w.verbs.map(v=>!x.verbs.includes(v.id)?'—':Object.keys(x.pregenerated||{}).some(k=>k.split('|')[0]===v.id)?'<span class="ok">✓</span>':'<span class="bad">!</span>')]))}</div></div>`
}
function scenes(){
 let s=scene()
 return title('Scene','Configurazione iniziale · riavvia la simulazione per applicare le modifiche')+
 `<div class="row">${select(options(p.scenes),s.id,id=>{sceneId=id;render()})}${button('+ Scena',()=>{sceneId=uid();p.scenes.push({...copy(s),name:'Nuova scena',id:sceneId});save();render()})}${button('Simula',()=>{resetSim();go(6)},'primary')}</div>
 <div class="grid section">${field(s,'name','Nome')}<label>Ambiente${select(options(p.locations),s.location,id=>{s.location=id;save()})}</label>${field(s,'date','Data e ora','datetime-local')}${field(s,'flags','Stato oggetti · flag','list')}${field(s,'events','Eventi iniziali','list')}
 ${field(p,'setting','Contesto narrativo','area')}</div>
 ${details('Coordinate Director · cm e gradi',field(s,'stage','Stage · player [x,y,yaw,pitch], place per ID','json',{rows:6,initial:{place:{}}}))}
 <h2>Presenze e percezione</h2><p class="muted">Per ogni coppia puoi escludere vista o udito. «Detective» rappresenta le azioni del giocatore.</p>
 ${table(['Agente','Presente','Posizione','Obiettivo','Non vede','Non sente'],p.characters.map(a=>{
 const toggle=(key,val,label)=>`<label class="row"><input type="checkbox" ${s[key].includes(val)?'checked':''} data-change="${bind(el=>{s[key]=s[key].filter(x=>x!==val);if(el.checked)s[key].push(val);save()})}">${esc(label)}</label>`
 return [esc(a.name),toggle('present',a.id,''),field(s.positions,a.id,''),field(s.goals,a.id,'','area'),...['blind','deaf'].map(k=>[...p.characters,{id:'player',name:'Detective'}].filter(x=>x!==a).map(x=>toggle(k,a.id+':'+x.id,x.name)).join(''))]
 }))}`
}
function resetSim(){
 const s=copy(scene())
 Object.assign(sim,{s,director:null,conversations:{},world:copy(p.locations.find(a=>a.id===s.location).world),timeline:[],inside:true,minutes:0})
 for(let msg of s.events)record(msg)
 save('simulation')
}
function record(text,source='player'){
 const s=sim.s
 const effects=s.present.map(id=>{
 const seen=!s.blind.includes(id+':'+source),heard=!s.deaf.includes(id+':'+source)
 return {id,status:id===source?'Agisce':seen&&heard?'Vede e sente':seen?'Vede':heard?'Sente':'Non percepisce'}
 })
 sim.timeline.push({time:sim.minutes,text,effects,flags:[...s.flags]});save('simulation')
}
function simulator(){
 if(!sim.s)resetSim()
 if(p.provider==='core')return directorScene()
 const {s,world:w}=sim
 const actions=w.actions.filter(a=>(a.if||[]).every(k=>k.startsWith('!')?!s.flags.includes(k.slice(1)):s.flags.includes(k)))
 return title('Simulatore','Regole locali · percezione logica, senza decisioni del Director')+
 `<div class="row"><h2>${esc(s.name)}</h2>${esc(s.date)} · +${sim.minutes} min ${button('Riavvia · '+esc(scene().name),()=>{resetSim();render()},'push')}</div>
 <div class="split section"><div class="stack"><h3>Detective</h3><div class="row">${button(sim.inside?'Esci':'Entra',()=>{sim.inside=!sim.inside;record(sim.inside?'Il detective entra':'Il detective esce');render()})}
 ${button('+ 5 min',()=>{sim.minutes+=5;record('Trascorrono cinque minuti');render()})}</div>
 ${sim.inside?`<hr><h3>Azioni disponibili</h3><div class="row">${actions.map(a=>button(esc((a.item==='letter'?(a.object==='drawer'?'Riponi lettera':'Mostra lettera'):a.verb==='raccogli'?'Prendi':a.label||a.verb)+' · '+(w.objects.find(x=>x.id===a.object)?.name||a.object)),()=>{
 s.flags=[...new Set([...s.flags,...(a.set||[])])].filter(x=>!a.clear?.includes(x));record(a.public||a.text||a.event);render()
 })).join('')}</div>
 <h3>Interroga</h3>${select(options(p.characters.filter(x=>s.present.includes(x.id))),s.present.includes(c.id)?c.id:s.present[0],id=>choose(p.characters.find(a=>a.id===id)),'Interlocutore')}
 <textarea id="sceneQ" placeholder="Domanda"></textarea>${button('Interroga · '+esc(providerNames[p.provider]),async()=>{
 const q=$('#sceneQ').value.trim(),a=p.characters.find(x=>x.id===(s.present.includes(c.id)?c.id:s.present[0]))
 if(!a||!q||busy)return
 
 const ctx={position:s.positions[a.id],goal:s.goals[a.id],events:sim.timeline.filter(e=>e.effects.some(f=>f.id===a.id&&f.status!=='Non percepisce')).slice(-5).map(e=>e.text)}
 record(q);sim.conversations??={};const session=sessions.find(x=>x.id===sim.conversations[a.id])||newSession(a);sim.conversations[a.id]=session.id;busy=true;render()
 try{const t=await turn(session,q,version(a),'testimony',1906,ctx);record(t.reply||t.error,a.id);save('sessions')}finally{busy=false;render()}
 },'primary',busy?'disabled':'')}`:''}
 ${pre(s.flags)}</div><div><h2>Timeline</h2>${sim.timeline.map(e=>`<div class="section"><small class="gold">+${e.time} min</small><p>${esc(e.text)}</p>${e.effects.map(f=>`<span class="tag">${esc(f.id+' · '+f.status)}</span>`).join('')}</div>`).join('')||'<p class="muted">Esegui un’azione per vedere le conseguenze.</p>'}</div></div>`
}
function directorScene(){
 const {s,world}=sim
 const d=sim.director??={log:[]}
 const execute=async action=>{
 if(busy)return
 const q=$('#coreQ').value.trim()
 if(!action&&!q)return
 busy=true;render()
 try{
 if(action){
 const body={sid:d.sid,seed:state.profiles.seed,stage:s.stage,action}
 if(!d.sid)body.files={Objects:world,Characters:{characters:p.characters,facts:p.facts,setting:p.setting}}
 const res=await fetch('/turn',{method:'POST',body:JSON.stringify({provider:'core',body})})
 const result=Object.assign({},...(await res.text()).trim().split('\n').map(line=>JSON.parse(line)))
 if(result.sid)d.sid=result.sid
 if(result.error)throw Error(result.error)
 d.log.push(result.action)
 }else{
 const a=c,session=newSession(a),v=version(a)
 session.sid=d.sid;session.coreVersion=v
 const t=await turn(session,q,v,'testimony',state.profiles.seed,{stage:s.stage,world},'core')
 d.sid=t.sid||d.sid;save('sessions')
 d.log.push({domanda:q,risposta:t.error||t.reply,stato:t.director?.state_diff})
 }
 }finally{busy=false;save('simulation');render()}
 }
 let choices=new Map(world.actions.map(({verb,object,item})=>[verb+' · '+object+(item?' · '+item:''),{verb,object,item}]))
 return title('Simulatore · Director','Sessione esterna dedicata. Testimoni e azioni provengono dall’host. Le posizioni usano Stage. I flag locali non vengono trasferiti.')+
 '<div class="row">'+actorSelect()+button('Nuova scena',()=>{resetSim();delete sim.director;render()})+'</div><hr><div class="row">'+
 [...choices].map(([label,a])=>button(esc(label),()=>execute(a))).join('')+
 '</div><hr><textarea id="coreQ" placeholder="Domanda"></textarea>'+button(busy?'In corso…':'Interroga',()=>execute(null),'primary')+pre(d.log)
}
