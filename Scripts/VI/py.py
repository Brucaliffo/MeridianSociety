"""Run a Phase VI step in the lab editor: python Scripts/VI/py.py Scripts/VI/step.py '{json args}'
Prepends ARGS, Scripts/V/lib.py (shared helpers) and Scripts/VI/lib.py (Phase VI overrides)."""
import sys,json
sys.path.insert(0,'Scripts/V');import mcp
mcp.session()
src='ARGS='+repr(json.loads(sys.argv[2]) if len(sys.argv)>2 else {})+'\n'
for f in ('Scripts/V/lib.py','Scripts/VI/lib.py',sys.argv[1]):src+=open(f,encoding='utf-8').read()+'\n'
r=mcp.call('call_tool',dict(toolset_name='editor_toolset.toolsets.python_scripting.PythonScriptingTools',tool_name='execute_python',arguments=dict(script=dict(content=src,language='Python'))))
try:print(json.loads(r)['returnValue'])
except Exception:print(r)
