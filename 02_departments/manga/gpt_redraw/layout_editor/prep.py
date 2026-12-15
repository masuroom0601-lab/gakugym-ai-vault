"""位置調整ページ用データを作る: python3 layout_editor/prep.py 2 [3 4 ...]  (話の番号)。
rebuild_gpt.sh の各ページ行を LAYOUT_OUT 付きで実行し、finish_page.py が置いた位置を集める(完成画像ごとに1ファイル)"""
import re, sys, json, os, subprocess, shutil
from PIL import Image
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(here, '..'))
lines = open('rebuild_gpt.sh').read().split('\n'); head = '\n'.join(lines[:6])
for ep in sys.argv[1:]:
    out = {}
    for ln in lines:
        m = re.search(r'put %s (\d+) (\S+)' % ep, ln)
        if not m or ln.lstrip().startswith('#'): continue
        nn, final = m.group(1), m.group(2); d = '/tmp/lay_%s_%s' % (ep, nn); shutil.rmtree(d, ignore_errors=True)
        r = subprocess.run(['bash', '-c', head + '\nexport LAYOUT_OUT=%s SCREEN_OUT=%s/screens.json\n' % (d, d) + ln], capture_output=True, text=True)
        f = os.path.join(d, os.path.basename(final) + '.json')
        if not os.path.exists(f): print('skip', ep, nn); continue
        j = json.load(open(f)); im = Image.open(j['raw']).convert('L').resize((1024, 1536))
        im.resize((480, 720)).convert('RGB').save('%s/img/e%s_p%s.jpg' % (here, ep, nn), quality=58)
        sf = d + '/screens.json'; scr = json.load(open(sf)) if os.path.exists(sf) else []
        out[nn] = dict(ep=ep, page=nn, img='img/e%s_p%s.jpg' % (ep, nn), items=j['items'], screens=scr)
    # 各話の1ページ目に、PDFを作るときだけ重ねる題名の箱(tools/title_boxes.json)も直せるように入れる。座標は完成ページ(1000x1414)→元絵(1024x1536)に直す
    tb = json.load(open('../tools/title_boxes.json')).get(ep, []); tp = '03' if ep == '1' else '01'; K = 889 / 1024
    if tb and tp in out:
        out[tp]['titles'] = [dict(i='t%d' % n, x=round((b['x'] - 56) / K, 1), y=round((b['y'] - 40) / K, 1), pad=round(b['pad'] / K, 1), gap=round(b['gap'] / K, 1),
                                  border=round(b['border'] / K, 1), lines=[[t, round(sz / K, 1)] for t, sz in b['lines']]) for n, b in enumerate(tb)]
    elif tb: print('題名の箱を置くページがない', ep, tp)
    json.dump(out, open('%s/layout_ep%s.json' % (here, ep), 'w'), ensure_ascii=False); print('第%s話' % ep, len(out), 'ページ')
