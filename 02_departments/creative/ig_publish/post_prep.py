#!/usr/bin/env python3
"""スマホ用「投稿準備ページ」のデータを作る(2026-12-29 益田さん決定)。

②総合型の7選・③スマホ対策の7選/倍率ランキングは、流行りの邦楽をアプリで付けるため自動投稿しない
(Instagram API は音楽ライブラリの曲を付けられず、下書き保存の機能も無い)。
代わりに、投稿日ごとに「動画を保存」「キャプションをコピー」できるページ(docs/post-prep/)を毎日更新する。

- 割り当て: packs/assign.json に「投稿日 → 台本」を記録し、一度決めた日は変えない。
  start(最初の投稿日)から順に、まだ割り当てていない動画を古い順に入れていく(できた動画が無い種類の日で止まる)。
  ③は accounts.json の cycle(7選→7選→ランキング)で日ごとの種類を決める。cutoff より前に作った動画は使わない(予約済みの分と重ならないように)
- 出力: docs/post-prep/data.json(ページが読む)。過去3日〜割り当て済みの最後の日まで
- 使い方: python3 post_prep.py [--dry-run]
"""
import datetime as dt
import json
import os
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ig_publish as ig  # noqa: E402

ASSIGN = os.path.join(HERE, 'packs', 'assign.json')
OUT = os.path.join(ig.ROOT, 'docs', 'post-prep', 'data.json')
RAW = 'https://raw.githubusercontent.com/masuroom0601-lab/gakugym-ai-vault/main/'
KIND = {'rules7': '7選', 'ranking': '倍率ランキング', 'kenkyu': '大学・学部研究'}
BGM = {'rules7': 'おすすめの流行曲(歌詞つき邦楽)', 'ranking': '10-FEET「第ゼロ感」', 'kenkyu': 'おすすめの流行曲(ナレーションの後ろで小さめに)'}
JST = dt.timezone(dt.timedelta(hours=9))


