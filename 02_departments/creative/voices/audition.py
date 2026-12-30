"""聴き比べ動画を作る(AivisSpeech Engine が動いている所で)。
python3 audition.py 出力.mp4 … audition_candidates.json の声を全部入れ、1人ずつ「番号・名前」を画面に出して同じせりふを読ませてつなぐ"""
import json, os, subprocess, sys, tempfile, urllib.parse, urllib.request, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.environ.get("AIVIS_URL", "http://127.0.0.1:10101")
C = json.load(open(os.path.join(HERE, "audition_candidates.json"), encoding="utf-8"))
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
def get(p): return json.load(urllib.request.urlopen(A + p))
def install(u):
    b = "----" + uuid.uuid4().hex
    body = f"--{b}\r\nContent-Disposition: form-data; name=\"url\"\r\n\r\nhttps://api.aivis-project.com/v1/aivm-models/{u}/download?model_type=AIVMX\r\n--{b}--\r\n".encode()
    urllib.request.urlopen(urllib.request.Request(A + "/aivm_models/install", data=body, method="POST", headers={"Content-Type": "multipart/form-data; boundary=" + b}), timeout=900)
items = [("女性", n, u) for n, u in C["female"].items()] + [("男性", n, u) for n, u in C["male"].items()]
have = {s["name"] for s in get("/speakers")}  # 長い名前(dopoiro さん)にも合うよう、下で startswith も見る
for _, n, u in items:
    if n not in have:
        try: install(u); print("入れた", n)
        except Exception as e: print("失敗", n, e)
sp = {s["name"]: s for s in get("/speakers")}
tmp = tempfile.mkdtemp(); parts = []
for i, (g, n, _) in enumerate(items, 1):
    s = sp.get(n) or next((v for k, v in sp.items() if k.startswith(n)), None)
    if not s: print("いない", n); continue
    sid = s["styles"][0]["id"]
    q = json.load(urllib.request.urlopen(urllib.request.Request(f"{A}/audio_query?speaker={sid}&text={urllib.parse.quote(C['line'])}", method="POST")))
    wav = os.path.join(tmp, f"{i}.wav")
    open(wav, "wb").write(urllib.request.urlopen(urllib.request.Request(f"{A}/synthesis?speaker={sid}", data=json.dumps(q).encode(), headers={"Content-Type": "application/json"})).read())
    txt = os.path.join(tmp, f"{i}.txt"); open(txt, "w", encoding="utf-8").write(f"{i}. {n}\n({g})")
    mp4 = os.path.join(tmp, f"{i}.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=0x1d2b53:s=720x1280:r=30", "-i", wav, "-af", "apad=pad_dur=0.6,loudnorm=I=-14",
                    "-vf", f"drawtext=fontfile={FONT}:textfile={txt}:fontcolor=white:fontsize=72:line_spacing=24:x=(w-text_w)/2:y=(h-text_h)/2",
                    "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", mp4], check=True)
    parts.append(mp4)
lst = os.path.join(tmp, "l.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", sys.argv[1]], check=True)
print("ok", sys.argv[1], len(parts), "人")
