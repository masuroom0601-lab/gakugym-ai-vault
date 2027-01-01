# 使い方: PIPER_BIN=… PIPER_MODEL=… python3 voices.py 出力フォルダ   (VOICEVOX と AivisSpeech を起動しておく)
import sys,os,json,subprocess,importlib.util
S=os.path.dirname(os.path.abspath(__file__))
spec=importlib.util.spec_from_file_location('b',S+'/../flat/build.py'); b=importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
VV={'n':('青山龍星','ノーマル',1.08)}
AV={'dog':('fumifumi','ノーマル'),'dogx':('fumifumi','ノーマル'),'dogh':('fumifumi','ノーマル'),'bear':('ほのか','ノーマル')}
def tts(who,text,f,speed=None,stress=None):
    if who=='n': n,s,sp=VV[who]; b.tts_vv(text,f,speed=speed or sp,stress=stress,speaker=(n,s))
    else: aiv(text,f,AV[who][0],.85 if who=='dogx' else 1.0)
import urllib.request as u,urllib.parse as up
def aiv(text,f,name,v):
    b.tts_aivis(text,f,name,'ノーマル')   # 声のモデルが無ければここで入る
    A=b.AIVIS; sp=json.load(u.urlopen(A+'/speakers')); i=next(x for x in sp if x['name'].startswith(name))['styles'][0]['id']
    q=json.load(u.urlopen(u.Request(f'{A}/audio_query?speaker={i}&text='+up.quote(text),method='POST'))); q['speedScale']=v
    open(f,'wb').write(u.urlopen(u.Request(f'{A}/synthesis?speaker={i}',data=json.dumps(q).encode(),headers={'Content-Type':'application/json'})).read())
def en(f): subprocess.run([os.environ['PIPER_BIN'],'--model',os.environ['PIPER_MODEL'],'--length_scale','1.5','--output_file',f],input=b'Borrow!',check=True,capture_output=True)
L=[('word',.10,'en','borrow'),('mean',.20,'n','借りる'),
('s1a',.28,'dogx','雨だワン'),('s1b',.16,'dogx','傘がないワン'),
('s2a',.55,'bear','ボロボロだけど'),('s2b',.12,'bear','使うクマ？'),
('s3',.38,'dog','ボロボロ！？'),
('s4a',.45,'dogh','ボロボロでも'),('s4b',.10,'dogh','借りるワン！'),
('band',.40,'n','ボロボロを借りる'),('hit1',.22,'n','ボロボロ'),('hit2',.22,'n','ボロボロ'),('en',.22,'en','borrow')]
t=0;T={};inp=[]
for k,g,w,x in L:
    f=f'{out}/{k}.wav'; raw=f+'.a.wav'
    if w=='en': en(raw)
    elif k=='hit1': tts(w,x,raw,speed=1.4)
    elif k=='hit2': tts(w,x,raw,speed=1.4,stress=[1])
    else: tts(w,x,raw)
    d=b.tighten(raw,f,gain_to=-23.0); t+=g; T[k]=[round(t,3),round(t+d,3)]; t+=d; inp+=['-f','lavfi','-t',f'{g:.3f}','-i','anullsrc=r=48000:cl=mono','-i',f]
n=len(L)*2
b.sh('ffmpeg','-y',*inp,'-filter_complex',''.join(f'[{j}:a]' for j in range(n))+f'concat=n={n}:v=0:a=1[a]','-map','[a]',f'{out}/voice.wav')
T['total']=round(t+.45,3); json.dump(T,open(f'{out}/t.json','w')); print(T)
