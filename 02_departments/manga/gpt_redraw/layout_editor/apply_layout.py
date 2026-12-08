"""位置エディタで保存した編集(JSON)を、そのページを作っている仕上げ行(rebuild_gpt.sh や epNN_pNN_finish.sh)に反映する。
使い方: python3 layout_editor/apply_layout.py edits.json   (edits.json: {"e1_p04": {"edits": {"0": {"x":..,"y":..,"fs":..}}}, ...})
位置を直したものは末尾に |x を付け(自動調整しない)、文字の大きさは FSCALE(1.25) を割り戻して書く。"""
import re, sys, json, os, glob
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FS = 1.25; ITEM = re.compile(r"'((?:balloon|oval|think|box|sfx|dark)\|[^']*)'")
edits = json.load(open(sys.argv[1])); n = 0; todo = {}
rb = open('rebuild_gpt.sh').read().split('\n')
for doc, v in edits.items():
    ep, pg = re.match(r'e(\d+)_p(\d+)', doc).groups()
    lay = json.load(open('layout_editor/layout_ep%s.json' % ep))[pg]['items']
    final = next(re.search(r'put %s %s (\S+)' % (ep, pg), l).group(1) for l in rb if re.search(r'put %s %s ' % (ep, pg), l) and not l.lstrip().startswith('#'))
    pat = re.compile(r'(\$F|finish_page\.py)\s+\S+\s+' + re.escape(final) + r'\s')
    hit = None
    for fn in ['rebuild_gpt.sh'] + sorted(glob.glob('ep0%s_p%s_*.sh' % (ep, pg))):
        txt = todo.get(fn) or open(fn).read().split('\n')
        for li, ln in enumerate(txt):
            if pat.search(ln) and not ln.lstrip().startswith('#'): hit = (fn, txt, li); break
        if hit: break
    if not hit: print('見つからない', doc); continue
    fn, txt, li = hit; todo[fn] = txt; ln = txt[li]; ms = list(ITEM.finditer(ln)); new = ln
    for idx, e in sorted(v['edits'].items(), key=lambda kv: -int(kv[0])):
        it = lay[int(idx)]; m = ms[int(idx)]; p = m.group(1).split('|')
        x = e.get('x', it['x']); y = e.get('y', it['y']); fs = e.get('fs', it['fs'])
        fs0 = fs if it['kind'] == 'sfx' else round(fs / FS)
        per = p[5] if len(p) > 5 else str(it['per'])
        s = '|'.join([p[0], str(round(x)), str(round(y)), p[3], str(fs0), per, 'x'])
        new = new[:m.start(1)] + s + new[m.end(1):]; n += 1
    txt[li] = new
    if sum(1 for l in txt if 'finish_page.py' in l or '$F ' in l) > 1: print('注意: 同じ行以外にも仕上げがある(帯など)', fn, doc)
for fn, txt in todo.items(): open(fn, 'w').write('\n'.join(txt))
print(n, '個を反映')
