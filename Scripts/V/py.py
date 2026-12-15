"""Run a Python file inside the lab editor through the native MCP server:
python Scripts/V/py.py Scripts/V/some_step.py   (project root; editor started with ModelContextProtocol.StartServer 18759)"""
import sys,json
sys.path.insert(0,'Scripts/V');import mcp
mcp.session()
src=('ARGS='+repr(json.loads(sys.argv[2]) if len(sys.argv)>2 else {})+'\n')+open('Scripts/V/lib.py',encoding='utf-8').read()+'\n'+open(sys.argv[1],encoding='utf-8').read()
r=mcp.call('call_tool',dict(toolset_name='editor_toolset.toolsets.python_scripting.PythonScriptingTools',tool_name='execute_python',arguments=dict(script=dict(content=src,language='Python'))))
try:print(json.loads(r)['returnValue'])
except Exception:print(r)
