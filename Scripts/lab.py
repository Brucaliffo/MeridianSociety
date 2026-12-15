"""Run from the project with python Scripts/lab.py ACTION."""
import argparse
from pathlib import Path
import subprocess
import runpy

root = Path(__file__).resolve().parents[1]
engine = Path('C:/Program Files/Epic Games/UE_5.9/Engine')
project = root / 'MeridianSociety.uproject'
parser = argparse.ArgumentParser()
parser.add_argument('action', choices='build launch discover before after capture stop'.split())
action = parser.parse_args().action
saved = root / 'Saved'
saved.mkdir(exist_ok=True)
if action == 'build':
    subprocess.run([engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe',
                    engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll',
                    'MeridianSocietyEditor','Win64','Development',f'-Project={project}',
                    '-NoEngineChanges','-NoHotReloadFromIDE','-NoUBA','-NoUBAWithLocal',
                    f'-Log={saved / "Build.log"}'], cwd=root, check=True)
elif action == 'launch':
    print(subprocess.Popen([engine/'Binaries/Win64/UnrealEditor.exe',project,
        '/Engine/Maps/Entry','-MeridianLab','-NoSplash','-Unattended','-NoSound','-NoLiveCoding',
        '-ExecCmds=ModelContextProtocol.StartServer 18759,t.IdleWhenNotForeground 0,r.ScreenPercentage 100'],cwd=root).pid)
elif action == 'discover':
    runpy.run_path(str(root/'Scripts/mcp_probe.py'))
else:
    request = saved/'Room.request'
    temp = request.with_suffix('.tmp')
    temp.write_text(action,encoding='ascii')
    temp.rename(request)
    print('Queued',action)
