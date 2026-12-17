#!/bin/bash
# Phase VIII-0C long-memory runs: 100 exchanges per character in two parts with a save + process restart between them,
# and an encounter break (2 game hours) every 25 exchanges.  usage: longmem0C.sh <char> <seed>
C=$1; SEED=$2
R=C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/AISandbox
$R/sim.sh $C long 1 50 longmem -nullrhi -MeridianSimAnchors=Long_$C -MeridianSimEncounter=25 -MeridianSimSave -MeridianSeed=$SEED
$R/sim.sh $C long 1 50 longmem -nullrhi -MeridianSimAnchors=Long_$C -MeridianSimEncounter=25 -MeridianSimSave -MeridianSeed=$SEED \
  -MeridianAIKeep -MeridianSimContinue -MeridianSimFirstTurn=50
