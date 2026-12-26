"""Join the nine voice clips with the video that already has sounds.
python3 voice.py <folder with 1..9.mp3 (or wav)> <video with sounds> <output video>
Each clip starts a little after its scene (LEAD). Sounds get quieter while the voice speaks."""
import glob,json,os,re,subprocess,sys
T=[0,10.5,20.5,34.5,43.5,51.5,60.5,75.5,90.5]; END=108; LEAD=[.6,.6,.6,.6,.2,.6,.3,.6,.6]   # voice starts this long after its scene
TRIM='silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse'
def ff(*a): 
    p=subprocess.run(['ffmpeg','-hide_banner','-y',*a],capture_output=True,text=True)
    if p.returncode: sys.exit(p.stderr[-1500:])
    return p.stderr
def main(d,vid,out):
    clips=[]
    for i in range(1,10):
        f=[x for x in glob.glob(f'{d}/{i}.*') if x.lower().endswith(('.mp3','.wav','.m4a'))]
        if len(f)!=1: sys.exit(f'scene {i}: need exactly one file named {i}.mp3 in {d}, found {len(f)}')
        clips.append(f[0])
    fc=[];late=0
    for i,f in enumerate(clips):
        e=ff('-i',f,'-af',TRIM+',loudnorm=I=-16:TP=-1.5:print_format=json','-f','null','-')
        m=json.loads(e[e.rindex('{'):e.rindex('}')+1]); dur=len(subprocess.run(['ffmpeg','-v','error','-i',f,'-af',TRIM,'-ac','1','-ar','8000','-f','s16le','-'],capture_output=True,check=True).stdout)/16000
        if dur<.5: sys.exit(f'scene {i+1}: {f} is silent or almost silent')
        room=(T+[END])[i+1]-T[i]-LEAD[i]; over=dur-room; late+=over>-.2
        print(f'scene {i+1}: voice {dur:5.1f} s, room {room:5.1f} s'+(f'  <-- too long by {over+.2:.1f} s, scene must grow' if over>-.2 else ''))
        ms=round((T[i]+LEAD[i])*1000); g=-16-float(m['input_i'])
        fc.append(f'[{i+1}:a]aresample=48000,aformat=channel_layouts=stereo,silenceremove=start_periods=1:start_threshold=-45dB,asetpts=N/SR/TB,volume={g:.2f}dB,adelay={ms}:all=1,asetpts=N/SR/TB[v{i}]')
    if late: sys.exit('Not joined: change the scene times first.')
    fc.append(''.join(f'[v{i}]' for i in range(9))+f'amix=9:normalize=0:duration=longest,apad=whole_dur={END},atrim=0:{END},alimiter=limit=0.8:level=0,asplit[v][k]')
    fc.append('[0:a]aresample=48000,aformat=channel_layouts=stereo[s];[s][k]sidechaincompress=threshold=0.03:ratio=2.2:attack=60:release=450:makeup=1[d]')
    fc.append(f'[d][v]amix=2:normalize=0,alimiter=limit=0.84:level=0,atrim=0:{END}[a]')
    ff('-i',vid,*sum([['-i',c] for c in clips],[]),'-filter_complex',';'.join(fc),'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(END),'-movflags','+faststart',out)
    e=ff('-i',out,'-vn','-af','volumedetect,ebur128','-f','null','-'); print('loudness',re.findall(r'I:\s+(-?[\d.]+) LUFS',e)[-1],'LUFS, peak',re.findall(r'max_volume: (\S+)',e)[-1],'dB')
if __name__=='__main__': main(*sys.argv[1:4])
