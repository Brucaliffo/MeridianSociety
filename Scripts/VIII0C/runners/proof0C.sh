#!/bin/bash
# Phase VIII-0C NullRHI proof: the same dialogue suite, same binary, same seed and conversation file, rendered vs -nullrhi.
# A sampler records the UE process working set every 2 s (peak RAM).
export MSYS_NO_PATHCONV=1
R=C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/AISandbox
mkdir -p $R/proof
for MODE in rendered nullrhi; do
  EXTRA=""; [ $MODE = nullrhi ] && EXTRA="-nullrhi"
  ( while true; do tasklist //fo csv //nh //fi "imagename eq UnrealEditor-Cmd.exe" >> $R/proof/ws_$MODE.csv 2>/dev/null; sleep 2; done ) &
  SP=$!
  T0=$(date +%s.%N)
  $R/dialogue.sh A_ordinary 1905 conv_proof_$MODE qwen3-8b $EXTRA -MeridianConvFile=Conversation_viii0b.json
  T1=$(date +%s.%N)
  kill $SP
  echo "$MODE wall_s=$(python -c "print(round($T1-$T0,1))")"
done
