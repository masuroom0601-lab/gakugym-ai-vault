#!/usr/bin/env python3
"""「共通テストまであと〇日」の画像を、①〜④の全アカウントのストーリーズに毎日 9:30 に投稿する(ig-countdown-story.yml から呼ぶ)。

2027-01-02 益田さん指示: リールと同じ動画をストーリーズに上げるのはやめ、ストーリーズの自動投稿はこの画像だけにする。
- 設定: accounts.json の countdown_story(enabled / time / start / until(省略可)/ image / accounts)
- 画像: creative/countdown/daily_classic/countdown-<日付>.png(Instagram は JPEG だけなので --prepare で .jpg を作る)
- 記録: posted/countdown_story.json。記録のあるアカウントには、その日はもう出さない
- 引数: --prepare(今日の JPEG を作る)/ --dry-run(画像の取り込みまで試し、公開しない。日付は IG_TODAY で指定できる)/ なし(投稿)
- 環境変数: <PREFIX>_IG_ACCESS_TOKEN, <PREFIX>_IG_USER_ID(省略可)
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ig_publish as ig  # noqa: E402

LOG = os.path.join(HERE, 'posted', 'countdown_story.json')


def make_container(base, uid, token, url):
    """画像のコンテナを作り、取り込みが終わるのを待つ(ここまでは公開されない)。失敗したら3回まで"""
    for n in range(3):
        try:
            cid = ig.api('POST', f'{base}/{uid}/media', {'media_type': 'STORIES', 'image_url': url, 'access_token': token})['id']
            for _ in range(24):
                st = ig.api('GET', f'{base}/{cid}', {'access_token': token, 'fields': 'status_code'}).get('status_code')
                if st == 'FINISHED':
                    return cid
                if st in ('ERROR', 'EXPIRED'):
                    break
                time.sleep(5)
            raise SystemExit(f'画像の取り込みが終わりませんでした(status_code={st})')
        except (SystemExit, OSError) as e:
            err = e
            print(f'画像の取り込みに失敗({n + 1}回目): {e}')
            if n < 2:
                time.sleep(20)
    raise SystemExit(str(err))


def main():
    dry, prep = '--dry-run' in sys.argv, '--prepare' in sys.argv
    conf = json.load(open(os.path.join(HERE, 'accounts.json'), encoding='utf-8'))
    c = conf['countdown_story']
    now = dt.datetime.now(ig.JST)
    today = os.environ.get('IG_TODAY') if (dry or prep) and os.environ.get('IG_TODAY') else now.strftime('%Y-%m-%d')
    if not c.get('enabled') or not c['start'] <= today <= c.get('until', '9999-12-31'):
        print(f'{today}: 投稿する期間ではありません(enabled={c.get("enabled")}、{c["start"]}〜{c.get("until", "期限なし")})')
        return 0
    png = c['image'].format(date=today)
    jpg = png[:-4] + '.jpg'
    if prep:
        if not os.path.exists(os.path.join(ig.ROOT, jpg)):
            from PIL import Image
            Image.open(os.path.join(ig.ROOT, png)).convert('RGB').save(os.path.join(ig.ROOT, jpg), quality=92)
            print('JPEG を作りました:', jpg)
        return 0
    log = json.load(open(LOG, encoding='utf-8')) if os.path.exists(LOG) else {}
    day = log.get(today, {})
    todo = [n for n in c['accounts'] if dry or not (day.get(n, {}).get('media_id') or day.get(n, {}).get('uncertain'))]
    if not todo:
        print(f'{today}: 全アカウントに投稿済みです')
        return 0
    h, m = map(int, c['time'].split(':'))
    target = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if not dry:
        if now < target - dt.timedelta(minutes=40):
            print(f'{c["time"]} の40分前より早いので、今回は投稿しません')
            return 0
        wait = (target - dt.timedelta(minutes=3) - now).total_seconds()
        if wait > 0:
            print(f'{int(wait)}秒待ちます'); sys.stdout.flush(); time.sleep(wait)
    url = f'https://raw.githubusercontent.com/{os.environ.get("GITHUB_REPOSITORY", "masuroom0601-lab/gakugym-ai-vault")}/main/' + urllib.parse.quote(jpg)
    base = f'https://graph.instagram.com/{conf["graph_version"]}'
    ready, failed = [], []
    for n in todo:   # 先に全アカウントの画像を取り込ませておき、時刻になったら続けて公開する
        a = conf['accounts'][n]
        token = (os.environ.get(a['secret_prefix'] + '_IG_ACCESS_TOKEN') or '').strip().strip('"\'')
        uid = (os.environ.get(a['secret_prefix'] + '_IG_USER_ID') or '').strip()
        try:
            if not token:
                raise SystemExit('アクセストークンが未登録です')
            if not uid:
                uid = str(ig.api('GET', f'{base}/me', {'access_token': token, 'fields': 'user_id'})['user_id'])
            if dry:   # 投稿の権限が無いとここで失敗する
                ig.api('GET', f'{base}/{uid}/content_publishing_limit', {'access_token': token, 'fields': 'quota_usage'})
                live = ig.api('GET', f'{base}/{uid}/stories', {'access_token': token, 'fields': 'media_type,timestamp'}).get('data', [])
                print(f'{a["label"]}: いま出ているストーリーズ {len(live)}件', [(s.get('media_type'), s.get('timestamp')) for s in live])
            ready.append((n, a, token, uid, make_container(base, uid, token, url)))
            print(f'{a["label"]}: 準備OK')
        except (SystemExit, OSError) as e:
            failed.append(n)
            day[n] = {'error': str(e)[:300]}
            print(f'::warning::{a["label"]}: 準備に失敗: {e}')
    if dry:
        print(f'試しの確認: {len(ready)}/{len(todo)} アカウントで投稿の準備ができました(公開はしていません)')
        return 1 if failed else 0
    wait = (target - dt.datetime.now(ig.JST)).total_seconds()
    if wait > 0:
        time.sleep(wait)
    for n, a, token, uid, cid in ready:
        try:
            mid = ig.api('POST', f'{base}/{uid}/media_publish', {'access_token': token, 'creation_id': cid})['id']
            day[n] = {'media_id': mid, 'posted_at': dt.datetime.now(ig.JST).strftime('%Y-%m-%dT%H:%M:%S+09:00')}
            print(f'{a["label"]}: ストーリーズに投稿しました media_id={mid}')
        except SystemExit as e:   # Instagram がはっきり断った。予備の回でやり直す
            # 5xx は「断られたが実は公開済み」のことがあるので、二重投稿を避けてやり直さない
            failed.append(n)
            day[n] = {'error': str(e)[:300], 'uncertain': 'エラー 5' in str(e)}
            print(f'::warning::{a["label"]}: 公開に失敗: {e}')
        except OSError as e:
            failed.append(n)
            day[n] = {'error': str(e)[:300], 'uncertain': True}
            print(f'::warning::{a["label"]}: 公開できたか分かりません(二重投稿を避けるため、やり直しません): {e}')
    log[today] = day
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    json.dump(log, open(LOG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
