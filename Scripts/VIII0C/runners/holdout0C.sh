#!/bin/bash
# Phase VIII-0C holdout: final configuration vs the VIII-0B conversation file, three seeds, never used while tuning.
R=C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/AISandbox
for S in 1905 2024 31337; do
  for T in X_holdout_arthur X_holdout_eleanor; do
    $R/dialogue.sh $T $S ship qwen3-8b -nullrhi
    $R/dialogue.sh $T $S conv_viii0b qwen3-8b -nullrhi -MeridianConvFile=Conversation_viii0b.json
  done
done
