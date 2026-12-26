# Built the first version of index.html, in the old white and blue colours. Do not run it again:
# index.html was later changed by hand to the "Registan daylight" colours (see docs/design/DESIGN.md).
import re,json,html
from pathlib import Path
M=Path(__file__).parent; S=M.parent; P=S/'uz/project/slides'
gone=json.loads((S/'mo_gone.json').read_text()); cams=json.loads((S/'mo_cams.json').read_text())
svg=lambda k:(M/f'a/{k}.svg').read_text()
draw=re.search(r'<svg[^>]*>(.*)</svg>',svg('3321136d'),re.S)[1]
draw=re.sub(r'<(path|rect) ',r'<\1 pathLength="100" ',draw)
fin=(P/'final.html').read_text(); lead=re.search(r'<svg class="mx" width="1920".*?>(.*?)</svg>',fin,re.S)[1]
lead=re.sub(r'(<path [^>]*stroke="#2F5BEA"[^>]*?)/>',r'\1 class="ld"/>',lead)
im=lambda k,x,y,w,h,i='',c='',st='':f'<img {f"id={i} " if i else ""}class="a {c}" src="a/{k}.webp" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{st}">'
words=lambda t:'<br>'.join(' '.join(f'<span class="w">{w}</span>' for w in l.split()) for l in t.split('|'))
def head(i,t,label='',sub=''):
    return f'<div id="{i}" class="hd">'+(f'<p class="label">{label}</p>' if label else '')+f'<h2{" style=margin-top:16px" if label else ""}>{words(t)}</h2>'+(f'<p class="sub">{sub}</p>' if sub else '')+'</div>'
