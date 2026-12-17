let search='',filter='Attivi'
const tabs=['Identità','Psicologia','Conversazione','Vita personale','Conoscenze','Segreti','Relazioni','Comportamento','Dati tecnici']
function newActor(duplicate=false){
 let a=duplicate?copy(c):{id:'',name:'',short:'',role:'',bio:'',personality:'',style:'',emotion:'',knows:[],secrets:[],reveal:[],relations:{},routine:[],goals:[],beliefs:[]}
 a.id=(duplicate?c.id:'agente')+'_'+uid().slice(0,6);if(duplicate)a.name+=' · copia'
 modal(duplicate?'Duplica personaggio':'Nuovo personaggio',field(a,'name','Nome completo','text',{temp:true})+field(a,'id','Identificativo','text',{temp:true})+button('Crea scheda',()=>{
 checkActor(a);if(p.characters.some(x=>x.id===a.id))throw Error('ID già in uso')
 if(duplicate)p.extra[a.id]=copy(extra())
 else a.short=a.name.split(' ')[0]
 p.characters.push(a);version(a);closeModal();tab=0;search='';filter='Attivi';choose(a)
 },'primary'))
}
function importActors(doc){
 let arr=doc.characters??[doc],facts=copy(p.facts)
 if(!arr.length)throw Error('Nessuna scheda')
 for(let f of doc.facts||[]){checkId(f.id);if(!f.text?.trim())throw Error('Descrizione assente');if(!facts.some(x=>x.id===f.id))facts.push(f)}
 const ids=new Set(p.characters.map(a=>a.id))
 for(let a of arr){checkActor(a,facts);if(ids.has(a.id))a.id+='_'+uid().slice(0,6);ids.add(a.id)}
 p.facts=facts;p.characters.push(...arr);arr.forEach(a=>version(a));save();filter='Attivi';search='';choose(arr[0]);note('Importati '+arr.length+' personaggi. ID già presenti duplicati.')
}
function rosterCount(){return filter==='Attivi'?active().length:filter==='Archiviati'?p.archived.length:p.characters.length}
function roster(){
 return p.characters.filter(a=>(filter==='Tutti'||p.archived.includes(a.id)===(filter==='Archiviati'))&&[a.name,a.role,a.id].join(' ').toLowerCase().includes(search.toLowerCase()))
 .map(a=>button(avatar(a)+`<span>${esc(a.name)}<small>${esc(a.role?.split(' di ')[0]||a.id)}</small></span>`,()=>choose(a),a===c?'active':'')).join('')||'<p class="muted">Nessun risultato</p>'
}
function portrait(){
 upload('image/png,image/jpeg,image/webp',async file=>{
 if(file.size>1500000||!/^image\/(png|jpeg|webp)$/.test(file.type))throw Error('PNG, JPEG o WebP fino a 1,5 MB')
 let reader=new FileReader();reader.onload=()=>{extra().portrait=reader.result;save();render()};reader.readAsDataURL(file)
 })
}
function identity(){
 const parts=c.name.split(' '),n={first:parts.shift(),last:parts.join(' ')}
 const update=()=>{let name=(n.first+' '+n.last).trim();if(name){c.name=name;$('#name').textContent=name;$('#roster').innerHTML=roster()}}
 const m=extra()
 return `<div class="grid">${field(n,'first','Nome','text',{after:update})}${field(n,'last','Cognome','text',{after:update})}
 ${field(c,'short','Nome breve')}${field(c,'role','Professione')}
 ${field(m,'age','Età','number',{exp:true,attrs:'min="0" max="130"'})}${field(m,'birth','Luogo di nascita','text',{exp:true})}
 ${field(c,'social_background','Classe sociale','area')}${field(c,'education','Istruzione','area')}
 ${field(c,'bio','Biografia','area',{rows:7,wide:true})}${field(c,'emotion','Stato emotivo')}<div>${button('Carica ritratto',portrait,'flat')}${m.portrait?button('Rimuovi',()=>{delete m.portrait;save();render()},'flat'):''}</div></div>`
}
const traits={intelligence:['Intelligenza','Intuitivo → analitico'],patience:['Pazienza','Impaziente → paziente'],aggression:['Aggressività','Pacato → ostile'],loyalty:['Lealtà','Opportunista → fedele'],empathy:['Empatia','Distaccato → partecipe'],sarcasm:['Sarcasmo','Letterale → pungente'],honesty:['Onestà','Reticente → sincero'],courage:['Coraggio','Timoroso → audace'],lying:['Capacità di mentire','Si tradisce → convincente'],curiosity:['Curiosità','Indifferente → inquisitivo']}
function sliders(obj,map,after){
 return Object.entries(map).map(([k,[name,help]])=>{return field(obj,k,name,'range',{exp:true,help,initial:50,after})}).join('')
}
function sheet(){
 const m=extra()
 const fields=(pairs)=>'<div class="grid">'+pairs.map(([k,label,type='area',exp=false])=>field(exp?m:c,k,label,type,{exp})).join('')+'</div>'
 switch(tab){
 case 0:return identity()
 case 1:return fields([['personality','Personalità'],['temperament','Temperamento']])+'<p class="muted">Scala Studio 0–100 · valore iniziale 50, senza effetto su Unreal</p><hr><div class="grid">'+sliders(m,traits)+'</div>'
 case 2:return fields([['register','Registro linguistico','text',true],['style','Stile'],['humour','Umorismo'],['expressions','Espressioni caratteristiche','list',true],['insult','Reazione agli insulti','area',true],['praise','Reazione ai complimenti','area',true],['preferred','Argomenti preferiti','list',true],['sensitive','Argomenti sensibili','list',true],['dislikes','Antipatie'],['concerns','Preoccupazioni','list']].map(x=>x[0]==='dislikes'?[...x,'list']:x))
 case 3:return fields(['interests','habits','memories','opinions','fears','ambitions','regrets'].map((k,i)=>[k,['Interessi','Abitudini','Ricordi','Opinioni','Paure','Ambizioni','Rimpianti'][i],'list',i===6]))
 case 4:return fields([['beliefs','Convinzioni','list'],['errors','Informazioni errate','list',true],['testimony','Testimonianze','list',true]])+matrix([c])+c.knows.map(id=>field(m,'source_'+id,'Origine · '+id,'text',{exp:true})).join('')
 case 5:return `<p class="muted">Assegna i segreti in Conoscenze. Le modalità manuali sono appunti Studio. Il Director decide cosa rivelare.</p>${c.secrets.map(id=>{
 const s=m.secretRules?.[id]||{}
 const commit=()=>{(m.secretRules??={})[id]=s}
 return details(id,`<p>${esc(p.facts.find(f=>f.id===id)?.text)}</p><hr>${select(['FORBIDDEN','OPTIONAL','REQUIRED'],s.mode||'FORBIDDEN',v=>{s.mode=v;commit();save()},'Modalità')}${field(s,'reason','Motivazione','area',{exp:true,after:commit})}${field(s,'informed','Persone informate','list',{exp:true,after:commit})}${field(s,'effects','Conseguenze','area',{exp:true,after:commit})}${pre(c.reveal?.filter(r=>r.fact===id))}`)
 }).join('')}${field(c,'reveal','Condizioni di rivelazione · JSON','json',{rows:8})}`
 case 6:return field(c,'relations','Relazioni narrative · JSON','json',{rows:7})+p.characters.filter(a=>a!==c).map(a=>{
 const r=m.links?.[a.id]||{}
 const commit=()=>{(m.links??={})[a.id]=r}
 return details(a.name,field(r,'type','Tipo di relazione','text',{exp:true,after:commit})+'<div class="grid">'+sliders(r,{trust:['Fiducia'],affection:['Affetto'],fear:['Paura'],resentment:['Risentimento']},commit)+'</div>'+field(r,'notes','Note','area',{exp:true,after:commit}))
 }).join('')
 case 7:return fields([['goals','Obiettivi','list'],['case_goals','Obiettivi investigativi','list'],['case_concerns','Preoccupazioni sul caso','list'],['priorities','Priorità','list',true],['reactions','Reazioni agli eventi','area',true],['conditions','Condizioni di intervento','area',true]])+field(c,'routine','Routine · JSON','json',{rows:9})
 case 8:return `<div class="row">${button('Modifica JSON',()=>jsonEditor('Scheda Unreal',c,v=>{checkActor(v);if(v.id!==c.id)throw Error('ID immutabile');version();p.characters[p.characters.indexOf(c)]=v;c=v;version()}))}
 ${button('Valida',()=>{checkActor(c);note('Scheda e riferimenti validi')})}${button('Esporta JSON',()=>download(c.id,c))}${button('Confronto A/B',compare)}</div>
 ${details('JSON completo · Unreal',pre(c),true)}${details('Proprietà originali',pre(state.original.characters.find(a=>a.id===c.id)))}${details('Estensioni Studio',pre(m))}`
 }
}
function compare(){
 const a=c,arr=versions(),options=arr.map((x,i)=>[i,'v'+(i+1)+' · '+x.date])
 let left=Math.max(0,arr.length-2),right=arr.length-1
 function side(i){
 let data=arr[i].data
 let records=sessions.filter(s=>s.actor===a.id).flatMap(s=>s.turns.filter(t=>t.version===i+1))
 return `<h2>v${i+1}</h2><hr>${button('Ripristina scheda',()=>{checkActor(data.actor);version();p.characters[p.characters.indexOf(c)]=copy(data.actor);p.extra[c.id]=copy(data.meta);c=p.characters.find(x=>x.id===a.id);checkActor(c);version();save();closeModal();render()})}
 ${pre({biografia:data.actor.bio,personalità:data.actor.personality})}${details('Configurazione',pre(data))}${details('Prompt, risposte e metriche',pre(records))}${details('Test',pre(runs.filter(r=>r.actor===a.id&&r.version===i+1)))}`
 }
 function show(){
 const A=arr[left].data,B=arr[right].data
 const diff=Object.keys({...A.actor,...B.actor}).filter(k=>json(A.actor[k])!==json(B.actor[k]))
 modal('Confronto A/B · '+a.name,`<div class="row">${select(options,left,v=>{left=+v;show()},'Versione A')}${select(options,right,v=>{right=+v;show()},'Versione B')}</div><p>Modifiche scheda · ${esc(diff.join(', ')||'Nessuna')}</p>
 <div class="grid"><div>${side(left)}</div><div>${side(right)}</div></div><hr>
 <textarea id="ab" placeholder="Stessa domanda per A e B"></textarea>${button('Confronta risposte · '+providerNames[p.provider],async el=>{
 const q=$('#ab').value.trim();if(!q||busy)return;busy=true;el.disabled=true
 try{for(let [n,i] of [left,right].entries()){
 let s=newSession(a);let t=await turn(s,q,i+1,mode,1906,{},p.provider);$('#out'+n).textContent=t.error||t.reply;save('sessions')
 }}finally{busy=false;el.disabled=false}
 })}<div class="grid"><p id="out0"></p><p id="out1"></p></div>`)
 }
 show()
}
function editor(){
 return `<div class="editor"><section class="panel"><div class="row"><h3>Personaggi</h3><span class="tag">${rosterCount()}</span>${button('+',()=>newActor(),'primary push','title="Nuovo personaggio"')}</div><hr>
 <div class="stack"><input type="search" aria-label="Cerca" placeholder="Cerca personaggio…" value="${esc(search)}" data-input="${bind(el=>{search=el.value;$('#roster').innerHTML=roster()})}">${select(['Attivi','Archiviati','Tutti'],filter,v=>{filter=v;render()},'Filtro')}</div>
 <div id="roster" class="list">${roster()}</div><hr><div class="stack">${button('Importa JSON',()=>upload('.json',async f=>importActors(JSON.parse(await f.text()))))}${button('Duplica',()=>newActor(true))}
 ${button(p.archived.includes(c.id)?'Riattiva':'Archivia',()=>{if(p.archived.includes(c.id))p.archived=p.archived.filter(id=>id!==c.id);else p.archived.push(c.id);save();render()},'flat')}</div></section><div class="grip" data-side="left"></div>
 <section class="center scroll"><div class="row">${avatar(c,true)}<div class="flex"><small class="gold">Scheda agente · ${esc(c.id)}</small><h1 id="name">${esc(c.name)}</h1></div>
 ${button('Versioni · '+versions().length,compare)}${button('Applica',()=>{checkActor(c);let n=version();render();note('Versione v'+n+' attiva per il prossimo turno')},'primary')}</div>
 <nav class="tabs">${tabs.map((x,i)=>button(x,()=>{tab=i;render()},i===tab?'active':'')).join('')}</nav>
 <p class="muted">Campi del gioco · <span class="gold">Studio</span> indica proprietà sperimentali</p><br>${sheet()}</section>
 <div class="grip" data-side="right"></div>${chat()}</div>`
}
