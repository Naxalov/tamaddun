cd "$(dirname "$0")"; rm -rf seg; mkdir seg
seq 0 57 | xargs -P 13 -I{} sh -c 'i={}; node shoot.js render $((i*120)) $((i*120+120)) 60 seg/$(printf %02d $i).mp4 || echo "part $i failed"'
for i in $(seq -w 0 57); do echo "file '$i.mp4'"; done > seg/l.txt
ffmpeg -v error -y -f concat -safe 0 -i seg/l.txt -c copy -movflags +faststart out.mp4 && ffprobe -v error -show_entries stream=nb_frames,duration,r_frame_rate -of csv=p=0 out.mp4
