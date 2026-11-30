"""暗い大ゴマ(上のコマ)だけ、明暗をのばして人物を見やすくする。
使い方: python3 fix_dark_top.py 元.png 出力.png 切り出す高さ(元画像の座標)  例: ... 497"""
import sys
from PIL import Image
import numpy as np
src, dst, h = sys.argv[1], sys.argv[2], int(sys.argv[3])
im = Image.open(src).convert('L'); W = im.size[0]
a = np.array(im.crop((0, 0, W, h))).astype(float)
lo, hi = np.percentile(a, 2), np.percentile(a, 99.5)
a = np.clip((a - lo) / (hi - lo), 0, 1) ** 0.6
out = im.copy(); out.paste(Image.fromarray((a * 255).astype('uint8')), (0, 0)); out.convert('RGB').save(dst)
