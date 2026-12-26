#!/bin/sh
# Add the sounds of the closing scene (108-116 s) after voice.py.
# usage: finale_sound.sh <sound folder> <silent 116 s video> <108 s video with voice> <output video>
set -e; D=$1
g(){ p=$(ffmpeg -hide_banner -i "$D/$1.mp3" -af volumedetect -f null - 2>&1 | sed -n 's/.*max_volume: \(.*\) dB/\1/p'); awk "BEGIN{print -1*($p)+($2)}"; }
F=aformat=sample_rates=48000:channel_layouts=stereo; T=silenceremove=start_periods=1:start_threshold=-38dB,asetpts=N/SR/TB
ffmpeg -v error -y -i "$2" -i "$D/whoosh.mp3" -i "$D/boom.mp3" -i "$D/pop.mp3" -i "$D/drone.mp3" -i "$3" -filter_complex "[1:a]$F,volume=$(g whoosh -12)dB,adelay=107900:all=1[a];[2:a]$F,volume=$(g boom -7)dB,$T,adelay=108700:all=1[b];[3:a]$F,volume=$(g pop -12)dB,$T,adelay=110350:all=1[c];[4:a]$F,atrim=1:11,asetpts=PTS-STARTPTS,loudnorm=I=-29:TP=-9:LRA=7,aresample=48000,atrim=0:10,afade=t=in:d=2,afade=t=out:st=7:d=2.9,adelay=106100:all=1[d];[5:a]$F,apad=whole_dur=116[v];[v][a][b][c][d]amix=5:normalize=0:duration=first,alimiter=limit=0.84:level=0,atrim=0:116[o]" -map 0:v -map '[o]' -c:v copy -c:a aac -b:a 192k -movflags +faststart "$4"
