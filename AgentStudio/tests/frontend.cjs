const vm=require('node:vm'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const root=path.resolve(__dirname,'..')
const read=file=>fs.readFileSync(file,'utf8').replace(/^\uFEFF/,'')
const load=n=>JSON.parse(read(path.join(root,'../Content/MeridianAI',n+'.json')))
const project=load('Characters')
const ctx=vm.createContext({console,assert,structuredClone,crypto,document:{addEventListener(){}},window:{},
 project,config:load('AIConfig'),schema:load('Conversation').json_schema,objects:load('Objects'),csvData:null})
for(const f of ['base','editor','chat','world','lab'])vm.runInContext(read(path.join(root,'web',f+'.js')),ctx)
const bench=path.join(root,'../Documentation/Office/VIII0/data')
const sample=fs.readdirSync(bench,{recursive:true}).find(f=>f.endsWith('.csv'))
if(sample)ctx.csvData=read(path.join(bench,sample))
vm.runInContext(`
state={original:project,profiles:config.generation,schema}
p={...project,extra:{},versions:{},knowledge:{},provider:'llama',limit:320,archived:[]}
sessions=[];c=p.characters[0];save=()=>{};render=()=>{}
for(let a of p.characters){
 c=a;checkActor(a)
 assert.equal(version(),1)
 for(tab=0;tab<tabs.length;tab++)assert(sheet().length>20)
 assert.equal(version(),1)
 const snap=snapshot(a)
 const req=buildRequest(snap,'Test','testimony',[],1906,{})
 for(const id of a.secrets)assert(!req.authorized.includes(id))
 assert.equal(req.body.seed,1906)
 assert.equal(req.body.temperature,config.generation.profiles.testimony.temperature)
 assert.equal(req.body.max_tokens,320)
 a.bio+=' edit';assert.equal(version(),2);assert.notEqual(versions()[0].data.actor.bio,a.bio)
}
assert(audit({reply:'Da ventidue anni, signore.',claims:['F_death']},[],snapshot(),[]).length)
assert.equal(csv('a,b\\n1,"ciao, mondo"')[0].b,'ciao, mondo')
if(csvData)assert('total_ms' in csv(csvData)[0])
sim={s:{present:['arthur','eleanor'],blind:['eleanor:player'],deaf:['eleanor:player'],flags:[]},timeline:[],minutes:0}
record('Mostra prova')
assert.equal(sim.timeline[0].effects[1].status,'Non percepisce')
assert.equal(sim.timeline[0].effects[0].status,'Vede e sente')
console.log('OK · schede, versioni, prompt, segreti, segnalazioni, CSV, percezione')
`,ctx)
