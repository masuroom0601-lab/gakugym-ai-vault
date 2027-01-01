# 犬などが真っ黒に化けたコマを見つける(2027-01-01 に長時間の連続書き出しで発生)。使い方: check_black.py コマ.jpg …
import subprocess,sys
bad=[]
for f in sys.argv[1:]:
    o=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf','scale=108:192','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    k=sum(1 for i in range(0,len(o),3) if max(o[i:i+3])<14); print(f[-8:-4],k,end=' ')
    if k>100: bad.append(f)
print('BAD' if bad else 'OK',bad); sys.exit(bool(bad))
