# The Meridian Society · UE 5.9 validation

The editor now opens the [detective office](Documentation/Office/index.html), and the game is a playable first-person exploration prototype of it ([Phase VII report and launch instructions](Documentation/Office/VII/Report.md)). Phase VII-B corrected the office's environmental defects (floating decor, loose roof slabs outside, luminous wall seams) without touching lighting or materials ([Phase VII-B report](Documentation/Office/VIIB/Report.md)); the Phase VII map is backed up at `/Game/Meridian/Backup/L_DetectiveOffice_PhaseVII`. The latest review is [Art Review IV](Documentation/Office/IV/index.html) ([report](Documentation/Office/IV/Report.md)); the experimental photorealistic desk study is [Vertical Slice V](Documentation/Office/V/index.html) ([report](Documentation/Office/V/Report.md)), approved as a technical experiment only, not for the production map. The [Phase VI lighting studies](Documentation/Office/VI/index.html) and the [blue-hour refinements](Documentation/Office/VI/B-variants.html) live in `/Game/Meridian/LightStudy`; B4 ([against B1](Documentation/Office/VI/B4-vs-B1.html)) is the approved lighting of the production office ([integration notes](Documentation/Office/VI/Integration.md)); the Phase IV map is backed up at `/Game/Meridian/Backup/L_DetectiveOffice_PhaseIV`. See [production notes](Documentation/Office/Review.md) for private asset dependencies before using a new checkout. The validation room remains available at /Game/Validation/Room.

The root project uses an editor and game target, a Blueprintable native game mode and Enhanced Input defaults. The validation level contains a PlayerStart facing the desk. No gameplay, custom pawn or input bindings were added. ToolchainProbe remains a separate ignored directory. Git ignores generated builds and caches. Keep Content, Config, Source, Scripts and Validation in version control.

## Repeat the experiment

Run each command from this folder on the Windows host. Close this project's editor before rebuilding or starting another session. The launcher assumes the installed Epic Games UE_5.9 location. Build and launch need normal host access. The sandbox could not reach the host loopback server.

```powershell
python Scripts/lab.py build
python Scripts/lab.py launch
# Wait for Meridian room automation ready and the MCP startup line in Saved/Logs/MeridianSociety.log
python Scripts/lab.py discover
python Scripts/lab.py before
# Wait for Validation/before.png to finish writing, then inspect it
python Scripts/lab.py after
# Wait for Validation/after.png, then compare
python Scripts/lab.py stop
```

Lab launch starts on Entry in a dedicated unattended editor. The before and after commands replace Lab_ actors in /Game/Validation/Room, save that map and overwrite their respective PNG. Reserve this level for generated content. Materials are cached by asset name. Use a fresh name when changing a shader. Avoid unsaved edits during automation. Run one request at a time. For a fresh render of the currently loaded lab scene use `python Scripts/lab.py capture` before stopping. Stop unregisters the callback and requests MCP shutdown, leaving the editor open.

The stop request alone left the HTTP listener open in this build. Close the saved lab editor normally after stop to release port 18759. The validation process exited normally and a host port check confirmed the listener was gone.

## Verified local interfaces

Paths below are relative to Engine under UE_5.9. Evidence comes from the installed plugin descriptors, Win64 modules, source comments and runtime logs.

- Plugins/Experimental/ModelContextProtocol contains the native server. ModelContextProtocolSettings.h and ModelContextProtocolModule.cpp document per-user settings, disabled default auto-start, ModelContextProtocol.StartServer [port], RefreshTools, DumpState and StopServer under the same prefix. The default endpoint uses port 8000 and /mcp. This launch used http://127.0.0.1:18759/mcp with no additional origins. Scripts/mcp_probe.py uses standard-library HTTP, JSON-RPC initialization, session headers, tools/list and tools/call. Server unreal-mcp 5.9.0-61469031 negotiated 2025-06-18 and returned call_tool, describe_tools, describe_toolsets and list_toolsets. The latter returned actual editor toolsets. This is a direct client run by Codex. No persistent Codex settings changed.
- Plugins/Experimental/Toolsets/MCPClientToolset is the opposite direction, a disabled-by-default adapter for local/private servers. ToolsetRegistry and the editor's MCP log showed 115 discoverable toolsets at startup. AgentCapability is passive discovery. No external agent or service was provisioned.
- Plugins/Experimental/AIAssistant includes the Unreal Assistant tab and external-agent launch code for codex-acp. That executable was absent from PATH. Plugins/Developer/UnrealCanvas includes the graph editor, render, annotations and bridge DLLs. Its umbrella descriptor groups components and its bridge exposes Movie Render Graph via MCP. Neither UI was exercised.
- Plugins/VirtualProduction/RemoteControl includes WebRemoteControl HTTP and WebSocket modules, WebControl.StartServer and /remote/object/call. This separate server was unnecessary. Plugins/Experimental/PythonScriptPlugin includes Content/Python/remote_execution.py and -ExecutePythonScript support. Neither remote Python nor a third-party plugin was enabled.
- Live control uses -ExecCmds and the project Content/Python/init_unreal.py Slate tick, gated by -MeridianLab. Saved/Room.request accepts only before, after, capture and stop. Scripts/room.py runs inside Unreal's Python on the editor thread, using editor subsystems and MaterialEditingLibrary. This keeps scene commands reproducible without a persistent network listener. The client wrapper queues requests asynchronously. Check LogPython for failures before retrying.
- Source/Developer/FunctionalTesting/Private/AutomationBlueprintFunctionLibrary.cpp shows the active viewport lock, game view and delayed shot. AutomationLibrary.take_high_res_screenshot takes an optional camera. We passed a 24 mm CineCameraActor, waited ten seconds plus a three-second delay, and wrote 1600 × 900 PNGs. MovieRenderPipeline is enabled for later work. No Movie Render Queue job was required.

## Observed results

The Win64 Development Editor build completed 8/8 actions in 29.16 seconds of executor time with MSVC 14.52.37032 and SDK 10.0.26100.0. The nonpreferred compiler and Fab dependency warnings remained. The editor logged MeridianSociety native module started, D3D12, SM6 and ray tracing enabled. The first script run exposed a missing focal length setter. Assigning current_focal_length fixed it. Both shots then ran in the same editor process. The startup map defaults were set after capture and have not been retested on restart.

| Observation in [before](Validation/before.png) | Change and observed result in [after](Validation/after.png) |
|---|---|
| Hot yellow wall and washed-out tabletop | Reduced point intensity from 1300 to 14 and added cool rectangular window fill. The green wall and red cube are easier to distinguish. |
| Bare aperture at left | Mullions, rails and sill give the opening depth. The exterior remains clipped. |
| Flat floor and wall | Board seams, rug border, skirting and panels establish scale and separate table legs from the background. |

The camera stayed fixed. Grain remains around glossy surfaces and the rug is strongly saturated. These are technical test frames. No packaged build or gameplay was tested.
