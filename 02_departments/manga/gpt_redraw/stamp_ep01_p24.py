"""第1話24ページ 2コマ目の看板に「学生団体 CAPS」を、看板の四隅に合わせて(遠近変形で)重ねる。
四隅(元の絵 1024x1536 の座標): 左上,右上,右下,左下"""
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import sys
sys.path.insert(0, '../tools'); import page_compose as pc
QUAD = [(836, 1090), (972, 1070), (972, 1184), (836, 1186)]
W, H = 600, 300
s = Image.new('L', (W, H), 255); d = ImageDraw.Draw(s)
f1 = ImageFont.truetype(pc.FONT_B, 92); f2 = ImageFont.truetype(pc.FONT_B, 118)
for t, f, y in (('学生団体', f1, 30), ('CAPS', f2, 150)):
    bb = d.textbbox((0, 0), t, font=f); d.text(((W - (bb[2] - bb[0])) // 2 - bb[0], y - bb[1]), t, font=f, fill=0)
k = 889 / 1024
dst = np.float32([[x * k + 56, y * k + 40] for x, y in QUAD])
M = cv2.getPerspectiveTransform(np.float32([[0, 0], [W, 0], [W, H], [0, H]]), dst)
pg = np.array(Image.open('ep01_p24_final.png').convert('L'))
w = cv2.warpPerspective(np.array(s), M, (pg.shape[1], pg.shape[0]), flags=cv2.INTER_AREA, borderValue=255)
mask = np.zeros(pg.shape, np.uint8); cv2.fillPoly(mask, [np.int32(dst)], 255)
mask = cv2.erode(mask, np.ones((5, 5), np.uint8))
# 看板の中を、まず白に(網点の灰色を消して、文字を読みやすく)、その上に文字
pg[mask > 0] = 255
pg[(mask > 0) & (w < 128)] = 0
Image.fromarray(pg).save('ep01_p24_final.png')
