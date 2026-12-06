"""正面から写った画面(長方形)に、スクリーンショットを貼る。元の絵の白い所だけに貼る(指やふちは残す)。
使い方: python3 screen_flat.py 仕上げ.png 元の絵.png x0 y0 x1 y1 画像 [top:割合]"""
import sys, numpy as np, cv2
from PIL import Image
fin, raw = sys.argv[1], sys.argv[2]; x0, y0, x1, y1 = map(int, sys.argv[3:7]); img = Image.open(sys.argv[7]).convert('L')
R = np.array(Image.open(raw).convert('L').resize((1024, 1536)))
w, h = x1 - x0, y1 - y0
if len(sys.argv) > 8 and sys.argv[8].startswith('top:'):
    t = float(sys.argv[8][4:]); sw, sh = img.size; hh = int(sw * h / w); y = int(t * sh); img = img.crop((0, y, sw, min(sh, y + hh)))
S = 3; img = img.resize((w * S, h * S), Image.LANCZOS)
k = 889 / 1024; X0, Y0, X1, Y1 = [int(round(v * k)) for v in (x0, y0, x1, y1)]; ox, oy = 56, 40
page = np.array(Image.open(fin).convert('L'))
small = np.array(img.resize((X1 - X0, Y1 - Y0), Image.LANCZOS))
mask = (cv2.resize(R[y0:y1, x0:x1], (X1 - X0, Y1 - Y0)) > 225).astype(np.uint8)
mask = cv2.erode(mask, np.ones((5, 5), np.uint8))
reg = page[oy + Y0: oy + Y1, ox + X0: ox + X1]
reg[mask > 0] = small[mask > 0]
Image.fromarray(page).save(fin)