def main():
    dry = '--dry-run' in sys.argv
    today = dt.datetime.now(JST).date()
    if os.environ.get('IG_TODAY'):
        today = dt.date.fromisoformat(os.environ['IG_TODAY'])
    asg = json.load(open(ASSIGN, encoding='utf-8'))
    posts = []
    for name, st in asg['accounts'].items():
        a = ig.load_conf(name)
        cands, _ = ig.candidates(name, dict(a, start_date=st['cutoff'], mode='auto'), '9999-12-31')
        used = set(st['slots'].values())
        free = [c for c in cands if c[2] not in used]
        cyc = a.get('cycle')
        day = dt.date.fromisoformat(st['start'])
        while str(day) in st['slots']:
            day += dt.timedelta(days=1)
        while day <= today + dt.timedelta(days=60):   # できている動画の分だけ先まで割り当てる
            want = cyc['pattern'][(day - dt.date.fromisoformat(cyc['start'])).days % len(cyc['pattern'])] if cyc else None
            pick = next((c for c in free if want is None or c[5] == want), None)
            if not pick:
                break
            free.remove(pick)
            st['slots'][str(day)] = pick[2]
            day += dt.timedelta(days=1)
        by_rel = {c[2]: c for c in cands}
        for d, rel in sorted(st['slots'].items()):
            if dt.date.fromisoformat(d) < today - dt.timedelta(days=3):
                continue
            c = by_rel.get(rel)
            if not c:   # 台本が消えた・直された等
                continue
            _, _, _, text, video, typ, _ = c
            try:
                cap = ig.caption_of(text)
            except ValueError as e:
                cap = f'(キャプションが見つかりません: {e})'
            posts.append({'date': d, 'account': name, 'label': a['label'], 'kind': KIND.get(typ, typ), 'bgm': BGM.get(typ, ''),
                          'video': RAW + urllib.parse.quote(video), 'file': os.path.basename(video),
                          'caption': cap, 'id': f'{name}:{d}:{os.path.basename(video)}'})
        st['next_unassigned'] = str(day)
        # 2026-12-29: 今日の分の動画を TikTok の下書き(受信箱)にも送る(1日1回。トークン未登録なら何もしない)
        rel_today = st['slots'].get(str(today))
        sent = st.setdefault('tiktok_sent', {})
        if a.get('tiktok') and rel_today and str(today) not in sent and not dry and by_rel.get(rel_today):
            try:
                import tiktok
                tp = tiktok.upload_draft(a['secret_prefix'], os.path.join(ig.ROOT, by_rel[rel_today][4]))
                if tp:
                    sent[str(today)] = tp
                    print(f'{name}: TikTok の下書きに送りました {by_rel[rel_today][4]}')
            except SystemExit as e:
                print(f'::warning::{name}: TikTok の下書きへの送信に失敗: {e}')
        # 2026-12-29 益田さん: TikTok だけ start より前(tiktok_start から)も始める。cutoff より前に作った動画のうち、
        # その日の種類(cycle)で、まだ TikTok に送っていない一番新しいものを送る(インスタは予約済みの期間)
        ts = st.get('tiktok_start')
        if a.get('tiktok') and ts and dt.date.fromisoformat(ts) <= today < dt.date.fromisoformat(st['start']) \
                and str(today) not in sent and not dry:
            want = cyc['pattern'][(today - dt.date.fromisoformat(cyc['start'])).days % len(cyc['pattern'])] if cyc else None
            done = set(st.setdefault('tiktok_early', {}).values())
            early, _ = ig.candidates(name, dict(a, start_date='2026-11-01', mode='auto'), '9999-12-31')
            early = [c for c in early if c[0] < st['cutoff'] and c[2] not in done and c[4]]
            pick = next((c for c in sorted(early, key=lambda c: c[0], reverse=True) if want is None or c[5] == want), None) \
                or next(iter(sorted(early, key=lambda c: c[0], reverse=True)), None)
            if pick:
                try:
                    import tiktok
                    tp = tiktok.upload_draft(a['secret_prefix'], os.path.join(ig.ROOT, pick[4]))
                    if tp:
                        sent[str(today)] = tp
                        st['tiktok_early'][str(today)] = pick[2]
                        print(f'{name}: TikTok の下書きに送りました(先行) {pick[4]}')
                except SystemExit as e:
                    print(f'::warning::{name}: TikTok の下書きへの送信に失敗: {e}')
    # 先行して TikTok に送った③の動画も、キャプションをコピーできるようにページに並べる(直近3日)
    for name, st in asg['accounts'].items():
        a = ig.load_conf(name)
        for d, rel in sorted(st.get('tiktok_early', {}).items()):
            if dt.date.fromisoformat(d) < today - dt.timedelta(days=3):
                continue
            p = os.path.join(ig.ROOT, rel)
            if not os.path.exists(p):
                continue
            t = open(p, encoding='utf-8').read()
            try:
                cap = ig.caption_of(t)
            except ValueError as e:
                cap = f'(キャプションが見つかりません: {e})'
            video = ig.video_of(t) or ''
            typ = 'ranking' if '/ranking/' in rel else 'rules7'
            posts.append({'date': d, 'account': name, 'label': a['label'], 'kind': 'TikTok用 ' + KIND.get(typ, typ),
                          'bgm': BGM.get(typ, ''), 'video': RAW + urllib.parse.quote(video), 'file': os.path.basename(video),
                          'caption': cap, 'id': f'{name}:tt:{d}:{os.path.basename(video)}'})
    # ①④はインスタに自動投稿済み。TikTok の下書きを仕上げるときにキャプションをコピーできるよう、直近3日の投稿を並べる
    for name in ('eiken', 'parents'):
        a = ig.load_conf(name)
        log = ig.load_log(name)
        for rel, e in log.items():
            at = e.get('posted_at', '')[:10]
            if not at or dt.date.fromisoformat(at) < today - dt.timedelta(days=3):
                continue
            p = os.path.join(ig.ROOT, rel)
            if not os.path.exists(p):
                continue
            t = open(p, encoding='utf-8').read()
            try:
                cap = ig.caption_of(t, a.get('credit', ''))
            except ValueError:
                continue
            video = e.get('video') or ig.video_of(t) or ''
            if not video:
                continue
            posts.append({'date': at, 'account': name, 'label': a['label'], 'kind': 'TikTok下書き用(インスタは自動投稿済み)',
                          'bgm': '好きな曲でOK(無しでも可)' if name == 'eiken' else '無し(ナレーション入り)',
                          'video': RAW + urllib.parse.quote(video), 'file': os.path.basename(video), 'caption': cap,
                          'id': f'{name}:{at}:{os.path.basename(video)}'})
    posts.sort(key=lambda p: (p['date'], p['account']))
    data = {'updated': dt.datetime.now(JST).strftime('%Y-%m-%d %H:%M'), 'today': str(today), 'posts': posts}
    print(json.dumps({k: (v if k != 'posts' else [(p['date'], p['account'], p['kind'], p['file']) for p in v]) for k, v in data.items()}, ensure_ascii=False, indent=1))
    if dry:
        return
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(data, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(asg, open(ASSIGN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
