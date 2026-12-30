"""完成動画チェック担当(video-qa.yml)の下ごしらえ。動画ごとに、チェック用の材料を作る。
python3 video_qa_prep.py 出力フォルダ 台本.md=動画.mp4 [台本.md=動画.mp4 ...]
作るもの(動画ごとに 出力フォルダ/<番号>/):
  cover.jpg     … 最初の画面(表紙)
  sheet-*.jpg   … 1.5秒ごとの画面を 4×3 に並べた一覧(左上→右下の順。各コマの左上に秒数)
  zone-*.jpg    … 同じ一覧に、Instagram の UI で隠れる場所(review/safe_zone.json)を赤く重ねたもの
  transcript.txt… 声の聞き取り(faster-whisper small・日本語。聞き取りの間違いも混ざる)
  info.txt      … 長さ・音の大きさ(LUFS)・台本のパス
"""
import os, subprocess, sys, json
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
model = None
def sh(*a): return subprocess.run(a, capture_output=True, text=True)
index = []
for i, pair in enumerate(sys.argv[2:], 1):
    draft, video = pair.split("=", 1)
    d = os.path.join(out, str(i)); os.makedirs(d, exist_ok=True)
    if not os.path.exists(video):
        open(os.path.join(d, "info.txt"), "w").write(f"台本: {draft}\n動画: {video}\n動画がありません\n"); index.append((draft, video, d)); continue
    dur = float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video).stdout.strip() or 0)
    lufs = next((l.split("I:")[1].strip() for l in sh("ffmpeg", "-nostats", "-i", video, "-af", "ebur128", "-f", "null", "-").stderr.splitlines() if l.strip().startswith("I:")), "?")
    sh("ffmpeg", "-loglevel", "error", "-y", "-ss", "0.3", "-i", video, "-frames:v", "1", "-vf", "scale=720:-1", os.path.join(d, "cover.jpg"))
    sh("ffmpeg", "-loglevel", "error", "-y", "-i", video, "-vf",
       f"fps=1/1.5,scale=360:-1,drawtext=fontfile={FONT}:text='%{{pts\\:hms}}':x=6:y=6:fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=4x3",
       os.path.join(d, "sheet-%02d.jpg"))
    # 2026-12-30 益田さん指示: Instagram の UI で隠れる場所(review/safe_zone.json)を赤い枠で重ねた一覧も作る。文字・絵が枠に入っていないかを見る
    SZ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "safe_zone.json"), encoding="utf-8"))
    k = 360 / SZ["W"]
    boxes = ",".join(f"drawbox=x={int(z['x0']*k)}:y={int(z['y0']*k)}:w={int((z['x1']-z['x0'])*k)}:h={int((z['y1']-z['y0'])*k)}:color=red@0.28:t=fill" for z in SZ["zones"])
    sh("ffmpeg", "-loglevel", "error", "-y", "-i", video, "-vf",
       f"fps=1/1.5,scale=360:-1,{boxes},drawtext=fontfile={FONT}:text='%{{pts\\:hms}}':x=6:y=6:fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=4x3",
       os.path.join(d, "zone-%02d.jpg"))
    lay = video[:-4] + ".layout.json"
    zone_txt = "(描画時の記録なし。zone-*.jpg を目で見て判断)"
    if os.path.exists(lay):
        iss = json.load(open(lay, encoding="utf-8")).get("issues", [])
        zone_txt = "なし" if not iss else "\n".join(f"- [{x['level']}] {x['t0']}〜{x['t1']}秒 {x['what']} → {x['zone']}" for x in iss)
    sh("ffmpeg", "-loglevel", "error", "-y", "-i", video, "-ar", "16000", "-ac", "1", os.path.join(d, "a.wav"))
    try:
        if model is None:
            from faster_whisper import WhisperModel
            model = WhisperModel("small", device="cpu", compute_type="int8")
        import wave, numpy as np   # faster-whisper の音声読み込み(PyAV)は版の組み合わせで失敗するので、WAV を自分で読む
        w = wave.open(os.path.join(d, "a.wav")); pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        segs, _ = model.transcribe(pcm, language="ja", vad_filter=False)
        tr = "\n".join(f"[{s.start:5.1f}-{s.end:5.1f}] {s.text.strip()}" for s in segs)
    except Exception as e:
        tr = f"(聞き取りに失敗: {e})"
    os.remove(os.path.join(d, "a.wav"))
    open(os.path.join(d, "transcript.txt"), "w", encoding="utf-8").write(tr + "\n")
    open(os.path.join(d, "info.txt"), "w", encoding="utf-8").write(f"台本: {draft}\n動画: {video}\n長さ: {dur:.1f}秒\n音の大きさ: {lufs}(目安 -14 LUFS 前後)\nInstagram の隠れる場所との重なり(描画時の自動チェック。ng は文字、warn はキャラ・物・名札):\n{zone_txt}\n")
    index.append((draft, video, d))
with open(os.path.join(out, "index.txt"), "w", encoding="utf-8") as f:
    for draft, video, d in index: f.write(f"{d}\t{draft}\t{video}\n")
print(open(os.path.join(out, "index.txt"), encoding="utf-8").read())
