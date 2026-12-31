#!/usr/bin/env python3
"""①英検アカウントの今日の投稿が「英検クイズ」か「爆速英単語」かを返す(2026-11-14追加、益田さん指示)。

2つのリールを1日おきに交互に投稿する。2026-11-14(クイズ)を起点に、
偶数日目=quiz、奇数日目=vocab。日付はJSTで判定する。

使い方: python3 post_kind.py [YYYY-MM-DD]  → その日に投稿する種類(quiz / goro / vocab)
      python3 post_kind.py --make [YYYY-MM-DD] → その日に作る種類(2027-01-01 からは明日投稿する種類)
"""
import datetime as dt, sys

START = dt.date(2026, 11, 14)  # この日は英検クイズ


# 2026-12-21 週次提案3(益田さん採用): 2週間だけ爆速英単語を週4本・クイズを週3本にする試行。
# 月・水・金・日=vocab、火・木・土=quiz。2027-01-05からは元の交互に戻る(1/5はquiz)
TRIAL_START = dt.date(2026, 12, 22)
TRIAL_END = dt.date(2027, 1, 4)


# 2026-12-29 益田さん決定: ①の Instagram 自動投稿(2026-12-31〜、1日1本)を「クイズ→クイズ→爆速英単語」の3日サイクルにする。
# 作る日もそれに合わせる(2026-12-31=quiz, 1/1=quiz, 1/2=vocab, …)。この日以降は上の試行・交互より優先する
CYCLE_START = dt.date(2026, 12, 31)
# 2026-12-30 益田さん決定: 新シリーズ「英単語語呂合わせ」を足して「クイズ→語呂→爆速英単語」の3日周期に(12/31=quiz, 1/1=goro, 1/2=vocab)
CYCLE = ["quiz", "goro", "vocab"]


def kind(day):
    if day >= CYCLE_START:
        return CYCLE[(day - CYCLE_START).days % 3]
    if TRIAL_START <= day <= TRIAL_END:
        return "quiz" if day.weekday() in (1, 3, 5) else "vocab"
    return "quiz" if (day - START).days % 2 == 0 else "vocab"


# 2026-12-31 益田さん指示: 投稿は「前日までに作った動画」を出す(当日の作成が遅れても投稿時刻を守るため)。
# そこで 2027-01-01 からは、その日に作るのは「明日投稿する種類」にする(1/1 に作るのは 1/2 の vocab)。
# 1/1 の goro は 12/31 に先に作っておく(x-threads-daily-draft を kind=goro で手動実行)。
AHEAD_FROM = dt.date(2027, 1, 1)


def make_kind(day):
    """その日に作る種類(=明日投稿する種類)"""
    return kind(day + dt.timedelta(days=1)) if day >= AHEAD_FROM else kind(day)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--make"]
    d = dt.date.fromisoformat(a[0]) if a else (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date()
    print(make_kind(d) if "--make" in sys.argv else kind(d))
