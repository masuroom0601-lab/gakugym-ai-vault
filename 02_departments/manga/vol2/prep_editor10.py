"""2巻 第10話を位置エディタ(第30番)で直せるように、配置データ layout_ep30.json とサムネイルを作る。
使い方: python3 vol2/prep_editor9.py    (エディタで直したあとの apply_layout.py → build_ep10.py のあとにも実行する)"""
import os, json, tempfile, subprocess
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ED = os.path.join(HERE, '..', 'gpt_redraw', 'layout_editor')
tmp = tempfile.mkdtemp(); lay = os.path.join(tmp, 'lay'); fin = os.path.join(tmp, 'fin'); os.makedirs(lay); os.makedirs(fin)
subprocess.run(['python3', os.path.join(HERE, 'build_ep10.py')], env=dict(os.environ, EP10_OUT=fin, EP10_LAYOUT_DIR=lay), check=True, stdout=subprocess.DEVNULL)
out = {}
for f in sorted(os.listdir(lay)):
    j = json.load(open(os.path.join(lay, f))); pg = f[1:3]
    im = Image.open(j['raw']).convert('L').resize((1024, 1536)); name = 'img/e30_p%s.jpg' % pg
    im.resize((480, 720)).convert('RGB').save(os.path.join(ED, name), quality=58)
    out[pg] = dict(ep='29', page=pg, img=name, items=j['items'], screens=[])
json.dump(out, open(os.path.join(ED, 'layout_ep30.json'), 'w'), ensure_ascii=False); print('2巻第10話', len(out), 'ページ')
