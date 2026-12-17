@echo off
rem Phase VIII-0D: MetaHuman Performance Lab in the real office (approved B4 lighting), from the editor build.
rem  F6 panel (sliders, presets, expressions, micro-expressions, gestures, gaze, scenarios), PgUp/PgDn cameras, +/- zoom,
rem  F3 AI debugger. Add -MeridianNoLLM to run without the local model, -MeridianObservations for detective observations.
set UE="C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
set PROJ="%~dp0..\..\MeridianSociety.uproject"
start "" %UE% %PROJ% /Game/Meridian/Maps/L_DetectiveOffice -game -windowed -ResX=1600 -ResY=900 -MeridianPerfLab %*
