"""中段の細い帯(想像4コマ)だけ、線をくっきりさせた版を作る。使い方: python3 band_sharpen.py 元.png 出力.png y0 y1"""
import sys, cv2, numpy as np
from PIL import Image
im=np.array(Image.open(sys.argv[1]).convert('L')).astype(np.float32); y0,y1=int(sys.argv[3]),int(sys.argv[4])
band=im[y0:y1]; bl=cv2.GaussianBlur(band,(0,0),2.2); sharp=np.clip(band+2.4*(band-bl),0,255)
lo,hi=np.percentile(sharp,1),np.percentile(sharp,99); sharp=np.clip((sharp-lo)/(hi-lo),0,1)**0.9*255
out=im.copy(); out[y0:y1]=sharp; Image.fromarray(out.astype('uint8')).convert('RGB').save(sys.argv[2])