feet=['Surat: Bernard Gagnon, CC0. Chizma shu suratdan ko‘chirilgan','Biri surat. Biri sun’iy intellekt ishi','Chapda: Nano Banana 3, o‘ngdagi surat asosida. O‘ngda: Bgag, CC0',
'Bitta katak — taxminan 10 ta natija. Suratlar namuna. Commons va Openverse, 2026-yil 26-dekabr','Bitta katak — taxminan 10 ta natija. Suratlar namuna. 2199 ta takror olib tashlandi',
'G‘oya: PixPlot, Yale DHLab. Hali saralanmagan. Suratlar: Wikimedia Commons, CC0 va jamoat mulki','Uchala madrasa suratlari, 2026-yil 26-dekabr. Sherdor suratlari: Bogaevskii, jamoat mulki; Bgag, CC0',
'Hali tayyor emas. Usul: Building Rome in a Day, 2009. Suratlar: CC0 va jamoat mulki','Suratlar: otkritka, jamoat mulki; T. T. Hammond va Jaan Künnap, CC BY-SA 4.0. Hisob: 26.12.2026']
# cards of scene 6: domes, portals, other parts
R=[('Gumbazlar',['0088bc1f','19f45ef0','82e8a02b','7f398c57','82b61560']),('Peshtoqlar',['ff282e8a','33950849','eb7da9e2','f45d69cc','c8e973e7','0801632f','986359fe','3e6a9252']),('Boshqa qismlar',['1cdcfe47','9aa81966','f5a47735','ae1bf6c6','2d0f87a5'])]
cards=''.join(im(k,440+c*169,384+r*176,156,156,f'k{r}_{c}','kc') for r,(_,ks) in enumerate(R) for c,k in enumerate(ks))
rl=''.join(f'<p id="rl{r}" class="a rl" style="left:128px;top:{384+r*176+52}px">{n}</p>' for r,(n,_) in enumerate(R))
parts=[(128,290,'392f488a',77,'Bitiklar'),(1400,290,'448e689b',110,'Gumbazlar'),(128,456,'bac045e5',204,'Koshinlar'),(1400,456,'4be0f12c',228,'Peshtoqlar'),(128,622,'f4542b06',157,'Hovlilar'),(1400,622,'0f8f39b1',107,'Interyerlar')]
pc=''.join(f'<div id="pc{i}" class="a pc" style="left:{x}px;top:{y}px"><img src="a/{k}.svg"><b data-n="{n}">0</b><i>{t}</i></div>' for i,(x,y,k,n,t) in enumerate(parts))
tl=''.join(f'<div id="tl{i}" class="a tl" style="left:{x}px"><s></s><p><b data-n="{n}" style="color:{c}">0</b> {t}</p></div>' for i,(x,n,t,c) in enumerate(((128,224,'1900-yilgacha','#0F172A'),(764,60,'1900–1990','#2F5BEA'),(1400,1355,'1991-yildan','#0F172A'))))
ck=['c4bcd1e1','77d1d0b2','e1ec04cd','f8daca45','a3f08815','d8b6c5db','0eb9c82d','04ee2ce1','6bba6c76','3b51923c']
cm=''.join(im(ck[c['n']],128+c['x'],400+c['y'],c['w'],c['h'],f'cm{c["n"]}') for c in cams)
rays='<svg id="rays" class="a" style="left:128px;top:400px" width="1664" height="520" viewBox="0 0 1664 520" fill="none" stroke="#2F5BEA" stroke-width="3.5" stroke-linecap="round">'+''.join(f'<path id="ry{c["n"]}" pathLength="100" d="M{c["cx"]} {c["cy"]}L{c["ex"]} {c["ey"]}"/>' for c in cams)+'</svg>'
def pol(i,x,y,w,h,k,iw,ih,yr,ov): return f'<div id="y{i}" class="a pol" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"><div class="a" style="left:16px;top:16px;width:{iw}px;height:{ih}px;overflow:hidden"><img src="a/{k}.webp" style="width:{iw}px;height:{ih}px"><svg class="a" style="left:0;top:0" width="{iw}" height="{ih}" fill="none">{ov}</svg></div><p>{yr}</p></div>'
el=lambda i,cx,cy,rx,ry,dash='':f'<ellipse class="{i}" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" stroke="#FFFFFF" stroke-width="9" pathLength="100"/><ellipse class="{i}" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" stroke="#2F5BEA" stroke-width="5" pathLength="100"/>'
pols=pol(0,960,110,552,412,'a120bc0f',520,336,'1910','')+pol(1,1000,512,552,412,'2538f4ff',520,336,'1964',el('e1',44,64,66,58))+pol(2,1470,270,332,511,'296d0bb6',300,435,'1979',el('e2',91,96,66,76))
def card(i,x,q,z): return f'<div id="{i}" class="a" style="left:{x}px;top:262px;width:817px;height:585px;border-radius:20px;overflow:hidden;background:#2F5BEA"><div class="in" style="position:absolute;left:0;top:0;width:817px;height:585px;transform-origin:0 0"><img class="q" src="a/{q}.webp" style="position:absolute;width:817px;height:585px"><img class="z" src="a/{z}.webp" style="position:absolute;left:244.7px;top:78.1px;width:226.95px;height:162.6px"></div></div>'
marks='<svg id="mk" class="a" style="left:128px;top:262px" width="817" height="585" fill="none">'+''.join(f'<g id="mk{i}">'+''.join(f'<ellipse pathLength="100" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" transform="rotate({r} {cx} {cy})" stroke="{c}" stroke-width="{w}"/>' for c,w in(('#FFFFFF',13),('#2F5BEA',7)))+'</g>' for i,(cx,cy,rx,ry,r) in enumerate(((137,437,58,58,0),(662,360,60,60,0),(425,189,345,32,-10.5))))+'</svg>'
css='''*{margin:0;padding:0;box-sizing:border-box}body{width:1920px;height:1080px;overflow:hidden;background:#fff;color:#475569;font-family:Inter;font-size:36px;line-height:1.35}
.a{position:absolute}.hd{position:absolute;left:128px;top:112px;width:1664px}h1,h2{font-family:'Space Grotesk';font-weight:600;letter-spacing:-.02em;color:#0F172A}h2{font-size:76px;line-height:1.1}
.label{font-size:30px;font-weight:600;color:#2F5BEA}.sub{margin-top:20px}.w{display:inline-block}
.foot{position:absolute;left:128px;bottom:56px;width:1340px;font-size:26px;line-height:1.2}.logo{position:absolute;right:128px;bottom:56px;font-family:'Space Grotesk';font-weight:600;font-size:30px;line-height:1.1;color:#0F172A}
.num{font-family:'Space Grotesk';font-weight:600;font-size:200px;line-height:1;letter-spacing:-.03em;color:#2F5BEA}.rl{font-weight:600;color:#0F172A;font-size:38px}
.pc{width:392px;height:154px;background:#EEF3FF;border-radius:20px}.pc img{position:absolute;left:20px;top:21px;width:112px}.pc b{position:absolute;left:152px;top:20px;font:600 64px/70px 'Space Grotesk';letter-spacing:-.02em;color:#0F172A}.pc i{position:absolute;left:154px;top:94px;font:600 32px/40px Inter}
.tl{top:809px;width:392px;height:100px}.tl s{position:absolute;left:181px;width:30px;height:30px;border-radius:15px;background:#2F5BEA;border:5px solid #fff}.tl p{position:absolute;top:38px;width:392px;text-align:center;font-size:32px;line-height:46px;white-space:nowrap}.tl b{font:600 44px/46px 'Space Grotesk';letter-spacing:-.02em}
.pol{background:#fff;border-radius:6px;box-shadow:0 14px 34px rgba(15,23,42,.35)}.pol p{position:absolute;left:0;right:0;bottom:8px;text-align:center;font:600 32px/48px 'Space Grotesk';color:#0F172A}
.cap{width:817px;top:872px;text-align:center;font-weight:600;color:#0F172A}.fr{border-radius:20px}'''
body=f'''<div id="s1" class="a" style="left:0;top:0;width:1920px;height:1080px">
<div id="bld" class="a" style="left:328px;top:424px;width:1264px;height:501.5px">
<svg id="dr" class="a" style="left:0;top:0" width="1264" height="501.5" viewBox="50 255 1840 730">{draw}</svg>
<div id="ph" class="a" style="left:0;top:0;width:1264px;height:501.5px;background:#fff"><img src="a/full.webp" style="width:1264px;height:501.5px"></div><div id="sp" class="a" style="top:-14px;width:5px;height:530px;background:#2F5BEA;border-radius:3px;left:625px"></div></div>
<h1 id="h1" class="a" style="left:128px;width:1664px;text-align:center;top:104px;font-size:120px;line-height:1.05">{words('Registonni|qayta tiklaymiz')}</h1></div>
<canvas id="fld" class="a" style="left:0;top:0" width="1920" height="1080"></canvas>
{card('cA',128,'2b981999','250ee868')}{marks}<svg id="xx" class="a" style="left:128px;top:262px" width="817" height="585" fill="none" stroke-linecap="round"><path pathLength="100" d="M60 545L757 40" stroke="#FFFFFF" stroke-width="20"/><path pathLength="100" d="M60 545L757 40" stroke="#2F5BEA" stroke-width="10"/></svg>
{card('cB',975,'8a1a9db0','d384bb56')}{marks.replace('id="mk','id="nk').replace('left:128px','left:975px')}<div id="rg" class="a" style="left:967px;top:254px;width:833px;height:601px;border-radius:27px;border:8px solid #2F5BEA"></div>
<p id="lA" class="a cap" style="left:128px">A<span>. AI</span></p><p id="lB" class="a cap" style="left:975px">B<span>. Haqiqiy</span></p>
<div id="cd" class="a" style="left:760px;top:936px;width:400px;height:10px;border-radius:5px;background:#CBD7F2;overflow:hidden"><div id="cdi" style="width:400px;height:10px;background:#2F5BEA;transform-origin:0 0"></div></div>
<p id="n4" class="a num" style="left:128px;top:470px">0</p><p id="c4" class="a" style="left:128px;top:700px;font-size:40px">qidiruv natijasi</p><p id="c5" class="a" style="left:128px;top:700px;font-size:40px">har xil surat</p>
{cards}{rl}
<div id="fr" class="a" style="left:640px;top:290px;width:640px;height:486px">{im('3fceacd0',0,0,640,486,'f0','fr')}{im('4ff6d582',0,0,640,486,'f1','fr')}{im('82755888',0,0,640,486,'f2','fr')}<div id="wp" class="a" style="top:-10px;left:-3px;width:6px;height:506px;border-radius:3px;background:#2F5BEA"></div></div>
<svg id="ld" class="a" style="left:0;top:0" width="1920" height="1080" fill="none">{lead}</svg>{pc}<div id="tll" class="a" style="left:128px;top:822px;width:1664px;height:5px;border-radius:3px;background:#CBD7F2;transform-origin:0 0"></div>{tl}
{rays}{im('5ca9fb9a',128,400,1664,520,'bs')}<canvas id="m3" class="a" style="left:0;top:0" width="1920" height="1080"></canvas>{cm}
<p id="tag" class="a" style="left:710px;width:500px;top:906px;text-align:center;font-size:30px;font-weight:600;color:#2F5BEA">G‘oya chizmasi</p>
{head('h2','Qaysi biri haqiqiy?')}{head('h3','AI soxtasi emas')}{head('h4','Internetdan nima topdik?','1-qadam')}{head('h5','Takrorlarini olib tashlaymiz','2-qadam')}{head('h6','Tartibsizlikdan tartibga','3-qadam','O‘xshash suratlar yonma-yon turadi.')}{head('h7','Har bir qism. Har bir davr.','Hozirgi natija')}{head('h8','Suratlardan 3D modelga','Keyingi qadam · Maqsadimiz')}
<div id="blue" class="a" style="left:0;top:0;width:1920px;height:1080px;background:#2F5BEA"></div>
{pols}<h1 id="h9" class="a" style="left:128px;top:384px;font-size:104px;line-height:124px;color:#fff;white-space:nowrap">{words('Sizda eski|suratlar bormi?')}</h1><p id="p9" class="a" style="left:128px;top:666px;font-size:44px;line-height:60px;color:#fff;white-space:nowrap">1791 ta suratdan atigi 60 tasi<br>1900–1990-yillarga oid.</p>
{''.join(f'<p id="ft{i+1}" class="foot"{" style=color:#fff" if i==8 else ""}>{t}</p>' for i,t in enumerate(feet))}<p id="lg" class="logo">naxalov.ai</p>'''
(M/'index.html').write_text(f'<!doctype html><html lang="uz"><meta charset="utf-8"><title>Registon</title><style>{(M/"fonts.css").read_text()}{css}</style><body>{body}<script>const GONE={json.dumps(gone)},ROWS={json.dumps([len(k) for _,k in R])};</script><script src="gsap.min.js"></script><script src="film.js"></script></body></html>')
