#!/usr/bin/env python3
"""英単語語呂合わせ(平面アイコン版)を、台本から1本の MP4 にする。
2026-12-30 益田さん決定: 語呂合わせシリーズはこの型(型メモ: 02_departments/x_threads/goro_kata_memo.md)。
台本の書き方: 02_departments/creative/goro_reel/flat/FLAT_FORMAT.md

使い方: python3 build.py 台本(.md の ```json か .json) 出力.mp4
要るもの: VOICEVOX(VV_URL 既定 127.0.0.1:50021)、AivisSpeech(AIVIS_URL 既定 127.0.0.1:10101)、
         Piper(PIPER_BIN / PIPER_MODEL)、ffmpeg、Node.js 22.19+(npx hyperframes)
手順は .claude/skills/ の hyperframes-animation / ffmpeg-cut / whisper-caption のとおり:
  声を1つずつ作る → 各声の前後と 0.3 秒超の間を詰める → 0.3 秒未満の間でつなぐ(=字幕の時刻が決まる)
  → HyperFrames の HTML を作って書き出す → 音の大きさ -14 LUFS・最後の言葉の 0.1 秒後で切る → 確かめる
"""
import html, json, math, os, re, shutil, subprocess, sys, tempfile, urllib.parse, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
VV = os.environ.get("VV_URL", "http://127.0.0.1:50021")
AIVIS = os.environ.get("AIVIS_URL", "http://127.0.0.1:10101")
NARRATOR = ("青山龍星", "ノーマル")          # 落ち着いた声・少し速め(2026-12-30 益田さん)
SPEED = 1.08
HIT_SPEED = 1.4
HF = "hyperframes@0.10.82"
FPS = 30
GAP = {"lead": 0.10, "after_word": 0.22, "line": 0.26, "band": 0.26, "hit": 0.22}
COLS_X = [650, 530]                         # 縦書きの列(右→左)。SNS の右側ボタンをよける
COL_MAX = 6                                  # 1列の文字数


def sh(*a, **k):
    return subprocess.run(a, check=True, capture_output=True, text=True, **k)


def dur(f):
    return float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f).stdout)


def load_script(p):
    t = open(p, encoding="utf-8").read()
    if p.endswith(".md"):
        m = re.search(r"```json\s*\n(.*?)\n```", t, re.S)
        if not m:
            raise SystemExit("台本に ```json のブロックがありません")
        t = m.group(1)
    return json.loads(t)


def norm_line(x):
    return x if isinstance(x, dict) else {"t": x}


def validate(S):
    err = []
    for k in ("level", "word", "mean", "goro", "scenes", "female", "end_svg"):
        if not S.get(k):
            err.append(f"{k} がない")
    G = S.get("goro") or {}
    for k in ("line", "hit", "mean_part"):
        if not G.get(k):
            err.append(f"goro.{k} がない")
    if G.get("hit") and G.get("line") and G["hit"] not in G["line"]:
        err.append("goro.hit が goro.line に入っていない")
    if G.get("mean_part") and G.get("line") and G["mean_part"] not in G["line"]:
        err.append("goro.mean_part が goro.line に入っていない")
    if len(G.get("line", "")) > 11:
        err.append("goro.line は11文字まで(帯に1行で入れる)")
    sc = S.get("scenes") or []
    if not 2 <= len(sc) <= 3:
        err.append("scenes は2〜3場面")
    for i, s in enumerate(sc):
        if not s.get("svg"):
            err.append(f"scenes[{i}].svg がない")
        ls = [norm_line(x) for x in s.get("lines", [])]
        if not 1 <= len(ls) <= 3:
            err.append(f"scenes[{i}].lines は1〜3つ")
        for l in ls:
            cols = l["t"].split("/")
            if len(cols) > 2:
                err.append(f"「{l['t']}」: 縦の列は2つまで")
            for c in cols:
                if len(c) > COL_MAX:
                    err.append(f"「{c}」: 1列は{COL_MAX}文字まで")
    fe = S.get("female") or {}
    if len(fe.get("t", "")) > 8:
        err.append("female.t(吹き出し)は8文字まで")
    for k, v in [("end_svg", S.get("end_svg", ""))] + [(f"scenes[{i}].svg", s.get("svg", "")) for i, s in enumerate(sc)]:
        if re.search(r"<script|on\w+=|href=|xlink:href|<image|<foreignObject", v or "", re.I):
            err.append(f"{k}: script・リンク・画像・外部読み込みは使えない(図形だけで描く)")
    if err:
        raise SystemExit("台本チェックで不合格:\n- " + "\n- ".join(err))


