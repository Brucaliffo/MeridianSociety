import unreal
import pathlib
import traceback
import time

def meridian_bridge():
    root = pathlib.Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
    request = root / 'Saved/Room.request'
    jobs = {}
    def tick(dt):
        try:
            if jobs:
                if time.monotonic() >= jobs['at']:
                    action = jobs.pop('action')
                    jobs.clear()
                    action()
                return
            if not request.exists():
                return
            stage = request.read_text(encoding='utf-8-sig').strip()
            request.unlink()
            if stage == 'stop':
                unreal.SystemLibrary.execute_console_command(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(), 'ModelContextProtocol.StopServer')
                unreal.unregister_slate_post_tick_callback(handle)
                return
            if stage not in ('before','after','capture','office','textiles','art3','art4'):
                return
            script = root / ('Scripts/review_office.py' if stage=='office' else 'Scripts/room.py')
            if stage=='textiles': script=root/'Scripts/textiles.py'
            if stage=='art3': script=root/'Scripts/III/run.py'
            if stage=='art4': script=root/'Scripts/IV/run.py'
            exec(compile(script.read_text(), str(script), 'exec'), dict(stage=stage, root=root, jobs=jobs))
        except Exception:
            unreal.log_error(traceback.format_exc())
    handle = unreal.register_slate_post_tick_callback(tick)
    unreal.log('Meridian room automation ready')

if unreal.SystemLibrary.get_command_line().find('-MeridianLab') >= 0:
    meridian_bridge()
