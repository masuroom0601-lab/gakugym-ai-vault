#!/usr/bin/env python3
"""Instagram の各アカウントにリールを1本投稿する(ig-publish.yml から呼ぶ)。2026-12-29 ④の publish.py を4アカウント共通にした。

- 設定: 02_departments/creative/ig_publish/accounts.json(アカウントごとの enabled / mode / start_date / sources)
- 対象: sources の台本(またはキャプションのファイル)のうち、
    ・ファイル名の日付が start_date 以降・今日以前
    ・動画ができている(本文の「- リール動画: <パス>」か「- 動画: `<パス>`」)
    ・まだ投稿していない(posted/<アカウント>.json に無く、frontmatter に posted_at も無い)
    ・mode: approval なら approved: true、auto なら status が review / approved(=校正担当に合格)
      (no_frontmatter の source は、動画がある=合格済み〔倍率ランキングはファクトチェック合格後にしか動画にならない〕とみなす)
  古い順に1本だけ投稿する。1日の上限は max_per_day(既定3)。
- 投稿: Instagram API with Instagram Login のコンテンツ公開(media_type=REELS)
    POST /<IG_USER_ID>/media → status_code が FINISHED になるまで待つ → POST /<IG_USER_ID>/media_publish
    動画・表紙は raw.githubusercontent.com の URL(リポジトリが公開のため)。表紙は <動画>-cover.jpg があれば使う。
- 結果: posted/<アカウント>.json に記録。frontmatter のある台本には posted_at と ig_media_id も書く(コミットはワークフロー側)
- 環境変数: IG_ACCESS_TOKEN(無ければ何もせず正常終了)、IG_USER_ID(省略可。無ければトークンから調べる)、GITHUB_REPOSITORY
- 引数: --account <名前>(必須)/ --dry-run(次に投稿するものを表示するだけ)/ --check(接続確認だけして ig-check/<名前>.md に書く)
        / --prepare(次に投稿するリールの表紙PNGをJPEGにする。Instagram の表紙はJPEGのみ)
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

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
JST = dt.timezone(dt.timedelta(hours=9))


def load_conf(name):
    c = json.load(open(os.path.join(HERE, 'accounts.json'), encoding='utf-8'))
    if name not in c['accounts']:
        raise SystemExit(f'accounts.json にアカウント「{name}」がありません({", ".join(c["accounts"])})')
    a = dict(c['accounts'][name])
    a['graph_version'] = c.get('graph_version', 'v27.0')
    return a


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
    if not m:
        return text
    body = m.group(1)
    for k, v in items.items():
        if re.search(rf'^{k}:', body, re.M):
            body = re.sub(rf'^{k}:.*$', f'{k}: {v}', body, flags=re.M)
        else:
            body += f'\n{k}: {v}'
    return f'---\n{body}\n---\n' + text[m.end():]


def caption_of(text, credit=''):
    m = re.search(r'## 投稿用キャプション[^\n]*\n+```[a-z]*\n(.*?)\n```', text, re.S)
    if not m:
        raise ValueError('「## 投稿用キャプション」のコードブロックが見つかりません')
    cap = m.group(1).strip()
    if credit and not any(n.strip() in cap for n in credit.split(':', 1)[-1].split('・')):   # 声の名前がどれか1つでも書いてあれば足さない
        cap += '\n\n' + credit
    bg = re.search(r'^bgm:\s*(\S+)', text, re.M)   # 2026-12-29: BGM(CC BY)の作者表記が無ければ足す
    if bg and 'Kevin MacLeod' not in cap:
        try:
            bj = json.load(open(os.path.join(ROOT, '02_departments/creative/bgm/tracks.json'), encoding='utf-8'))
            title = next((x['title'] for x in bj['tracks'] if x['file'] == bg.group(1)), bg.group(1))
            cap += '\n' + bj['credit_format'].format(title=title)
        except Exception as e:
            print('BGM の表記を足せませんでした:', e)
    cap = cap.replace('{{BGM}}', '').rstrip()
    if len(cap) > 2200:
        raise ValueError(f'キャプションが2200文字を超えています({len(cap)}文字)')
    tags = re.findall(r'(?<![\w&])#[^\s#]+', cap)
    if len(tags) > 5:   # 2026-12-29 益田さん指示: ハッシュタグは5個。多い分は後ろから外す
        for t in tags[5:]:
            cap = re.sub(r'[ \u3000]?' + re.escape(t) + r'(?![^\s#])', '', cap, count=1)
        cap = re.sub(r'\n{3,}', '\n\n', cap).strip()
    return cap


def comment_of(text, src, a):
    """コメント欄に書き込む一言(2026-12-29 益田さん指示)。台本の「## コメント欄に入れる一言」、無ければ型ごとの既定"""
    m = re.search(r'## コメント欄に入れる一言[^\n]*\n+```[a-z]*\n(.*?)\n```', text, re.S)
    if m:
        line = m.group(1).strip().splitlines()[0].strip() if m.group(1).strip() else ''
        if line and not line.startswith('('):
            return line[:150]
    return (a.get('comment_default') or {}).get(src.get('type', 'reel'), '')


