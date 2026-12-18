"""位置エディタで保存した編集(JSON)を、そのページを作っている仕上げ行(rebuild_gpt.sh や epNN_pNN_finish.sh)に反映する。
使い方: python3 layout_editor/apply_layout.py edits.json   (edits.json: {"e1_p04": {"edits": {"0": {"x":..,"y":..,"fs":..,"text":..,"per":..,"del":true}}, "adds": [{"kind":..,"x":..,"y":..,"fs":..,"per":..,"text":..}]}, ...})
文字(text)の変更・削除(del)・追加(adds)もここで反映する。構造が変わるので、反映後は prep.py で配置データを作り直すこと
位置を直したものは末尾に |xx を付け(自動調整しない・大きさもそのまま)。"""
import re, sys, json, os, glob
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FS = 1.25; ITEM = re.compile(r"'((?:balloon|oval|think|box|sfx|dark|spike|aori|face)\|[^']*)'")
edits = json.load(open(sys.argv[1])); n = 0; todo = {}
rb = open('rebuild_gpt.sh').read().split('\n')
K = 889 / 1024
for doc, v in edits.items():
    ep, pg = re.match(r'e(\d+)_p(\d+)', doc).groups()
    if ep in ('28', '29', '30', '31'):   # 2巻 第8話(28)・第9話(29): 直したあとの最終の項目を vol2/ep08_items.json に丸ごと保存(あれば自動配置の代わりに使う)。反映後は vol2/build_ep08.py(または make_digest.py)と vol2/prep_editor.py を実行
        sf = {'28': '../vol2/ep08_items.json', '29': '../vol2/ep09_items.json', '30': '../vol2/ep10_items.json', '31': '../vol2/ep11_items.json'}[ep]; sj = json.load(open(sf)) if os.path.exists(sf) else {}
        base = json.load(open('layout_editor/layout_ep%s.json' % ep))[pg]['items']
        san2 = lambda s: s.replace("'", '’').replace('|', '｜').replace('\n', '¶')
        rows = []
        for idx, it in enumerate(base):
            e = (v.get('edits') or {}).get(str(idx), {})
            if e.get('del'): continue
            txt = san2(e['text']) if e.get('text') is not None else it['text']
            rows.append('|'.join([it['kind'], str(round(e.get('x', it['x']))), str(round(e.get('y', it['y']))), txt, str(e.get('fs', it['fs'])), str(e['per'] if e.get('per') is not None else it['per']), 'xx']))
        for a in (v.get('adds') or []):
            if a.get('kind') == 'pnl': print('2巻ではコマの貼り付けは未対応', doc); continue
            rows.append('|'.join([a['kind'], str(round(a['x'])), str(round(a['y'])), san2(a['text']), str(a['fs']), str(a['per']), 'xx']))
        sj[str(int(pg))] = rows; n += 1
        json.dump(sj, open(sf, 'w'), ensure_ascii=False, indent=1); continue
    if ep == '9':   # 巻末(あとがき・奥付): 文章は cover/backmatter_items.json。反映後は cover/make_backmatter.py を実行してページと配置データを作り直す
        bf = '../cover/backmatter_items.json'; bj = json.load(open(bf)); its = bj[pg]
        for idx, e in sorted((v.get('edits') or {}).items(), key=lambda kv: -int(kv[0])):
            if e.get('del'): its.pop(int(idx)); n += 1; continue
            for k in ('x', 'y', 'fs', 'per'):
                if e.get(k) is not None: its[int(idx)][k] = round(e[k], 1) if k in ('x', 'y') else e[k]
            if e.get('text') is not None: its[int(idx)]['text'] = e['text'].replace('\n', '¶'); 
            n += 1
        for a in (v.get('adds') or []):
            its.append(dict(kind=a['kind'], x=round(a['x'], 1), y=round(a['y'], 1), fs=a['fs'], per=a['per'], text=a['text'].replace('\n', '¶'))); n += 1
        json.dump(bj, open(bf, 'w'), ensure_ascii=False, indent=1); continue
    # 題名の箱(tools/title_boxes.json): {"t0": {"x":..,"y":..,"sc":..,"text":"1行ごとに改行"}} 座標は元絵(1024x1536)の値で来るので、完成ページの値に直して書く
    if v.get('titles'):
        tf = '../tools/title_boxes.json'; tj = json.load(open(tf))
        for tid, e in v['titles'].items():
            b = tj[ep][int(tid[1:])]; sc = e.get('sc', 1)
            if 'x' in e: b['x'] = round(56 + e['x'] * K, 1)
            if 'y' in e: b['y'] = round(40 + e['y'] * K, 1)
            if 'text' in e or 'sc' in e:
                tx = e['text'].split('\n') if 'text' in e else [l[0] for l in b['lines']]
                old = [l[1] for l in b['lines']]
                b['lines'] = [[t, round(((old[i] if i < len(old) else old[-1]) * sc), 1)] for i, t in enumerate(tx) if t != '']
            n += 1
        json.dump(tj, open(tf, 'w'), ensure_ascii=False, indent=1)
    # コマの絵の貼り付け(kind=pnl): paste_ops.json に「完成画像名 → 貼る操作」で記録。finish_page.py が元絵に貼ってから網点仕上げをする
    pn = [a for a in (v.get('adds') or []) if a.get('kind') == 'pnl']
    if pn:
        pf = 'paste_ops.json'; pj = json.load(open(pf)) if os.path.exists(pf) else {}
        fin = next(re.search(r'put %s %s (\S+)' % (ep, pg), l).group(1) for l in rb if re.search(r'put %s %s ' % (ep, pg), l) and not l.lstrip().startswith('#'))
        for a in pn:
            se, sp = re.match(r'e(\d+)_p(\d+)', a['src']).groups()
            sfin = next(re.search(r'put %s %s (\S+)' % (se, sp), l).group(1) for l in rb if re.search(r'put %s %s ' % (se, sp), l) and not l.lstrip().startswith('#'))
            sraw = next(re.search(r'(?:\$F|finish_page\.py)\s+(\S+)\s+' + re.escape(sfin) + r'\s', l).group(1) for l in rb if re.search(r'(?:\$F|finish_page\.py)\s+\S+\s+' + re.escape(sfin) + r'\s', l) and not l.lstrip().startswith('#'))
            op = dict(src=sraw, sx=round(a['sx']), sy=round(a['sy']), sw=round(a['sw']), sh=round(a['sh']), x=round(a['x']), y=round(a['y']), w=round(a['w']), h=round(a['h']))
            if op not in pj.setdefault(fin, []): pj[fin].append(op); n += 1
        json.dump(pj, open(pf, 'w'), ensure_ascii=False, indent=1)
        v = dict(v, adds=[a for a in v['adds'] if a.get('kind') != 'pnl'])
    if not (v.get('edits') or v.get('adds') or v.get('screens')): continue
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
    if v.get('screens'):   # スマホ画面の四隅: n番目の phone_screen.py 呼び出しの前に QUAD=... を付ける(あれば置き換える)
        segs = new.split(' && '); cnt = -1
        for si, sg in enumerate(segs):
            if 'phone_screen.py' not in sg: continue
            cnt += 1; q = v['screens'].get(str(cnt))
            if not q: continue
            sg = re.sub(r'QUAD=\S+\s+', '', sg); segs[si] = 'QUAD=' + ','.join(str(round(x, 1)) for x in q) + ' ' + sg.lstrip(); n += 1
        new = ' && '.join(segs)
    txt[li] = new
    if sum(1 for l in txt if 'finish_page.py' in l or '$F ' in l) > 1: print('注意: 同じ行以外にも仕上げがある(帯など)', fn, doc)
for fn, txt in todo.items(): open(fn, 'w').write('\n'.join(txt))
print(n, '個を反映')
