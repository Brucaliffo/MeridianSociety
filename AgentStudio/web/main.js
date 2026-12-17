function go(i){view=i;render();$('main').scrollTop=0}
function providerSelect(){
 return select(Object.entries(providerNames),p.provider,v=>{if(busy){render();return}p.provider=v;if(v==='core')mode='testimony';save();render()},'Provider AI')
}
function settings(){
 return title('Impostazioni','Dati locali · nessuna scrittura in Content o LocalAI')+
 `<div class="grid"><div><h2>Inferenza</h2><hr><p>${esc(state.model)} · 127.0.0.1:18089</p>
 <p class="muted">Solo CPU · quattro thread a priorità ridotta. La porta 8089 resta riservata al gioco.</p><br>
 ${button('Avvia CPU',async()=>{await post('cpu',{});note('Avvio richiesto. Verifica lo stato fra qualche secondo.')})}
 ${button('Verifica stato',health)}
 <hr>${field(p,'limit','Limite token per risposte JSON','number',{attrs:'min="1" max="1024"'})}
 ${details('Profili caricati da AIConfig',pre(state.profiles.profiles))}
 </div><div><h2>Archivio</h2><hr>
 ${button('Esporta progetto',exportAll,'primary')} ${button('Importa Studio.json',()=>upload('.json',async f=>{
 const v=JSON.parse(await f.text())
 if(!v.characters||!v.facts||!v.locations?.[0]?.world||!v.scenes?.length||!v.versions||!v.extra||!v.knowledge||!v.archived||!['mock','llama','core'].includes(v.provider))throw Error('Archivio Studio non valido')
 await post('validate',v)
 v.characters.forEach(a=>checkActor(a,v.facts))
 modal('Importazione progetto','La bozza corrente sarà esportata prima della sostituzione. Sessioni e test restano nello storico.<hr>'+button('Importa e ricarica',async()=>{
 await exportAll();Object.assign(p,v);state.records.project.value=p;save();await flush();location.reload()
 }))
 }))}
 <p class="muted">Characters.json e Objects.json per il gioco. Studio.json conserva anche estensioni, versioni, ambienti e scene.</p><hr>
 <h3>MeridianCore</h3><p>Contratto VIII-0C · ${state.contract?'presente':'atteso'} · host esterno su 18101</p>
 <p class="muted">Nessun avvio di Unreal. Il collegamento diretto a llama.cpp offre solo un’anteprima.</p></div></div>`
}
async function exportAll(){await flush();const res=await post('export',p);note('Esportato in '+res.path)}
function dashboard(){
 return title('The Meridian Society',p.setting)+
 `<div class="row">${[[1,p.characters.length],[2,p.locations.length],[3,p.scenes.length],[4,p.facts.length],[7,runs.length]].map(([i,n])=>button('<span class="stat">'+n+'</span> '+pages[i],()=>go(i),'flex')).join('')}</div>
 <div class="split section"><div><h2>Personaggi</h2><div class="list">${active().map(a=>button(avatar(a)+esc(a.name),()=>{view=1;choose(a)})).join('')}</div></div><div><h2>Conversazioni recenti</h2>
 ${sessions.slice(0,8).map(s=>button(esc(s.actor+' · '+s.date+' · '+s.turns.length+' turni'),()=>{const a=p.characters.find(x=>x.id===s.actor);if(a){c=a;sessionId=s.id;go(5)}else modal('Storico',pre(s))},'flat')).join('')||'<p class="muted">Nessuna conversazione salvata</p>'}</div></div>`
}
async function health(){
 Object.assign(state,await (await fetch('/health')).json());render()
}
function render(){
 const prev=$('.center'),old=prev?.dataset.key===c.id+'-'+tab?prev.scrollTop:0
 if(!$('dialog').open)handlers.clear()
 const page=[dashboard,editor,locations,scenes,knowledge,chat,simulator,lab,monitor,settings][view]()
 $('#shell').innerHTML=`<aside><div class="brand"><svg viewBox="0 0 42 46"><circle cx="21" cy="23" r="17"/><path d="M21 0v46M0 23h42M9 33V13l12 15 12-15v20M14 4h14M14 42h14"/></svg><div>Meridian<small class="gold">Agent Studio</small></div></div>
 <nav>${pages.map((name,i)=>(['Progetto','','','','','Sviluppo','','','','Sistema'][i]?'<small>'+(['Progetto','','','','','Sviluppo','','','','Sistema'][i])+'</small>':'')+button(icon(i)+name,()=>go(i),view===i?'active':'')).join('')}</nav>
 <div class="bottom"><small>Motore locale</small><p>${esc(state.model)}</p><span class="${state.online?'ok':'muted'}">● ${state.online?'Disponibile':'Disconnesso'}</span></div></aside>
 <header><span class="muted">The Meridian Society　 /</span> ${pages[view]} ${view===5?actorSelect():''}<span class="push"></span>${providerSelect()}${button('Esporta',exportAll)}</header>
 <main>${[1,5].includes(view)?page:'<div class="page">'+page+'</div>'}</main>
 <footer><span class="gold">PHASE IX</span>　 Archivio locale <span id="saved" class="ok"></span><span class="push">${esc(providerNames[p.provider])}　·　127.0.0.1:8766</span></footer>`
 status();scrollChat()
 if($('.center')){$('.center').dataset.key=c.id+'-'+tab;$('.center').scrollTop=old}
 for(let side of ['left','right']){
 let width=localStorage.getItem('column-'+side)
 if(width&&$('.editor'))$('.editor').style.setProperty('--'+side,width+'%')
 }
}
document.addEventListener('pointerdown',e=>{
 const side=e.target.dataset.side;if(!side)return
 const ed=$('.editor'),rect=ed.getBoundingClientRect()
 e.target.setPointerCapture(e.pointerId)
 e.target.onpointermove=ev=>{
 const gap=(side==='left'?ev.clientX-rect.left:rect.right-ev.clientX)/rect.width*100
 const w=Math.min(side==='left'?24:38,Math.max(side==='left'?15:26,gap))
 ed.style.setProperty('--'+side,w+'%');localStorage.setItem('column-'+side,w)
 }
 e.target.onlostpointercapture=()=>e.target.onpointermove=null
})
async function init(){
 state=await (await fetch('/state')).json()
 ;[p,sessions,runs,sim]=['project','sessions','runs','simulation'].map(k=>state.records[k].value)
 c=active()[0]||p.characters[0]
 for(let a of p.characters){
 if(!versions(a).length){
 if(['arthur','eleanor'].includes(a.id))Object.assign(extra(a),a.id==='arthur'?{age:58,birth:'Bermondsey'}:{age:22})
 version(a)
 }
 }
 render()
}
init().catch(e=>{$('#shell').textContent=e.message;error(e)})