def log_path(name):
    return os.path.join(HERE, 'posted', f'{name}.json')


def load_log(name):
    p = log_path(name)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def video_of(text):
    m = re.search(r'^- (?:リール)?動画: `?([^\s`]+\.mp4)`?', text, re.M)
    return m.group(1) if m else None


def candidates(name, a, today):
    log = load_log(name)
    out = []
    for si, src in enumerate(a['sources']):
        for p in sorted(glob.glob(os.path.join(ROOT, src['drafts']))):
            rel = os.path.relpath(p, ROOT)
            m = re.search(r'(\d{4}-\d{2}-\d{2})', os.path.basename(p))
            if not m or 'sample' in os.path.basename(p):
                continue
            d = m.group(1)
            if d < a.get('start_date', '9999') or d > today or rel in log:
                continue
            text = open(p, encoding='utf-8').read()
            fm = frontmatter(text)
            if fm.get('posted_at'):
                continue
            if fm.get('test') == 'true':   # 2026-12-30: 通し確認用の台本は投稿しない
                continue
            if any(fm.get(k) != v for k, v in src.get('where', {}).items()):   # 例: reel_format が canva_7rules のものだけ
                continue
            v = video_of(text)
            if not v or not os.path.exists(os.path.join(ROOT, v)):
                continue
            if src.get('no_frontmatter'):
                if a.get('mode') == 'approval' and not re.search(r'^approved: true', text, re.M):
                    continue
            elif a.get('mode', 'approval') == 'approval':
                if fm.get('approved') != 'true':
                    continue
            elif fm.get('status') not in ('review', 'approved') and fm.get('approved') != 'true':
                continue
            if fm.get('factcheck') == 'ng':   # 数字の確認に通らなかった台本(④003など)は自動でも出さない
                continue
            if fm.get('video_qa') == 'ng':   # 2026-12-30: 完成動画チェック担当が「出せない」と判定した動画は出さない
                continue
            out.append((d, si, rel, text, v, src.get('type', 'reel'), src))
    out.sort(key=lambda x: (x[0], x[1], x[2]))
    return out, log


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


BGM_DIR = os.path.join(ROOT, '02_departments/creative/bgm')


def bgm_track(use, day):
    """BGMの曲を決める(2026-12-29 益田さん指示: APIでは音楽ライブラリの曲を付けられないため、フリー曲を動画に入れる)。
    use: rules7=日替わりで順番 / ranking=いつも同じ曲"""
    m = json.load(open(os.path.join(BGM_DIR, 'tracks.json'), encoding='utf-8'))
    ts = [t for t in m['tracks'] if t['use'] == use and t.get('ok', True) and os.path.exists(os.path.join(BGM_DIR, 'tracks', t['file']))]
    if not ts:
        raise SystemExit(f'BGM({use})の曲がありません。bgm-fetch.yml を実行してください')
    t = ts[dt.date.fromisoformat(day).toordinal() % len(ts)]
    return t, m['credit_format'].format(title=t['title'])