# ---------------- 声 ----------------
_aivis_sp = None


def tts_vv(text, out, speed=SPEED, stress=None, speaker=NARRATOR):
    sp = json.load(urllib.request.urlopen(VV + "/speakers"))
    s = next(x for x in sp if x["name"] == speaker[0])
    sid = next((y["id"] for y in s["styles"] if y["name"] == speaker[1]), s["styles"][0]["id"])
    q = json.load(urllib.request.urlopen(urllib.request.Request(f"{VV}/audio_query?speaker={sid}&text=" + urllib.parse.quote(text), method="POST")))
    q.update(speedScale=speed, prePhonemeLength=0.03, postPhonemeLength=0.05)
    if stress:   # 英単語の強く読む所に合わせて、音の部分のモーラを高く・少し長く
        ms = [m for ap in q["accent_phrases"] for m in ap["moras"]]
        v = [m for m in ms if m["pitch"] > 0]
        if v:
            b = sum(m["pitch"] for m in v) / len(v)
            for j, m in enumerate(ms):
                if m["pitch"] > 0:
                    m["pitch"] = b + (0.55 if j + 1 in stress else -0.25)
                if j + 1 in stress:
                    m["vowel_length"] *= 1.3
    raw = out + ".raw.wav"
    open(raw, "wb").write(urllib.request.urlopen(urllib.request.Request(f"{VV}/synthesis?speaker={sid}", data=json.dumps(q).encode(), headers={"Content-Type": "application/json"})).read())
    sh("ffmpeg", "-y", "-i", raw, "-ar", "48000", "-ac", "1", out)


def tts_aivis(text, out, name, style):
    global _aivis_sp
    G = json.load(open(os.path.join(ROOT, "02_departments/creative/voices/goro_voices.json"), encoding="utf-8"))
    if _aivis_sp is None:
        _aivis_sp = json.load(urllib.request.urlopen(AIVIS + "/speakers"))
    if not any(s["name"].startswith(name) for s in _aivis_sp):
        b = "----" + uuid.uuid4().hex
        body = f'--{b}\r\nContent-Disposition: form-data; name="url"\r\n\r\nhttps://api.aivis-project.com/v1/aivm-models/{G["models"][name]}/download?model_type=AIVMX\r\n--{b}--\r\n'.encode()
        urllib.request.urlopen(urllib.request.Request(AIVIS + "/aivm_models/install", data=body, method="POST", headers={"Content-Type": "multipart/form-data; boundary=" + b}), timeout=900)
        _aivis_sp = json.load(urllib.request.urlopen(AIVIS + "/speakers"))
    s = next(x for x in _aivis_sp if x["name"].startswith(name))
    st = next((y for y in s["styles"] if y["name"] == style), s["styles"][0])
    q = json.load(urllib.request.urlopen(urllib.request.Request(f"{AIVIS}/audio_query?speaker={st['id']}&text=" + urllib.parse.quote(text), method="POST")))
    raw = out + ".raw.wav"
    open(raw, "wb").write(urllib.request.urlopen(urllib.request.Request(f"{AIVIS}/synthesis?speaker={st['id']}", data=json.dumps(q).encode(), headers={"Content-Type": "application/json"})).read())
    sh("ffmpeg", "-y", "-i", raw, "-ar", "48000", "-ac", "1", out)


