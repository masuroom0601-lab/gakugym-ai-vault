# mix.py 声フォルダ 絵フォルダ 出力mp4 "cuts"
import json,subprocess,sys,os
vd,fd,out,cuts=sys.argv[1],sys.argv[2],sys.argv[3],json.loads(sys.argv[4])
S=os.path.dirname(os.path.abspath(__file__)); C=os.path.abspath(S+'/../..'); W=os.path.abspath(fd)+'_sfx'; os.makedirs(W,exist_ok=True); T=json.load(open(vd+'/t.json')); D=round(T['total']*24)/24; c2,c3,c4,c5=cuts
subprocess.run(['node','-e',"require(process.argv[1]).make(process.argv[2])",C+'/parents_reel/sfx.js',W],check=True)
ev=[('pop',.05,.28),('whoosh',c2-.05,.25),('boing',c2+.15,.16),('pop',T['s2a'][0]-.03,.2),('don',c3,.5),('boing',c4,.18),('kira',c4+.1,.16),('jaan',T['band'][0]-.2,.2),('pop',T['hit1'][0]-.05,.2),('pop',T['hit2'][0]-.05,.2)]
bgm=C+'/bgm/tracks/fluffing-a-duck.mp3'
inp=['-framerate','24','-i',fd+'/%04d.jpg','-i',vd+'/voice.wav','-i',bgm,'-f','lavfi','-i','anoisesrc=c=pink:r=48000:a=0.5']
for n,_,_ in ev: inp+=['-i',f'{W}/sfx-{n}.wav']
f=f"[1:a]aresample=48000,apad,atrim=0:{D},asplit=2[v][k];[2:a]aresample=48000,aformat=channel_layouts=mono,atrim=0:{D},volume=0.20[b0];[b0][k]sidechaincompress=threshold=0.03:ratio=4:attack=15:release=250[b];[3:a]highpass=f=900,lowpass=f=7000,atrim=0:{D},volume=0.035[r];"
for i,(n,t,g) in enumerate(ev): f+=f"[{i+4}:a]aresample=48000,volume={g},adelay={int(max(0,t)*1000)}[e{i}];"
f+="[v][b][r]"+''.join(f'[e{i}]' for i in range(len(ev)))+f"amix=inputs={3+len(ev)}:normalize=0:duration=longest,atrim=0:{D},loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]"
subprocess.run(['ffmpeg','-v','error','-y',*inp,'-filter_complex',f,'-map','0:v','-map','[a]','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','17','-preset','slow','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-t',str(D),'-movflags','+faststart',out],check=True)
print(out,D)
