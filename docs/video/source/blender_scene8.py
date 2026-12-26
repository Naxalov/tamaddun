"""Schematic model with the same proportions as the wire drawing in scene 8. Concept only, not a measured model.
blender -b --factory-startup -P scene8.py -- <folder> <k> <n>   renders every n-th frame starting at k
The camera follows the same path as model() in film.js, so the solid building covers the drawn lines.
T0 = seconds into scene 8 of the first picture, 60 pictures a second."""
import bpy,sys,math
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; out,mode=A[0],A[1]; STEP=int(A[2]) if len(A)>2 else 1; T0,T1=8.9,15.25
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
def mat(n,c,r=.6):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; return m
W=mat('white',(.86,.87,.9)); L=mat('light',(.62,.7,.93)); B=mat('blue',(.028,.105,.82),.28); G=mat('ground',(.93,.94,.97),.9)
def link(o,m):
    S.collection.objects.link(o); o.data.materials.append(m); return o
def box(n,x0,x1,y0,y1,z0,z1,m):
    v=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]; me=bpy.data.meshes.new(n)
    me.from_pydata(v,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); return link(bpy.data.objects.new(n,me),m)
def prof(cx,h,H,b=0,n=14):
    sp=b+(H-b)*.56; R=[(cx+h,b)]+[(cx+h-h*(1-math.cos(i/n*math.pi/2))*.55-h*.45*i/n,sp+(H-sp)*math.sin(i/n*math.pi/2)**.9) for i in range(n+1)]
    return R+[(2*cx-x,z) for x,z in R[::-1]][1:]
def arch(n,cx,h,H,y0,y1,b,m):
    p=prof(cx,h,H,b); k=len(p); me=bpy.data.meshes.new(n)
    me.from_pydata([(x,y0,z) for x,z in p]+[(x,y1,z) for x,z in p],[],[tuple(range(k))[::-1],tuple(range(k,2*k))]+[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)])
    me.validate(); o=link(bpy.data.objects.new(n,me),m); bpy.context.view_layer.objects.active=o
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); return o
def cut(o,t):
    m=o.modifiers.new('c','BOOLEAN'); m.operation='DIFFERENCE'; m.object=t; m.solver='EXACT'; t.hide_render=True
def turn(n,cx,cy,P,m,k=64,rib=0):
    v=[];f=[]
    for r,z in P:
        for i in range(k): a=i/k*2*math.pi; q=r*(1+rib*abs(math.sin(a*12))); v.append((cx+q*math.cos(a),cy+q*math.sin(a),z))
    for j in range(len(P)-1): f+=[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for i in range(k)]
    f.append(tuple(range(k))[::-1]); f.append(tuple(range((len(P)-1)*k,len(P)*k))); me=bpy.data.meshes.new(n); me.from_pydata(v,[],f)
    for p in me.polygons: p.use_smooth=len(p.vertices)==4 and not rib
    return link(bpy.data.objects.new(n,me),m)
P=box('portal',-50,50,0,34,0,100,W); cut(P,arch('n',0,30,74,-5,26,-.1,W)); cut(P,arch('dr',0,10,28,20,40,-.1,W))
arch('back',0,29.9,73.8,25.6,25.9,.1,L)
for s in(-1,1):
    for b in(8,35,62): cut(P,arch('w',s*41,4.6,b+20,-5,3,b,W)); arch('wl',s*41,4.5,b+19.9,2.6,2.9,b+.1,L)
    a,b=(-96,-50) if s<0 else(50,96); w=box('wing',a,b,2,34,0,50,W)
    for x in(58,68,78,88):
        for z,H in((2,21),(27,45)): cut(w,arch('a',s*x,3.7,H,-3,8,z,W)); arch('al',s*x,3.6,H-.1,7.6,7.9,z+.1,L)
    turn('min',s*105,8,[(9.5,0),(8.8,25),(8.2,50),(7.6,75),(7.2,90),(8.2,93),(11,97),(11,99)],W); turn('mc',s*105,8,[(7.6,86),(7.5,88)],B)
    turn('drum',s*73,20,[(15,50),(15,67)],W); turn('band',s*73,20,[(15.3,58),(15.3,63)],B)
    turn('dome',s*73,20,[(15,67),(17.2,72),(17.7,77),(17.3,82),(15.6,87),(12.6,92),(8.6,96.5),(4,100.5),(.4,104)],B,192,.045)
