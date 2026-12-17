@echo off
rem Phase VIII-0D: Performance Lab from the packaged build (copy next to MeridianSociety.exe).
start "" "%~dp0MeridianSociety.exe" -windowed -ResX=1600 -ResY=900 -MeridianPerfLab %*
