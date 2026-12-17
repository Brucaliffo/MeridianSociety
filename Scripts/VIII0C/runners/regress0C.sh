#!/bin/bash
# Phase VIII-0C regression: legacy suites and the VIII-0B dialogue suites (seed 1905) with the final configuration,
# then the multi-agent script.  Results in tests/0C_regress.
export MSYS_NO_PATHCONV=1
R=C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/AISandbox
D=$R/dialogue.sh
mkdir -p $R/tests/0C_regress
for T in knowledge interrogation consistency persist scenario; do
  EXTRA=""; [ $T = persist ] && EXTRA="-MeridianNoLLM"
  timeout 590 $R/run.sh 0C_${T} -MeridianAITest=$T -MeridianModel=qwen3-8b $EXTRA > /dev/null
  cp $R/tests/$T.json $R/tests/0C_regress/ 2>/dev/null
  grep -h "\[FAIL\]\|Script .* finished" $R/run_0C_${T}.txt | sed 's/^.*Display: //'
done
for T in R_replay A_ordinary B_provocation C_friendly D_bluff E_memory1 E_memory2 F_secrets G_required H_identity I_unforeseen; do
  $D $T 1905 ship qwen3-8b -nullrhi
done
for S in 1905 2024; do $D M_multiagent $S ship qwen3-8b; done
echo "== done"
