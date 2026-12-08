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
        r = subprocess.run(['bash', '-c', head + '\nexport LAYOUT_OUT=%s\n' % d + ln], capture_output=True, text=True)
        f = os.path.join(d, os.path.basename(final) + '.json')
        if not os.path.exists(f): print('skip', ep, nn); continue
        j = json.load(open(f)); im = Image.open(j['raw']).convert('L').resize((1024, 1536))
        im.resize((480, 720)).convert('RGB').save('%s/img/e%s_p%s.jpg' % (here, ep, nn), quality=58)
        out[nn] = dict(ep=ep, page=nn, img='img/e%s_p%s.jpg' % (ep, nn), items=j['items'])
    json.dump(out, open('%s/layout_ep%s.json' % (here, ep), 'w'), ensure_ascii=False); print('第%s話' % ep, len(out), 'ページ')
