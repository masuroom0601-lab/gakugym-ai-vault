"""グレーの網点を減らす下ごしらえ。明暗にS字カーブをかけ、暗い所は黒、明るい所は白に寄せる(中間のグレーを減らす)。
使い方: python3 crisp_raw.py 元.png 出力.png [強さ(既定8)] [中心(0-1。既定0.45)]"""
import sys
from PIL import Image
import numpy as np
src, dst = sys.argv[1], sys.argv[2]
k = float(sys.argv[3]) if len(sys.argv) > 3 else 8
c = float(sys.argv[4]) if len(sys.argv) > 4 else 0.45
a = np.array(Image.open(src).convert('L')).astype(float) / 255
lo, hi = np.percentile(a, 1), np.percentile(a, 99.5)
a = np.clip((a - lo) / (hi - lo), 0, 1)
s = 1 / (1 + np.exp(-k * (a - c)))
s0, s1 = 1 / (1 + np.exp(k * c)), 1 / (1 + np.exp(-k * (1 - c)))
a = (s - s0) / (s1 - s0)
Image.fromarray((a * 255).astype('uint8')).convert('RGB').save(dst)
