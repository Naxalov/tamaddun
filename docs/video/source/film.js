// Scene starts (s). Each voice line begins 0.6 s after its scene starts.
const T=[0,10.5,20.5,34.5,43.5,51.5,60.5,75.5,90.5,108],END=116;
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
let seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
const tl=gsap.timeline({paused:true,defaults:{ease:'power3.out',duration:.8}});
let S=0;const at=t=>T[S]+t;
const ft=(e,a,b,t)=>tl.fromTo(e,a,{immediateRender:true,...b},at(t));
const show=(e,t,d=.5,y=24)=>ft(e,{opacity:0,y},{opacity:1,y:0,duration:d},t);
const hide=(e,t,d=.4)=>tl.to(e,{opacity:0,duration:d,ease:'power1.in'},at(t));
const draw=(e,t,d=1)=>{gsap.set(e,{opacity:0,strokeDasharray:'100 100'});ft(e,{strokeDashoffset:100},{strokeDashoffset:0,duration:d,ease:'power2.inOut'},t);tl.set(e,{opacity:1},at(t+.01))};
const head=(id,t,out)=>{gsap.set(id,{opacity:1});ft(id+' .w',{opacity:0,y:44},{opacity:1,y:0,duration:1.05,ease:'expo.out',stagger:.09},t);const l=$$(id+' .label');if(l.length)show(l,t-.15);const s=$$(id+' .sub');if(s.length)show(s,t+.5);if(out!=null)tl.to(id,{opacity:0,y:-26,duration:.35,ease:'power2.in'},at(out))};
const count=(el,a,b,t,d,ease='power1.inOut')=>{const o={v:a};el.textContent=a;tl.fromTo(o,{v:a},{v:b,duration:d,ease,onUpdate:()=>el.textContent=Math.round(o.v)},at(t))};
const foot=(n,t,out)=>{ft('#ft'+n,{opacity:0},{opacity:1,duration:.5},t);if(out!=null)hide('#ft'+n,out,.3)};
gsap.set('#blue',{opacity:0});

