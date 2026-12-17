@echo off
rem Phase VIII-0D: Performance Lab without the local language model (performance only, offline fallback lines).
start "" "%~dp0MeridianSociety.exe" -windowed -ResX=1600 -ResY=900 -MeridianPerfLab -MeridianNoLLM %*
