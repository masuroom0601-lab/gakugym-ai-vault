"""表紙→第1話〜第7話(付録まで)を1冊のPDFにする。右開き(日本の漫画の読み順)で、横にめくって読める。
使い方: python3 tools/build_book.py   → published/勇者サークル_全話.pdf
 - 1ページ目=表紙(右ページに単独)。2ページ目以降は見開きが(2,3)(4,5)…になる。
 - 第1話の最初の2ページ(キャラ紹介)と、第7話の付録の2ページが、それぞれ見開きになるよう、必要なら白紙を1枚入れる(付録は第7話の本編のあと、付録の直前に入れる)。
"""
import os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_pdf import load_pages, ROOT
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, DictionaryObject

W, H = 1000, 1414
cover = Image.open(os.path.join(ROOT, "cover", "cover_v3_title.png")).convert("RGB").resize((W, H), Image.LANCZOS)
pages = [("表紙", cover)]
blank = lambda: Image.new("RGB", (W, H), "white")
for ep in range(1, 8):
    ims, k = load_pages(ep)
    for n, im in enumerate(ims, 1):
        if ep == 7 and n == len(ims) - 1 and len(pages) % 2 == 0:  # 付録の先頭が見開きの右ページ(=偶数ページ)に来るよう、付録の直前に白紙を1枚入れる
            pages.append(("白紙", blank()))
        if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
        if not (ep == 7 and n >= len(ims) - 1): im = im.convert("L")  # 白黒ページはグレーで保存(容量を減らす)。付録だけカラー
        pages.append((f"第{ep}話 p{n}", im))
out = os.path.join(ROOT, "published", "勇者サークル_全話.pdf"); os.makedirs(os.path.dirname(out), exist_ok=True)
tmp = out + ".tmp.pdf"
import tempfile
from reportlab.pdfgen import canvas
PW, PH = W * 72 / 150, H * 72 / 150  # 150dpi相当
cv = canvas.Canvas(tmp, pagesize=(PW, PH), pageCompression=1)
with tempfile.TemporaryDirectory() as td:
    for i, (_, p) in enumerate(pages):
        fp = os.path.join(td, f"{i:03d}.jpg"); p.resize((900, 1273), Image.LANCZOS).save(fp, "JPEG", quality=60, optimize=True)  # JPEGにして容量を抑える
        cv.drawImage(fp, 0, 0, PW, PH); cv.showPage()
    cv.save()
r = PdfReader(tmp); w = PdfWriter(); w.append(r)
w._root_object[NameObject("/ViewerPreferences")] = DictionaryObject({NameObject("/Direction"): NameObject("/R2L")})  # 右開き
w._root_object[NameObject("/PageLayout")] = NameObject("/TwoPageRight")  # 見開き表示(1ページ目は単独)
w.add_metadata({"/Title": "勇者サークルを追放されたけど、新しく入ったSNSサークルが楽し過ぎるのでそのまま幸せになります!", "/Author": "masupica / 学生団体CAPS"})
with open(out, "wb") as f: w.write(f)
os.remove(tmp)
print(f"{len(pages)}ページ → {out} ({os.path.getsize(out)/1e6:.1f}MB)")
for i, (n, _) in enumerate(pages, 1):
    if n in ("第1話 p1", "第1話 p3", "第7話 p26", "第7話 p25") or n.startswith("白紙"): print(" ", i, n)
