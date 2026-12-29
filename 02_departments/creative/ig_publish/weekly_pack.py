#!/usr/bin/env python3
"""予約投稿パックを作る(2026-12-29 益田さん決定)。

②総合型の7選・③スマホ対策の7選/倍率ランキングは、流行りの邦楽をアプリで付けるため自動投稿せず、
益田さんが週1回まとめてアプリで予約投稿する。そのための「1週間分の動画+キャプション+投稿日の割り当て」を作る。

- 対象: accounts.json の manual_weekly_pack: true のアカウント(sources の台本のうち、校正に合格して動画ができたもの)
- まだパックに入れていないもの(packs/state.json の packed に無いもの)で、cutoff 以降の日付のものを古い順に使う
- 投稿日: state の next_date から days 日分。cycle があれば日ごとに種類を決める(③: 7選→7選→ランキング)
- 出力: packs/<アカウント>-<最初の投稿日>.md(日ごとに 動画のパス・GitHubのリンク・キャプション)。state を更新
- 使い方: python3 weekly_pack.py --account sumaho [--days 7] [--dry-run]
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ig_publish as ig  # noqa: E402

STATE = os.path.join(HERE, 'packs', 'state.json')
REPO = 'masuroom0601-lab/gakugym-ai-vault'


def main():
    args = sys.argv[1:]
    name = args[args.index('--account') + 1]
    days = int(args[args.index('--days') + 1]) if '--days' in args else 7
    dry = '--dry-run' in args
    a = ig.load_conf(name)
    st_all = json.load(open(STATE, encoding='utf-8'))
    st = st_all[name]
    a2 = dict(a, start_date=st['cutoff'], mode='auto')
    far = '9999-12-31'
    cands, _ = ig.candidates(name, a2, far)
    cands = [c for c in cands if c[2] not in st['packed']]
    start = dt.date.fromisoformat(st['next_date'])
    cyc = a.get('cycle')
    lines = [f'# {a["label"]} 予約投稿パック({start} 〜 {start + dt.timedelta(days=days - 1)})', '',
             'アプリで「リール」→ 動画を選ぶ → **音楽(おすすめの流行曲。倍率ランキングは第ゼロ感)** → キャプションを貼る →',
             '「ストーリーズでもシェア」をオン → 詳細設定から日時を予約、の順で1本ずつ。', '']
    used, slots = [], []
    for i in range(days):
        day = start + dt.timedelta(days=i)
        want = None
        if cyc:
            want = cyc['pattern'][(day - dt.date.fromisoformat(cyc['start'])).days % len(cyc['pattern'])]
        pick = next((c for c in cands if c not in used and (want is None or c[5] == want)), None)
        if not pick:
            slots.append((day, want, None))
            continue
        used.append(pick)
        slots.append((day, want, pick))
    for day, want, pick in slots:
        kind = {'rules7': '7選', 'ranking': '倍率ランキング'}.get(want or (pick[5] if pick else ''), want or '7選')
        lines.append(f'## {day.strftime("%m/%d")}({"月火水木金土日"[day.weekday()]}) {kind}')
        if not pick:
            lines += ['', '(この種類のできた動画がまだありません。前後の日と入れ替えるか、この日はお休みにしてください)', '']
            continue
        d, _, rel, text, video, _, _ = pick
        try:
            cap = ig.caption_of(text)
        except ValueError as e:
            cap = f'(キャプションが見つかりません: {e})'
        lines += ['', f'- 動画: `{video}`(作成日 {d})',
                  f'- ダウンロード: https://github.com/{REPO}/raw/main/{video}',
                  f'- 台本: `{rel}`', '', '```', cap, '```', '']
    out = os.path.join(HERE, 'packs', f'{name}-{start}.md')
    text_out = '\n'.join(lines) + '\n'
    print(text_out)
    if dry:
        return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(text_out)
    st['packed'] += [p[2] for p in used]
    st['next_date'] = str(start + dt.timedelta(days=days))
    st['last_pack'] = os.path.relpath(out, ig.ROOT)
    json.dump(st_all, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('パックを書きました:', os.path.relpath(out, ig.ROOT), '/ 動画:', ' '.join(p[4] for p in used))


if __name__ == '__main__':
    main()
