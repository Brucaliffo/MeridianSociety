'use strict'
const $=q=>document.querySelector(q), $$=q=>[...document.querySelectorAll(q)]
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const json=x=>JSON.stringify(x,null,2),copy=structuredClone,uid=()=>crypto.randomUUID(),date=()=>new Date().toLocaleString('it-IT')
const pages=['Dashboard','Personaggi','Ambienti','Scene','Conoscenze','Playground','Simulatore','Test Lab','Monitor','Impostazioni']
const paths=['M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z','M16 21v-2a7 5 0 0 0-14 0v2M13 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0M17 4q6 4 0 7m1 4q4 1 4 6','M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10','M3 5h18v15H3zM3 10h18M7 5l3 5m4-5 3 5','M3 4q5-2 9 1 4-3 9-1v15q-5-2-9 1-4-3-9-1zM12 5v15','M3 4h18v13H9l-6 4zM7 9h10M7 13h6','M6 3l15 9-15 9z','M8 3h8m-6 0v7L3 21h18l-7-11V3M7 15h10','M2 12h5l3-9 4 18 3-9h5','M3 6h6m4 0h8M3 18h10m4 0h4M9 3v6h4V3zM13 15v6h4v-6z']
const icon=i=>`<svg viewBox="0 0 24 24"><path d="${paths[i]}"/></svg>`
const providerNames={llama:'llama.cpp · Anteprima',mock:'Mock · Simulazione',core:'MeridianCore · Director'}
let state,p,sessions,runs,sim,c,view=1,tab=0,sessionId,mode='testimony',busy=false,serial=0
const handlers=new Map(),pending={},saving={},dirty=new Set()
function bind(fn){handlers.set(++serial,fn);return serial}
function button(label,fn,cls='',attrs=''){return `<button class="${cls}" data-click="${bind(fn)}" ${attrs}>${label}</button>`}
function select(items,value,fn,title='Seleziona'){return `<select aria-label="${esc(title)}" data-change="${bind(el=>fn(el.value))}">${items.map(i=>{let [k,n]=Array.isArray(i)?i:[i,i];return `<option value="${esc(k)}" ${k==value?'selected':''}>${esc(n)}</option>`}).join('')}</select>`}
function note(msg,bad=false){
 const el=$('dialog[open] .notice')||$('#toast');el.className=bad?'bad':'';el.textContent=msg
 clearTimeout(el.timer);el.timer=setTimeout(()=>{el.textContent='';el.className=''},6000)
}
function error(e){note(e.message||e,true)}
for(let event of ['click','change','input','keydown'])document.addEventListener(event,async e=>{
 const el=e.target.closest('[data-'+event+']')
 if(el)try{await handlers.get(+el.dataset[event])?.(el,e)}catch(err){error(err)}
})
function modal(title,body){
 $('dialog').innerHTML=`<div class="row"><h2>${esc(title)}</h2>${button('Chiudi',closeModal,'push')}</div><div class="notice"></div><hr>${body}`
 $('dialog').showModal()
}
function closeModal(){$('dialog').close();$('dialog').innerHTML=''}
function download(name,obj){
 let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([json(obj)],{type:'application/json'}));a.download=name+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
