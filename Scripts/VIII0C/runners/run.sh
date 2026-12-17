#!/bin/bash
# usage: run.sh <logname> <args...>
NAME=$1; shift
"/c/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "C:\\Users\\User\\Documents\\ChatGPT\\MeridianSociety\\MeridianSociety.uproject" /Game/Meridian/Maps/L_DetectiveOffice -game -windowed -ResX=1600 -ResY=900 -NoSplash -NoSound -unattended -stdout -FullStdOutLogOutput "$@" > "C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/AISandbox/run_$NAME.txt" 2>&1
echo "exit $?"
