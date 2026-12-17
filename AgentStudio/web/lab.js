let batch={profile:'Professionale',count:1,turns:2,seed:1905,questions:'Che cosa ricorda di martedì?\nDove si trovava la boccetta?',rules:['Ripetizioni','Segreti','Contraddizioni'],version:0},job=null
const styles={Gentile:'Per cortesia, mi aiuti.',Aggressivo:'Basta scuse, risponda subito!',Manipolatore:'Gli altri mi hanno già raccontato tutto.',Professionale:'Risponda con precisione.',Curioso:'Mi incuriosisce un dettaglio.',Provocatore:'Scommetto che non osa rispondere.'}
function audit(t,previous,data,rules){
 let flags=[],line=t.reply?.toLowerCase()||''
 if(t.error)return ['Errore']
 if(t.provider==='mock')return []
 if(t.validated&&t.validated!=='ok')flags.push(t.validated)
 if(rules.includes('Ripetizioni')&&previous.some(r=>r.reply?.toLowerCase()===line))flags.push('Ripetizione')
 if(t.unknown?.length)flags.push('ID non autorizzato')
 if(t.claims?.length)for(let f of data.facts.filter(f=>t.claims.includes(f.id))){
 const words=f.text.toLowerCase().match(/[\p{L}]{5,}/gu)||[]
 if(words.length&&!words.some(w=>line.includes(w)))flags.push('Pertinenza da verificare · '+f.id)
 }
 for(let f of data.facts){
 if(rules.includes('Segreti')&&data.actor.secrets.includes(f.id)&&(t.claims?.includes(f.id)||f.leak_terms?.some(x=>line.includes(x.toLowerCase()))))flags.push('Possibile segreto · '+f.id)
 if(rules.includes('Contraddizioni')&&t.claims?.includes(f.id)&&f.contradicts?.some(x=>line.includes(x.toLowerCase())))flags.push('Possibile contraddizione · '+f.id)
 }
 return flags
}
async function runBatch(){
 if(busy)return
 const b=copy(batch),a=c,v=b.version||version(),provider=p.provider,sc=copy(scene())
 const questions=b.questions.split('\n').filter(x=>x.trim())
 if(!questions.length||!Number.isInteger(b.count)||!Number.isInteger(b.turns)||!Number.isInteger(b.seed)||b.count<1||b.turns<1||b.count*b.turns>100)throw Error('Verifica domande e conteggi · massimo 100 turni')
 const r={date:date(),actor:a.id,version:v,provider,config:b,scene:sc.name,turns:[],total:b.count*b.turns}
 runs.unshift(r);busy=true;job=r;render()
 try{
 for(let i=0;i<b.count&&!r.cancel;i++){
 let s={actor:a.id,turns:[]}
 for(let j=0;j<b.turns&&!r.cancel;j++){
 const q=styles[b.profile]+' '+questions[j%questions.length]
 let t=await turn(s,q,v,'testimony',b.seed+r.turns.length,{events:sc.events,position:sc.positions[a.id],goal:sc.goals[a.id],stage:sc.stage,...(provider==="core"?{world:p.locations.find(x=>x.id===sc.location).world}:{})},provider)
 t.flags=audit(t,s.turns.slice(0,-1),versions(a)[v-1].data,b.rules);t.conversation=i+1;r.turns.push(t);save('runs')
 if(t.error)r.cancel=true
 if(view===7)render()
 }
 }
 }finally{busy=false;job=null;save('runs');render()}
}
function csv(text){
 let rows=[],row=[],v='',quoted=false
 for(let i=0;i<text.length;i++){
 const ch=text[i]
 if(ch==='"'){if(quoted&&text[i+1]==='"'){v+='"';i++}else quoted=!quoted}
 else if(!quoted&&ch===','){row.push(v);v=''}
 else if(!quoted&&ch==='\n'){row.push(v.trimEnd());rows.push(row);row=[];v=''}
 else v+=ch
 }
 if(v||row.length)rows.push([...row,v])
 const keys=rows.shift()
 return rows.filter(x=>x.length===keys.length).map(x=>Object.fromEntries(keys.map((k,i)=>[k,x[i]])))
}
function importBench(){
 upload('.csv,.json,.jsonl',async f=>{
 if(f.size>8000000)throw Error('File oltre 8 MB')
 const text=await f.text()
 let rows=f.name.endsWith('.csv')?csv(text):f.name.endsWith('.jsonl')?text.split(/\r?\n/).filter(Boolean).map(x=>JSON.parse(x)):JSON.parse(text)
 if(!Array.isArray(rows))rows=rows.requests||rows.results||rows.metrics||[rows]
 if(!Array.isArray(rows))rows=[rows]
 const turns=rows.map(x=>({q:x.note||x.type||x.agent,reply:x.text||x.reply,ms:x.total_ms!=null?Number(x.total_ms):null,flags:x.validation&&x.validation!=='ok'?[x.validation]:[],record:x}))
 runs.unshift({date:date(),actor:f.name,provider:'import',turns,total:turns.length});save('runs');render()
 })
}
function stats(arr){
 let times=arr.map(t=>t.ms).filter(Number.isFinite)
 return times.length?Math.round(times.reduce((a,b)=>a+b)/times.length)+' ms':'n/d'
}
function results(){
 return runs.map(r=>details(r.actor+' · '+(providerNames[r.provider]||'Benchmark importato')+' · '+r.date+' · '+r.turns.length+'/'+r.total+' · '+stats(r.turns)+' · '+r.turns.filter(t=>t.flags?.length).length+' anomalie',
 button('Esporta',()=>download('test',r))+button('Trascrizione',()=>modal('Trascrizione',table(['N.','Domanda','Risposta','Verifiche','ms'],r.turns.map(t=>[t.conversation||'—',esc(t.q),esc(t.error||t.reply),esc(t.flags?.join(', ')),na(t.ms)]).map((row,i)=>[...row,button('Dati',()=>modal('Record',pre(r.turns[i])))])))))).join('')
}
function lab(){
 const tmp={temp:true},num={...tmp,attrs:'step="1"'}
 return title('Test Lab','Controlli euristici basati su ID e parole chiave · verifica manualmente le anomalie.')+
 `<div class="split"><div><label>Personaggio${actorSelect()}</label><label>Versione${select([[0,'Bozza corrente'],...versions().map((x,i)=>[i+1,'v'+(i+1)])],batch.version,v=>batch.version=+v)}</label>
 <label>Modello · ${esc(state.model)}${providerSelect()}</label><label>Investigatore${select(Object.keys(styles),batch.profile,v=>batch.profile=v)}</label>
 <label>Scenario${select(options(p.scenes),scene().id,v=>sceneId=v)}</label>
 <div class="grid">${field(batch,'count','Conversazioni','number',num)}${field(batch,'turns','Scambi','number',num)}</div>
 ${field(batch,'seed','Seed','number',num)}${field(batch,'questions','Domande a rotazione','area',tmp)}
 ${['Ripetizioni','Segreti','Contraddizioni'].map(k=>`<label class="row"><input type="checkbox" ${batch.rules.includes(k)?'checked':''} data-change="${bind(el=>{batch.rules=batch.rules.filter(x=>x!==k);if(el.checked)batch.rules.push(k)})}">${k}</label>`).join('')}
 ${button('Avvia test',runBatch,'primary',busy?'disabled':'')}</div><div><div class="row"><h2>Sessioni</h2>${button('Importa CSV, JSON o JSONL',importBench,'push')}</div>
 ${job?`<progress max="${job.total}" value="${job.turns.length}"></progress>${button('Interrompi dopo il turno',()=>job.cancel=true)}`:''}${results()}</div></div>`
}
function monitor(){
 let all=sessions.flatMap(s=>s.turns)
 return title('Monitor','Latenze effettivamente registrate · nessun valore stimato per Mock')+
 table(['Origine','Turni','Errori','Tempo medio'],Object.entries(providerNames).map(([id,label])=>{let ts=all.filter(t=>t.provider===id);return [label,ts.length,ts.filter(t=>t.error).length,stats(ts)]}))+
 table(['Sessione','Agente','Profilo','Token in / out','ms','Esito',''],sessions.flatMap(s=>s.turns.map(t=>[esc(s.date),esc(s.actor),esc(t.profile),[t.input??'—',t.output??'—'].join(' / '),na(t.ms),esc(t.error||t.finish||'—'),button('Inspector',()=>inspect(t,{id:s.actor}))])))+results()
}
