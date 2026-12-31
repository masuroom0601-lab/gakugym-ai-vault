"""第9話 p3・p4 のホワイトボードの円(IOS尺度の7ペア)を、重なりが段階的に変わるように描き直す。
元の円を消して(インペイント)から、0→ほぼ完全重なりの7ペアを自前で描く。使い方: python3 vol2/fix_circles9.py"""
import cv2, numpy as np, os, shutil, random
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, 'ep09', 'raw')
RATIO = [1.9, 1.5, 1.2, 0.9, 0.6, 0.3, 0.12]   # 中心間距離/半径。左(離れている)→右(ほぼ重なる)
def pair(layer, cx, cy, r, ratio, seed):
    rnd = random.Random(seed); S = 4; d = ratio * r
    dr = ImageDraw.Draw(layer)
    for k, ox in enumerate((-d / 2, d / 2)):
        ph = rnd.uniform(0, 6.28); amp = rnd.uniform(0.01, 0.025)
        pts = []
        for t in np.linspace(0, 2 * np.pi * 1.03, 90):
            rr = r * (1 + amp * np.sin(2 * t + ph))
            pts.append(((cx + ox + rr * np.cos(t)) * S, (cy + rr * np.sin(t)) * S))
        dr.line(pts, fill=105, width=int(2.4 * S), joint='curve')
def run(name, regions):
    src = os.path.join(RAW, f'{name}_raw.png'); bak = os.path.join(RAW, f'{name}_raw_before_circles.png')
    if not os.path.exists(bak): shutil.copy(src, bak)
    im = np.array(Image.open(bak).convert('L')); h, w = im.shape
    bg = cv2.medianBlur(im, 31); dark = ((bg.astype(int) - im) > 8).astype(np.uint8)
    thin = dark & (1 - cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))))
    m = np.zeros_like(thin)
    for boxes, keep, pairs, r in regions:
        for x0, y0, x1, y1 in boxes: m[y0:y1, x0:x1] = thin[y0:y1, x0:x1]
        for x0, y0, x1, y1 in keep: m[y0:y1, x0:x1] = 0
    m = cv2.dilate(m, np.ones((9, 9), np.uint8)) * 255
    base = cv2.inpaint(im, m, 4, cv2.INPAINT_TELEA)
    S = 4; layer = Image.new('L', (w * S, h * S), 255)
    for boxes, keep, pairs, r in regions:
        for cx, cy, k in pairs: pair(layer, cx, cy, r, RATIO[k], 7 + k)
    lay = np.array(layer.resize((w, h), Image.LANCZOS))
    out = np.where(base > 205, np.minimum(base, lay), base).astype(np.uint8)
    Image.fromarray(out).convert('RGB').save(src)
# p3: 1コマ目=実春が描いている途中(2ペアまで)、3コマ目=イヅルが円の列を前に悩む(右端は枠で切れる)
run('p03', [([(360, 105, 1000, 262)], [(505, 236, 548, 345)], [(400, 200, 0), (545, 200, 1)], 26),
            ([(445, 1140, 1024, 1285), (700, 1085, 1024, 1140)], [(640, 1252, 760, 1330)], [(492, 1225, 0), (604, 1225, 1), (712, 1230, 2), (815, 1225, 3), (905, 1225, 4), (985, 1225, 5)], 24)])
run('p04', [([(395, 60, 1000, 245)], [(640, 198, 690, 262)], [(485, 92, 0), (615, 92, 1), (755, 92, 2), (895, 92, 3), (515, 182, 4), (650, 184, 5), (810, 182, 6)], 24)])
