"""位置調整ページ用データを作る: python3 layout_editor/prep.py 1   (第1話)。rebuild_gpt.sh の各ページ行を LAYOUT_OUT 付きで実行して位置を集める"""
import re, sys, json, os, subprocess
from PIL import Image
ep = sys.argv[1]; here = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(here, '..'))
lines = open('rebuild_gpt.sh').read().split('\n')
head = '\n'.join(lines[:6]); out = {}
for ln in lines:
    m = re.search(r'put %s (\d+) ' % ep, ln)
    if not m or '$F ' not in ln: continue
    nn = m.group(1); raw = re.search(r'\$F (\S+) ', ln).group(1)
    lay = '/tmp/lay_%s_%s.json' % (ep, nn)
    if os.path.exists(lay): os.remove(lay)
    subprocess.run(['bash', '-c', head + '\nexport LAYOUT_OUT=%s\n' % lay + ln], capture_output=True)
    if not os.path.exists(lay): print('skip', nn); continue
    items = json.load(open(lay)); re_items = re.findall(r"'((?:balloon|oval|think|box|sfx|dark)\|[^']*)'", ln)
    im = Image.open(raw).convert('L').resize((1024, 1536)); im.resize((512, 768)).convert('RGB').save('%s/img/e%s_p%s.jpg' % (here, ep, nn), quality=62)
    out[nn] = dict(ep=ep, page=nn, img='img/e%s_p%s.jpg' % (ep, nn), items=items, raw=re_items)
json.dump(out, open('%s/layout_ep%s.json' % (here, ep), 'w'), ensure_ascii=False)
print(len(out), 'pages')