// 1 — the drawing builds itself, then the photo arrives
S=0;{
 const all=$$('#dr path,#dr rect'),x=e=>e.getBBox().x+e.getBBox().width/2;
 all.forEach(e=>{e.dataset.f=e.getAttribute('fill')});
 const ord=all.slice().sort((a,b)=>Math.abs(x(a)-966)-Math.abs(x(b)-966));
 ord.forEach((e,i)=>{const t=.25+i/ord.length*2.5;
  gsap.set(e,{fillOpacity:0});draw(e,t,1.15);
  tl.to(e,{fillOpacity:1,duration:.6,ease:'power1.inOut'},at(2.7+i/ord.length*1.1))});
 ft('#bld',{scale:1.3,y:-125},{scale:1.36,y:-128,duration:4,ease:'sine.inOut'},0);
 tl.to('#bld',{scale:1,y:0,duration:1.7,ease:'expo.inOut'},at(3.85));
 ft('#h1 .w',{opacity:0,y:60},{opacity:1,y:0,duration:1.2,ease:'expo.out',stagger:.2},4.7);
 ft('#ph',{clipPath:'inset(0 639px 0 625px)'},{clipPath:'inset(0 639px 0 0px)',duration:1.5,ease:'power2.inOut'},6.9);
 ft('#sp',{x:0,opacity:0,scaleY:0},{scaleY:1,opacity:1,duration:.4},6.5);
 tl.to('#sp',{x:-625,duration:1.5,ease:'power2.inOut'},at(6.9));tl.to('#sp',{opacity:0,duration:.3},at(8.3));
 foot(1,5.2,9.6);hide('#h1',9.55,.35);
 gsap.set('#s1',{transformOrigin:'1040px 772px'});ft('#s1',{scale:1},{scale:34,duration:1.05,ease:'power3.in'},9.6);
 tl.fromTo('#blue',{opacity:0},{opacity:1,duration:.22,ease:'none',immediateRender:false},at(10.12));tl.to('#lg',{opacity:0,duration:.2},at(9.9));tl.to('#lg',{opacity:1,duration:.4},at(11.4));tl.set('#s1',{display:'none'},at(10.6));
}
// 2 — blue splits into two pictures
S=1;{
 ft('#cA',{x:15,y:-6,scaleX:1.24,scaleY:1.95},{x:0,y:0,scaleX:1,scaleY:1,duration:1,ease:'power3.inOut'},.12);
 ft('#cB',{x:-15,y:-6,scaleX:1.24,scaleY:1.95},{x:0,y:0,scaleX:1,scaleY:1,duration:1,ease:'power3.inOut'},.12);
 gsap.set('#cA,#cB',{opacity:0});tl.set('#cA,#cB',{opacity:1},at(.06));tl.set('#blue',{opacity:0},at(.12));
 ft('#cA .q',{opacity:0},{opacity:1,duration:.7},.8);ft('#cB .q',{opacity:0},{opacity:1,duration:.7},1.05);
 show('#lA',1.1);show('#lB',1.35);
 gsap.set('#lA span,#lB span',{opacity:0});
 // each picture is named in turn, without saying which is which
 tl.to('#cA',{y:-14,duration:.4,yoyo:true,repeat:1,ease:'sine.inOut'},at(1.8));tl.to('#cB',{y:-14,duration:.4,yoyo:true,repeat:1,ease:'sine.inOut'},at(3.1));
 head('#h2',5.1,10.1);foot(2,1.6,10);
 ft('#cd',{opacity:0,scaleX:.4},{opacity:1,scaleX:1,duration:.4},6.4);ft('#cdi',{scaleX:1},{scaleX:0,duration:3,ease:'none'},6.8);hide('#cd',9.8,.25);
}
// 3 — the answer, and what the AI got wrong
S=2;{
 ft('#rg',{opacity:0,scale:1.06},{opacity:1,scale:1,duration:.6,ease:'back.out(1.6)'},.7);
 tl.to('#lB span',{opacity:1,duration:.4},at(.8));tl.to('#lA span',{opacity:1,duration:.4},at(1.5));
 head('#h3',.75,12.9);foot(3,.5,13);
 const z={scale:3.6,x:-244.7*3.6,y:-78.1*3.6,duration:2.1,ease:'power3.inOut'};
 gsap.set('#cA .z,#cB .z',{opacity:0});
 for(const c of['#cA','#cB']){tl.to(c+' .in',z,at(2.5));tl.to(c+' .z',{opacity:1,duration:.7,ease:'none'},at(3.6))}
 draw('#mk0 ellipse',5.4,.7);draw('#mk1 ellipse',6,.7);draw('#mk2 ellipse',7.4,1.1);
 draw('#nk0 ellipse',9.2,.6);draw('#nk1 ellipse',9.7,.6);draw('#nk2 ellipse',10.3,.9);tl.to('#nk',{opacity:0,duration:.2},at(12));
 draw('#xx path',12.1,.45);tl.to('#mk',{opacity:0,duration:.2},at(12));
 hide('#lA,#lB',12.9,.25);hide('#rg',12.9,.25);
 tl.to('#cB .z',{opacity:0,duration:.4,ease:'none'},at(12.6));tl.to('#cB .in',{scale:1,x:0,y:0,duration:.9,ease:'power2.inOut'},at(12.6));
 tl.to('#cA,#xx',{y:1100,rotation:-9,duration:.85,ease:'power3.in'},at(12.9));
 tl.to('#cB',{x:960-975-408.5,y:560-262-292.5,scaleX:77/817,scaleY:77/585,borderRadius:'100px',duration:.95,ease:'power3.inOut'},at(13.35));
 tl.to('#cB',{opacity:0,duration:.25},at(14.25));
}
// 4 and 5 — the field of results
const F={n:0,s:2.4,cx:960,cy:560,fall:0,keep:0,pile:0,mark:0,o:0};
const all=new Image(),kp=new Image();all.src='a/a948713e.webp';kp.src='a/648d81fa.webp';
const gs=new Set(GONE),cell=[];for(let i=0;i<402;i++){const c=i%26,r=i/26|0;cell.push({i,x:2+c*38,y:2+r*38,g:gs.has(i),d:Math.hypot((c-12.5)*1,(r-7)*1.05)+rnd()*2.2,a:rnd(),b:rnd(),v:rnd()})}
cell.slice().sort((a,b)=>a.d-b.d).forEach((c,k)=>c.k=k);
const ctx=$('#fld').getContext('2d'),cl=(v)=>Math.max(0,Math.min(1,v)),eo=v=>1-Math.pow(1-v,3),io=v=>v<.5?4*v*v*v:1-Math.pow(-2*v+2,3)/2;
function field(){ctx.clearRect(0,0,1920,1080);if(F.o<=0)return;const q=all.naturalWidth/988;ctx.imageSmoothingQuality='high';
 for(const c of cell){const p=eo(cl((F.n-c.k)/14));if(p<=0)continue;
  let x=F.cx+(c.x+16-494)*F.s,y=F.cy+(c.y+16-306)*F.s,s=F.s*(.3+.7*p),a=F.o*p,rot=0;
  if(c.g){const f=cl(F.fall*1.9-c.a*.9);if(f>=1)continue;x+=(c.b-.5)*160*f;y+=f*f*820;rot=(c.b-.5)*2.4*f;a*=1-Math.pow(f,4);const m=F.mark*(1-f);s*=1-.16*m}
  else if(F.pile>0){const f=io(cl(F.pile*1.5-c.a*.5));x+=(960+(c.b-.5)*620-x)*f;y+=(640+(c.v-.5)*330-y)*f;s*=1+f*1.2;a*=1-cl(F.pile*3-2.1)}
  ctx.save();ctx.globalAlpha=a;ctx.translate(x,y);ctx.rotate(rot);ctx.scale(s,s);
  ctx.drawImage(all,(c.x-1)*q,(c.y-1)*q,34*q,34*q,-17,-17,34,34);
  if(c.g&&F.mark>0){ctx.globalAlpha=a*F.mark*.72;ctx.fillStyle='#FBF7EF';ctx.fillRect(-17,-17,34,34)}
  if(!c.g&&F.keep>0){const k=cl(F.keep*1.6-c.b*.6);if(k>0){ctx.globalAlpha=a*k;ctx.lineWidth=3;ctx.strokeStyle='#24408E';ctx.beginPath();ctx.roundRect(-16,-16,32,32,5);ctx.stroke()}}
  ctx.restore()}
 if(F.keep>0||F.fall>0){ctx.save();ctx.globalAlpha=F.o*cl(F.fall*2)*(1-cl(F.pile*3));ctx.strokeStyle='#E3D3B5';ctx.lineWidth=2;for(const c of cell)if(c.g){ctx.beginPath();ctx.roundRect(F.cx+(c.x-494)*F.s,F.cy+(c.y-306)*F.s,32*F.s,32*F.s,5);ctx.stroke()}ctx.restore()}
}
S=3;{
 tl.set(F,{o:1},at(-.05));
 tl.to(F,{n:34,duration:.9,ease:'none'},at(-.1));tl.to(F,{n:416,duration:5.9,ease:'sine.inOut'},at(.8));
 tl.to(F,{s:1,cx:1298,cy:606,duration:2.1,ease:'power3.inOut'},at(.3));
 head('#h4',1.65,8.7);foot(4,1.2,8.7);
 show('#n4',2.7);show('#c4',3);tl.to({},{duration:4.6,onUpdate:()=>{$('#n4').textContent=Math.round(4022*Math.min(1,Math.max(0,F.n-7)/402))}},at(2.6));
 tl.fromTo('#n4',{scale:1},{scale:1.08,duration:.18,yoyo:true,repeat:1,ease:'sine.inOut',transformOrigin:'0 60%',immediateRender:false},at(7.1));
 hide('#c4',8.6);
}
S=4;{
 head('#h5',.15,7.35);foot(5,.4,7.4);
 tl.to(F,{mark:1,duration:1.5,ease:'power1.inOut'},at(1));
 tl.to(F,{fall:1,duration:2.6,ease:'none'},at(2.9));count2(4022,1823,3.0,2.3);
 tl.to(F,{keep:1,duration:1,ease:'none'},at(5));show('#c5',5.2);
 hide('#n4,#c5',7.3,.3);tl.to(F,{pile:1,duration:1.35,ease:'none'},at(7.2));tl.set(F,{o:0},at(8.7));
}
function count2(a,b,t,d){const o={v:a},el=$('#n4');tl.fromTo(o,{v:a},{v:b,duration:d,ease:'power2.inOut',immediateRender:false,onUpdate:()=>{el.textContent=Math.round(o.v)}},at(t))}
// 6 — pile to rows: domes with domes, portals with portals
S=5;{
 head('#h6',.2,8.55);foot(6,.5,8.5);
 const st=[4.2,6.1,7.2];let z=0;
 ROWS.forEach((n,r)=>{for(let c=0;c<n;c++){const e='#k'+r+'_'+c,L=440+c*169+78,Y=384+r*176+78;
  const px=960+(rnd()-.5)*720-L,py=640+(rnd()-.5)*330-Y,ro=(rnd()-.5)*46,t0=rnd()*.45-.15;
  gsap.set(e,{zIndex:Math.floor(rnd()*20)});
  ft(e,{x:px,y:py,rotation:ro,scale:.4,opacity:0},{scale:1.5,opacity:1,duration:.5,ease:'back.out(1.4)'},t0);
  tl.to(e,{rotation:ro*1.25,duration:3,ease:'sine.inOut'},at(.8));
  tl.set(e,{zIndex:40},at(st[r]+c*.11));
  {const q=st[r]+c*.11;tl.to(e,{x:0,duration:.95,ease:'power3.inOut'},at(q));tl.to(e,{y:0,duration:.95,ease:'sine.inOut'},at(q));tl.to(e,{scale:1.72,duration:.4,ease:'sine.out'},at(q));tl.to(e,{scale:1,duration:.55,ease:'power2.inOut'},at(q+.4))}tl.to(e,{rotation:0,duration:.85,ease:'power3.inOut'},at(Math.max(3.82,st[r]+c*.11)));
  if(r==1&&c==0)continue;
  tl.to(e,{opacity:0,scale:.6,duration:.35,ease:'power2.in'},at(8.55+Math.abs(c-1)*.02))}
  show('#rl'+r,st[r]+.1);hide('#rl'+r,8.5,.3)});
 // one portal grows and becomes the next scene
 tl.set('#k1_0',{zIndex:60},at(8.4));tl.to('#k1_0',{x:960-518,y:533-638,scale:486/156,duration:.9,ease:'power3.inOut'},at(8.5));tl.to('#k1_0',{opacity:0,duration:.4,ease:'none'},at(9.25));
}
// 7 — three periods, then the parts
S=6;{
 gsap.set('#f0,#f1,#f2',{opacity:1});
 ft('#fr',{opacity:0},{opacity:1,duration:.45,ease:'none'},.2);
 head('#h7',.35,14.5);foot(7,.6,14.5);
 ft('#tll',{scaleX:0},{scaleX:.5*392/1664+.002,duration:.8,ease:'power2.inOut'},.5);tl.to('#tll',{scaleX:.5,duration:1.2,ease:'power2.inOut'},at(4));tl.to('#tll',{scaleX:1,duration:1.4,ease:'power2.inOut'},at(7.2));
 [[1,0,224,1.6],[4.8,1,60,1],[8.1,2,1355,1.9]].forEach(([t,i,n,d])=>{show('#tl'+i,t);count($('#tl'+i+' b'),0,n,t,d,'power2.out')});
 const wipe=(id,t)=>{ft(id,{clipPath:'inset(0 100% 0 0)'},{clipPath:'inset(0 0% 0 0)',duration:1.5,ease:'power2.inOut'},t);tl.fromTo('#wp',{x:0,opacity:1},{x:640,duration:1.5,ease:'power2.inOut',immediateRender:false},at(t));tl.to('#wp',{opacity:0,duration:.2},at(t+1.4))};
 gsap.set('#wp',{opacity:0});wipe('#f1',4.3);wipe('#f2',7.5);
 for(let i=0;i<6;i++){const t=10.9+i*.17,L=i%2==0;ft('#pc'+i,{opacity:0,x:L?-70:70},{opacity:1,x:0,duration:.6},t);const b=$('#pc'+i+' b');count(b,0,+b.dataset.n,t,1.1,'power2.out');
  tl.to('#pc'+i,{opacity:0,x:L?-120:120,duration:.4,ease:'power2.in'},at(14.35+i*.03))}
 ft('#ld',{opacity:0},{opacity:1,duration:.7},11.9);hide('#ld',14.2,.25);hide('#tl0,#tl1,#tl2,#tll',14.4,.35);
}
// 8 — photos find their places, then the flat picture opens into space
const M={o:0,z:0,r:0,l:0,p:0,b:0,f:0};
// solid building: Blender pictures (blender_scene8.py), 60 a second, first one at B0
const B0=T[7]+8.9,BN=381,bim=new Map();let bcur=null;
async function solid(t){const i=Math.max(0,Math.min(BN-1,Math.floor((t-B0)*60+1e-3)));if(M.b<=0||M.o<=0){bcur=null;return}if(!bim.has(i)){const m=new Image();m.src='a/b8/'+String(i).padStart(4,'0')+'.webp';await m.decode();if(bim.size>6)bim.delete(bim.keys().next().value);bim.set(i,m)}bcur=bim.get(i)}
const mc=document.createElement('canvas');mc.width=1160;mc.height=620;const mx2=mc.getContext('2d');
S=7;{
 tl.to('#fr',{y:128,duration:.8,ease:'power3.inOut'},at(-.35));
 ft('#bs',{opacity:0},{opacity:1,duration:.6,ease:'none'},.3);tl.set('#fr',{opacity:0},at(.95));
 head('#h8',.3,14.2);foot(8,.6,14.2);
 for(let i=0;i<10;i++){const t=2.7+[0,2,4,6,8,1,3,5,7,9][i]*.27,L=i<5;ft('#cm'+i,{opacity:0,x:L?-90:90,scale:.6},{opacity:1,x:0,scale:1,duration:.6,ease:'back.out(1.5)'},t);draw('#ry'+i,t+.35,.55);
  tl.to('#cm'+i,{opacity:0,x:L?-160:160,duration:.4,ease:'power2.in'},at(14+i%5*.03))}
 tl.to('#rays',{opacity:.35,duration:.8},at(6.6));hide('#rays',13.9,.3);
 tl.to(M,{o:1,p:1,duration:1.1,ease:'none'},at(5.9));tl.to('#bs',{opacity:0,duration:1,ease:'none'},at(6.4));
 tl.to(M,{l:1,duration:2,ease:'power1.inOut'},at(6.5));tl.to(M,{z:1,duration:2,ease:'power2.inOut'},at(6.9));
 tl.to(M,{r:.62,duration:2.4,ease:'power2.inOut'},at(6.9));tl.to(M,{r:-.62,duration:5.2,ease:'sine.inOut'},at(9.3));
 tl.to(M,{b:1,duration:1.7,ease:'sine.inOut'},at(8.95));tl.to(M,{f:1,duration:.7,ease:'none'},at(10.2));
 show('#tag',7.6);hide('#tag',14,.3);
 gsap.set('#blue',{clipPath:'none'});
}
const g3=$('#m3').getContext('2d'),E3=[],P3=[];{
 const ln=(w,...p)=>E3.push({w,p}),rect=(w,x0,y0,x1,y1,z)=>ln(w,[x0,y0,z],[x0,y1,z],[x1,y1,z],[x1,y0,z],[x0,y0,z]);
 const box=(w,x0,x1,h,z0,z1)=>{rect(w,x0,0,x1,h,z0);rect(w*.6,x0,0,x1,h,z1);for(const x of[x0,x1])ln(w*.7,[x,h,z0],[x,h,z1])};
 const arch=(w,cx,half,h,z,b=0)=>{const p=[[cx-half,b,z]];const sp=b+(h-b)*.56;for(let i=0;i<=12;i++){const u=i/12;p.push([cx-half+half*(1-Math.cos(u*1.5708))*.55+half*.45*u,sp+(h-sp)*Math.pow(Math.sin(u*1.5708),.9),z])}const q=p.slice(0,-1).reverse().map(v=>[2*cx-v[0],v[1],v[2]]);ln(w,...p,...q)};
 const ring=(w,cx,cz,r,y,n=28)=>ln(w,...Array.from({length:n+1},(_,i)=>[cx+r*Math.cos(i/n*6.2832),y,cz+r*Math.sin(i/n*6.2832)]));
 box(3.4,-50,50,100,0,-34);rect(2,-39,0,39,92,0);arch(3.4,0,30,74,0);arch(1.6,0,30,74,-26);arch(2,0,10,28,-26);
 for(const s of[-1,1]){for(const b of[8,35,62])arch(1.8,s*41,4.6,b+20,0,b);
  const a=s<0?-96:50,b=s<0?-50:96;box(3,a,b,50,-2,-34);for(const x of[58,68,78,88]){arch(1.6,s*x,3.7,21,-2,2);arch(1.6,s*x,3.7,45,-2,27)}
  const mx=s*105,mz=-8;for(const[y,r]of[[0,9.5],[25,8.8],[50,8.2],[75,7.6],[90,7.2],[99,11]])ring(2,mx,mz,r,y);for(let i=0;i<8;i++){const c=Math.cos(i*.7854),d=Math.sin(i*.7854);ln(1.6,[mx+9.5*c,0,mz+9.5*d],[mx+7.2*c,90,mz+7.2*d],[mx+11*c,99,mz+11*d])}
  const dx=s*73,dz=-20,prof=[[15,50],[15,68],[17.6,74],[17.4,81],[14.6,89],[9.5,96],[4,101],[0,104]];for(const[r,y]of prof.slice(0,5))ring(2,dx,dz,r,y);for(let i=0;i<16;i++)ln(1.7,...prof.map(([r,y])=>[dx+r*Math.cos(i*.3927),y,dz+r*Math.sin(i*.3927)]));
  // side wings of the courtyard
  const x0=s*96,x1=s*66;for(const x of[x0,x1]){ln(2,[x,0,-34],[x,44,-34],[x,44,-150],[x,0,-150])}
  for(let k=0;k<6;k++)ln(1.2,[x1,0,-44-k*17],[x1,18,-44-k*17],[x1,18,-54-k*17],[x1,0,-54-k*17])}
 ln(2.2,[-96,44,-150],[96,44,-150]);ln(2.2,[-96,0,-150],[96,0,-150]);rect(2.2,-26,0,26,66,-150);arch(1.8,0,16,50,-150);
 for(const e of E3)for(let i=1;i<e.p.length;i++){const a=e.p[i-1],b=e.p[i],L=Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);for(let k=0;k<L/4.2;k++){const u=rnd();P3.push([a[0]+(b[0]-a[0])*u+(rnd()-.5)*1.6,a[1]+(b[1]-a[1])*u+(rnd()-.5)*1.6,a[2]+(b[2]-a[2])*u+(rnd()-.5)*1.6,rnd()])}}
 // points on the front walls
 for(let i=0;i<1500;i++){const x=(rnd()-.5)*192,h=Math.abs(x)<50?100:50,y=rnd()*h;if(Math.abs(x)<28&&y<66)continue;P3.push([x,y,Math.abs(x)<50?0:-2,rnd()])}
}
function model(){g3.clearRect(0,0,1920,1080);if(M.o<=0)return;const c=Math.cos(M.r),s=Math.sin(M.r),tilt=.2*M.z,ct=Math.cos(tilt),st=Math.sin(tilt);
 const pr=([x,y,z])=>{z=(z+45)*M.z;const X=x*c+z*s;let Z=-x*s*M.z+z*c;const y0=y-48,Y=y0*ct-Z*st*-1*-1,Z2=y0*st+Z*ct,k=3.05*520/(520-Z2);return[960+X*k,655-Y*k,Z2]};
 const al=z=>Math.max(.18,Math.min(1,.62+z/150));
 const W=1-M.f;g3.globalAlpha=1;if(W>0)for(const p of P3){const[a,b,z]=pr(p),v=cl(M.p*1.5-p[3]*.5);if(v<=0)continue;g3.globalAlpha=W*M.o*v*al(z)*.75;g3.fillStyle='#24408E';g3.beginPath();g3.arc(a,b,1.9,0,7);g3.fill()}
 g3.lineJoin=g3.lineCap='round';if(W>0)for(let i=0;i<E3.length;i++){const e=E3[i],v=cl(M.l*1.7-.7*i/E3.length);if(v<=0)continue;const q=e.p.map(pr),z=q.reduce((t,u)=>t+u[2],0)/q.length;g3.globalAlpha=W*M.o*Math.min(1,v*4)*al(z);g3.strokeStyle='#24408E';g3.lineWidth=e.w;g3.beginPath();const w=io(v)*(q.length-1),n=Math.floor(w);g3.moveTo(q[0][0],q[0][1]);for(let k=1;k<=n;k++)g3.lineTo(q[k][0],q[k][1]);if(n<q.length-1){const f=w-n,a=q[n],b=q[n+1];g3.lineTo(a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f)}g3.stroke()}
 if(bcur){mx2.globalCompositeOperation='source-over';mx2.clearRect(0,0,1160,620);mx2.drawImage(bcur,0,0);if(M.b<1){const y=560-M.b*640,g=mx2.createLinearGradient(0,y,0,y+90);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'#000');mx2.globalCompositeOperation='destination-in';mx2.fillStyle=g;mx2.fillRect(0,0,1160,620)}g3.globalAlpha=M.o;g3.drawImage(mc,380,300)}
 g3.globalAlpha=1}
