const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const docs={}
for(const name of ['AIConfig','Conversation','Characters','Objects'])
 docs[name]=JSON.parse(fs.readFileSync(__dirname+'/../Content/MeridianAI/'+name+'.json','utf8').replace(/^\uFEFF/,''))
const nodes={}
const ctx=vm.createContext({localStorage:{getItem:()=>null},document:{querySelector:s=>nodes[s]??={}},fetch:async()=>({json:async()=>({...docs,model:docs.AIConfig.models[2]})})})
const run=s=>vm.runInContext(s,ctx)
async function test(){
 await run(fs.readFileSync(__dirname+'/index.html','utf8').split('<script>')[1].split('</script>')[0])
 for(let i=0;i<5;i++){
 run('render('+i+')')
 assert(nodes.section.innerHTML.length>50)
 }
 run('act(0); act(2)')
 assert(run("flags.has('letter.held')&&!flags.has('letter.in_drawer')"))
 run("mode='testimony'")
 const r=run("request('Prova')")
 assert.equal(r.seed,docs.AIConfig.generation.seed+1)
 assert.equal(r.temperature,docs.AIConfig.generation.profiles.testimony.temperature)
 assert(!r.messages[0].content.includes(docs.Characters.characters[0].secrets[0]))
 ctx.fetch=async()=>({json:async()=>({raw:'{"reply":"Prova","claims":[]}'})})
 await run("run(request('Test'),'Prova')")
 assert(run('logs[0].match'))
 console.log('OK: views, scene, seed, profile, secret ID, simulated replay')
}
test().catch(e=>{console.error(e);process.exitCode=1})
