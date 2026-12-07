"""仕上げた原稿の、白い画面(スマホ・PCの画面)に、本物のスクリーンショットを、画面の傾きと大きさに合わせて貼る。
使い方: python3 screen_img.py 仕上げ.png 元の絵.png x0 y0 x1 y1 閾値 画像ファイル [fx0,fy0,fx1,fy1]
  x0..y1=元の絵(1024x1536)の上で、画面をふくむ範囲 / 最後の引数=画像のうち使う範囲(0〜1の割合。省略は上寄せで画面の縦横比に合わせて切る)
  環境変数 ROT=90 などで、貼る向きを90度ずつ回す。GRAY=0.9 で白を少し落とす(なじませる)。"""
import sys, os, cv2, numpy as np
from PIL import Image
fin, raw = sys.argv[1], sys.argv[2]; x0, y0, x1, y1 = map(int, sys.argv[3:7]); thr = int(sys.argv[7]); imgf = sys.argv[8]
R = np.array(Image.open(raw).convert('L').resize((1024, 1536)))
if os.environ.get('QUAD'):
    quad = np.float32(os.environ['QUAD'].split(',')).reshape(4, 2)
else:
    b = (R[y0:y1, x0:x1] > thr).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(b, 4)
    i = 1 + np.argmax(st[1:, 4]); m = (lab == i).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); c = max(cs, key=cv2.contourArea)
    ap = cv2.approxPolyDP(c, 0.03 * cv2.arcLength(c, True), True).reshape(-1, 2)
    q = ap.astype(np.float32) if len(ap) == 4 else cv2.boxPoints(cv2.minAreaRect(c))
    q = q + np.float32([x0, y0])
    q = q[np.argsort(q[:, 1])]; top = q[:2][np.argsort(q[:2, 0])]; bot = q[2:][np.argsort(q[2:, 0])[::-1]]
    quad = np.vstack([top, bot])
if os.environ.get('QROT') or os.environ.get('QSCALE'):  # 四角を、反時計回りにQROT度回し、QSCALE倍にする(はみ出しは白い部分でカット)
    th = np.radians(float(os.environ.get('QROT', 0))); sc = float(os.environ.get('QSCALE', 1)); c0 = quad.mean(0); dd = quad - c0
    quad = np.float32([[c0[0] + sc * (p[0] * np.cos(th) + p[1] * np.sin(th)), c0[1] + sc * (-p[0] * np.sin(th) + p[1] * np.cos(th))] for p in dd])
quad = np.roll(quad, -(int(os.environ.get('ROT', 0)) // 90), axis=0)
k = 889 / 1024; Q = np.float32([[56 + p[0] * k, 40 + p[1] * k] for p in quad]); print('quad', quad.round().tolist())
w = (np.linalg.norm(Q[1] - Q[0]) + np.linalg.norm(Q[2] - Q[3])) / 2; h = (np.linalg.norm(Q[3] - Q[0]) + np.linalg.norm(Q[2] - Q[1])) / 2
src = Image.open(imgf).convert('L')
if len(sys.argv) > 9 and sys.argv[9].startswith('top:'):
    ar = w / h; sw, sh = src.size; y0 = int(float(sys.argv[9][4:]) * sh); hh = int(sw / ar)
    src = src.crop((0, y0, sw, min(sh, y0 + hh)))
elif len(sys.argv) > 9:
    fx0, fy0, fx1, fy1 = map(float, sys.argv[9].split(',')); src = src.crop((int(fx0 * src.width), int(fy0 * src.height), int(fx1 * src.width), int(fy1 * src.height)))
elif os.environ.get('FIT')=='1':
    sw, sh = src.size; ar = w / h
    if sw / sh > ar: nh = int(sw / ar); c = Image.new('L', (sw, nh), 255); c.paste(src, (0, (nh - sh) // 2)); src = c
    else: nw = int(sh * ar); c = Image.new('L', (nw, sh), 255); c.paste(src, ((nw - sw) // 2, 0)); src = c
else:
    ar = w / h; sw, sh = src.size
    if sw / sh > ar: src = src.crop((0, 0, int(sh * ar), sh))
    else: src = src.crop((0, 0, sw, int(sw / ar)))
S = 3; W, H = int(w * S), int(h * S); src = src.resize((W, H), Image.LANCZOS)
g = float(os.environ.get('GRAY', 0.93)); a = np.array(src).astype(np.float32); a = 255 - (255 - a) * 1.0; a = np.minimum(a, 255 * g + (a - 0) * (1 - g))
src = np.clip(a, 0, 255).astype(np.uint8)
M = cv2.getPerspectiveTransform(np.float32([[0, 0], [W, 0], [W, H], [0, H]]), Q)
page = np.array(Image.open(fin).convert('L'))
warp = cv2.warpPerspective(src, M, (page.shape[1], page.shape[0]), flags=cv2.INTER_AREA, borderValue=255)
msk = cv2.warpPerspective(np.full((H, W), 255, np.uint8), M, (page.shape[1], page.shape[0])); msk = cv2.erode(msk, np.ones((5, 5), np.uint8))
if os.environ.get('WHITEONLY'):  # 絵の白い部分だけに貼る(指・縁の上には貼らない)
    A = np.float32([[k, 0, 56], [0, k, 40]]); wb = (R > thr).astype(np.uint8)
    n_, lab_, _, _ = cv2.connectedComponentsWithStats(wb, 4); c0 = quad.mean(0).astype(int); lid = lab_[min(max(c0[1], 0), 1535), min(max(c0[0], 0), 1023)]
    wb = (lab_ == lid).astype(np.uint8) if lid > 0 else wb  # 画面の中心とつながっている白だけ(コマの外の白は除く)
    wm = cv2.warpAffine(wb * 255, A, (page.shape[1], page.shape[0]))
    wm = cv2.erode(cv2.morphologyEx(wm, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)), np.ones((3, 3), np.uint8)); msk = np.minimum(msk, wm)
Image.fromarray(np.where(msk > 128, warp, page)).save(fin)
