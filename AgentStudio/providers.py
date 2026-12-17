"""Only transport and format validation. The Director owns game policy."""
from abc import ABC, abstractmethod
import json
import re
import time
import urllib.request

URL = 'http://127.0.0.1:18089'
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


local = urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())


class AIProvider(ABC):
    @abstractmethod
    def generate(self, request):
        """Yield incremental text and a final record."""


class MockProvider(AIProvider):
    def generate(self, request):
        msg = '[Simulazione] ' + request['messages'][-1]['content'][:160]
        yield dict(raw=msg, reply=msg, origin='Mock · simulazione')


class LlamaCppProvider(AIProvider):
    def __init__(self, filename):
        self.filename = filename

    def available(self):
        try:
            with local.open(URL+'/v1/models', timeout=1) as r:
                return any(m['id'].replace(chr(92),'/').split('/')[-1] == self.filename
                           for m in json.load(r)['data'])
        except (OSError, KeyError, ValueError):
            return False

    def generate(self, request):
        if not self.available():
            raise ValueError('Qwen3 8B assente sulla porta isolata 18089. Usa Avvia CPU in Impostazioni.')
        body = dict(request, stream=True, stream_options={'include_usage': True})
        req = urllib.request.Request(URL+'/v1/chat/completions', json.dumps(body).encode(),
                                     {'Content-Type': 'application/json'})
        start = time.monotonic()
        elapsed = lambda: round((time.monotonic()-start)*1000)
        raw, usage, timing = '', {}, {}
        first = sentence = stop = None
        with local.open(req, timeout=180) as stream:
            for line in stream:
                if not line.startswith(b'data:'):
                    continue
                payload = line[5:].strip()
                if payload == b'[DONE]':
                    break
                chunk = json.loads(payload)
                if chunk.get('error'):
                    raise ValueError(str(chunk['error']))
                usage = chunk.get('usage') or usage
                timing = chunk.get('timings') or timing
                for item in chunk.get('choices', []):
                    stop = item.get('finish_reason') or stop
                    delta = item.get('delta', {}).get('content')
                    if not delta:
                        continue
                    if first is None:
                        first = elapsed()
                    raw += delta
                    if sentence is None and re.search(r'[.!?](?:\s|"|$)', raw):
                        sentence = elapsed()
                    yield {'delta': delta}
        result = dict(origin='llama.cpp · anteprima', raw=raw, ms=elapsed(), first=first,
                      sentence=sentence, input=usage.get('prompt_tokens'), output=usage.get('completion_tokens'),
                      rate=timing.get('predicted_per_second'), finish=stop)
        try:
            if stop == 'length':
                raise ValueError('Limite token raggiunto. Aumenta il limite e rigenera in un ramo.')
            if not raw.strip():
                raise ValueError('Risposta vuota')
            if 'json_schema' in body:
                out = json.loads(raw)
                claims = out['claims']
                if (not isinstance(out['reply'], str) or not out['reply'].strip()
                    or not isinstance(claims, list) or not all(isinstance(v,str) for v in claims)
                    or len(claims) > body['json_schema']['properties']['claims']['maxItems']):
                    raise ValueError('Formato reply/claims non valido')
                result.update(reply=out['reply'], claims=claims)
            else:
                result['reply'] = raw
        except (KeyError, ValueError, TypeError) as err:
            result['error'] = 'Risposta incompleta o non valida · '+str(err)
        yield result
