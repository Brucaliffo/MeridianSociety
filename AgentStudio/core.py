"""Client of VIII-0C 0.1.0-preliminary. Never starts or switches the Director."""
import json
import re
import time
import urllib.request
from urllib.error import HTTPError
from providers import AIProvider, local

BASE_URL = 'http://127.0.0.1:18101/v1'


def identifier(value):
    if not re.fullmatch('[a-zA-Z0-9_-]+',value):
        raise ValueError('Identificativo Director non valido')
    return value


class MeridianCoreProvider(AIProvider):
    def call(self,path,data=None):
        body = json.dumps(data,ensure_ascii=False).encode() if data is not None else None
        if body and len(body)>262144:
            raise ValueError('Overlay oltre il limite di 256 KiB')
        req = urllib.request.Request(BASE_URL+path,body,{'Content-Type':'application/json'})
        try:
            with local.open(req,timeout=30) as resp:
                return json.load(resp)
        except HTTPError as exc:
            raise ValueError('Director HTTP '+str(exc.code)+' · '+exc.read(1024).decode(errors='replace')) from exc
        except OSError as exc:
            raise ValueError('Host Director non disponibile su 18101') from exc

    def stream(self,path):
        with local.open(BASE_URL+path+'/stream',timeout=90) as r:
            for line in r:
                if line.startswith(b'data:'):
                    event=json.loads(line[5:])
                    if event['type']=='sentence':
                        yield {'delta':event['text']+' '}
                    if event['type'] in ('done','error','final'):
                        break

    def generate(self,request):
        sid=request.get('sid')
        if not sid:
            ov=self.call('/data/overlays',{'files':request['files']})
            report=self.call('/data/overlays/'+identifier(ov['id'])+'/validate',{})
            if not report['ok']:
                raise ValueError(str(report['errors']))
            session=self.call('/sessions',dict(label='Agent Studio IX',seed=request['seed'],
                model='qwen3-8b',data_overlay=ov['id'],stage=request.get('stage') or {},options={'prefetch':False}))
            sid=identifier(session['id'])
            yield dict(sid=sid,overlay=ov['id'],warnings=report.get('warnings'))
        path='/sessions/'+identifier(sid)
        end=time.monotonic()+120
        while True:
            status=self.call(path)['status']
            if status=='ready':
                break
            if status not in ('starting','busy') or time.monotonic()>end:
                raise ValueError('Sessione Director · '+status)
            time.sleep(.35)
        if 'action' in request:
            action=self.call(path+'/actions',request['action'])
            yield dict(sid=sid,action=action)
            return
        accepted=self.call(path+'/turns',request['turn'])
        path+='/turns/'+identifier(accepted['turn_id'])
        yield {'turnId':accepted['turn_id']}
        if accepted['status']=='streaming':
            try:
                yield from self.stream(path)
            except (OSError,ValueError):
                pass
        while True:
            result=self.call(path)
            if result['status']!='streaming':
                break
            if time.monotonic()>end:
                raise ValueError('Timeout del Director')
            time.sleep(.3)
        try:
            trace=self.call(path+'/prompt')
        except ValueError:
            trace=None
        m={k:v for k,v in (result.get('metric') or {}).items() if v!=-1}
        yield dict(sid=sid,origin=result.get('source'),intent=(result.get('intent') or {}).get('describe'),
            profile=result.get('profile'),validated=result.get('validation'),raw=result.get('raw'),
            reply=result.get('answer'),trace=trace,director=result,authorized=(trace or {}).get('revealable'),
            first=m.get('ttft_ms'),sentence=m.get('first_sentence_ms'),ms=m.get('total_ms'),
            input=m.get('prompt_tokens'),output=m.get('tokens'),rate=m.get('tok_s'),
            error='Turno fallito' if result['status']=='failed' else None)
