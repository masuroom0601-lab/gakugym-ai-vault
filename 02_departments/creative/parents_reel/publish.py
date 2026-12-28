#!/usr/bin/env python3
"""④保護者向けアカウントのリールを Instagram に1本投稿する(parents-publish.yml から呼ぶ)。

- 設定: 02_departments/parents/posting.yml(mode: approval / auto、enabled、start_date、graph_version)
- 対象: 02_departments/parents/drafts/reel-<日付>-00N.md のうち、
    動画ができていて(「- リール動画: <パス>」)、まだ投稿していない(posted_at が無い)もの。
    approval モードは frontmatter に approved: true があるものだけ、auto モードは status: review のもの。
    古い順(日付→番号)に1本だけ投稿する。
- 投稿: Instagram API with Instagram Login のコンテンツ公開(media_type=REELS)
    POST /<IG_USER_ID>/media → status_code が FINISHED になるまで待つ → POST /<IG_USER_ID>/media_publish
- 結果: 台本の frontmatter に posted_at と ig_media_id を書き足す(コミットはワークフロー側)
- 環境変数: PARENTS_IG_ACCESS_TOKEN, PARENTS_IG_USER_ID(無ければ何もせず正常終了)、GITHUB_REPOSITORY
- 引数: --dry-run(投稿せず、次に投稿する動画とキャプションを表示するだけ)
"""
import datetime as dt
import glob
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
DRAFTS = os.path.join(ROOT, '02_departments/parents/drafts')
CONF = os.path.join(ROOT, '02_departments/parents/posting.yml')
JST = dt.timezone(dt.timedelta(hours=9))


