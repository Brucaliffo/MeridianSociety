#!/bin/bash
# usage: run_lab_script.sh <script name without .json> [extra args]  -- runs a Performance Lab script in the editor build
# Refuses to run if the last module build failed (a stale binary would run without the lab's own save slot).
cd "$(dirname "$0")/../.."
grep -q "Result: Succeeded" Saved/Build.log || { echo "last build failed"; exit 1; }
NAME=$1; shift
rm -rf "Saved/PerfLab/$(python -c "import json;print(json.load(open('Scripts/VIII0D/lab_scripts/$NAME.json'))['tag'])")"
MSYS_NO_PATHCONV=1 bash Scripts/VIII0C/runners/run.sh "lab_$NAME" "-MeridianPerfScript=$(pwd -W)/Scripts/VIII0D/lab_scripts/$NAME.json" "$@"
