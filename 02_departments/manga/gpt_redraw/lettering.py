"""はずむ手書き風の英字ロゴを、仕上げ済みページの上に直接入れる(ふち白・中は黒、1文字ずつ上下・傾き・大きさをずらす)。
使い方: python3 lettering.py ページ.png 'Welcome|to CAPS!' x y 文字の高さ 全体の傾き(度) [seed]
  x,y は1行目の左上(ページ1000x1414の座標)。'|'で改行。"""
import sys, random, math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
page, text, x0, y0, fs, tilt = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6])
seed = int(sys.argv[7]) if len(sys.argv) > 7 else 3
random.seed(seed)
FONT = '/usr/share/fonts/truetype/inter/Inter-Black.ttf'
import glob
cands = ['/usr/share/fonts/opentype/inter/Inter-Black.otf', '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'] + glob.glob('/usr/share/fonts/**/DejaVuSans-Bold.ttf', recursive=True)
FONT = cands[0] if cands else FONT
import os
if os.environ.get('FONTFILE'): FONT = os.environ['FONTFILE']
elif os.environ.get('MARKER'): FONT = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'  # マーカーで書いた感じ(ふちなし・細め)
im = Image.open(page).convert('L'); W, H = im.size
lay = Image.new('L', (W + 400, H + 400), 0)      # 文字の黒
halo = Image.new('L', (W + 400, H + 400), 0)     # ふち(白)
off = 200
y = y0
for line in text.split('|'):
    x = x0
    for k, ch in enumerate(line):
        if ch == ' ': x += int(fs * 0.35); continue
        if os.environ.get('UNIFORM'):   # 文字の大きさ・行頭をそろえ、ゆれは小さく(ホワイトボードの書き文字用)
            s = fs; f = ImageFont.truetype(FONT, s)
            g = Image.new('L', (int(s * 1.6), int(s * 1.8)), 0); ImageDraw.Draw(g).text((int(s * 0.3), int(s * 0.2)), ch, font=f, fill=255)
            g = g.rotate(random.uniform(-2.5, 2.5), center=(g.size[0] // 2, g.size[1] // 2), resample=Image.BICUBIC)
            lay.paste(255, (x + off - int(s * 0.3), y + int(random.uniform(-0.03, 0.03) * fs) + off - int(s * 0.2)), g)
            x += int(s * (0.98 if ord(ch) > 0x2E80 else (0.30 if ch in '.,' else 0.62))); continue
        s = int(fs * random.uniform(0.9, 1.15)); f = ImageFont.truetype(FONT, s)
        bb = f.getbbox(ch); w, h = bb[2] - bb[0] + 8, bb[3] - bb[1] + 8
        g = Image.new('L', (w + 40, h + 40), 0); ImageDraw.Draw(g).text((20 - bb[0], 20 - bb[1]), ch, font=f, fill=255)
        g = g.rotate(random.uniform(-float(os.environ.get('ROT', 9)), float(os.environ.get('ROT', 9))), expand=True, resample=Image.BICUBIC)
        dy = int(random.uniform(-0.12, 0.12) * fs) + (int(fs * 0.12) if k % 2 else 0)
        lay.paste(255, (x + off - 20, y + dy + off - 20), g)
        x += (int(s * 0.98) if ord(ch) > 0x2E80 else int((bb[2] - bb[0]) * 1.02) + int(fs * 0.04))
    y += int(fs * 1.12)
# 全体を少し傾ける
cx, cy = x0 + off + 100, y0 + off + fs
lay = lay.rotate(tilt, center=(cx, cy), resample=Image.BICUBIC)
halo = lay.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1.2))
halo = halo.point(lambda v: 255 if v > 60 else 0)
if os.environ.get('THICK') and int(os.environ['THICK']) > 1: lay = lay.filter(ImageFilter.MaxFilter(int(os.environ['THICK'])))
lay = lay.point(lambda v: 255 if v > (40 if os.environ.get('THICK') else 110) else 0)
lay = lay.crop((off, off, off + W, off + H)); halo = halo.crop((off, off, off + W, off + H))
if os.environ.get('TONE'):   # 網点入りの文字: 白ふちなし。中を網点、まわりを細い黒線に
    import numpy as np, sys as _s
    _s.path.insert(0, '../tools'); from manga_finish import halftone
    g = np.full((H, W), int(os.environ['TONE']), np.uint8)
    dots = Image.fromarray(halftone(g, cell=4))
    edge = ImageChops.subtract(lay.filter(ImageFilter.MaxFilter(int(os.environ.get('EDGE', 5)))), lay)
    im.paste(dots, (0, 0), lay); im.paste(0, (0, 0), edge)
elif True:
    if not os.environ.get('MARKER'): im.paste(255, (0, 0), halo)
    im.paste(0, (0, 0), lay)
im.save(page)
