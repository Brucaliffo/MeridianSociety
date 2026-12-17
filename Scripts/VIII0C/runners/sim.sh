#!/bin/bash
# Phase VIII-0C: one simulated-player run (one character, one profile, N sessions).
# usage: sim.sh <char> <profile> <sessions> <turns> <out> [extra args...]
export MSYS_NO_PATHCONV=1
C=$1; P=$2; N=$3; T=$4; OUT=$5; shift 5
R=C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/AISandbox
TAG=sim_${OUT}_${C}_${P}
timeout 5400 $R/run.sh $TAG -MeridianAIInstance=$TAG -MeridianAITest=simulate -MeridianAITag=$TAG -MeridianAISlot=$TAG -MeridianSimChar=$C -MeridianSimProfile=$P \
  -MeridianSimSessions=$N -MeridianSimTurns=$T -MeridianSimOut=$OUT "$@" > /dev/null
echo "$TAG: $(ls $R/sim/$OUT/${C}_${P}_*.json 2>/dev/null | wc -l) session files; $(grep -c 'Error' $R/run_$TAG.txt) error lines"
