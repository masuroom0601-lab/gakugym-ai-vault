"""位置エディタで保存した編集(JSON)を、そのページを作っている仕上げ行(rebuild_gpt.sh や epNN_pNN_finish.sh)に反映する。
使い方: python3 layout_editor/apply_layout.py edits.json   (edits.json: {"e1_p04": {"edits": {"0": {"x":..,"y":..,"fs":..,"text":..,"per":..,"del":true}}, "adds": [{"kind":..,"x":..,"y":..,"fs":..,"per":..,"text":..}]}, ...})
文字(text)の変更・削除(del)・追加(adds)もここで反映する。構造が変わるので、反映後は prep.py で配置データを作り直すこと
位置を直したものは末尾に |xx を付け(自動調整しない・大きさもそのまま)。"""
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
    for fn in ['rebuild_gpt.sh'] + sorted(glob.glob('*.sh')):
        txt = todo.get(fn) or open(fn).read().split('\n')
        for li, ln in enumerate(txt):
            if pat.search(ln) and not ln.lstrip().startswith('#'): hit = (fn, txt, li); break
        if hit: break
    if not hit: print('見つからない', doc); continue
    fn, txt, li = hit; todo[fn] = txt; ln = txt[li]; ms = list(ITEM.finditer(ln)); new = ln
    san = lambda t: t.replace("'", '’').replace('|', '｜').replace('\n', '¶')
    for idx, e in sorted((v.get('edits') or {}).items(), key=lambda kv: -int(kv[0])):
        it = lay[int(idx)]; m = ms[int(idx)]; p = m.group(1).split('|')
        if e.get('del'):    # 削除: その項目(と直前の空白1つ)を行から取る
            st = m.start(0) - (1 if m.start(0) > 0 and new[m.start(0) - 1] == ' ' else 0)
            new = new[:st] + new[m.end(0):]; n += 1; continue
        x = e.get('x', it['x']); y = e.get('y', it['y']); fs = e.get('fs', it['fs'])
        per = str(e['per']) if e.get('per') is not None else (p[5] if len(p) > 5 else str(it['per']))
        text = san(e['text']) if e.get('text') is not None else p[3]
        s = '|'.join([p[0], str(round(x)), str(round(y)), text, str(fs), per, 'xx'])
        new = new[:m.start(1)] + s + new[m.end(1):]; n += 1
    adds = v.get('adds') or []
    if adds:            # 追加: 最後の項目のあとに足す
        last = list(ITEM.finditer(new))[-1]
        extra = ''.join(" '%s|%s|%s|%s|%s|%s|xx'" % (a['kind'], round(a['x']), round(a['y']), san(a['text']), a['fs'], a['per']) for a in adds)
        new = new[:last.end(0)] + extra + new[last.end(0):]; n += len(adds)
    txt[li] = new
    if sum(1 for l in txt if 'finish_page.py' in l or '$F ' in l) > 1: print('注意: 同じ行以外にも仕上げがある(帯など)', fn, doc)
for fn, txt in todo.items(): open(fn, 'w').write('\n'.join(txt))
print(n, '個を反映')
