"""Place the sound effects under the film. usage: mix.py <sound folder> <video in> <video out>
Files in the folder: boom drone pencil whoosh tick pop counter fall shutter photo riser marker (any audio type)."""
import os,subprocess,sys
GAIN=float(os.environ.get('GAIN',7))   # whole mix; lower it when the voice is added
BED=float(os.environ.get('BED',0))     # background only, dB
from pathlib import Path
F,V,O=Path(sys.argv[1]),sys.argv[2],sys.argv[3]
T=[0,10.5,20.5,34.5,43.5,51.5,60.5,75.5,90.5]
C=[]  # (sound, start second, gain dB, speed)
def c(n,scene,t,g,sp=1.0): C.append((n,T[scene-1]+t,g,sp))
# 1 drawing, title, photo, dive into the arch
c('pencil',1,.25,-17); c('boom',1,4.65,-9); c('whoosh',1,6.9,-17,.9); c('riser',1,7.9,-17); c('boom',1,10.3,-11)
# 2 almost silent: three ticks in the pause
for t in(6.8,7.8,8.8): c('tick',2,t,-17)
# 3 answer, circles, strike, drop
c('pop',3,.7,-16); c('whoosh',3,2.7,-19,.8)
for t,g in((5.4,-15),(6.0,-15),(7.4,-14),(9.2,-20),(9.7,-20),(10.3,-19),(12.1,-13)): c('marker',3,t,g)
c('whoosh',3,13.0,-18)
# 4 counting up, small hit on 4022
c('counter',4,1.2,-19); c('boom',4,6.2,-17)
# 5 the repeats fall, the rest gather
c('fall',5,2.95,-14); c('pop',5,5.1,-18); c('whoosh',5,7.3,-17)
# 6 one tap per card
c('photo',6,.35,-19)
for st,n in((4.2,5),(6.1,8),(7.2,5)):
    for k in range(n): c('photo',6,st+k*.11+.62,-25,1.25+.05*(k%3))
c('whoosh',6,8.45,-18)
# 7 three periods, then six parts
for t in(1.0,4.8,8.1): c('tick',7,t,-15)
for t in(4.3,7.5): c('whoosh',7,t,-20,.85)
for k in range(6): c('pop',7,10.9+k*.17,-20,1+.04*k)
c('boom',7,11.9,-16)
# 8 cameras, then the slow rise
for k in range(10): c('shutter',8,2.75+k*.27,-20,1+.03*(k%3))
c('riser',8,6.1,-16,.8); c('boom',8,9.1,-13); c('pencil',8,6.5,-24); c('whoosh',8,14.2,-16)
# 9 three photo drops, two circles, quiet end
c('photo',9,1.2,-12); c('whoosh',9,4.6,-20); c('photo',9,5.25,-12); c('marker',9,5.9,-16); c('photo',9,7.7,-12); c('marker',9,8.3,-16)
c('whoosh',9,10.2,-20); c('photo',9,10.9,-19); c('boom',9,12.7,-14)
src=lambda n:next(p for p in sorted(F.iterdir()) if p.stem==n)
D=108; names=sorted({x[0] for x in C}); inp=['-i',V]; g=[]
for i,n in enumerate(names,1):
    inp+=['-i',str(src(n))]; u=[x for x in C if x[0]==n]
    # each sound: same peak level before its own gain; silence at the head removed so it lands on time
    pk=subprocess.run(['ffmpeg','-hide_banner','-i',str(src(n)),'-af','volumedetect','-f','null','-'],capture_output=True,text=True).stderr.split('max_volume: ')[1].split(' dB')[0]
    trim='' if n in('riser','counter','whoosh') else ',silenceremove=start_periods=1:start_threshold=-38dB,asetpts=N/SR/TB'
    g.append(f'[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={-float(pk)}dB{trim},asplit={len(u)}'+''.join(f'[{n}{k}]' for k in range(len(u))))
    for k,(_,t,db,sp) in enumerate(u): g.append(f'[{n}{k}]asetrate={round(48000*sp)},aresample=48000,volume={db}dB,adelay={round(t*1000)}:all=1,asetpts=N/SR/TB[o{n}{k}]')
i=len(names)+1; inp+=['-i',str(src('drone'))]; N=11   # 14 s pieces that overlap by 3.5 s, so the loop has no gap
g.append(f'[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=1:15,asetpts=PTS-STARTPTS,afade=t=in:d=3.5:curve=qsin,afade=t=out:st=10.5:d=3.5:curve=qsin,asplit={N}'+''.join(f'[d{k}]' for k in range(N)))
for k in range(N): g.append(f'[d{k}]adelay={k*10500}:all=1[e{k}]')
g.append(''.join(f'[e{k}]' for k in range(N))+f"amix=inputs={N}:normalize=0:duration=longest,atrim=0:{D},loudnorm=I=-36:TP=-9:LRA=7,aresample=48000,volume={BED}dB,volume='if(between(t,17,20.4),0.35,1)':eval=frame,afade=t=out:st=103:d=5[bed]")
outs=''.join(f'[o{n}{k}]' for n in names for k in range(sum(x[0]==n for x in C)))
g.append(f'{outs}[bed]amix=inputs={len(C)+1}:normalize=0:duration=longest,atrim=0:{D},volume={GAIN}dB,alimiter=limit=0.7:level=0,apad=whole_dur={D}[a]')
subprocess.run(['ffmpeg','-v','error','-y',*inp,'-filter_complex',';'.join(g),'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(D),'-movflags','+faststart',O],check=True)
print(len(C),'sounds placed')
