#!/bin/bash
# usage: dialogue.sh <test> <seed> [experiment] [model] [extra args...]
export MSYS_NO_PATHCONV=1
T=$1; SEED=$2; EXP=${3:-ship}; M=${4:-qwen3-8b}; shift 4 2>/dev/null
R=C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/AISandbox
TAG=${T}_${M}_${EXP}_${SEED}
GEN=""; [ "$EXP" != "ship" ] && [ "${EXP#conv_}" = "$EXP" ] && GEN="-MeridianGen=$EXP"   # conv_* = ship generation, other conversation file
SLOT="";
case $T in E_memory2) SLOT="-MeridianAISlot=test_dialogue_E_memory1_${M}_${EXP}_${SEED} -MeridianAIKeep";; esac
timeout 900 $R/run.sh dlg_$TAG -MeridianAITest=dialogue -MeridianDialogue=$T -MeridianAITag=$TAG -MeridianSeed=$SEED -MeridianModel=$M $GEN $SLOT "$@" > /dev/null
grep -h "Script .* finished\|\[FAIL\]" $R/run_dlg_$TAG.txt | sed 's/^.*Display: //' | head -8
