"""Build the tall Instagram version (1080x1920) from index.html and film.js -> index_v.html, film_v.js"""
import re
h=open('index.html').read(); f=open('film.js').read()
def H(a,b,n=1):
    global h; assert h.count(a)==n,(a[:70],h.count(a)); h=h.replace(a,b)
def J(a,b,n=1):
    global f; assert f.count(a)==n,(a[:70],f.count(a)); f=f.replace(a,b)
def P(id,css):   # new place for an element
    global h; m=re.search(r'(<\w+ id="?'+id+r'"?[ >][^>]*?style=)("[^"]*"|[^\s>]+)',h); assert m,id
    old=dict(x.split(':',1) for x in m[2].strip('"').split(';') if x); old.update(css); h=h[:m.start(2)]+'"'+';'.join(f'{k}:{v}' for k,v in old.items())+'"'+h[m.end(2):]
px=lambda **k:{a:f'{b}px' for a,b in k.items()}
# --- page
H('body{width:1920px;height:1080px','body{width:1080px;height:1920px')
H('.hd{position:absolute;left:128px;top:112px;width:1664px}','.hd{position:absolute;left:72px;top:250px;width:960px}')
H('h2{font-size:76px;line-height:1.1}','h2{font-size:74px;line-height:1.1}')
H('.foot{position:absolute;left:128px;bottom:56px;width:1340px','.foot{position:absolute;left:72px;top:1512px;width:880px')
H('.pc{width:392px;height:154px','.pc{width:301px;height:130px')
H('.pc img{position:absolute;left:20px;top:21px;width:112px}','.pc img{position:absolute;left:18px;top:21px;width:88px}')
H(".pc b{position:absolute;left:152px;top:20px;font:600 64px/70px",".pc b{position:absolute;left:122px;top:14px;font:600 56px/62px")
H('.pc i{position:absolute;left:154px;top:94px;font:600 32px/40px Inter}','.pc i{position:absolute;left:123px;top:78px;font:600 28px/36px Inter}')
H('.tl{top:809px;width:392px','.tl{top:1370px;width:312px');H('.tl s{position:absolute;left:181px','.tl s{position:absolute;left:141px')
H('.tl p{position:absolute;top:38px;width:392px;text-align:center;font-size:32px','.tl p{position:absolute;top:38px;width:312px;text-align:center;font-size:29px')
H('.cap{width:817px;top:872px;text-align:center;font-weight:600;color:#1B2340}','.cap{background:#24408E;color:#fff;border-radius:14px;padding:4px 26px;font-weight:600;font-size:42px}')
# 1
P('s1',px(width=1080,height=1920));P('bld',px(left=-92,top=800));P('h1',px(left=40,top=290,width=1000))
J("ft('#bld',{scale:1.3,y:-125},{scale:1.36,y:-128,duration:4","ft('#bld',{scale:1.42,y:-90},{scale:1.48,y:-94,duration:4")
J("tl.to('#bld',{scale:1,y:0,duration:1.7","tl.to('#bld',{scale:.78,y:0,duration:1.7")
J("transformOrigin:'1040px 772px'","transformOrigin:'602px 1127px'")
# canvases
for i in('fld','m3'):
    m=re.search(rf'<canvas id="{i}"[^>]*>',h); h=h.replace(m[0],m[0].replace('1920','1080@').replace('1080"','1920"').replace('1080@','1080'))
