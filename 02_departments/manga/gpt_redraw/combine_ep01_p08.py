"""第1話8ページ: a=ep01_p08_raw_a.png, b=ep01_p08_raw_b.png。
a の1〜3コマ目 + b の3コマ目(鍵を持って手が離れていく) + a の4・5コマ目 の6段に組む"""
from PIL import Image
a = Image.open('ep01_p08_raw_a.png').convert('RGB'); b = Image.open('ep01_p08_raw_b.png').convert('RGB')
# コマの縦位置(白い仕切りの間): 1(0-380) 2(386-651) 3(657-924) 4(931-1167) 5(1174-1535)
P = {1: (0, 380), 2: (386, 651), 3: (657, 924), 4: (931, 1167), 5: (1174, 1535)}
def cut(img, k): y0, y1 = P[k]; return img.crop((0, y0, 1024, y1 + 1))
parts = [cut(a, 1), cut(a, 2), cut(a, 3), cut(b, 3), cut(a, 4), cut(a, 5)]
# 6段を1536に収める: 1段目と6段目を少し詰める
heights = [p.height for p in parts]; total = sum(heights) + 5 * 6
scale_to = 1536 - 5 * 6 - 2
k = scale_to / sum(heights)
out = Image.new('RGB', (1024, 1536), 'white'); y = 0
for i, p in enumerate(parts):
    nh = max(10, round(p.height * k)) if i not in () else p.height
    out.paste(p.resize((1024, nh), Image.LANCZOS), (0, y)); y += nh + 6
out.save('ep01_p08_raw.png'); print(heights, '→ 縮尺', round(k, 3), 'y末', y)
