"""位置エディタで保存した編集(JSON)を rebuild_gpt.sh に反映する。
使い方: python3 layout_editor/apply_layout.py edits.json   (edits.json: {"e1_p04": {"edits": {"0": {"x":..,"y":..,"fs":..}}}, ...})
位置を直したものは末尾に |x を付け(自動調整しない)、文字の大きさは FSCALE(1.25) を割り戻して書く。"""
import re, sys, json, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FS = 1.25
edits = json.load(open(sys.argv[1])); L = open('rebuild_gpt.sh').read().split('\n'); n = 0
for doc, v in edits.items():
    ep, pg = re.match(r'e(\d+)_p(\d+)', doc).groups()
    lay = json.load(open('layout_editor/layout_ep%s.json' % ep))[pg]['items']
    li = next(i for i, ln in enumerate(L) if re.search(r'put %s %s ' % (ep, pg), ln) and '$F ' in ln)
    ln = L[li]; ms = list(re.finditer(r"'((?:balloon|oval|think|box|sfx|dark)\|[^']*)'", ln)); new = ln
    for idx, e in sorted(v['edits'].items(), key=lambda kv: -int(kv[0])):
        it = lay[int(idx)]; m = ms[int(idx)]; p = m.group(1).split('|')
        x = e.get('x', it['x']); y = e.get('y', it['y']); fs = e.get('fs', it['fs'])
        fs0 = fs if it['kind'] == 'sfx' else round(fs / FS)
        per = p[5] if len(p) > 5 else str(it['per'])
        s = '|'.join([p[0], str(round(x)), str(round(y)), p[3], str(fs0), per, 'x'])
        new = new[:m.start(1)] + s + new[m.end(1):]; n += 1
    L[li] = new
open('rebuild_gpt.sh', 'w').write('\n'.join(L)); print(n, '個を反映')
