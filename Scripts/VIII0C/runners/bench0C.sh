#!/bin/bash
# Phase VIII-0C performance runs.  usage: bench0C.sh <tag> <scenario> <resx> <resy> <maxfps|0> <gpu_layers> [extra args]
export MSYS_NO_PATHCONV=1
TAG=$1; SC=$2; RX=$3; RY=$4; FPS=$5; NGL=$6; shift 6
R=C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/AISandbox
FPSARG=""; [ "$FPS" != "0" ] && FPSARG="-MeridianMaxFPS=$FPS"
timeout 900 "/c/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "C:\\Users\\User\\Documents\\ChatGPT\\MeridianSociety\\MeridianSociety.uproject" \
  /Game/Meridian/Maps/L_DetectiveOffice -game -RenderOffScreen -ResX=$RX -ResY=$RY -NoSplash -NoSound -unattended -stdout -FullStdOutLogOutput \
  -MeridianAIBench=$SC -MeridianAITag=0C_$TAG -MeridianModel=qwen3-8b -MeridianGpuLayers=$NGL $FPSARG "$@" > $R/run_bench0C_$TAG.txt 2>&1
python -c "
import json,sys
d=json.load(open(r'$R/bench/0C_$TAG.json',encoding='utf-8'));f=d.get('frames',{});s=d.get('system',{})
print('$TAG', 'fps=%.1f'%f.get('avg_fps',0), 'p95=%.1fms'%f.get('frame_ms_p95',0), 'vp=%sx%s'%(s.get('viewport_x'),s.get('viewport_y')), 'vram=%s'%s.get('gpu_used_mb'), 'llama=%s'%s.get('llama_vram_mb'))
" 2>/dev/null || echo "$TAG: no result"
