#!/bin/bash
# Phase VIII-0C massive campaign: 10 profiles x 2 characters x SESSIONS sessions x TURNS turns.
# Two game instances run in parallel (one per character), each with its own llama-server and port.
# Resumable: finished sessions are skipped.  usage: campaign0C.sh <out> <sessions> <turns> [profiles...] [-- extra args]
export MSYS_NO_PATHCONV=1
R=C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/AISandbox
OUT=$1; N=$2; T=$3; shift 3
PROFILES=(); EXTRA=()
while [ $# -gt 0 ]; do if [ "$1" = "--" ]; then shift; EXTRA=("$@"); break; fi; PROFILES+=("$1"); shift; done
[ ${#PROFILES[@]} -eq 0 ] && PROFILES=(professional aggressive empathetic manipulative curious confused romantic suspicious adversarial brilliant)
for P in "${PROFILES[@]}"; do
  $R/sim.sh arthur $P $N $T $OUT -MeridianAIPort=8101 -RenderOffScreen "${EXTRA[@]}" &
  sleep 20
  $R/sim.sh eleanor $P $N $T $OUT -MeridianAIPort=8111 -RenderOffScreen "${EXTRA[@]}" &
  wait
  echo "$(date +%H:%M) $P done: $(ls $R/sim/$OUT/*.json 2>/dev/null | wc -l) sessions in total"
done
