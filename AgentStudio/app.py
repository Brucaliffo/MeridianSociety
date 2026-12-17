import json
import sqlite3
import subprocess
import threading
import time
import webbrowser
import sys
import socket
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from providers import LlamaCppProvider, MockProvider
from core import MeridianCoreProvider

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
SOURCE = ROOT/'Content/MeridianAI'
OFFICE = ROOT/'Documentation/Office'
HOST = '127.0.0.1:8766'
DB = BASE/'data/studio.sqlite'
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
cfg = read(SOURCE/'AIConfig.json')
model = next(m for m in cfg['models'] if m['id']=='qwen3-8b')
llama = LlamaCppProvider(model['file'])
providers = {'llama':llama,'mock':MockProvider(),'core':MeridianCoreProvider()}
child = None
lock = threading.Lock()


def launch():
    global child
    with lock:
        if llama.available() or (child and child.poll() is None):
            return
        with socket.socket() as sock:
            if not sock.connect_ex(('127.0.0.1',18089)):
                raise ValueError('Porta 18089 occupata')
        with (BASE/'data/cpu.log').open('w') as log:
            child = subprocess.Popen([str(ROOT/'LocalAI/llama/llama-server.exe'),'-m',
                str(ROOT/'LocalAI/models'/model['file']),'--host','127.0.0.1','--port','18089',
                '-c',str(cfg['server']['ctx']),'-np','2','-ngl','0','-t','4','-tb','4',
                '--reasoning','off','--no-webui'],cwd=BASE,stdout=log,stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))


def validate(p):
    if p.get('provider') not in ('mock','core','llama') or not isinstance(p.get('limit'),int) or not 1<=p['limit']<=1024:
        raise ValueError('Provider o limite token non valido')
    for k in ('extra','knowledge','versions'):
        if not isinstance(p[k],dict):
            raise ValueError('Archivio non valido · '+k)
    for group in ('characters','facts','locations','scenes'):
        items = p[group]
        if not isinstance(items,list) or not items:
            raise ValueError('Elenco vuoto · '+group)
        ids = [row['id'] for row in items]
        if any(not isinstance(i,str) or not i.strip() or i in ('__proto__','constructor','prototype') for i in ids) or len(ids)!=len(set(ids)):
            raise ValueError('Identificativi mancanti o duplicati · '+group)
    for a in p['locations']:
        world=a['world']
        for k in ('objects','actions','verbs'):
            if not isinstance(world[k],list) or not all(isinstance(x,dict) for x in world[k]):
                raise ValueError('Ambiente non valido')
        if any(not isinstance(obj.get('verbs'),list) for obj in world['objects']):
            raise ValueError('Verbi oggetto non validi')
    for sc in p['scenes']:
        if not any(a['id']==sc['location'] for a in p['locations']):
            raise ValueError('Ambiente mancante')
        if not all(isinstance(sc[k],list) for k in ('present','blind','deaf','events','flags')):
            raise ValueError('Scena non valida')
    facts = {f['id'] for f in p['facts']}
    for f in p['facts']:
        if not f['text'].strip():
            raise ValueError('Fatto privo di descrizione')
    for c in p['characters']:
        if not isinstance(p['versions'].get(c['id'],[]),list):
            raise ValueError('Versioni non valide')
        if not c['name'].strip() or not isinstance(c['knows'],list) or not isinstance(c['secrets'],list):
            raise ValueError('Scheda personaggio incompleta')
        if set(c['knows'])-facts or set(c['secrets'])-set(c['knows']):
            raise ValueError('Conoscenze o segreti incoerenti · '+c['id'])


def init():
    DB.parent.mkdir(exist_ok=True)
    with sqlite3.connect(DB) as db:
        db.execute('create table if not exists records(kind text primary key, revision integer, data text)')
        if db.execute('select count(*) from records').fetchone()[0]:
            return
        chars = read(SOURCE/'Characters.json')
        objs = read(SOURCE/'Objects.json')
        for name,doc in [('Characters',chars),('Objects',objs)]:
            (DB.parent/(name+'.original.json')).write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf8')
        actors = chars['characters']
        p = dict(chars,locations=[dict(id='studio',name='Studio di Sir Henry',world=objs)],
            scenes=[dict(id='calloway',name='Casa Calloway',location='studio',date='1905-11-16T09:00',
              present=[c['id'] for c in actors],flags=['letter.in_drawer'],positions={},goals={},events=[],blind=[],deaf=[])],
            extra={},knowledge={},versions={},archived=[],provider='llama',limit=320)
        validate(p)
        for k,v in [('project',p),('sessions',[]),('runs',[]),('simulation',{})]:
            db.execute('insert into records values(?,0,?)',(k,json.dumps(v)))


