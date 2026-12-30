# Watch(bradautomates/claude-video)をこのリポジトリで使うためのメモ(2026-12-30)

益田さんの指示: **動画を外に送らない**設定。`WATCH_ENGINE=local`(Google に送らない)・文字起こしは `whisperx`(ローカル。Groq/OpenAI に送らない)。
`~/.config/watch/.env` に GEMINI/GROQ/OPENAI のキーは入れない。

## クラウドのセッションで入れ直す手順(コンテナが新しくなると消えるため)
1. `pip install "yt-dlp[default,curl-cffi]"` と `python3 .claude/skills/watch/scripts/setup.py --engine local`
2. WhisperX: この環境では download.pytorch.org がつながらないので、torch は PyPI から入れる
   `uv venv ~/.cache/watch/whisperx-venv --python 3.12` → `uv pip install --python ~/.cache/watch/whisperx-venv/bin/python torch==2.8.0 torchaudio==2.8.0 whisperx==3.8.6`
3. Hugging Face の xet 転送(cas-server.xethub.hf.co)がつながらないので `export HF_HUB_DISABLE_XET=1` を付けて動かす
4. 音声区間の検出(silero-vad)は github.com のページを開けないため、`git clone --depth 1 https://github.com/snakers4/silero-vad ~/.cache/torch/hub/snakers4_silero-vad_master`
   して、venv の `whisperx/vads/silero.py` の `torch.hub.load(...)` をそのローカルの場所(source='local')に向ける
5. ウォームアップと完了の印(`.deps-ok`)・設定(WATCH_WHISPER_BACKEND=whisperx, WATCH_WHISPERX_LANGUAGE=ja, SETUP_COMPLETE=true)を書く
6. 確認: `python3 .claude/skills/watch/scripts/setup.py --json` で `whisperx_ready: true`

## できないこと
- Instagram(www.instagram.com と動画の配信元 *.cdninstagram.com)はこの環境のネットワーク設定で止められている。
  Instagram のリールは、スマホやパソコンで保存した動画ファイルをもらうか、益田さんのパソコンの Claude Code で Watch を使う
- 文字起こしは small モデル(日本語は「模試→もし」など聞き間違いがある)。精度が要るときは WATCH_WHISPERX_MODEL=medium などに上げる
