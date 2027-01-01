# 使い方: anim.py blend voicedir out pct spp frames|all   (12fps のコマ撮り風)
import bpy,sys,json,math,random,wave,array,time,os
from mathutils import Vector,Matrix,Euler,Quaternion
src,vd,out,pct,spp,sel=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]),int(sys.argv[5]),sys.argv[6]
FPS=12; T=json.load(open(vd+'/t.json')); N=int(round(T['total']*FPS))
w=wave.open(vd+'/voice.wav'); a=array.array('h',w.readframes(w.getnframes())); sr=w.getframerate()
def env(t):
    i=int(t*sr); s=a[i:i+sr//FPS]; return min(1,(sum(x*x for x in s)/max(1,len(s)))**.5/3500) if len(s) else 0
bpy.ops.wm.open_mainfile(filepath=src,use_scripts=False)
D=bpy.data.objects; sc=bpy.context.scene; AL=.31; M=bpy.data.materials
# --- 場面ごとの基本ポーズを取り出し、キーを消して毎コマ手で置く
anim=[o for o in D if o.animation_data]; base={}
for f in (1,25,49,73):
    sc.frame_set(f)
    for o in anim: base[f,o.name]=(o.location.copy(),o.rotation_quaternion.copy() if o.rotation_mode=='QUATERNION' else o.rotation_euler.copy(),o.scale.copy())
for o in anim: o.animation_data_clear()
def put(o,b):
    o.location=b[0]; o.scale=b[2]
    if o.rotation_mode=='QUATERNION': o.rotation_quaternion=b[1]
    else: o.rotation_euler=b[1]
def reach(n,side,tgt):
    R=D[f'RIG_{n}']; E=D[f'RIG_{n}_arm{side}']; MW=Matrix.LocRotScale(R.location,R.rotation_euler,R.scale)
    v=MW.inverted()@Vector(tgt)-E.location; E.rotation_quaternion=Vector((0,0,-1)).rotation_difference(v); E.scale=(1,1,v.length/AL)
def armdir(n,side,d): E=D[f'RIG_{n}_arm{side}']; E.rotation_quaternion=Vector((0,0,-1)).rotation_difference(Vector(d)); E.scale=(1,1,1)
def ss(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def back(x): x=max(0,min(1,x)); return 1+2.7*(x-1)**3+1.7*(x-1)**2
OFF=(.0001,)*3
def show(names,on):
    for o in D:
        if any(o.name.startswith(p) for p in names): o.scale=(1,1,1) if on else OFF
def face(n,eye,mouth,brow):
    for e,k in (('eye','N'),('happy','H'),('wide','W'),('pupil','W')): show([f'EXP_{n}_{e}1',f'EXP_{n}_{e}-1'],eye==k)
    show([f'EXP_{n}_eyehl'],eye=='N'); show([f'EXP_{n}_mouth_sad'],mouth=='sad'); show([f'EXP_{n}_mouth_smile'],mouth=='smile'); show([f'EXP_{n}_mouth_open',f'EXP_{n}_tongue'],mouth=='open'); show([f'EXP_{n}_brow'],brow)
def blink(n):
    for s in (1,-1): D[f'EXP_{n}_eye{s}'].scale=(1.1,1,.12); D[f'EXP_{n}_eyehl{s}'].scale=OFF
def talk(n,e,rest):
    if e>.22:
        face_m(n,'open'); k=.55+.75*e
        for p in ('mouth_open','tongue'): D[f'EXP_{n}_{p}'].scale=(.8+.25*e,1,k)
    else: face_m(n,rest)
def face_m(n,m):
    show([f'EXP_{n}_mouth_sad'],m=='sad'); show([f'EXP_{n}_mouth_smile'],m=='smile'); show([f'EXP_{n}_mouth_open',f'EXP_{n}_tongue'],m=='open')
# --- 雨(毎コマ作る)
for n in ('FX_rain_open','FX_rain_umb'): D[n].scale=OFF; D[n].hide_render=True
for o in list(D):
    if o.name.startswith('FX_ring'): bpy.data.objects.remove(o)
random.seed(11); NR=560
drops=[(random.uniform(-3.4,3.4),random.uniform(-1.6,6),random.uniform(0,5.2),random.uniform(.16,.34),random.uniform(5.2,7.2)) for _ in range(NR)]
rm=bpy.data.meshes.new('rain12'); rm.from_pydata([(0,0,0)]*(NR*4),[],[(4*i,4*i+1,4*i+2,4*i+3) for i in range(NR)]); rm.materials.append(M['MAT_rain']); ro=D.new('FX_rain12',rm); sc.collection.objects.link(ro)
def rain(t,um,faces):
    co=[]
    for x,y,z,l,v in drops:
        z=(z-v*t)%5.2-.1; x2=x+.13*(5-z)*-1+.3; q=0
        if um and math.hypot(x2-um[0],y-um[1])<.66 and z<um[2]: q=1
        for fx,fz,r in faces:                       # 顔の真ん前は通さない
            if y<0 and abs(x2-fx)<r and abs(z-l/2-fz)<r+.1: q=1
        if q: co+=[0,9,-3]*4; continue
        w=.0045; X=x2-.13*l; co+=[x2-w,y,z,x2+w,y,z,X+w,y,z-l,X-w,y,z-l]
    rm.vertices.foreach_set('co',co); rm.update()
rings=[]
for k in range(30):
    cu=bpy.data.curves.new(f'ring{k}','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0045; sp=cu.splines.new('POLY'); sp.points.add(27); sp.use_cyclic_u=True
    for i,p in enumerate(sp.points): an=i*math.tau/28; p.co=(.08*math.cos(an),.075*math.sin(an),0,1)
    cu.materials.append(M['MAT_rain']); o=D.new(f'FX_r12_{k}',cu); sc.collection.objects.link(o); rings.append((o,random.randrange(8)))
def ringset(n):
    for k,(o,ph) in enumerate(rings):
        c=(n+ph)//8; p=(n+ph)%8; r=random.Random(k*977+c)
        o.location=(r.uniform(-1.9,1.9),r.uniform(-1.5,1.2),.014); s=(.25,.6,.95,1.2)[p] if p<4 else .0001; o.scale=(s,s,1 if p<4 else s)
leaks=[D[f'FX_leak{k}'] for k in range(7)]+[D[f'FX_leakb{k}'] for k in range(3)]
def leakset(n,um,cx,cnt):
    for k,o in enumerate(leaks):
        if k>=cnt: o.scale=OFF; continue
        r=random.Random(k*31+(n+k*3)//9); p=(n+k*3)%9
        side=(-1,1)[k%2]; x0=cx+side*r.uniform(.42,.52); z=1.28-.035*p*p
        if z<.05: o.scale=OFF
        else: o.location=(x0,-.38,z); g=min(1,.4+.3*p); o.scale=(g*.8,)*2+(g*.9,)
# --- カメラ
CAM=D['CAM_main']
def cam(f,k,sh=(0,0)):
    p,r,_=base[f,'CAM_main']; fw=r.to_matrix()@Vector((0,0,-1)); CAM.location=p+fw*(k)+Vector((sh[0],0,sh[1])); CAM.rotation_euler=r
c2=T['s2a'][0]-.50; c3=T['s3'][0]-.10; c4=T['s4a'][0]-.16; c5=T['band'][0]-.20
U=D['RIG_umbrella']; dog=D['RIG_dog']; bear=D['RIG_bear']; dh=D['RIG_dog_head']; bh=D['RIG_bear_head']; tear=D['FX_tear']
def setframe(n):
    t=(n+.25)/FPS; e=env(n/FPS)
    f=1 if t<c2 else 25 if t<c3 else 49 if t<c5 else 73
    for o in anim: put(o,base[f,o.name])
    j=(-1)**n; um=None; tear.scale=OFF
    if f==1:
        u=t/c2; dog.location.x+=.009*j; dog.rotation_euler.z+=.012*j
        up=ss((t-.5)/.5)*(1-ss((t-T['s1a'][0]+.1)/.3)); dh.rotation_euler=(.10-.42*up,.07+.03*math.sin(t*2.2),.12*math.sin(t*1.3)); 
        face('dog','N','sad',True); talk('dog',e if t>T['s1a'][0]-.05 else 0,'sad')
        if n in (9,10,27,38): blink('dog')
        q=(t-T['s1a'][0])/1.1
        if q>0: q%=1; tear.scale=(min(1,q*4),)*3; tear.location=base[1,'FX_tear'][0]+Vector((.012*q,0,-.16*q*q))
        cam(1,.22*ss(u)); faces=[(0,.9,.3)]; leakset(n,None,0,0)
    elif f==25:
        q=t-c2; u=back(q/.55); dx=1.75*(1-u); hop=abs(math.sin(q*math.pi/.275))*.07*(q<.55); g=Vector(base[25,'RIG_umbrella'][0])
        give=ss((t-T['s2a'][0]+.05)/.3); g+=Vector((dx+.30*(1-give),0,hop+.02*math.sin(t*5))); bear.location.x+=dx; bear.location.z+=hop
        bear.rotation_euler.z+=-.25*(1-min(1,max(0,u))); U.location=g; U.rotation_euler.y+=.09*math.sin(t*6)*(1-.5*give)+.15*(1-give); reach('bear',-1,g)
        tl=ss((t-T['s2b'][0])/.25); bh.rotation_euler.y+=-.20*tl; bh.rotation_euler.x+=.05*math.sin(t*7)*e
        dh.rotation_euler.z+=-.35*(1-ss(q/.4)); dh.rotation_euler.x+=-.05*tl
        face('dog','N','smile',False); face('bear','N','smile',True); talk('bear',e,'smile')
        if n%23 in (0,): blink('dog')
        if abs(t-T['s2b'][0]-.35)<.05: blink('bear')
        cam(25,.12*ss(q/(c3-c2))); um=(g.x-.19,g.y,g.z+.9); faces=[(dog.location.x,.9,.3),(bear.location.x,1.1,.38)]; leakset(n,None,0,0)
    elif f==49:
        q=t-c3; g=Vector(base[49,'RIG_umbrella'][0])
        if t<c4:
            p=max(0,1-q/.45); z=.16*math.sin(min(1,q/.3)*math.pi); sq=1+.10*math.sin(min(1,q/.42)*math.tau)*-1
            dog.location.z+=z; g.z+=z; dog.scale=(2-sq if sq>0 else 1,2-sq,sq); U.location=g; U.rotation_euler.y+=.05*j*p; reach('dog',1,g)
            face('dog','W','open',True); k=.7+.6*e
            for s in (1,-1): D[f'EXP_dog_wide{s}'].scale=(1+.18*p,1,1+.18*p); D[f'EXP_dog_pupil{s}'].location.x+=.010*j
            for m in ('mouth_open','tongue'): D[f'EXP_dog_{m}'].scale=(.9,1,k)
            cam(49,.10*back(q/.25),(.02*j*p,.012*j*p)); leakset(n,um,0,7)
        else:
            r=t-c4; h=abs(math.sin(r*math.pi/.42)); z=.07*h; dog.location.z+=z; dog.rotation_euler.y=.05*math.sin(r*math.pi/.42); g.z+=z; g.x+=.02*math.sin(r*math.pi/.42); U.location=g; U.rotation_euler.y+=.08*math.sin(r*math.pi/.42); reach('dog',1,g)
            dh.rotation_euler=(-.06,.08*math.sin(r*math.pi/.42),.05); armdir('dog',-1,(-.75,-.3,.55+.35*math.sin(r*9)))
            face('dog','H','open',False); talk('dog',max(e,.24),'smile'); cam(49,.10-.04*ss(r/.5)); leakset(n,um,0,4)
        um=(g.x-.28,g.y,g.z+.9); faces=[(0,.9,.32)]
    else:
        r=t-c5; b=math.pi/.5; h=abs(math.sin(r*b)); g=Vector(base[73,'RIG_umbrella'][0]); z=.06*h; dog.location.z+=z; g.z+=z; U.location=g; U.rotation_euler.y+=.06*math.sin(r*b); reach('dog',1,g)
        dh.rotation_euler.y+=.06*math.sin(r*b); armdir('dog',-1,(-.75,-.3,.65+.3*math.sin(r*8)))
        bear.location.z+=.035*abs(math.sin(r*b+.8)); bh.rotation_euler.y+=.05*math.sin(r*b+.6); armdir('bear',1,(.62+.34*math.sin(r*9.5),-.25,.9))
        face('dog','H','open',False); face('bear','H','open',False)
        for m in ('mouth_open','tongue'): D[f'EXP_bear_{m}'].scale=(1,1,.85+.15*math.sin(r*9))
        cam(73,.10*ss(r/2.5)); um=(g.x-.30,g.y,g.z+.9); faces=[(dog.location.x,.9,.3),(bear.location.x,1.1,.38)]; leakset(n,um,dog.location.x-.02,3)
    rain(t,um,faces); ringset(n); bpy.context.view_layer.update()
s=sc; s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=spp; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=3; c.diffuse_bounces=2; c.transparent_max_bounces=12; c.seed=3
s.render.resolution_percentage=pct; s.render.use_persistent_data=False; s.render.image_settings.media_type='IMAGE'; s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=96
print('N',N,'cuts',[round(x,2) for x in (c2,c3,c4,c5)],flush=True); sc.frame_set(1)
for n in (range(N) if sel=='all' else map(int,sel.split(','))):
    p=f'{out}/{n:04d}.jpg'
    if sel=='all' and os.path.exists(p): continue
    t0=time.time(); setframe(n); s.render.filepath=p; bpy.ops.render.render(write_still=True); print('F',n,round(time.time()-t0,1),flush=True)
