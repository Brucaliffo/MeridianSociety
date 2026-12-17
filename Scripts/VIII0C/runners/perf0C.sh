#!/bin/bash
# Phase VIII-0C performance matrix (rendered, off-screen; studio graphics untouched). Results: bench/0C_<tag>.json
R=C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/AISandbox
B=$R/bench0C.sh
$B idle_1080_unc        idle          1920 1080 0  99
$B idle_1440_unc        idle          2560 1440 0  99
$B int_1080_unc         interrogation 1920 1080 0  99
$B int_1080_60          interrogation 1920 1080 60 99
$B int_1080_90          interrogation 1920 1080 90 99
$B int_1440_unc         interrogation 2560 1440 0  99
$B int_1440_60          interrogation 2560 1440 60 99
$B int_1440_90          interrogation 2560 1440 90 99
$B int_1080_60_ngl28    interrogation 1920 1080 60 28
$B int_1080_60_ngl20    interrogation 1920 1080 60 20
$B int_1440_60_ngl28    interrogation 2560 1440 60 28
$B prefetch_on_1080_60  prefetch      1920 1080 60 99 -MeridianPrefetch=1
$B prefetch_off_1080_60 prefetch      1920 1080 60 99 -MeridianPrefetch=0
echo "== done"
