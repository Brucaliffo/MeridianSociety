#!/bin/sh
# Build and render one study configuration, then wait for the render log: sh Scripts/VI/run.sh A
rm -f Saved/Reel/V/study_$1.log
out=$(python Scripts/VI/py.py Scripts/VI/study.py "{\"cfg\":\"$1\"}"); echo "$out"
case "$out" in *Error*|*Traceback*) exit 1;; esac
until grep -q "batch complete" Saved/Reel/V/study_$1.log 2>/dev/null; do sleep 5; done
tail -2 Saved/Reel/V/study_$1.log
