#!/usr/bin/env python3
"""TikTok の下書き(受信箱)に動画を送る(2026-12-29 益田さん決定)。

TikTok の Content Posting API は、アプリ審査(App Audit)に通るまで直接の公開投稿ができない(本人だけに見える非公開になる)。
審査なしで使える「Upload(受信箱へ送る)」で、毎日の動画を各アカウントの TikTok の下書きに送る。
益田さんは TikTok アプリの通知を開き、流行りの曲を付け、キャプション(投稿準備ページでコピー)を貼って投稿する。
※ Upload ではキャプションを一緒に送れない(TikTok の仕様)。

- 認証: TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET(アプリ共通)と、アカウントごとの <PREFIX>_TIKTOK_REFRESH_TOKEN(365日有効)。
  実行のたびにリフレッシュトークンから24時間有効のアクセストークンを取り直す
- 送り方: POST /v2/post/publish/inbox/video/init/(FILE_UPLOAD)→ 返ってきた upload_url に動画を PUT
- 使い方(単体): python3 tiktok.py --account eiken --video <動画のパス> [--dry-run]
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = 'https://open.tiktokapis.com'


def _req(method, url, data=None, headers=None, raw=None):
    h = dict(headers or {})
    body = raw
    if data is not None:
        if h.get('Content-Type', '').startswith('application/json'):
            body = json.dumps(data).encode()
        else:
            body = urllib.parse.urlencode(data).encode()
            h.setdefault('Content-Type', 'application/x-www-form-urlencoded')
    req = urllib.request.Request(url, data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            txt = r.read().decode() or '{}'
            return json.loads(txt) if txt.strip().startswith('{') else {}
    except urllib.error.HTTPError as e:
        raise SystemExit(f'TikTok API エラー {e.code}: {e.read().decode(errors="replace")[:500]}')


def access_token(prefix):
    key, sec = os.environ.get('TIKTOK_CLIENT_KEY', '').strip(), os.environ.get('TIKTOK_CLIENT_SECRET', '').strip()
    rt = os.environ.get(f'{prefix}_TIKTOK_REFRESH_TOKEN', '').strip() or (os.environ.get('TIKTOK_REFRESH_TOKEN', '').strip() if os.environ.get('TIKTOK_ACCOUNT_PREFIX', prefix) == prefix else '')
    if not (key and sec and rt):
        return None
    r = _req('POST', f'{API}/v2/oauth/token/', {'client_key': key, 'client_secret': sec, 'grant_type': 'refresh_token', 'refresh_token': rt})
    if not r.get('access_token'):
        raise SystemExit(f'TikTok のトークン更新に失敗: {str(r)[:300]}')
    # 2026-12-30: TikTok は更新のたびに新しいリフレッシュトークンを返し、古いものは使えなくなる。
    # 新しいものを GitHub の Secret に書き戻す(GH_SECRETS_PAT = Secrets の読み書きだけ許可したトークン が必要)
    new = r.get('refresh_token', '')
    if new and new != rt:
        print(f'::add-mask::{new}')
        name = f'{prefix}_TIKTOK_REFRESH_TOKEN' if os.environ.get(f'{prefix}_TIKTOK_REFRESH_TOKEN') else 'TIKTOK_REFRESH_TOKEN'
        pat, repo = os.environ.get('GH_SECRETS_PAT', ''), os.environ.get('GITHUB_REPOSITORY', '')
        if pat and repo:
            import subprocess
            p = subprocess.run(['gh', 'secret', 'set', name, '--repo', repo, '--body', new], env=dict(os.environ, GH_TOKEN=pat), capture_output=True, text=True)
            print(f'TikTok: 新しいリフレッシュトークンを {name} に保存しました' if p.returncode == 0 else f'::warning::TikTok: 新しいリフレッシュトークンを保存できませんでした: {p.stderr[:200]}')
        else:
            print(f'::warning::TikTok: 新しいリフレッシュトークンが発行されましたが、GH_SECRETS_PAT が無いため保存できません。次回はトークンが使えなくなります')
    return r['access_token']


def upload_draft(prefix, video_path):
    """動画を TikTok の下書き(受信箱)に送り、publish_id を返す。トークン未登録なら None"""
    tok = access_token(prefix)
    if not tok:
        print(f'TikTok({prefix}): トークン未登録のため送らない')
        return None
    size = os.path.getsize(video_path)
    init = _req('POST', f'{API}/v2/post/publish/inbox/video/init/',
                {'source_info': {'source': 'FILE_UPLOAD', 'video_size': size, 'chunk_size': size, 'total_chunk_count': 1}},
                {'Authorization': f'Bearer {tok}', 'Content-Type': 'application/json; charset=UTF-8'})
    d = init.get('data') or {}
    if not d.get('upload_url'):
        raise SystemExit(f'TikTok の送信準備に失敗: {str(init)[:300]}')
    _req('PUT', d['upload_url'], raw=open(video_path, 'rb').read(),
         headers={'Content-Type': 'video/mp4', 'Content-Length': str(size), 'Content-Range': f'bytes 0-{size - 1}/{size}'})
    pid = d.get('publish_id')
    for _ in range(10):   # 受信箱に届いたか確かめる(最大約2分)
        time.sleep(12)
        st = _req('POST', f'{API}/v2/post/publish/status/fetch/', {'publish_id': pid},
                  {'Authorization': f'Bearer {tok}', 'Content-Type': 'application/json; charset=UTF-8'})
        s = (st.get('data') or {}).get('status', '')
        print('TikTok 状態:', s)
        if s in ('SEND_TO_USER_INBOX', 'PUBLISH_COMPLETE'):
            break
        if s == 'FAILED':
            raise SystemExit(f'TikTok の取り込みに失敗: {str(st)[:300]}')
    return pid


if __name__ == '__main__':
    a = sys.argv[1:]
    acc, video = a[a.index('--account') + 1], a[a.index('--video') + 1]
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ig_publish as ig
    conf = ig.load_conf(acc)
    if '--dry-run' in a:
        print('TikTok に送る予定:', video, '/ prefix', conf['secret_prefix'])
    else:
        print('publish_id:', upload_draft(conf['secret_prefix'], os.path.join(ig.ROOT, video) if not os.path.isabs(video) else video))