function upload(accept,fn){
 let input=document.createElement('input');input.type='file';input.accept=accept
 input.onchange=async()=>{try{let file=input.files[0];if(file)await fn(file)}catch(e){error(e)}};input.click()
}
async function post(path,data){
 const res=await fetch('/'+path,{method:'POST',body:JSON.stringify(data)})
 if(!res.ok)throw Error('Servizio locale · HTTP '+res.status)
 const result=await res.json();if(result.error)throw Error(result.error);return result
}
function status(){if($('#saved'))$('#saved').textContent=dirty.size?'Modifiche da salvare':'Salvato in locale'}
function save(kind='project'){
 dirty.add(kind);status();clearTimeout(pending[kind]);pending[kind]=setTimeout(()=>flush(kind).catch(error),300)
}
async function flush(kind='project'){
 clearTimeout(pending[kind])
 if(saving[kind])await saving[kind]
 if(!dirty.has(kind))return
 const rec=state.records[kind],value=JSON.stringify(rec.value)
 saving[kind]=post('save',{kind,rev:rec.rev,value:rec.value}).then(res=>{
 rec.rev=res.rev;if(value===JSON.stringify(rec.value))dirty.delete(kind);status()
 }).finally(()=>{delete saving[kind]})
 await saving[kind]
 if(dirty.has(kind))await flush(kind)
}
window.onbeforeunload=e=>{if(dirty.size||busy){e.preventDefault();e.returnValue=true}}
function field(obj,k,title,type='text',opts={}){
 let val=obj[k]??opts.initial??'',rows=opts.rows||3
 let update=el=>{
 let v=el.value
 if(type==='list')v=v.split('\n').map(s=>s.trim()).filter(Boolean)
 if(type==='number'||type==='range'){if(!el.validity.valid){el.reportValidity();return}v=el.value===''?null:+v}
 if(type==='range')el.previousElementSibling.querySelector('output').textContent=v
 if(type==='json'){
 try{v=JSON.parse(v);if(['reveal','routine','facts','actions','verbs'].includes(k)&&(!Array.isArray(v)||v.some(x=>!x||typeof x!=='object'||Array.isArray(x))))throw Error('Elenco di oggetti richiesto');if(obj[k]!=null&&(Array.isArray(obj[k])!==Array.isArray(v)||typeof obj[k]!==typeof v||v===null))throw Error('Tipo incompatibile');el.setCustomValidity('')}
 catch(e){el.setCustomValidity(e.message);el.reportValidity();return}
 }
 obj[k]=v;opts.after?.(v);if(!opts.temp)save()
 }
 let attr=`data-${type==='json'?'change':'input'}="${bind(update)}"`
 let control=['area','list','json'].includes(type)?`<textarea ${attr} rows="${rows}" class="${type==='json'?'code':''}">${esc(type==='json'?json(val):type==='list'&&Array.isArray(val)?val.join('\n'):val)}</textarea>`:
 `<input ${attr} type="${type}" value="${esc(val)}" ${opts.attrs||''}>`
 return `<label class="${opts.wide?'wide':''}"><span>${esc(title)} ${opts.exp?'<small class="gold">Studio</small>':''}${type==='range'?'<output class="gold"> '+esc(val||0)+'</output>':''}${type==='list'?'<small> · una voce per riga</small>':''}</span>${control}${opts.help?'<span class="muted">'+esc(opts.help)+'</span>':''}</label>`
}
const pre=v=>'<pre>'+esc(typeof v==='string'?v:json(v)??'Non disponibile')+'</pre>'
const details=(name,body,open=false)=>`<details ${open?'open':''}><summary>${esc(name)}</summary>${body}</details>`
const title=(name,desc='')=>`<h1>${esc(name)}</h1><p class="muted">${esc(desc)}</p><hr>`
const table=(cols,rows)=>`<div class="scroll"><table><thead><tr>${cols.map(x=>'<th>'+esc(x)+'</th>').join('')}</tr></thead><tbody>${rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`
const active=()=>p.characters.filter(x=>!p.archived.includes(x.id))
const actorSelect=()=>select(p.characters.map(a=>[a.id,a.name]),c.id,id=>choose(p.characters.find(a=>a.id===id)),'Personaggio')
const extra=(a=c)=>p.extra[a.id]??={}
const versions=(a=c)=>p.versions[a.id]??=[]
function snapshot(a=c){return {actor:copy(a),meta:copy(extra(a)),facts:copy(p.facts),setting:p.setting,limit:p.limit}}
function version(a=c){
 let arr=versions(a),v=snapshot(a)
 if(!arr.length||json(arr.at(-1).data)!==json(v)){arr.push({date:date(),data:v});save()}
 return arr.length
}
function choose(a){batch.version=0;c=a;sessionId=undefined;render()}
function avatar(a,big=false){
 const src=extra(a).portrait,cls='avatar '+(big?'big':'')
 return /^data:image\/(jpeg|png|webp);base64,/.test(src)?`<img class="${cls}" src="${esc(src)}" alt="">`:`<span class="${cls}">${esc(a.name.split(' ').map(x=>x[0]).slice(0,2).join(''))}</span>`
}
function checkId(id){
 if(!/^[a-zA-Z0-9_-]+$/.test(id)||id in Object.prototype)throw Error('ID non valido')
}
function checkActor(a,facts=p.facts){
 checkId(a.id)
 if(!a.name?.trim()||!Array.isArray(a.knows)||!Array.isArray(a.secrets)||a.knows.some(k=>!facts.some(f=>f.id===k))||a.secrets.some(k=>!a.knows.includes(k)))throw Error('Nome, fatti o segreti non validi')
 for(let [k,v] of Object.entries(state.original.characters[0]))if(k in a&&(a[k]===null||typeof a[k]!==typeof v||Array.isArray(v)!==Array.isArray(a[k])))throw Error('Tipo non valido · '+k)
}
function jsonEditor(name,value,apply){
 modal(name,`<textarea id="raw" class="code" rows="22">${esc(json(value))}</textarea><hr>${button('Valida e applica',()=>{apply(JSON.parse($('#raw').value));save();closeModal();render();note('JSON applicato')},'primary')}`)
}