def read_conf():
    c = {}
    for line in open(CONF, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if ':' in line:
            k, v = line.split(':', 1)
            c[k.strip()] = v.strip()
    return c


def frontmatter(text):
    m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    fm = {}
    if m:
        for line in m.group(1).splitlines():
            if ':' in line:
                k, v = line.split(':', 1)
                fm[k.strip()] = v.strip()
    return fm


def set_frontmatter(text, items):
    m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    body = m.group(1)
    for k, v in items.items():
        if re.search(rf'^{k}:', body, re.M):
            body = re.sub(rf'^{k}:.*$', f'{k}: {v}', body, flags=re.M)
        else:
            body += f'\n{k}: {v}'
    return f'---\n{body}\n---\n' + text[m.end():]


def caption_of(text):
    m = re.search(r'## 投稿用キャプション[^\n]*\n+```[a-z]*\n(.*?)\n```', text, re.S)
    if not m:
        raise SystemExit('投稿用キャプションが見つかりません')
    cap = m.group(1).strip()
    if 'VOICEVOX' not in cap:
        cap += '\n\n音声: VOICEVOX:青山龍星'
    if len(cap) > 2200:
        raise SystemExit(f'キャプションが2200文字を超えています({len(cap)}文字)')
    return cap


def candidates(conf, today):
    out = []
    for p in sorted(glob.glob(os.path.join(DRAFTS, 'reel-*.md'))):
        m = re.search(r'reel-(\d{4}-\d{2}-\d{2})-(\d{3})\.md$', p)
        if not m:
            continue
        d = m.group(1)
        if d < conf.get('start_date', '0000') or d > today:
            continue
        text = open(p, encoding='utf-8').read()
        fm = frontmatter(text)
        if fm.get('posted_at'):
            continue
        vm = re.search(r'^- リール動画: (\S+\.mp4)', text, re.M)
        if not vm or not os.path.exists(os.path.join(ROOT, vm.group(1))):
            continue
        if fm.get('status') == 'ng':
            continue
        if conf.get('mode', 'approval') == 'approval':
            if fm.get('approved') != 'true':
                continue
        elif fm.get('status') not in ('review', 'approved') and fm.get('approved') != 'true':
            continue
        out.append((d, m.group(2), p, text, vm.group(1)))
    return out


def api(method, url, params):
    data = urllib.parse.urlencode(params).encode() if method == 'POST' else None
    if method == 'GET':
        url += '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors='replace')
        body = body.replace(params.get('access_token', '###'), '***')
        raise SystemExit(f'Instagram API エラー {e.code}: {body}')


def check():
    """--check: 投稿せずに、トークンとIDで Instagram につながるかだけ確かめて ig-check.md に書く"""
    conf = read_conf()
    token, uid = (os.environ.get('PARENTS_IG_ACCESS_TOKEN') or '').strip().strip('"\''), (os.environ.get('PARENTS_IG_USER_ID') or '').strip()
    now = dt.datetime.now(JST).strftime('%Y-%m-%d %H:%M')
    lines = [f'# ④ Instagram 接続チェック({now} JST)', '']
    if not token or not uid:
        lines.append('- NG: Secret(PARENTS_IG_ACCESS_TOKEN / PARENTS_IG_USER_ID)が見つかりません')
    else:
        lines.append(f'- 登録されたトークン: 先頭「{token[:4]}」・{len(token)}文字(本来は IGAA で始まる約180〜200文字)')
        lines.append(f'- 登録されたユーザーID: 先頭「{uid[:4]}」・{len(uid)}文字(本来は 17841460482124382)')
        base = f'https://graph.instagram.com/{conf.get("graph_version", "v27.0")}'
        try:
            me = api('GET', f'{base}/me', {'access_token': token, 'fields': 'user_id,username,account_type,media_count'})
            lines.append(f'- OK: @{me.get("username")} につながりました(種類: {me.get("account_type")}, 投稿数: {me.get("media_count")})')
            ok_id = str(me.get('user_id')) == uid.strip() or str(me.get('id')) == uid.strip()
            lines.append('- OK: PARENTS_IG_USER_ID が一致' if ok_id else f'- 注意: PARENTS_IG_USER_ID が /me の user_id と違います(/me は {me.get("user_id")} / id {me.get("id")})')
        except SystemExit as e:
            lines.append(f'- NG: {e}')
    out = os.path.join(ROOT, '02_departments/parents/ig-check.md')
    open(out, 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def main():
    if '--check' in sys.argv:
        return check()
    dry = '--dry-run' in sys.argv
    conf = read_conf()
    if conf.get('enabled', 'true') != 'true':
        print('posting.yml で enabled: false になっているので投稿しません')
        return
    today = dt.datetime.now(JST).strftime('%Y-%m-%d')
    cands = candidates(conf, today)
    if not cands:
        print(f'投稿する動画がありません(mode={conf.get("mode")})')
        return
    d, num, path, text, video = cands[0]
    cap = caption_of(text)
    repo = os.environ.get('GITHUB_REPOSITORY', 'masuroom0601-lab/gakugym-ai-vault')
    raw = f'https://raw.githubusercontent.com/{repo}/main/'
    video_url = raw + urllib.parse.quote(video)
    cover = video[:-4] + '-cover.jpg'
    cover_url = raw + urllib.parse.quote(cover) if os.path.exists(os.path.join(ROOT, cover)) else None
    print(f'次に投稿: {os.path.basename(path)}(残り {len(cands) - 1} 本)\n動画: {video_url}\n表紙: {cover_url}\n--- キャプション ---\n{cap}\n---')
    if dry:
        return
    token, uid = (os.environ.get('PARENTS_IG_ACCESS_TOKEN') or '').strip().strip('"\''), (os.environ.get('PARENTS_IG_USER_ID') or '').strip()
    if not token or not uid:
        print('PARENTS_IG_ACCESS_TOKEN / PARENTS_IG_USER_ID が未登録なので投稿しません(手順書: 01_HQ/setup guides/parents-instagram-auto-post-setup.md)')
        return
    base = f'https://graph.instagram.com/{conf.get("graph_version", "v27.0")}'
    params = {'access_token': token, 'media_type': 'REELS', 'video_url': video_url, 'caption': cap, 'share_to_feed': 'true'}
    if cover_url:
        params['cover_url'] = cover_url
    cid = api('POST', f'{base}/{uid}/media', params)['id']
    print('コンテナ作成:', cid)
    status = ''
    for _ in range(20):   # 最大10分待つ
        time.sleep(30)
        st = api('GET', f'{base}/{cid}', {'access_token': token, 'fields': 'status_code,status'})
        status = st.get('status_code', '')
        print('状態:', status, st.get('status', ''))
        if status in ('FINISHED', 'ERROR', 'EXPIRED'):
            break
    if status != 'FINISHED':
        raise SystemExit(f'動画の取り込みが完了しませんでした(status_code={status})')
    mid = api('POST', f'{base}/{uid}/media_publish', {'access_token': token, 'creation_id': cid})['id']
    now = dt.datetime.now(JST).strftime('%Y-%m-%dT%H:%M:%S+09:00')
    open(path, 'w', encoding='utf-8').write(set_frontmatter(text, {'posted_at': now, 'ig_media_id': mid}))
    print(f'投稿しました: {os.path.basename(path)} media_id={mid}')


if __name__ == '__main__':
    main()
