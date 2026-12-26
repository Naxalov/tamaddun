#!/bin/sh
# Tall Instagram version, 1080x1920: build the page, then render 58 parts, 13 at a time.
set -e; cd "$(dirname "$0")"; python3 vert.py; rm -rf segv; mkdir segv
seq 0 57 | xargs -P 13 -I{} sh -c 'i={}; node shoot_v.js render $((i*120)) $((i*120+120)) 60 segv/$(printf %02d $i).mp4 || echo "part $i failed"'
for i in $(seq -w 0 57); do echo "file '$i.mp4'"; done > segv/l.txt
ffmpeg -v error -y -f concat -safe 0 -i segv/l.txt -c copy -movflags +faststart outv.mp4
