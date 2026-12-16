"""vol2/ep08/raw の各ページから、人物のマスク(白=人物)を vol2/ep08/mask/ に作る。pip install rembg onnxruntime が必要(モデルは初回に自動取得)"""
import os, sys
from rembg import new_session, remove
from PIL import Image
here = os.path.dirname(os.path.abspath(__file__)); raw = here + '/ep08/raw'; out = here + '/ep08/mask'; os.makedirs(out, exist_ok=True)
s = new_session('isnet-anime')
for pg in [int(a) for a in sys.argv[1:]] or [1] + list(range(5, 23)):
    remove(Image.open(f'{raw}/p{pg:02d}_raw.png').convert('RGB'), session=s, only_mask=True).save(f'{out}/mask{pg:02d}.png'); print(pg)
