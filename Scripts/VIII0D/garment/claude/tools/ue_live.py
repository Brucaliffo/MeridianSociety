# Run Python inside the open Unreal Editor (Python Remote Execution must be enabled in Project Settings).
# usage: python ue_live.py <script.py | -c "code"> [timeout s]
import sys, time, os
sys.path.insert(0, r'C:/Program Files/Epic Games/UE_5.9/Engine/Plugins/Experimental/PythonScriptPlugin/Content/Python')
import remote_execution as re_
arg = sys.argv[1]
if arg == '-c': code, rest = sys.argv[2], sys.argv[3:]
else: code, rest = open(arg, encoding='utf-8').read(), sys.argv[2:]
cfg = re_.RemoteExecutionConfig()
rx = re_.RemoteExecution(cfg); rx.start()
t0 = time.time(); nodes = []
while time.time() - t0 < 6 and not nodes:
    time.sleep(0.3); nodes = rx.remote_nodes
if not nodes:
    print('NO_EDITOR: no Unreal Editor answered (is Remote Execution enabled?)'); rx.stop(); sys.exit(2)
node = next((n for n in nodes if 'MeridianSociety' in n.get('project_name', '')), nodes[0])
rx.open_command_connection(node['node_id'])
r = rx.run_command(code, unattended=True, exec_mode=re_.MODE_EXEC_FILE)
for o in r.get('output', []): print(o.get('output', '').rstrip())
print('RESULT', r.get('success'), r.get('result', '')[:2000])
rx.stop()