def store(data):
    kind = data['kind']
    if kind=='project':
        validate(data['value'])
    with sqlite3.connect(DB) as db:
        if not db.execute('update records set revision=revision+1,data=? where kind=? and revision=?',
                     (json.dumps(data['value']),kind,data['rev'])).rowcount:
            raise ValueError('Dati cambiati in un’altra finestra. Ricarica prima di modificare.')
    return {'rev':data['rev']+1}


def export(p):
    validate(p)
    folder = BASE/'exports'/str(time.time_ns())
    folder.mkdir(parents=True)
    doc = {k:v for k,v in read(DB.parent/'Characters.original.json').items()}
    doc.update({k:p[k] for k in ('setting','facts','characters')})
    doc['characters'] = [c for c in doc['characters'] if c['id'] not in p['archived']]
    if not doc['characters']:
        raise ValueError('Nessun personaggio attivo')
    for name,value in [('Characters',doc),('Objects',p['locations'][0]['world']),('Studio',p)]:
        (folder/(name+'.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
    return {'path':str(folder)}


class Handler(BaseHTTPRequestHandler):
    def send(self,value,mime='application/json'):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(value if isinstance(value,bytes) else json.dumps(value).encode())

    def do_GET(self):
        if self.headers.get('Host')!=HOST:
            return self.send_error(403)
        if self.path=='/state':
            with sqlite3.connect(DB) as db:
                records = {k:dict(rev=r,value=json.loads(v)) for k,r,v in db.execute('select * from records')}
            return self.send(dict(records=records,original=read(DB.parent/'Characters.original.json'),
                profiles=cfg['generation'],schema=read(SOURCE/'Conversation.json')['json_schema'],
                model=model['label'],online=llama.available(),contract=(OFFICE/'VIII0C/openapi.yaml').exists()))
        if self.path=='/health':
            return self.send(dict(online=llama.available(),contract=(OFFICE/'VIII0C/openapi.yaml').exists()))
        name = 'index.html' if self.path=='/' else self.path[1:]
        path = BASE/'web'/name
        if path.resolve().parent!=(BASE/'web').resolve() or not path.is_file():
            return self.send_error(404)
        self.send(path.read_bytes(),{'.js':'text/javascript','.css':'text/css','.html':'text/html'}[path.suffix])

    def do_POST(self):
        if self.headers.get('Host')!=HOST or self.headers.get('Origin')!='http://'+HOST:
            return self.send_error(403)
        streaming = False
        def emit(obj):
            self.wfile.write((json.dumps(obj)+'\n').encode())
            self.wfile.flush()
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<=64*1024*1024:
                raise ValueError('Richiesta oltre 64 MiB')
            data=json.loads(self.rfile.read(n))
            if self.path=='/save':
                return self.send(store(data))
            if self.path=='/validate':
                validate(data)
                return self.send({'valid':True})
            if self.path=='/export':
                return self.send(export(data))
            if self.path=='/capture':
                import base64, re
                name=data['name']
                if not re.fullmatch('[a-z0-9-]{1,40}',name):
                    raise ValueError('Nome non valido')
                blob=base64.b64decode(data['image'],validate=True)
                if not blob.startswith(bytes.fromhex('ffd8ff')):
                    raise ValueError('JPEG atteso')
                with (BASE/'screenshots'/(name+'.jpg')).open('xb') as f:
                    f.write(blob)
                return self.send({'saved':True})
            if self.path=='/cpu':
                launch()
                return self.send({'started':True})
            if self.path=='/turn':
                provider=providers[data['provider']]
                body=data['body']
                if (data['provider']!='core' and not 1<=body['max_tokens']<=1024) or n>524288:
                    raise ValueError('Limiti della richiesta superati')
                self.send(b'','application/x-ndjson')
                streaming=True
                for item in provider.generate(body):
                    emit(item)
                return
            self.send_error(404)
        except Exception as exc:
            (emit if streaming else self.send)({'error':str(exc)})


if __name__=='__main__':
    init()
    address='http://'+HOST
    try:
        server=ThreadingHTTPServer(('127.0.0.1',8766),Handler)
    except OSError:
        if '--open' in sys.argv:
            webbrowser.open(address)
        raise
    print(address,flush=True)
    if '--open' in sys.argv:
        webbrowser.open(address)
    try:
        server.serve_forever()
    finally:
        if child and child.poll() is None:
            child.terminate()
