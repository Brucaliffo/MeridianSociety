"""Read-only native UE MCP discovery, using Python's standard library."""
import json
import urllib.request

headers = {'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def rpc(method, params, i=None):
    msg = dict(jsonrpc='2.0', method=method, params=params)
    if i is not None:
        msg['id'] = i
    req = urllib.request.Request('http://127.0.0.1:18759/mcp',json.dumps(msg).encode(),headers)
    with client.open(req,timeout=12) as res:
        if res.headers.get('Mcp-Session-Id'):
            headers['Mcp-Session-Id'] = res.headers['Mcp-Session-Id']
        if i is None:
            return
        data = res.read().decode()
        if data.startswith('event:') or data.startswith('data:'):
            data = next(s[5:] for s in data.splitlines() if s.startswith('data:'))
        reply = json.loads(data)
        if 'error' in reply:
            raise RuntimeError(reply['error'])
        return reply['result']

info = rpc('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='MeridianLab',version='1')),1)
print(info['serverInfo'],info['protocolVersion'])
headers['MCP-Protocol-Version'] = info['protocolVersion']
rpc('notifications/initialized',{})
print([t['name'] for t in rpc('tools/list',{},2)['tools']])
result = rpc('tools/call',dict(name='list_toolsets',arguments={}),3)
print(str(result['content'])[:400])