# 2, 3: two pictures, one over the other
i=h.index('<div id="cA"'); j=h.index('<div id="cd"'); w=h[i:j].replace('left:128px;top:262px','left:0;top:0').replace('left:975px;top:262px','left:0;top:617px').replace('left:967px;top:254px','left:-8px;top:609px')
w=w.replace('class="a cap" style="left:128px"','class="a cap" style="left:22px;top:22px"').replace('class="a cap" style="left:975px"','class="a cap" style="left:22px;top:639px"')
h=h[:i]+'<div id="w2" class="a" style="left:172px;top:384px;width:817px;height:1202px;transform:scale(.9);transform-origin:0 0">'+w+'</div>\n'+h[j:]
P('cd',px(left=72,top=352))
J("{x:15,y:-6,scaleX:1.24,scaleY:1.95}","{x:0,y:-192,scaleX:1.45,scaleY:1.8}");J("{x:-15,y:-6,scaleX:1.24,scaleY:1.95}","{x:0,y:222,scaleX:1.45,scaleY:1.8}")
J("gsap.set('#lA span,#lB span',{opacity:0});","gsap.set('#lA span,#lB span',{opacity:0,display:'none'});")
J("tl.to('#lB span',{opacity:1,duration:.4},at(.8));tl.to('#lA span',{opacity:1,duration:.4},at(1.5));","tl.set('#lB span',{display:'inline'},at(.78));tl.set('#lA span',{display:'inline'},at(1.48));tl.to('#lB span',{opacity:1,duration:.4},at(.8));tl.to('#lA span',{opacity:1,duration:.4},at(1.5));")
J("tl.to('#cA,#xx',{y:1100,rotation:-9","tl.to('#cA,#xx',{x:-1200,rotation:-9")
J("{x:960-975-408.5,y:560-262-292.5,scaleX:77/817,scaleY:77/585","{x:0,y:(960-384)/.9-617-292.5,scaleX:77/817/.9,scaleY:77/585/.9")
# 4, 5: the field, 22 in a row
J("s:2.4,cx:960,cy:560","s:2.4,cx:540,cy:960")
J("cell.push({i,x:2+c*38,y:2+r*38,g:gs.has(i),d:Math.hypot((c-12.5)*1,(r-7)*1.05)+rnd()*2.2","const C=i%22,R=i/22|0;cell.push({i,x:2+c*38,y:2+r*38,X:2+C*38,Y:2+R*38,g:gs.has(i),d:Math.hypot(C-10.5,R-9)+rnd()*2.2")
J("ctx.clearRect(0,0,1920,1080)","ctx.clearRect(0,0,1080,1920)")
J("F.cx+(c.x+16-494)*F.s,y=F.cy+(c.y+16-306)*F.s","F.cx+(c.X+16-418)*F.s,y=F.cy+(c.Y+16-361)*F.s")
J("F.cx+(c.x-494)*F.s,F.cy+(c.y-306)*F.s","F.cx+(c.X-418)*F.s,F.cy+(c.Y-361)*F.s")
J("x+=(960+(c.b-.5)*620-x)*f;y+=(640+(c.v-.5)*330-y)*f","x+=(540+(c.b-.5)*620-x)*f;y+=(980+(c.v-.5)*560-y)*f")
J("s:1,cx:1298,cy:606","s:1.09,cx:540,cy:1106")
P('n4',px(left=72,top=444));P('c4',px(left=72,top=638));P('c5',px(left=72,top=638))
# 6: four rows with their names above
pos={};G=190;y=[550,816,1006,1272]
for r,n in enumerate((5,8,5)):
    for c in range(n):
        R,C=(r if r<1 else r+1,c) if r!=1 else (1+c//5,c%5)
        pos[r,c]=(72+C*G,y[R]);P(f'k{r}_{c}',px(left=72+C*G,top=y[R],width=176,height=176))
for r,t in enumerate((490,756,1212)): P(f'rl{r}',px(left=72,top=t))
J("L=440+c*169+78,Y=384+r*176+78;","[L,Y]=KP[r+'_'+c];");f=f.replace("// 6 — pile to rows","const KP="+str({f'{a}_{b}':[x+88,z+88] for (a,b),(x,z) in pos.items()}).replace("'",'"')+";\n// 6 — pile to rows",1)
J("px=960+(rnd()-.5)*720-L,py=640+(rnd()-.5)*330-Y","px=540+(rnd()-.5)*620-L,py=980+(rnd()-.5)*560-Y")
k=pos[1,0]; FX,FY,FS=220,650,1.125   # frame: 640x486 at this place, shown 1.125 times larger
J("{x:960-518,y:533-638,scale:486/156",f"{{x:{540-k[0]-88},y:{FY+243-k[1]-88},scale:{486*FS/176}")
# 7: cards over and under the picture
P('fr',px(left=FX,top=FY));J("gsap.set('#f0,#f1,#f2',{opacity:1});",f"gsap.set('#f0,#f1,#f2',{{opacity:1}});gsap.set('#fr',{{scale:{FS}}});")
q=lambda x,y:(540+(x-320)*FS,FY+243+(y-243)*FS)
cards=[('pc2',0,0,139,213),('pc0',1,0,213,127),('pc1',2,0,551,206),('pc4',0,1,235,420),('pc5',1,1,313,420),('pc3',2,1,364,284)]
ld=''
for id,c,r,a,b in cards:
    L=72+c*317.5;T=460 if r==0 else 1212;P(id,px(left=L,top=T));X,Y=q(a,b);x0=min(max(X,L+40),L+261);y0=T+130 if r==0 else T
    ld+=f'<path d="M{x0:.0f} {y0}L{X:.0f} {Y:.0f}" stroke="#FFFFFF" stroke-width="7" stroke-linecap="round"/><path d="M{x0:.0f} {y0}L{X:.0f} {Y:.0f}" stroke="#24408E" stroke-width="3.5" stroke-dasharray="3 10" stroke-linecap="round" class="ld"/><circle cx="{X:.0f}" cy="{Y:.0f}" r="11" fill="#24408E" stroke="#FFFFFF" stroke-width="4"/>'
h=re.sub(r'(<svg id="ld"[^>]*?)width="1920" height="1080"([^>]*>).*?</svg>',lambda m:m[1]+'width="1080" height="1920"'+m[2]+ld+'</svg>',h,flags=re.S)
P('tll',px(left=72,top=1383,width=936));P('tl0',px(left=72));P('tl1',px(left=384));P('tl2',px(left=696))
J(".5*392/1664+.002","1/6+.002")
# 8: cameras around the picture
P('bs',px(left=-292,top=700));P('tag',px(left=290,top=1332))
J("tl.to('#fr',{y:128,duration:.8",f"tl.to('#fr',{{y:{960-FY-243-1},scale:1,duration:.8")
cm=[(250,530),(50,600),(16,900),(50,1236),(250,1290),(660,530),(855,600),(884,900),(855,1236),(660,1290)]
for i,(x,y_) in enumerate(cm): P(f'cm{i}',px(left=x,top=y_))
ray=[(345,660,395,735),(185,726,245,775),(196,962,250,962),(185,1234,245,1150),(345,1288,395,1190)]; ray+=[(1080-a,b,1080-c,d) for a,b,c,d in ray]
h=re.sub(r'(<svg id="rays"[^>]*?)style="[^"]*" width="1664" height="520" viewBox="0 0 1664 520"([^>]*>).*?</svg>',lambda m:m[1]+'style="left:0;top:0" width="1080" height="1920"'+m[2]+''.join(f'<path id="ry{i}" pathLength="100" d="M{a} {b}L{c} {d}"/>' for i,(a,b,c,d) in enumerate(ray))+'</svg>',h,flags=re.S)
J("show('#tag',7.6)","tl.to('#cm2,#cm7',{opacity:0,duration:.5},at(6.9));show('#tag',7.6)")
J("g3.clearRect(0,0,1920,1080);if(M.o<=0)return;","g3.setTransform(1,0,0,1,0,0);g3.clearRect(0,0,1080,1920);if(M.o<=0)return;g3.setTransform(1,0,0,1,-420,300);")
# 9
P('blue',px(width=1080,height=1920));P('y0',px(left=44,top=700));P('y1',px(left=92,top=1064));P('y2',px(left=700,top=806))
J("960px 600px","540px 960px");J("l=[960,1000,1470][i],t=[110,512,270][i]","l=[44,92,700][i],t=[700,1064,806][i]")
J("drop(0,960,530,1.9,-3,.9);tl.to('#y0',{scale:1.98","drop(0,540,900,1.72,-3,.9);tl.to('#y0',{scale:1.8");J("y:'-=1150'","y:'-=1700'")
J("drop(1,610,520,1.72,-2.5,4.95)","drop(1,470,590,1.55,-2.5,4.95)");J("drop(2,1470,520,1.68,3,7.4)","drop(2,690,1090,1.42,3,7.4)")
P('h9',px(left=72,top=262));P('p9',px(left=72,top=526))
# 10
P('fin',px(width=1080,height=1920));P('zb',px(left=-34,top=640));P('hz',px(left=72,top=270));P('pz',px(left=72,top=560))
P('lz',{**px(left=72,top=1330),'width':'936px','padding':'0','text-align':'center','font':"600 60px/136px 'Space Grotesk'"})
J("528px 646px","540px 960px",2)
H('<script src="film.js">','<script src="film_v.js">')
i=h.index('Chapda:'); print(h[i-20:i+140])
h=h[:i]+h[i:i+200].replace('Chapda:','Yuqorida:').replace('ngdagi surat','PAST',1).replace('ngda:','PASTDA',1)+h[i+200:]
h=re.sub(r"o[‘ʻ'’]PAST asosida",'pastdagi surat asosida',h);h=re.sub(r"O[‘ʻ'’]PASTDA",'Pastda:',h);i=h.index('Yuqorida:'); print(h[i-20:i+140])
open('index_v.html','w').write(h);open('film_v.js','w').write(f)
