"""台本(.md の json か .json)で使う AivisSpeech の声のモデルだけを AivisSpeech Engine に入れる。
使い方: python3 install_aivis.py 台本 [台本 ...]   (AIVIS_URL 既定 http://127.0.0.1:10101)"""
import json, os, re, sys, urllib.request, uuid
HERE = os.path.dirname(os.path.abspath(__file__))
AIVIS = os.environ.get("AIVIS_URL", "http://127.0.0.1:10101")
G = json.load(open(os.path.join(HERE, "goro_voices.json"), encoding="utf-8"))

def script(p):
    t = open(p, encoding="utf-8").read()
    if p.endswith(".md"):
        m = re.search(r"```json\s*\n(.*?)\n```", t, re.S); t = m.group(1) if m else "{}"
    return json.loads(t)

need = set()
for p in sys.argv[1:]:
    S = script(p); goro = bool(S.get("goro"))
    vs = [S.get("narrator") or ""]
    if goro: vs += [G.get("goro_narrator", "")] + [v[0] for v in G.get("goro_pair", {}).values()]
    for d in (S.get("cast") or {}).values():
        if d.get("voice"): vs.append(d["voice"])
        look = d.get("look", "boy"); v = (goro and G.get("goro_humans", {}).get(look)) or G["voices"].get(look)
        if v: vs.append(v[0])
    need |= {v.split(":")[1] for v in vs if v.startswith("aivis:")}

have = {s["name"] for s in json.load(urllib.request.urlopen(AIVIS + "/speakers"))}
for name in sorted(n for n in need if not any(h == n or h.startswith(n) for h in have)):
    u = G["models"].get(name)
    if not u: print("モデル UUID が goro_voices.json に無い:", name); continue
    b = "----" + uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"url\"\r\n\r\nhttps://api.aivis-project.com/v1/aivm-models/{u}/download?model_type=AIVMX\r\n--{b}--\r\n").encode()
    r = urllib.request.Request(AIVIS + "/aivm_models/install", data=body, method="POST", headers={"Content-Type": "multipart/form-data; boundary=" + b})
    try: urllib.request.urlopen(r, timeout=600); print("入れた:", name)
    except Exception as e: print("失敗:", name, e)
print("使う AivisSpeech の声:", ", ".join(sorted(need)) or "なし")
