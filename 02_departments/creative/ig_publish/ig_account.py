"""2026-12-30 追加(③の運用会議「プロフィールに来た人がフォローしていないのでは?」の原因調べ):
アカウント全体の数字を Instagram API から取る。リールごとの数字は ig_insights.py。
- プロフィール(名前・自己紹介文・リンク・フォロワー数・投稿数)
- 日ごとの: プロフィール表示数・フォロー/フォロー解除・リーチ(フォロワー/フォロワー外)・再生数
- 見た人(engaged_audience)とフォロワーの年齢・性別(直近30日)
- リールごとの「最初の3秒で飛ばされた割合」(reels_skip_rate)
usage: python3 ig_account.py --account sumaho [--days 45]
出力: 04_analytics/ig-insights/<account>-account-<日付>.md / .json
"""
import argparse, datetime as dt, json, os, sys, urllib.request, urllib.parse, urllib.error

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ap = argparse.ArgumentParser(); ap.add_argument('--account', required=True); ap.add_argument('--days', type=int, default=45)
o = ap.parse_args()
conf = json.load(open(os.path.join(os.path.dirname(__file__), 'accounts.json')))['accounts'][o.account]
P = conf['secret_prefix']; token = (os.environ.get(f'{P}_IG_ACCESS_TOKEN') or '').strip()
if not token: sys.exit(f'{P}_IG_ACCESS_TOKEN がありません')
base = 'https://graph.instagram.com/v27.0'
JST = dt.timezone(dt.timedelta(hours=9))
errors = []

def get(path, params):
    q = dict(params, access_token=token)
    try:
        with urllib.request.urlopen(f'{base}/{path}?' + urllib.parse.urlencode(q), timeout=60) as r: return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors='replace').replace(token, '***')[:300]
        errors.append(f'{path} {params.get("metric", "")}: {msg}'); return {}

prof = get('me', {'fields': 'user_id,username,name,biography,website,followers_count,follows_count,media_count'})
uid = prof.get('user_id') or 'me'

# 日ごと(1日ずつ total_value で取る。follow_type などの内訳つき)
days = []
today = dt.datetime.now(JST).replace(hour=0, minute=0, second=0, microsecond=0)
for i in range(o.days, 0, -1):
    d0 = today - dt.timedelta(days=i); d1 = d0 + dt.timedelta(days=1)
    rng = {'period': 'day', 'metric_type': 'total_value', 'since': int(d0.timestamp()), 'until': int(d1.timestamp())}
    row = {'date': f'{d0:%m/%d}'}
    r = get(f'{uid}/insights', dict(rng, metric='profile_views,accounts_engaged,views'))
    for x in r.get('data', []): row[x['name']] = (x.get('total_value') or {}).get('value')
    r = get(f'{uid}/insights', dict(rng, metric='follows_and_unfollows', breakdown='follow_type'))
    for x in r.get('data', []):
        for b in ((x.get('total_value') or {}).get('breakdowns') or [{}])[0].get('results', []):
            row['follow_' + b['dimension_values'][0].lower()] = b['value']
    r = get(f'{uid}/insights', dict(rng, metric='reach', breakdown='follow_type'))
    for x in r.get('data', []):
        row['reach'] = (x.get('total_value') or {}).get('value')
        for b in ((x.get('total_value') or {}).get('breakdowns') or [{}])[0].get('results', []):
            row['reach_' + b['dimension_values'][0].lower()] = b['value']
    days.append(row)

# 年齢・性別(見た人とフォロワー)
demo = {}
for metric in ('engaged_audience_demographics', 'follower_demographics'):
    for bd in ('age', 'gender'):
        r = get(f'{uid}/insights', {'metric': metric, 'period': 'lifetime', 'timeframe': 'this_month', 'metric_type': 'total_value', 'breakdown': bd})
        for x in r.get('data', []):
            res = ((x.get('total_value') or {}).get('breakdowns') or [{}])[0].get('results', [])
            demo[f'{metric}/{bd}'] = {b['dimension_values'][0]: b['value'] for b in res}

# リールごとの最初の3秒スキップ率
skips = []
r = get('me/media', {'fields': 'id,caption,media_product_type,timestamp', 'limit': 50})
for m in r.get('data', []):
    if m.get('media_product_type') != 'REELS': continue
    x = get(f'{m["id"]}/insights', {'metric': 'reels_skip_rate,views'})
    v = {y['name']: (y.get('values') or [{}])[0].get('value') for y in x.get('data', [])}
    t = dt.datetime.strptime(m['timestamp'], '%Y-%m-%dT%H:%M:%S%z').astimezone(JST)
    skips.append({'date': f'{t:%m/%d %H:%M}', 'cap': (m.get('caption') or '').split('\n')[0][:30].replace('|', '/'), 'views': v.get('views'), 'skip_rate': v.get('reels_skip_rate')})

day = dt.datetime.now(JST).strftime('%Y-%m-%d')
out = os.path.join(ROOT, '04_analytics', 'ig-insights', f'{o.account}-account-{day}.md')
L = [f'# {conf["label"]} アカウント全体の数字({day} 取得・Instagram API)', '', '## プロフィール']
for k in ('username', 'name', 'biography', 'website', 'followers_count', 'follows_count', 'media_count'):
    L.append(f'- {k}: {str(prof.get(k, "")).replace(chr(10), " / ")}')
L += ['', '## 日ごと', '| 日付 | プロフィール表示 | フォロー | 解除 | リーチ | うちフォロワー外 | 再生 | 反応した人 |', '|---|---|---|---|---|---|---|---|']
for d in days:
    L.append(f"| {d['date']} | {d.get('profile_views')} | {d.get('follow_follower')} | {d.get('follow_non_follower')} | {d.get('reach')} | {d.get('reach_non_follower')} | {d.get('views')} | {d.get('accounts_engaged')} |")
L += ['', '※ follows_and_unfollows の内訳は API の仕様で FOLLOWER=フォローした人、NON_FOLLOWER=フォロー解除した人', '', '## 年齢・性別(直近30日)']
for k, v in demo.items(): L.append(f'- {k}: ' + ', '.join(f'{a} {b}' for a, b in sorted(v.items())))
L += ['', '## リールごとの最初の3秒スキップ率', '| 投稿日時 | 1行目 | 再生 | スキップ率 |', '|---|---|---|---|']
for s in skips: L.append(f"| {s['date']} | {s['cap']} | {s['views']} | {s['skip_rate']} |")
if errors: L += ['', '## 取れなかったもの'] + [f'- {e}' for e in errors[:15]]
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
json.dump({'profile': prof, 'days': days, 'demographics': demo, 'skips': skips, 'errors': errors}, open(out.replace('.md', '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n'.join(L[:20])); print('→', out, '/ エラー', len(errors))
