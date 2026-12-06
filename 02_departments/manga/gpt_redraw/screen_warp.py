"""元の絵の白い画面(スマホ・パソコン・ノートの面)の4隅をはかって、文字を、その傾きどおりに貼る(遠近をつける)。
使い方: python3 screen_warp.py 仕上げ.png 元の絵.png x0 y0 x1 y1 閾値 'fx|fy|文字|大きさ(画面の高さに対する%)|濃さ(0黒〜255白)' ...
  x0..y1 = 元の絵(1024x1536)の上で、画面をふくむ範囲。fx,fy = 画面の中の位置(0〜100%、左上が0|0)。¶で改行。
  環境変数 FLIP=1 で、画面の「上」を、はかった4隅の回し方で逆にする。ROT=90 などで90度ずつ回す。"""
import sys, os, cv2, numpy as np
sys.path.insert(0, '../tools'); import page_compose as pc
from PIL import Image, ImageDraw, ImageFont
fin, raw = sys.argv[1], sys.argv[2]; x0, y0, x1, y1 = map(int, sys.argv[3:7]); thr = int(sys.argv[7]); specs = sys.argv[8:]
R = np.array(Image.open(raw).convert('L').resize((1024, 1536)))
b = (R[y0:y1, x0:x1] > thr).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(b, 4)
if os.environ.get('QUAD'):
    _q = np.float32(os.environ['QUAD'].split(',')).reshape(4, 2); m = None
else:
    i = 1 + np.argmax(st[1:, 4]); m = (lab == i).astype(np.uint8)
if m is not None:
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); c = max(cs, key=cv2.contourArea)
    ap = cv2.approxPolyDP(c, 0.03 * cv2.arcLength(c, True), True).reshape(-1, 2)
    q = ap.astype(np.float32) if len(ap) == 4 else cv2.boxPoints(cv2.minAreaRect(c))
    q = q + np.float32([x0, y0])
    q = q[np.argsort(q[:, 1])]; top = q[:2][np.argsort(q[:2, 0])]; bot = q[2:][np.argsort(q[2:, 0])[::-1]]
    quad = np.vstack([top, bot])
else:
    quad = _q                      # TL,TR,BR,BL
rot = int(os.environ.get('ROT', 0)) // 90
quad = np.roll(quad, -rot, axis=0)
k = 889 / 1024; A = lambda p: np.float32([56 + p[0] * k, 40 + p[1] * k])
Q = np.float32([A(p) for p in quad]); print('quad(元の絵)', quad.round().tolist())
w = int((np.linalg.norm(Q[1] - Q[0]) + np.linalg.norm(Q[2] - Q[3])) / 2) * 3; h = int((np.linalg.norm(Q[3] - Q[0]) + np.linalg.norm(Q[2] - Q[1])) / 2) * 3
cv = Image.new('L', (w, h), 255); d = ImageDraw.Draw(cv)
for s in specs:
    fx, fy, t, fs, gray = s.split('|'); fsz = max(8, int(h * float(fs) / 100)); f = ImageFont.truetype(pc.FONT_B, fsz)
    for j, line in enumerate(t.split('¶')):
        d.text((w * float(fx) / 100, h * float(fy) / 100 + j * fsz * 1.25), line, font=f, fill=int(gray))
src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
Mx = cv2.getPerspectiveTransform(src, Q)
page = np.array(Image.open(fin).convert('L'))
warp = cv2.warpPerspective(np.array(cv), Mx, (page.shape[1], page.shape[0]), flags=cv2.INTER_AREA, borderValue=255)
msk = cv2.warpPerspective(np.full((h, w), 255, np.uint8), Mx, (page.shape[1], page.shape[0]))
msk = cv2.erode(msk, np.ones((5, 5), np.uint8))
out = np.where(msk > 128, np.minimum(page, warp), page)
Image.fromarray(out).save(fin)