def mix_bgm(video, track_file, out):
    """動画の音をBGMに差し替える(長さは動画に合わせ、最後0.8秒でフェードアウト)"""
    import subprocess
    v = os.path.join(ROOT, video)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', v], capture_output=True, text=True, check=True).stdout.strip())
    fo = max(0.0, dur - 0.8)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', v, '-stream_loop', '-1', '-i', os.path.join(BGM_DIR, 'tracks', track_file),
                    '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100',
                    '-af', f'afade=t=in:st=0:d=0.2,afade=t=out:st={fo:.2f}:d=0.8,volume=0.85', '-t', f'{dur:.3f}',
                    '-movflags', '+faststart', os.path.join(ROOT, out)], check=True)


def publish_video(base, uid, token, params):
    """動画のコンテナを作り、取り込み完了(FINISHED)を待って公開する。公開した media_id を返す"""
    cid = api('POST', f'{base}/{uid}/media', dict(params, access_token=token))['id']
    print(params['media_type'], 'コンテナ作成:', cid)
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
    return api('POST', f'{base}/{uid}/media_publish', {'access_token': token, 'creation_id': cid})['id']


def creds():
    token = (os.environ.get('IG_ACCESS_TOKEN') or '').strip().strip('"\'')
    uid = (os.environ.get('IG_USER_ID') or '').strip()
    return token, uid