def tts_en(word, out):
    raw = out + ".raw.wav"
    subprocess.run([os.environ["PIPER_BIN"], "--model", os.environ["PIPER_MODEL"], "--length_scale", "1.1", "--output_file", raw], input=word.encode(), check=True, capture_output=True)
    sh("ffmpeg", "-y", "-i", raw, "-ar", "48000", "-ac", "1", out)


def tighten(src, out, gain_to=None):
    """ffmpeg-cut: 前後の無音を取り、中の 0.3 秒より長い間を 0.3 秒(前後 0.15 秒ずつ)に詰める。"""
    trim = out + ".trim.wav"
    sh("ffmpeg", "-y", "-i", src, "-af", "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.02,areverse,"
       "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.03,areverse", trim)
    o = subprocess.run(["ffmpeg", "-i", trim, "-af", "silencedetect=noise=-40dB:d=0.3", "-f", "null", "-"], capture_output=True, text=True).stderr
    ss = [float(x) for x in re.findall(r"silence_start: ([-0-9.]+)", o)]
    se = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", o)]
    D = dur(trim)
    keep, cur = [], 0.0
    for a, b in zip(ss, se):
        keep.append((cur, max(0.0, a) + 0.15)); cur = b - 0.15
    keep.append((cur, D))
    f = "".join(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS[a{i}];" for i, (a, b) in enumerate(keep)) + "".join(f"[a{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=0:a=1"
    if gain_to is not None:
        mv = float(re.search(r"mean_volume: ([-0-9.]+)", subprocess.run(["ffmpeg", "-i", trim, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr).group(1))
        f += f",volume={gain_to - mv:.1f}dB"
    sh("ffmpeg", "-y", "-i", trim, "-filter_complex", f + "[o]", "-map", "[o]", "-ar", "48000", "-ac", "1", out)
    return dur(out)


# ---------------- HTML ----------------
def vt_html(cid, start, length, x, text, track):
    return f'<div id="{cid}" class="clip vt abs" data-start="{start:.3f}" data-duration="{length:.3f}" data-track-index="{track}" style="left:{x}px"><span>{html.escape(text)}</span></div>'


def build_html(S, T, total, credit):
    G = S["goro"]
    sc = S["scenes"]
    E = html.escape
    parts, anims = [], []
    # 場面
    for i, s in enumerate(sc):
        a, b = T["scene"][i]
        arrow = ""
        if i == 0 and s.get("arrow"):
            x, y = s["arrow"]
            arrow = f'<svg id="arrow0" class="abs" style="left:{x - 40}px;top:{y - 40}px" width="200" height="200" viewBox="0 0 220 220"><path d="M200 200 L70 70 L70 130 M70 70 L130 70" fill="none" stroke="#1d1d1d" stroke-width="44" stroke-linecap="round" stroke-linejoin="round"/><path d="M200 200 L70 70 L70 130 M70 70 L130 70" fill="none" stroke="#e60033" stroke-width="26" stroke-linecap="round" stroke-linejoin="round"/></svg>'
            anims.append('tl.fromTo("#arrow0", { x: 30, y: 30, opacity: 0 }, { x: 0, y: 0, opacity: 1, duration: 0.25, ease: "power2.out" }, 0.05);')
            anims.append('tl.to("#arrow0", { x: 12, y: 12, duration: 0.3, yoyo: true, repeat: 3, ease: "sine.inOut" }, 0.3);')
            anims.append(f'tl.to("#arrow0", {{ opacity: 0, duration: 0.15 }}, {min(1.55, b - 0.2):.3f});')
        parts.append(f'<div id="scene{i}" class="clip scene abs" data-start="{a:.3f}" data-duration="{b - a:.3f}" data-track-index="0"><svg id="art{i}" class="abs art" style="left:0;top:0" width="1080" height="1920" viewBox="0 0 1080 1920">{s["svg"]}</svg>{arrow}</div>')
        # その場面の物を出す: data-at="N"(N 番目のセリフ)の物は、そのセリフの声に合わせてはずんで出る
        for j, t0 in enumerate(T["lines"][i]):
            if f'data-at="{j}"' not in s["svg"]:
                continue
            anims.append(f'tl.fromTo("#art{i} [data-at=\\"{j}\\"]", {{ scale: 0.3, opacity: 0, transformOrigin: "50% 50%", transformBox: "fill-box" }}, {{ scale: 1, opacity: 1, duration: 0.35, ease: "back.out(2.4)" }}, {t0[0]:.3f});')
        if 'sway' in s["svg"]: anims.append(f'tl.fromTo("#art{i} .sway", {{ rotation: -4, transformOrigin: "50% 100%", transformBox: "fill-box" }}, {{ rotation: 4, duration: 0.5, yoyo: true, repeat: {max(1, int((b - a) / 0.5))}, ease: "sine.inOut" }}, {a:.3f});')
    # 最初の字幕(英単語 → 意味)
    w0, w1 = T["word"]; m0, m1 = T["mean"]
    parts.append(f'<div id="c1" class="clip cap abs" data-start="0" data-duration="{m0 - 0.02:.3f}" data-track-index="3"><span>{E(S["word"])}</span></div>')
    parts.append(f'<div id="c2" class="clip cap ja abs" data-start="{m0 - 0.02:.3f}" data-duration="{T["first_line"] - m0:.3f}" data-track-index="3"><span>{E(S["mean"])}</span></div>')
    anims += ['pop("#c1 span", 0);', f'pop("#c2 span", {m0 - 0.02:.3f});']
    # セリフの縦書き(1つのセリフ = 1〜2列。新しいセリフで前の列を消す)
    n = 0
    for i, s in enumerate(sc):
        ls = [norm_line(x) for x in s["lines"]]
        for j, l in enumerate(ls):
            cols = l["t"].split("/")
            starts = T["cols"][i][j]
            end = T["line_end"][i][j]
            for k, c in enumerate(cols):
                st = starts[k] - 0.02
                parts.append(vt_html(f"v{n}", st, end - st, COLS_X[k], c, 3 + k))
                anims.append(f'pop("#v{n} span", {st:.3f});')
                n += 1
    # 吹き出し(女声)
    f0, f1 = T["female"]
    parts.append(f'''<div id="bubble" class="clip abs" data-start="{f0 - 0.02:.3f}" data-duration="{T['band'] - (f0 - 0.02):.3f}" data-track-index="1" style="left:0;top:0;width:1080px;height:1920px">
<svg id="bubbleShape" class="abs" style="left:120px;top:690px" width="660" height="260" viewBox="0 0 660 260"><path d="M40 10 H620 a30 30 0 0 1 30 30 V150 a30 30 0 0 1 -30 30 H290 L255 245 L240 180 H40 a30 30 0 0 1 -30 -30 V40 a30 30 0 0 1 30 -30 z" fill="#ffffff" stroke="#1d1d1d" stroke-width="8" stroke-linejoin="round"/></svg>
<div id="bubbleText" class="abs" style="left:130px;top:735px;width:640px;text-align:center;font-size:{min(76, int(600 / max(1, len(S['female']['t']))))}px;font-weight:900;color:#1d1d1d;line-height:1">{E(S['female']['t'])}</div></div>''')
    last = len(sc) - 1
    lsvg = sc[last]["svg"]
    anims.append(f'tl.fromTo("#bubbleShape, #bubbleText", {{ scale: 0.3, opacity: 0, transformOrigin: "35% 100%" }}, {{ scale: 1, opacity: 1, duration: 0.3, ease: "back.out(2.4)" }}, {f0 - 0.02:.3f});')
    if "hide-on-bubble" in lsvg: anims.append(f'tl.to("#art{last} .hide-on-bubble", {{ opacity: 0, duration: 0.15 }}, {f0 - 0.17:.3f});')
    if "shake" in lsvg: anims.append(f'tl.fromTo("#art{last} .shake", {{ x: 0 }}, {{ x: 8, duration: 0.06, yoyo: true, repeat: 7, ease: "none" }}, {f0 + 0.03:.3f});')
    if "on-bubble" in lsvg.replace("hide-on-bubble", ""): anims.append(f'tl.fromTo("#art{last} .on-bubble", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25 }}, {f0 + 0.03:.3f});')
    # 締めの帯
    bs = T["band"]
    line = G["line"]; hit = G["hit"]; mp = G["mean_part"]
    i_hit = line.index(hit)
    pre, rest = line[:i_hit], line[i_hit + len(hit):]
    rest_h = E(rest).replace(E(mp), f'<span class="hl">{E(mp)}</span>', 1) if mp in rest else E(rest)
    pre_h = E(pre).replace(E(mp), f'<span class="hl">{E(mp)}</span>', 1) if mp in pre else E(pre)
    fs = min(72, int(630 / max(1, len(line))))
    parts.append(f'''<div id="sceneEnd" class="clip scene abs" data-start="{bs:.3f}" data-duration="{total - bs:.3f}" data-track-index="0">
<svg id="artEnd" class="abs" style="left:0;top:0" width="1080" height="1920" viewBox="0 0 1080 1920">{S["end_svg"]}</svg>
<div id="band" class="abs"></div>
<div id="bandtext" class="abs" style="font-size:{fs}px">{pre_h}<span id="hit">{E(hit)}<i id="ul1" class="ul"></i><i id="ul2" class="ul" style="top:calc(100% + 18px)"></i><b id="engl">{E(S["word"])}</b></span>{rest_h}</div></div>''')
    l0 = T["band_line"][0]; h1 = T["hit1"][0]; h2 = T["hit2"][0]; e0 = T["en"][0]
    anims += [f'tl.fromTo("#band", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.2, ease: "power1.out" }}, {bs:.3f});',
              f'tl.fromTo("#bandtext", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.05 }}, {l0 - 0.02:.3f});',
              f'tl.fromTo("#ul1", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.3, ease: "power2.out" }}, {h1 - 0.02:.3f});',
              f'tl.fromTo("#ul2", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.3, ease: "power2.out" }}, {h2 - 0.02:.3f});',
              f'tl.fromTo("#engl", {{ scale: 0.3, opacity: 0, transformOrigin: "0% 100%" }}, {{ scale: 1, opacity: 1, duration: 0.3, ease: "back.out(2)" }}, {e0 - 0.02:.3f});']
    tpl = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    return (tpl.replace("{{VOICE_DUR}}", f"{T['voice_dur']:.3f}").replace("{{TOTAL}}", f"{total:.3f}").replace("{{LEVEL}}", E(S["level"])).replace("{{WORD}}", E(S["word"]))
            .replace("{{MEAN}}", E(S["mean"])).replace("{{WORD_FS}}", str(min(112, int(540 / (0.62 * max(1, len(S["word"]))))))).replace("{{MEAN_FS}}", str(min(64, int(520 / max(1, len(S["mean"]) + 2))))).replace("{{CREDIT}}", E(credit)).replace("{{PARTS}}", "\n".join(parts))
            .replace("{{ANIMS}}", "\n      ".join(anims)))


def main(src, out):
    S = load_script(src)
    validate(S)
    G = S["goro"]
    work = tempfile.mkdtemp(prefix="goroflat-")
    proj = os.path.join(work, "proj"); os.makedirs(os.path.join(proj, "assets"))
    # ---- 声を順に作る(種類, 文, ファイル) ----
    seq = []   # (key, gap_before, file)
    def add(key, gap, maker):
        f = os.path.join(work, f"{len(seq):02d}.wav"); raw = f + ".a.wav"; maker(raw)
        tighten(raw, f, gain_to=(-21.0 if key == "female" else -24.0))
        seq.append((key, gap, f))
    add("word", GAP["lead"], lambda f: tts_en(S["word"], f))
    add("mean", GAP["after_word"], lambda f: tts_vv(S.get("mean_yomi") or S["mean"], f))
    for i, s in enumerate(S["scenes"]):
        for j, l in enumerate([norm_line(x) for x in s["lines"]]):
            yomi = (l.get("yomi") or l["t"]).split("/")
            for k, c in enumerate(yomi):
                add(("col", i, j, k), GAP["line"], lambda f, c=c: tts_vv(c, f))
    fe = S["female"]
    fem_name = fe.get("voice", "ほのか")
    try:
        add("female", GAP["line"], lambda f: tts_aivis(fe.get("yomi") or fe["t"], f, fem_name, fe.get("style", "ノーマル")))
    except Exception as e:
        if os.environ.get("ALLOW_VV_FEMALE"):   # この会話の環境(AivisSpeech が無い)での試し用だけ
            print("注意: AivisSpeech が使えないので VOICEVOX の女声で代用:", e)
            fem_name = None
            seq_f = os.path.join(work, "fem.raw.wav")
            add("female", GAP["line"], lambda f: tts_vv(fe.get("yomi") or fe["t"], f, speed=1.0, speaker=("春日部つむぎ", "ノーマル")))
        else:
            raise
    add("band_line", GAP["band"], lambda f: tts_vv(G.get("line_yomi") or G["line"], f))
    add("hit1", GAP["hit"], lambda f: tts_vv(G.get("hit_yomi") or G["hit"], f, speed=HIT_SPEED))
    add("hit2", GAP["hit"], lambda f: tts_vv(G.get("hit_yomi") or G["hit"], f, speed=HIT_SPEED, stress=G.get("hit_stress") or None))
    add("en", GAP["hit"], lambda f: tts_en(S["word"], f))
    # ---- つなぐ(間は全部 0.3 秒未満なので、ここで時刻が決まる) ----
    t, pos, inp = 0.0, {}, []
    for key, gap, f in seq:
        t += gap; d = dur(f); pos[key] = (round(t, 3), round(t + d, 3)); t += d
        inp += ["-f", "lavfi", "-t", f"{gap:.3f}", "-i", "anullsrc=r=48000:cl=mono", "-i", f]
    last_end = t
    total = math.floor((last_end + 0.1) * FPS) / FPS
    n = len(seq) * 2
    voice = os.path.join(proj, "assets", "voice.wav")
    sh("ffmpeg", "-y", *inp, "-filter_complex", "".join(f"[{j}:a]" for j in range(n)) + f"concat=n={n}:v=0:a=1[a]", "-map", "[a]", voice)
    # ---- 時刻表 ----
    T_voice_dur = dur(voice)
    sc = S["scenes"]
    T = {"voice_dur": T_voice_dur, "word": pos["word"], "mean": pos["mean"], "female": pos["female"], "band_line": pos["band_line"], "hit1": pos["hit1"], "hit2": pos["hit2"], "en": pos["en"]}
    T["lines"], T["cols"], T["line_end"] = [], [], []
    for i, s in enumerate(sc):
        ls = [norm_line(x) for x in s["lines"]]
        T["lines"].append([pos[("col", i, j, 0)] for j in range(len(ls))])
        T["cols"].append([[pos[("col", i, j, k)][0] for k in range(len((l.get("yomi") or l["t"]).split("/")))] for j, l in enumerate(ls)])
    starts = [T["lines"][i][0][0] for i in range(len(sc))]
    T["first_line"] = starts[0] - 0.02
    T["band"] = round(pos["band_line"][0] - 0.2, 3)
    T["scene"] = []
    for i in range(len(sc)):
        a = 0.0 if i == 0 else round(starts[i] - 0.05, 3)
        b = T["band"] if i == len(sc) - 1 else round(starts[i + 1] - 0.05, 3)
        T["scene"].append((a, b))
        if not 1.5 <= b - a <= 4.6:
            print(f"注意: 場面{i + 1} が {b - a:.1f} 秒(型は2〜4秒)")
    for i, s in enumerate(sc):
        ls = [norm_line(x) for x in s["lines"]]
        ends = []
        for j in range(len(ls)):
            nxt = T["lines"][i][j + 1][0] - 0.02 if j + 1 < len(ls) else (T["female"][0] - 0.02 if i == len(sc) - 1 else T["scene"][i][1])
            ends.append(round(nxt, 3))
        T["line_end"].append(ends)
    # ---- クレジット ----
    credit = "音声: VOICEVOX:" + NARRATOR[0]
    if fem_name:
        credit += f" / AivisSpeech:{fem_name}"
        if fem_name in ("ほのか", "わかな", "すみれ", "れな", "かりん", "さつき", "もえ"):
            credit += "(声は x.com/dopoiro のAI)"
    else:
        credit += "・春日部つむぎ"
    credit += " / 英語の発音: Piper(LJSpeech)"
    bgm = S.get("bgm") or "fluffing-a-duck.mp3"
    tracks = json.load(open(os.path.join(ROOT, "02_departments/creative/bgm/tracks.json"), encoding="utf-8"))
    title = next((x["title"] for x in tracks["tracks"] if x["file"] == bgm), bgm)
    screen_credit = credit + " / " + tracks["credit_format"].format(title=title)
    # ---- HTML ----
    open(os.path.join(proj, "index.html"), "w", encoding="utf-8").write(build_html(S, T, total, screen_credit))
    open(os.path.join(proj, "hyperframes.json"), "w").write(json.dumps({"name": "goro-flat"}))
    shutil.copy(os.path.join(ROOT, "02_departments/creative/bgm/tracks", bgm), os.path.join(proj, "assets", "bgm.mp3"))
    gsap = os.environ.get("GSAP_JS") or os.path.join(HERE, "node_modules/gsap/dist/gsap.min.js")
    shutil.copy(gsap, os.path.join(proj, "assets", "gsap.min.js"))
    # ---- 確かめる(HyperFrames の check) → 書き出し ----
    chk = subprocess.run(["npx", "-y", HF, "check"], cwd=proj, capture_output=True, text=True)
    print("\n".join(l for l in chk.stdout.splitlines() if "⚠" in l or "✖" in l or "error(s)" in l))
    errs = sum(int(x) for x in re.findall(r"(\d+) error\(s\)", chk.stdout))
    if errs:
        raise SystemExit(f"HyperFrames check でエラー {errs} 件")
    if re.search(r"outside_safe_zone|container_overflow", chk.stdout):
        print("注意: 文字が画面の安全な範囲から出ている所がある(上の ⚠ を見る)")
    r = subprocess.run(["npx", "-y", HF, "render", "--output", os.path.join(work, "render.mp4")], cwd=proj, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-3000:], r.stderr[-3000:]); raise SystemExit("書き出しに失敗")
    frames = int(round(total * FPS))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sh("ffmpeg", "-y", "-i", os.path.join(work, "render.mp4"), "-frames:v", str(frames), "-t", f"{total:.4f}",
       "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,volume=1.3dB", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS), "-crf", "18",
       "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", "-shortest", out)
    # ---- 最後の確かめ: 長さ・最後の言葉のあとの余り・0.3 秒超の無音(声だけで見る)----
    o = subprocess.run(["ffmpeg", "-i", voice, "-af", "silencedetect=noise=-38dB:d=0.31", "-f", "null", "-"], capture_output=True, text=True).stderr
    long_sil = [float(x) for x in re.findall(r"silence_duration: ([0-9.]+)", o)]
    D = dur(out)
    print(f"長さ {D:.2f}秒 / 最後の言葉の終わり {last_end:.2f}秒 → 余り {D - last_end:.2f}秒 / 0.3秒超の無音 {long_sil or 'なし'}")
    print("字幕の時刻(声の始まり): " + ", ".join(f"{k if isinstance(k, str) else 'セリフ'}={v[0]:.2f}" for k, v in pos.items()))
    print("クレジット: " + credit)
    if not 7.0 <= D <= 14.5:
        raise SystemExit(f"長さが型(9〜13秒前後)から外れている: {D:.2f}")
    shutil.rmtree(work, ignore_errors=True) if not os.environ.get("KEEP_WORK") else print("作業フォルダ:", work)
    print("ok", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
