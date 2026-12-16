"""表紙→第1話〜第7話(付録まで)+D散歩(第8話。付録のあと)を1冊のPDFにする。右開き(日本の漫画の読み順)で、横にめくって読める。
使い方: python3 tools/build_book.py   → published/勇者サークル_全話.pdf
        python3 tools/build_book.py sample   → 全ページ中央に「maspica」の透かしを入れた published/勇者サークル_全話_サンプル版.pdf
 - 1ページ目=表紙(右ページに単独)。2ページ目以降は見開きが(2,3)(4,5)…になる。
 - 第1話の最初の2ページ(キャラ紹介)と、第7話の付録の2ページが、それぞれ見開きになるよう、必要なら白紙を1枚入れる(付録はD散歩のあと・あとがきの直前に置く)。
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
appendix = []  # 第7話の付録(最後の2ページ)は、D散歩のあと・あとがきの直前に置く
for ep in range(1, 9):
    ims, k = load_pages(ep)
    if ep == 8:  # 外伝の表紙(軽い扉)を1ページ挟む
        pages.append(("外伝表紙", Image.open(os.path.join(ROOT, "names", "ep08", "cover.png")).convert("L")))
    for n, im in enumerate(ims, 1):
        if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
        if ep == 7 and n >= len(ims) - 1: appendix.append((f"第{ep}話 p{n}", im)); continue  # 付録だけカラー
        pages.append((f"第{ep}話 p{n}", im.convert("L")))  # 白黒ページはグレーで保存(容量を減らす)
if len(pages) % 2 == 0: pages.append(("白紙", blank()))  # 付録の先頭が見開きの右ページ(=偶数ページ)に来るよう白紙を1枚
pages += appendix
# 巻末: あとがき → 奥付 → 裏表紙(cover/make_backmatter.py で作る。すべてカラー)
for nm, fn in (("あとがき", "backmatter_atogaki.png"), ("奥付", "backmatter_okuduke.png"), ("裏表紙", "backmatter_back.png")):
    pages.append((nm, Image.open(os.path.join(ROOT, "cover", fn)).convert("RGB").resize((W, H), Image.LANCZOS)))
SAMPLE = len(sys.argv) > 1 and sys.argv[1] == "sample"
out = os.path.join(ROOT, "published", "勇者サークル_全話_サンプル版.pdf" if SAMPLE else "勇者サークル_全話.pdf"); os.makedirs(os.path.dirname(out), exist_ok=True)
tmp = out + ".tmp.pdf"
import tempfile
from PIL import ImageDraw, ImageFont
def watermark(p, text="maspica"):
    """ページ中央に、斜めの大きな透かし文字(白い縁つきの半透明の黒。白地でも黒地でも見える)"""
    base = p.convert("RGBA"); w, h = base.size
    f = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc", int(w * 0.17))
    lay = Image.new("RGBA", (w * 2, w), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.text((w, w // 2), text, font=f, anchor="mm", fill=(0, 0, 0, 95), stroke_width=6, stroke_fill=(255, 255, 255, 120))
    lay = lay.rotate(30, resample=Image.BICUBIC, center=(w, w // 2))
    base.alpha_composite(lay, (-(w // 2), h // 2 - w // 2), (w // 2, 0)) if False else base.alpha_composite(lay.crop((w // 2, 0, w // 2 + w, w)), (0, h // 2 - w // 2))
    return base.convert("L") if p.mode == "L" else base.convert("RGB")
from reportlab.pdfgen import canvas
PW, PH = W * 72 / 150, H * 72 / 150  # 150dpi相当
cv = canvas.Canvas(tmp, pagesize=(PW, PH), pageCompression=1)
with tempfile.TemporaryDirectory() as td:
    for i, (_, p) in enumerate(pages):
        p = p.resize((900, 1273), Image.LANCZOS)
        if SAMPLE: p = watermark(p)
        fp = os.path.join(td, f"{i:03d}.jpg"); p.save(fp, "JPEG", quality=60, optimize=True)  # JPEGにして容量を抑える
        cv.drawImage(fp, 0, 0, PW, PH); cv.showPage()
    cv.save()
r = PdfReader(tmp); w = PdfWriter(); w.append(r)
w._root_object[NameObject("/ViewerPreferences")] = DictionaryObject({NameObject("/Direction"): NameObject("/R2L")})  # 右開き
w._root_object[NameObject("/PageLayout")] = NameObject("/TwoPageRight")  # 見開き表示(1ページ目は単独)
w.add_metadata({"/Title": "勇者サークルを追放されたけど、新しく入ったSNSサークルが楽し過ぎるのでそのまま幸せになります!", "/Author": "maspica / 学生団体CAPS"})
with open(out, "wb") as f: w.write(f)
os.remove(tmp)
print(f"{len(pages)}ページ → {out} ({os.path.getsize(out)/1e6:.1f}MB)")
for i, (n, _) in enumerate(pages, 1):
    if n in ("第1話 p1", "第1話 p3", "第7話 p26", "第7話 p25") or n.startswith("白紙"): print(" ", i, n)