// 9 — the missing piece
S=8;{
 const B={r:0},bl=$('#blue');tl.set('#blue',{opacity:1},at(-.75));
 tl.fromTo(B,{r:0},{r:1500,duration:.9,ease:'power3.in',immediateRender:false,onUpdate:()=>{bl.style.clipPath=B.r>=1500?'none':`circle(${B.r}px at 960px 600px)`}},at(-.75));
 tl.to(M,{o:0,duration:.01},at(.2));
 tl.to('#lg',{color:'#ffffff',duration:.25},at(-.15));foot(9,.7);
 const pose=(i,cx,cy)=>{const w=[552,552,332][i],h=[412,412,511][i],l=[960,1000,1470][i],t=[110,512,270][i];return{x:cx-l-w/2,y:cy-t-h/2}};
 const drop=(i,cx,cy,s,r,t)=>{const p=pose(i,cx,cy);ft('#y'+i,{...p,y:p.y-60,scale:s*1.35,rotation:r+7,opacity:0},{y:p.y,scale:s,rotation:r,opacity:1,duration:.7,ease:'power3.out'},t)};
 drop(0,960,530,1.9,-3,.9);tl.to('#y0',{scale:1.98,duration:3,ease:'sine.inOut'},at(1.6));tl.to('#y0',{y:'-=1150',rotation:-10,duration:.85,ease:'power3.in'},at(4.5));
 drop(1,610,520,1.72,-2.5,4.95);draw('.e1',5.9,.8);
 drop(2,1470,520,1.68,3,7.4);draw('.e2',8.3,.8);
 tl.fromTo('#y0',{x:0,y:-900,scale:1,rotation:-14},{y:0,rotation:-4,duration:1,ease:'power3.out',immediateRender:false},at(10.5));
 tl.to('#y1',{x:0,y:0,scale:1,rotation:3,duration:1.1,ease:'power3.inOut'},at(10.2));tl.to('#y2',{x:0,y:0,scale:1,rotation:5,duration:1.1,ease:'power3.inOut'},at(10.3));
 ft('#h9 .w',{opacity:0,y:50},{opacity:1,y:0,duration:1.2,ease:'expo.out',stagger:.14},12.7);show('#p9',14,.7);
}
// 10 — the invitation
S=9;{
 const B={r:0},z=$('#fin');tl.set(z,{opacity:1},at(-.1));z.style.clipPath='circle(0px at 528px 646px)';
 tl.fromTo(B,{r:0},{r:1700,duration:.9,ease:'power3.inOut',immediateRender:false,onUpdate:()=>{z.style.clipPath=B.r>=1700?'none':`circle(${B.r}px at 528px 646px)`}},at(-.1));
 ft('#zb',{opacity:0,y:40},{opacity:1,y:0,duration:.9},.45);
 ft('#hz .w',{opacity:0,y:60},{opacity:1,y:0,duration:1.2,ease:'expo.out',stagger:.18},.6);show('#pz',1.5,.7);
 gsap.set('#lz',{transformOrigin:'0 50%'});ft('#lz',{opacity:0,scale:.86},{opacity:1,scale:1,duration:.7,ease:'back.out(1.6)'},2.3);
}
const zg=$('#zb').getContext('2d');let zi=-1,zp=-1;
async function fin(t){if(t<T[9]-.1)return;const i=380-Math.max(0,Math.min(380,Math.floor((t-T[9]-.3)*60+1e-3)));if(i===zi)return;zi=i;const m=new Image();m.src='a/b8/'+String(i).padStart(4,'0')+'.webp';await m.decode();zg.clearRect(0,0,1160,620);zg.drawImage(m,0,0)}
tl.set({}, {}, END);
window.DUR=END;window.seek=async t=>{tl.seek(Math.min(t,END-1e-3),false);field();await solid(t);await fin(t);model()};
window.ready=Promise.all([document.fonts.load("600 76px 'Space Grotesk'",'Aʻ‘'),document.fonts.load('400 36px Inter','A‘'),document.fonts.load('600 36px Inter','A‘'),...[...document.images,all,kp].map(i=>i.decode())]).then(()=>{seek(0);return true});
