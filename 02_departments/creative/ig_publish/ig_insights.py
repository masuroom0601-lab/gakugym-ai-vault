"""2026-12-30 追加: 自分のアカウントのリールの数字(再生・リーチ・保存・シェア・平均視聴)を Instagram API から直接取る。
vidIQ のクレジットが切れていても、自分のアカウントの数字は取れる。
usage: python3 ig_insights.py --account eiken [--limit 80]
環境変数: <PREFIX>_IG_ACCESS_TOKEN(ig-insights.yml が渡す)
出力: 04_analytics/ig-insights/<account>-<日付>.md と、サムネイル(表紙)の縮小画像 04_analytics/ig-insights/thumbs/<account>/<日付>-<id>.jpg
"""
import argparse, datetime as dt, json, os, sys, urllib.request, urllib.parse, urllib.error, subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))

ap = argparse.ArgumentParser(); ap.add_argument('--account', required=True); ap.add_argument('--limit', type=int, default=80); ap.add_argument('--no-thumbs', action='store_true')
o = ap.parse_args()
conf = json.load(open(os.path.join(os.path.dirname(__file__), 'accounts.json')))['accounts'][o.account]
P = conf['secret_prefix']; token = (os.environ.get(f'{P}_IG_ACCESS_TOKEN') or '').strip()
if not token: sys.exit(f'{P}_IG_ACCESS_TOKEN がありません')
base = 'https://graph.instagram.com/v27.0'

def get(url, params):
    q = dict(params, access_token=token)
    try:
        with urllib.request.urlopen(url + '?' + urllib.parse.urlencode(q), timeout=60) as r: return json.loads(r.read().decode())
    except urllib.error.HTTPError as e: return {'error': e.read().decode(errors='replace').replace(token, '***')[:300]}

items, url, params = [], f'{base}/me/media', {'fields': 'id,caption,media_type,media_product_type,timestamp,like_count,comments_count,permalink,thumbnail_url', 'limit': 50}
while url and len(items) < o.limit:
    r = get(url, params)
    if 'error' in r: sys.exit('一覧の取得に失敗: ' + r['error'])
    items += r.get('data', []); url = (r.get('paging') or {}).get('next'); params = {}
    if url: url, _, qs = url.partition('?'); params = {k: v[0] for k, v in urllib.parse.parse_qs(qs).items() if k != 'access_token'}
items = items[:o.limit]
JST = dt.timezone(dt.timedelta(hours=9))
rows, err1 = [], None
tdir = os.path.join(ROOT, '04_analytics', 'ig-insights', 'thumbs', o.account); os.makedirs(tdir, exist_ok=True)
for m in items:
    t = dt.datetime.strptime(m['timestamp'], '%Y-%m-%dT%H:%M:%S%z').astimezone(JST)
    ins = {}
    if m.get('media_product_type') == 'REELS':
        r = get(f'{base}/{m["id"]}/insights', {'metric': 'views,reach,saved,shares,total_interactions,ig_reels_avg_watch_time'})
        if 'error' in r: err1 = err1 or r['error']
        for x in r.get('data', []): ins[x['name']] = (x.get('values') or [{}])[0].get('value', x.get('total_value', {}).get('value'))
    cap = (m.get('caption') or '').split('\n')[0][:40].replace('|', '/')
    th = ''
    if m.get('thumbnail_url') and not o.no_thumbs:
        f = os.path.join(tdir, f'{t:%Y-%m-%d}-{m["id"]}.jpg')
        if not os.path.exists(f):
            try:
                raw = f + '.raw'; urllib.request.urlretrieve(m['thumbnail_url'], raw)
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-vf', 'scale=270:-2', '-q:v', '4', f], check=True); os.remove(raw)
            except Exception as e: f = ''
        th = os.path.relpath(f, ROOT) if f else ''
    w = ins.get('ig_reels_avg_watch_time')
    rows.append({'date': f'{t:%m/%d %H:%M}', 'type': m.get('media_product_type'), 'cap': cap, 'views': ins.get('views'), 'reach': ins.get('reach'), 'likes': m.get('like_count'),
                 'comments': m.get('comments_count'), 'saved': ins.get('saved'), 'shares': ins.get('shares'), 'avg_watch_s': round(w / 1000, 1) if isinstance(w, (int, float)) else None,
                 'url': m.get('permalink'), 'thumb': th})
day = dt.datetime.now(JST).strftime('%Y-%m-%d')
out = os.path.join(ROOT, '04_analytics', 'ig-insights', f'{o.account}-{day}.md')
L = [f'# {conf["label"]} リールの数字({day} 取得・Instagram API)', '', '| 投稿日時 | 種類 | 1行目 | 再生 | リーチ | いいね | コメ | 保存 | シェア | 平均視聴(秒) |', '|---|---|---|---|---|---|---|---|---|---|']
for r in rows: L.append(f"| {r['date']} | {r['type']} | [{r['cap']}]({r['url']}) | {r['views']} | {r['reach']} | {r['likes']} | {r['comments']} | {r['saved']} | {r['shares']} | {r['avg_watch_s']} |")
if err1: L += ['', '※ 数字(insights)の取得エラー: ' + err1]
open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
json.dump(rows, open(out.replace('.md', '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n'.join(L[:12])); print('...', len(rows), '件 →', out)
