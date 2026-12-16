"""2巻 第8話を位置エディタ(第28番=2巻第8話)で直せるように、配置データ layout_ep28.json とサムネイルを作る。
使い方: python3 vol2/prep_editor.py    (エディタで直したあとの apply_layout.py のあとにも実行する)"""
import os, json, shutil, subprocess, sys, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ED = os.path.join(HERE, '..', 'gpt_redraw', 'layout_editor')
tmp = tempfile.mkdtemp(); lay = os.path.join(tmp, 'lay'); fin = os.path.join(tmp, 'fin'); os.makedirs(lay); os.makedirs(fin)
env = dict(os.environ, EP08_OUT=fin, EP08_LAYOUT_DIR=lay)
subprocess.run(['python3', os.path.join(HERE, 'build_ep08.py')], env=env, check=True, stdout=subprocess.DEVNULL)
subprocess.run(['python3', os.path.join(HERE, 'make_digest.py')], env=dict(os.environ, EP08_LAYOUT_DIR=lay), check=True, stdout=subprocess.DEVNULL)
out = {}
for f in sorted(os.listdir(lay)):
    j = json.load(open(os.path.join(lay, f))); b = f[:-9]   # pNN.png.json / digest_pN.png.json
    if b.startswith('digest_p'): pg = '%02d' % (int(b[8]) + 1); j['raw'] = os.path.join(HERE, 'ep08', 'raw', 'd%s_raw.png' % pg)
    else: pg = b[1:3]
    im = Image.open(j['raw']).convert('L').resize((1024, 1536)); name = 'img/e28_p%s.jpg' % pg
    im.resize((480, 720)).convert('RGB').save(os.path.join(ED, name), quality=58)
    out[pg] = dict(ep='28', page=pg, img=name, items=j['items'], screens=[])
json.dump(out, open(os.path.join(ED, 'layout_ep28.json'), 'w'), ensure_ascii=False); print('2巻第8話', len(out), 'ページ')
