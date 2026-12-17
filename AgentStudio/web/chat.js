let drafts={},inFlight
function newSession(a=c,turns=[],parent=null){
 const s={id:uid(),actor:a.id,date:date(),turns:copy(turns),parent}
 sessions.unshift(s);save('sessions');return s
}
function current(){
 const s=sessions.find(x=>x.actor===c.id&&(!sessionId||sessionId===x.id))
 if(s)sessionId=s.id
 return s
}
function buildRequest(snapshot,q,profile,turns,seed,scene){
 const {actor:a,facts,setting,limit}=snapshot,g=state.profiles
 const available=facts.filter(f=>a.knows.includes(f.id)&&!a.secrets.includes(f.id)).map(f=>({id:f.id,text:f.text}))
 const persona=Object.fromEntries(['name','role','bio','personality','temperament','education','social_background','style','humour','emotion','interests','habits','memories','ambitions'].map(k=>[k,a[k]]))
 const system=`Sei ${a.name}. ${setting}\nScheda: ${JSON.stringify(persona)}\nFatti disponibili: ${JSON.stringify(available)}\nScena: ${JSON.stringify(scene)}\nRispondi brevemente in italiano in prima persona. Se non sai, dillo. Non inventare dettagli. ${profile==='reaction'?'Reagisci con una sola battuta.':'In claims indica soltanto gli ID dei fatti dichiarati.'}`
 const history=turns.filter(t=>t.reply&&!t.error&&t.provider===p.provider).slice(-3).flatMap(t=>[{role:'user',content:t.q},{role:'assistant',content:t.reply}])
 let body={messages:[{role:'system',content:system},...history,{role:'user',content:q}],...g.profiles[profile],seed,stream:true,cache_prompt:true,chat_template_kwargs:{enable_thinking:false}}
 if(profile!=='reaction'){body.json_schema=state.schema;body.max_tokens=+limit||g.profiles[profile].max_tokens}
 return {body,authorized:available.map(f=>f.id),history}
}
async function turn(s,q,v,profile,seed,scene={},provider=p.provider,onDelta=()=>{}){
 let data=p.versions[s.actor][v-1].data
 let t={q,version:v,profile,provider,date:date(),...(provider==='core'?{body:{stage:scene.stage,turn:{to:s.actor,[profile==='reaction'?'situation':'say']:q},seed,
 ...(s.sid&&s.coreVersion===v?{sid:s.sid}:{files:{Characters:{setting:data.setting,characters:p.characters.map(a=>a.id===s.actor?data.actor:a),facts:data.facts},Objects:scene.world||p.locations[0].world}})}}:buildRequest(data,q,profile,s.turns,seed,scene))}
 s.turns.push(t)
 try{
 const res=await fetch('/turn',{method:'POST',body:JSON.stringify({provider,body:t.body})})
 if(!res.ok)throw Error('HTTP '+res.status)
 const reader=res.body.pipeThrough(new TextDecoderStream()).getReader()
 let rest='',text=''
 while(true){
 let {value,done}=await reader.read();if(done)break
 const lines=(rest+value).split('\n');rest=lines.pop()
 for(let line of lines){
 let item=JSON.parse(line)
 if(item.delta){text+=item.delta;onDelta(text)}else Object.assign(t,item)
 }
 }
 if(rest)Object.assign(t,JSON.parse(rest))
 if(t.sid){s.sid=t.sid;s.coreVersion=v;delete t.body.files}
 if(!t.reply&&!t.error)throw Error('Flusso interrotto')
 if(t.claims)t.unknown=t.claims.filter(id=>!t.authorized.includes(id))
 if(t.provider==='llama'&&!t.error)t.flags=audit(t,s.turns.slice(0,-1),data,['Ripetizioni','Segreti','Contraddizioni'])
 }catch(err){t.error=err.message}
 return t
}
function warningsFor(t,a){
 if(t.flags||t.provider!=='llama'||!t.reply)return t.flags||[]
 const data=p.versions[a.id]?.[t.version-1]?.data
 return data?audit(t,[],data,['Contraddizioni','Segreti']):[]
}
const na=x=>x==null?'Non disponibile':esc(x)
function inspect(t,actor=c){
 let {messages,...params}=t.body||{}
 if(t.provider==='core'){messages=t.trace?[{content:t.trace.system},{content:t.trace.user}]:undefined;params=t.trace?.sampling}
 modal('Inspector AI · v'+t.version,`<div class="row"><span class="tag gold">${esc(providerNames[t.provider])}</span>${esc(t.date)}</div>
 ${table(['Diagnostica','Valore'],Object.entries({'Origine':t.origin,'Profilo':t.profile,'Intent riconosciuto':t.intent,'Token ingresso':t.input,'Token uscita':t.output,'Primo frammento (ms)':t.first,'Prima frase stimata (ms)':t.sentence,'Totale (ms)':t.ms,'Token/s':t.rate?.toFixed(2),'Fine':t.finish,'Fallback':t.fallback,'Validazione Director':t.validated,'Segnali euristici':warningsFor(t,actor).join(' · ')||undefined,'Errore':t.error}).map(([k,v])=>[k,na(v)]))}
 ${details('Risposta originale',pre(t.raw),true)}${details('Risposta visualizzata',pre(t.reply))}${details('Prompt di sistema',pre(messages?.[0]?.content))}
 ${details('Contesto completo',pre(messages))}${details('Memoria inviata',pre(t.history))}${details('Fatti e regole',pre({fatti:t.authorized,claims:t.claims,fuoriElenco:t.unknown,regola:t.provider==='core'?t.trace:'Anteprima · conosciuti meno segreti. Nessuna validazione narrativa.'}))}${details('Parametri',pre(params))}${t.director?details('Turno Director',pre(t.director)):''}`)
}
function historyModal(){
 modal('Cronologia · '+c.name,sessions.filter(s=>s.actor===c.id).map(s=>`<div class="row section"><div class="flex">${esc(s.date)} · ${s.turns.length} turni ${s.parent?'· Ramo':''}<p class="muted">${esc(s.turns[0]?.q?.slice(0,100))}</p></div>${button('Apri',()=>{sessionId=s.id;closeModal();render()})}${button('Esporta',()=>download('dialogo-'+s.id,s))}</div>`).join('')||'Nessuna sessione')
}
async function send(q,branch,profile=mode,scene={}){
 if(!q.trim()||busy)return
 checkActor(c)
 let s=current()
 if(branch!=null)s=newSession(c,s.turns.slice(0,branch),s.id)
 if(!s)s=newSession()
 sessionId=s.id;const v=version(),actor=c.id
 busy=true;inFlight={s,q,text:''};drafts[actor]='';renderChat()
 try{
 const t=await turn(s,q,v,profile,state.profiles.seed+sessions.reduce((n,x)=>n+x.turns.length,0)+1,scene,p.provider,raw=>{
 inFlight.text=raw
 if($('#stream')){$('#stream').textContent=raw;scrollChat()}
 })
 save('sessions');await flush('sessions');return t
 }finally{busy=false;inFlight=null;renderChat()}
}
function scrollChat(){const el=$('.messages');if(el)el.scrollTop=el.scrollHeight}
function renderChat(){if($('.chat')){$('.chat').outerHTML=chat();scrollChat()}}
function chat(){
 const s=current(),last=s?.turns.at(-1),waiting=inFlight?.s===s&&inFlight
 const start=()=>{sessionId=newSession().id;drafts[c.id]='';renderChat()}
 return `<section class="chat"><div class="chatTop"><div class="row"><h3>${icon(5)} Conversazione</h3>${button('Nuova',start,'push flat')}${button('Cronologia',historyModal,'flat')}</div>
 <div class="row">${esc(c.name)} <span class="tag">v${versions().length}</span> <small class="gold">${esc(c.emotion)}</small></div>
 <div class="muted">${p.provider==='mock'?'Mock · simulazione':esc(state.model)} · Fiducia ${esc(last?.director?.state_after?.trust??"n/d")} · ${last?.ms!=null?last.ms+' ms':'Latenza n/d'}</div></div>
 <div class="messages">${!s?.turns.length&&!waiting?`<div class="empty">${avatar(c,true)}<h2>${esc(c.short||c.name)}</h2>${p.provider==='mock'?'Simulazione senza inferenza':p.provider==='core'?'Director esterno · profilo automatico':'Anteprima locale · senza Director'}<br>Le modifiche si applicano al prossimo invio.<br>${p.provider==='core'?'Una nuova versione apre una nuova sessione Director.':'Memoria degli ultimi tre scambi.'}</div>`:''}
 ${(s?.turns||[]).map((t,i)=>!t.error&&!t.reply?'':`<div class="bubble"><p class="question">${esc(t.q)}</p><small class="gold">${esc(c.short)} · v${t.version} · ${esc(providerNames[t.provider])}</small>
 <p class="${t.error?'bad':''}">${esc(t.error||t.reply)}</p>${warningsFor(t,c).length?'<span class="bad">'+esc(warningsFor(t,c).join(' · '))+'</span>':''}<div class="row">${button('Inspector',()=>inspect(t),'flat')}${button('Rigenera in un ramo',()=>send(t.q,i,t.profile),'flat')}<small>${t.ms!=null?t.ms+' ms':''}</small></div></div>`).join('')}
 ${waiting?`<p class="question">${esc(waiting.q)}</p><small>${p.provider==="core"?"Frasi validate":"Flusso grezzo"}</small><p id="stream">${esc(waiting.text||'In elaborazione…')}</p>`:''}</div>
 <div class="compose"><div class="row">${select(p.provider==='core'?[['testimony','Auto · Director'],['reaction','Reazione · ID situazione']]:[['conversation','Conversazione'],['testimony','Testimonianza'],['reaction','Reazione']],mode,v=>{mode=v;renderChat()},'Profilo')}${button('Reset memoria',start,'flat')}${button('Salva',async()=>{if(!s)newSession();await flush('sessions');note('Conversazione salvata')},'flat')}${s?button('Esporta',()=>download('dialogo-'+s.id,s),'flat'):''}</div>
 <textarea rows="3" placeholder="Scrivi a ${esc(c.short||c.name)}…" data-input="${bind(el=>drafts[c.id]=el.value)}" data-keydown="${bind((el,e)=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();return send(el.value)}})}">${esc(drafts[c.id])}</textarea>
 <div class="row"><span class="muted">${esc(providerNames[p.provider])}</span>${button(busy?'In corso…':'Invia ↗',()=>send($('.compose textarea').value),'primary push',busy?'disabled':'')}</div></div></section>`
}