for q in((-34.6,-33.2,0,88),(33.2,34.6,0,88),(-33.2,33.2,86.6,88)): box('fr',q[0],q[1],-.5,.5,q[2],q[3],B)
for s in(-1,1):
    a,b=(-96,-66) if s<0 else(66,96); w=box('side',a,b,34.01,150,0,44,W)
    for k in range(6):
        c=arch('sa',0,5,18,-3,3,-.1,W); c.rotation_euler=(0,0,math.radians(90)); c.location=(s*66,50+k*17,0); cut(w,c)
box('bk',-66,66,140,150,0,44,W); bp=box('bp',-26,26,139,151,0,66,W); cut(bp,arch('ba',0,16,50,130,147,-.1,W)); arch('bl',0,15.9,49.8,146.6,146.9,.1,L)
for o in list(S.objects):
    if o.type=='MESH' and o.name.split('.')[0] in('portal','wing','side','bk','bp'): m=o.modifiers.new('b','BEVEL'); m.width=.45; m.segments=2; m.limit_method='ANGLE'
g=box('gr',-900,900,-900,900,-1,0,G); g.is_shadow_catcher=True; S.render.film_transparent=True; S.render.image_settings.color_mode='RGBA'
c=bpy.data.cameras.new('c'); c.lens=3.05*520/1920*36; c.shift_y=115/1920; c.clip_end=5000; o=bpy.data.objects.new('c',c); S.collection.objects.link(o); S.camera=o
def rot(t):
    p=(t-6.9)/2.4
    if p<1: return .62*(4*p**3 if p<.5 else 1-(-2*p+2)**3/2)
    p=min(1,(t-9.3)/5.2); return .62+(-1.24)*(1-math.cos(math.pi*p))/2
def cam(t):
    a=rot(t); ct,st=math.cos(.2),math.sin(.2); P=Vector((0,45,48))
    o.location=P+Vector((-520*ct*math.sin(a),-520*ct*math.cos(a),520*st)); o.rotation_euler=(P-o.location).to_track_quat('-Z','Y').to_euler()
sun=bpy.data.lights.new('s','SUN'); sun.energy=2.3; sun.angle=.09; sun.color=(1,.95,.87); so=bpy.data.objects.new('s',sun); so.rotation_euler=(math.radians(40),0,math.radians(-30)); S.collection.objects.link(so)
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.86,.9,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.42
S.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences
for t in('OPTIX','CUDA'):
    try: p.compute_device_type=t; p.get_devices(); [setattr(d,'use',d.type==t) for d in p.devices]; S.cycles.device='GPU'; print('device',t); break
    except Exception as e: print(t,e)
S.cycles.samples=32; S.cycles.use_denoising=True; S.cycles.denoising_use_gpu=True; S.cycles.denoiser='OPTIX'; S.render.use_persistent_data=True; S.render.use_motion_blur=False
S.view_settings.view_transform='Standard'; S.view_settings.exposure=0; S.render.resolution_x,S.render.resolution_y=1920,1080; S.render.use_border=True; S.render.use_crop_to_border=True; S.render.border_min_x,S.render.border_max_x=380/1920,1540/1920; S.render.border_min_y,S.render.border_max_y=(1080-920)/1080,(1080-300)/1080; S.render.image_settings.file_format='PNG'
N=round((T1-T0)*60)
for f in ([0,45,90,150,240,320] if mode=='still' else range(int(mode),N,STEP)):
    cam(T0+f/60); S.render.filepath=f'{out}/{f:04d}.png'; bpy.ops.render.render(write_still=True)