def check(name, a):
    token, uid = creds()
    now = dt.datetime.now(JST).strftime('%Y-%m-%d %H:%M')
    lines = [f'# {a["label"]} Instagram 接続チェック({now} JST)', '']
    p = a['secret_prefix']
    if not token:
        lines.append(f'- NG: Secret({p}_IG_ACCESS_TOKEN)が見つかりません')
    else:
        lines.append(f'- 登録されたトークン: 先頭「{token[:4]}」・{len(token)}文字(本来は IGAA で始まる約160〜200文字)')
        lines.append(f'- 登録されたユーザーID: 先頭「{uid[:4]}」・{len(uid)}文字(本来は 1784… の17桁)')
        try:
            me = api('GET', f'https://graph.instagram.com/{a["graph_version"]}/me', {'access_token': token, 'fields': 'user_id,username,account_type,media_count'})
            lines.append(f'- OK: @{me.get("username")} につながりました(種類: {me.get("account_type")}, 投稿数: {me.get("media_count")})')
            if not uid:
                lines.append(f'- OK: {p}_IG_USER_ID は未登録(省略可。トークンから {me.get("user_id")} を使う)')
            else:
                ok = str(me.get('user_id')) == uid or str(me.get('id')) == uid
                lines.append(f'- OK: {p}_IG_USER_ID が一致' if ok else f'- 注意: {p}_IG_USER_ID が /me の user_id と違います(/me は {me.get("user_id")})。Secret を消すか直してください')
        except SystemExit as e:
            lines.append(f'- NG: {e}')
    lines.append(f'- 設定: enabled={a.get("enabled")} mode={a.get("mode")} start_date={a.get("start_date")}')
    os.makedirs(os.path.join(HERE, 'ig-check'), exist_ok=True)
    open(os.path.join(HERE, 'ig-check', f'{name}.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def audio_audit(name, a):
    """--audio-audit: 直近のリールが Instagram の音楽ライブラリの曲(著作権のある音源)を使っているかを調べる。
    API は曲名を返さないが、音楽ライブラリの曲を付けたリールは media_url が返らない(公式ドキュメントの仕様)ので、その有無で判定する"""
    token, _ = creds()
    lines = [f'# {a["label"]} 過去リールのBGM(音楽ライブラリ使用の有無)', '',
             '| 投稿日 | 種類 | 音楽ライブラリの曲 | キャプション冒頭 |', '|---|---|---|---|']
    if not token:
        lines.append('| - | - | トークン未登録 | - |')
    else:
        r = api('GET', f'https://graph.instagram.com/{a["graph_version"]}/me/media',
                {'access_token': token, 'fields': 'timestamp,media_product_type,media_type,media_url,caption', 'limit': 40})
        for m in r.get('data', []):
            if m.get('media_type') != 'VIDEO':
                continue
            lic = 'なし(元の音声)' if m.get('media_url') else '**あり**'
            cap = (m.get('caption') or '').split('\n')[0][:30].replace('|', '/')
            lines.append(f'| {m.get("timestamp", "")[:10]} | {m.get("media_product_type")} | {lic} | {cap} |')
    os.makedirs(os.path.join(HERE, 'ig-check'), exist_ok=True)
    open(os.path.join(HERE, 'ig-check', f'{name}-audio.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def backfill_comments(name, a):
    """コメント欄の一言がまだ付いていない直近3日の投稿に、一言を付ける(コメント権限を後から足したとき・失敗したときの取り戻し)"""
    if not a.get('comment'):
        return
    token, uid = creds()
    if not token:
        return
    base = f'https://graph.instagram.com/{a["graph_version"]}'
    log = load_log(name)
    since = (dt.datetime.now(JST) - dt.timedelta(days=3)).strftime('%Y-%m-%d')
    todo = {}
    for si, src in enumerate(a['sources']):   # 旧 publish.py で投稿した分(台本の frontmatter にだけ記録がある)も拾う
        for p in glob.glob(os.path.join(ROOT, src['drafts'])):
            rel = os.path.relpath(p, ROOT)
            text = open(p, encoding='utf-8').read()
            fm = frontmatter(text)
            mid = (log.get(rel) or {}).get('ig_media_id') or fm.get('ig_media_id')
            at = (log.get(rel) or {}).get('posted_at') or fm.get('posted_at', '')
            if mid and at[:10] >= since and not (log.get(rel) or {}).get('comment_id'):
                todo[rel] = (mid, at, text, src)
    for rel, (mid, at, text, src) in sorted(todo.items()):
        cm = comment_of(text, src, a)
        if not cm:
            continue
        e = log.setdefault(rel, {'posted_at': at, 'ig_media_id': mid})
        try:
            e['comment_id'] = api('POST', f'{base}/{mid}/comments', {'access_token': token, 'message': cm})['id']
            e['comment'] = cm
            e.pop('comment_error', None)
            print(f'コメント欄に書き込みました(取り戻し): {rel} 「{cm}」')
        except SystemExit as err:
            e['comment_error'] = str(err)[:300]
            print(f'::warning::コメントの書き込みに失敗: {rel} {err}')
    if todo:
        os.makedirs(os.path.dirname(log_path(name)), exist_ok=True)
        json.dump(log, open(log_path(name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def is_holiday(day):
    """土日と日本の祝日(jpholiday が入っていれば祝日も。無ければ土日だけ)"""
    if day.weekday() >= 5:
        return True
    try:
        import jpholiday
        return bool(jpholiday.is_holiday(day))
    except ImportError:
        return False


def post_target(day, pt):
    """2026-12-31 益田さん指示: ①は 1/7 までは毎日 8:00、1/8 からは平日 6:30・休日(土日祝) 8:00 に投稿が終わるようにする"""
    if pt.get('until') and str(day) <= pt['until']:
        hm = pt['until_time']
    else:
        hm = pt['holiday'] if is_holiday(day) else pt['weekday']
    h, m = map(int, hm.split(':'))
    return dt.datetime(day.year, day.month, day.day, h, m, tzinfo=JST)


def main():
    args = sys.argv[1:]
    if '--account' not in args:
        raise SystemExit('--account <名前> を指定してください')
    name = args[args.index('--account') + 1]
    a = load_conf(name)
    if '--check' in args:
        return check(name, a)
    if '--audio-audit' in args:
        return audio_audit(name, a)
    dry, prep = '--dry-run' in args, '--prepare' in args
    if '--backfill-comments' in args:
        return backfill_comments(name, a)
    if not a.get('enabled') and not dry:
        print(f'{a["label"]}: enabled: false なので投稿しません')
        return
    now = dt.datetime.now(JST)
    if os.environ.get('IG_TODAY'):   # 試験用: 日付を指定して「その日なら何を出すか」を見る
        now = dt.datetime.fromisoformat(os.environ['IG_TODAY'] + 'T12:00:00+09:00')
    today = now.strftime('%Y-%m-%d')
    cands, log = candidates(name, a, today)
    posted_today = sum(1 for v in log.values() if v.get('posted_at', '').startswith(today))
    if posted_today >= a.get('max_per_day', 3) and not dry:
        print(f'{a["label"]}: 今日はもう {posted_today} 本投稿したので終わり')
        return
    if a.get('not_before') and not dry and now.strftime('%H:%M') < a['not_before']:   # 2027-01-02: 1日1本のアカウントが、夜中の回で先に出てしまわないように
        print(f'{a["label"]}: {a["not_before"]} より前なので、今回は投稿しません')
        return
    if not cands:
        print(f'{a["label"]}: 投稿するものがありません(mode={a.get("mode")}, start_date={a.get("start_date")})')
        return
    cyc = a.get('cycle')
    if cyc:   # 例: ③は「7選→7選→ランキング」の順に1日1本(start からの日数で今日の種類を決める)
        k = (now.date() - dt.date.fromisoformat(cyc['start'])).days % len(cyc['pattern'])
        want = cyc['pattern'][k]
        cands = [c for c in cands if c[5] == want]
        if not cands:
            print(f'{a["label"]}: 今日の種類({want})で投稿できるものがありません')
            return
        print(f'今日の種類: {want}')
    ahead = False
    if a.get('prepared_ahead'):   # 2026-12-31 益田さん指示: 前日までに作って、まだ投稿していない動画を出す(当日の作成の遅れに左右されない)
        older = [c for c in cands if c[0] < today]
        if older:
            cands = sorted(older, key=lambda c: (c[0], c[2])); ahead = True   # 古いものから順に
        else:
            print('::warning::前日までに作った動画がありません。今日作った動画があればそれを出します')
    if a.get('pick') == 'newest' and not ahead:   # 季節の話題が古くならないよう、新しいものから出す
        cands.sort(key=lambda c: (c[0], c[2]), reverse=True)
    if a.get('post_time') and not dry and not prep and not os.environ.get('IG_NO_WAIT'):   # 2026-12-31: 決めた時刻に投稿が終わるようにする
        target = post_target(now.date(), a['post_time'])
        if now < target - dt.timedelta(minutes=30):
            print(f'{a["label"]}: 投稿時刻 {target:%H:%M} の30分前より早いので、今回は投稿しません')
            return
        wait = (target - dt.timedelta(minutes=a['post_time'].get('lead_min', 7)) - dt.datetime.now(JST)).total_seconds()
        if wait > 0:
            print(f'{a["label"]}: 投稿時刻 {target:%H:%M} に間に合うよう、{int(wait)}秒待ってから投稿します'); sys.stdout.flush(); time.sleep(wait)
    d, _, rel, text, video, _, src = cands[0]
    try:
        cap = caption_of(text, a.get('credit', ''))
    except ValueError as e:
        raise SystemExit(f'{rel}: {e}')
    track = None
    if src.get('bgm'):   # BGM入りの動画(<動画>-bgm.mp4)を投稿する。キャプションの最後に作曲者表記を入れる(CC BY 4.0 の条件)
        track, credit = bgm_track(src['bgm'], d)
        if credit not in cap:
            cap += '\n\n' + credit
        bgm_video = video[:-4] + '-bgm.mp4'
    cover_png, cover_jpg = video[:-4] + '-cover.png', video[:-4] + '-cover.jpg'
    if prep and track and not os.path.exists(os.path.join(ROOT, bgm_video)):
        mix_bgm(video, track['file'], bgm_video)
        print(f'BGM「{track["title"]}」を入れた動画を作りました:', bgm_video)
    if track:
        if not os.path.exists(os.path.join(ROOT, bgm_video)) and not prep:
            raise SystemExit(f'BGM入りの動画がありません({bgm_video})。--prepare を先に実行してください')
        video = bgm_video
    if prep:
        if not os.path.exists(os.path.join(ROOT, cover_jpg)) and os.path.exists(os.path.join(ROOT, cover_png)):
            from PIL import Image
            Image.open(os.path.join(ROOT, cover_png)).convert('RGB').save(os.path.join(ROOT, cover_jpg), quality=90)
            print('表紙をJPEGにしました:', cover_jpg)
        return
    repo = os.environ.get('GITHUB_REPOSITORY', 'masuroom0601-lab/gakugym-ai-vault')
    raw = f'https://raw.githubusercontent.com/{repo}/main/'
    video_url = raw + urllib.parse.quote(video)
    cover_url = raw + urllib.parse.quote(cover_jpg) if os.path.exists(os.path.join(ROOT, cover_jpg)) else None
    print(f'{a["label"]} 次に投稿: {rel}(候補 {len(cands)} 本)' + (f'\nBGM: {track["title"]}' if track else '') + f'\n動画: {video_url}\n表紙: {cover_url}\n--- キャプション ---\n{cap}\n---')
    if dry:
        return
    token, uid = creds()
    if not token:
        print(f'{a["secret_prefix"]}_IG_ACCESS_TOKEN が未登録なので投稿しません')
        return
    base = f'https://graph.instagram.com/{a["graph_version"]}'
    if not uid:   # ユーザーIDの Secret は省略可(トークンから調べる)
        uid = str(api('GET', f'{base}/me', {'access_token': token, 'fields': 'user_id'})['user_id'])
    params = {'media_type': 'REELS', 'video_url': video_url, 'caption': cap, 'share_to_feed': 'true'}
    if cover_url:
        params['cover_url'] = cover_url
    mid = publish_video(base, uid, token, params)
    stamp = dt.datetime.now(JST).strftime('%Y-%m-%dT%H:%M:%S+09:00')
    log[rel] = {'posted_at': stamp, 'ig_media_id': mid, 'video': video}
    if track:
        log[rel]['bgm'] = track['title']
    print(f'リールを投稿しました: {rel} media_id={mid}')
    cm = comment_of(text, src, a) if a.get('comment') else ''
    if cm:   # 2026-12-29 益田さん指示: 投稿直後に、視聴者のコメントを誘う一言を自分のアカウントからコメント欄に入れる
        try:
            cid2 = api('POST', f'{base}/{mid}/comments', {'access_token': token, 'message': cm})['id']
            log[rel]['comment'] = cm
            log[rel]['comment_id'] = cid2
            print(f'コメント欄に書き込みました: {cm}')
        except SystemExit as e:
            log[rel]['comment_error'] = str(e)[:300]
            print(f'::warning::コメントの書き込みに失敗(リールは投稿済み。トークンに instagram_business_manage_comments の権限が要る): {e}')
    if a.get('tiktok'):   # 2026-12-29 益田さん決定: 同じ動画を TikTok の下書き(受信箱)にも送る(曲とキャプションはアプリで)
        try:
            import tiktok
            tp = tiktok.upload_draft(a['secret_prefix'], os.path.join(ROOT, video))
            if tp:
                log[rel]['tiktok_publish_id'] = tp
                print(f'TikTok の下書きに送りました: publish_id={tp}')
        except SystemExit as e:
            log[rel]['tiktok_error'] = str(e)[:300]
            print(f'::warning::TikTok の下書きへの送信に失敗(インスタは投稿済み): {e}')
    if a.get('story'):   # 2026-12-29 益田さん指示: リールを投稿したら、同じ動画をストーリーズにも上げる
        try:
            sid = publish_video(base, uid, token, {'media_type': 'STORIES', 'video_url': video_url})
            log[rel]['story_media_id'] = sid
            print(f'ストーリーズにも投稿しました: media_id={sid}')
        except SystemExit as e:
            log[rel]['story_error'] = str(e)[:300]
            print(f'::warning::ストーリーズへの投稿に失敗(リールは投稿済み): {e}')
    os.makedirs(os.path.dirname(log_path(name)), exist_ok=True)
    json.dump(log, open(log_path(name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if frontmatter(text):
        open(os.path.join(ROOT, rel), 'w', encoding='utf-8').write(set_frontmatter(text, {'posted_at': stamp, 'ig_media_id': mid}))


if __name__ == '__main__':
    main()
